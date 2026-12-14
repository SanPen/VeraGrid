# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Network simplex solver for integer difference constraints on a DAG.

Gansner, Koutsofios, North and Vo, "A technique for drawing directed graphs"
(IEEE TSE, 1993) solve two problems of the layered drawing with the same
linear program::

    minimize    sum_e weight(e) * (rank(head(e)) - rank(tail(e)))
    subject to  rank(head(e)) - rank(tail(e)) >= minlen(e)   for every edge e

Layer assignment uses it with unit ``minlen`` to obtain short edges, and the
orthogonal coordinate assignment uses it on an auxiliary graph to obtain
straight edges. Edges are addressed by index, so parallel edges are allowed.
The graph must be acyclic and connected when its directions are ignored.
"""

from __future__ import annotations

import numba as nb
import numpy as np


@nb.njit(cache=True)
def _build_incidence(node_count: int, tails: np.ndarray, heads: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Build the compressed incidence lists of every node.

    :param node_count: Number of nodes.
    :param tails: Tail node of every edge.
    :param heads: Head node of every edge.
    :return: Pointer array (``node_count + 1``) and incident edge indices.
    """
    edge_count: int = tails.shape[0]
    degree: np.ndarray = np.zeros(node_count + 1, dtype=np.int64)
    edge: int
    for edge in range(edge_count):
        degree[tails[edge] + 1] += 1
        degree[heads[edge] + 1] += 1

    # Prefix sums turn the degrees into the start offset of each node list.
    pointer: np.ndarray = np.zeros(node_count + 1, dtype=np.int64)
    node: int
    for node in range(node_count):
        pointer[node + 1] = pointer[node] + degree[node + 1]

    fill: np.ndarray = pointer[:node_count].copy()
    incident: np.ndarray = np.zeros(2 * edge_count, dtype=np.int64)
    for edge in range(edge_count):
        incident[fill[tails[edge]]] = edge
        fill[tails[edge]] += 1
        incident[fill[heads[edge]]] = edge
        fill[heads[edge]] += 1
    return pointer, incident


@nb.njit(cache=True)
def _initial_ranks(node_count: int, tails: np.ndarray, heads: np.ndarray, minlens: np.ndarray,
                   pointer: np.ndarray, incident: np.ndarray) -> tuple[np.ndarray, bool]:
    """Assign feasible ranks by longest paths towards the sinks.

    Sinks get rank zero and every other node the smallest rank that keeps all
    of its outgoing edges feasible, which is a valid start for the simplex.

    :param node_count: Number of nodes.
    :param tails: Tail node of every edge.
    :param heads: Head node of every edge.
    :param minlens: Minimum length of every edge.
    :param pointer: Incidence pointer array.
    :param incident: Incident edge indices.
    :return: Initial ranks and whether the graph is acyclic.
    """
    out_degree: np.ndarray = np.zeros(node_count, dtype=np.int64)
    edge: int
    for edge in range(tails.shape[0]):
        out_degree[tails[edge]] += 1

    # Kahn's algorithm on reversed edges emits every node after all of its
    # successors, so each rank is final when the node is emitted.
    queue: np.ndarray = np.zeros(node_count, dtype=np.int64)
    queue_end: int = 0
    node: int
    for node in range(node_count):
        if out_degree[node] == 0:
            queue[queue_end] = node
            queue_end += 1
        else:
            pass

    ranks: np.ndarray = np.zeros(node_count, dtype=np.int64)
    assigned: np.ndarray = np.zeros(node_count, dtype=np.bool_)
    queue_start: int = 0
    while queue_start < queue_end:
        node = queue[queue_start]
        queue_start += 1
        has_successor: bool = False
        best: int = 0
        position: int
        for position in range(pointer[node], pointer[node + 1]):
            edge = incident[position]
            if tails[edge] == node:
                candidate: int = ranks[heads[edge]] - minlens[edge]
                if not has_successor or candidate < best:
                    best = candidate
                    has_successor = True
                else:
                    pass
            else:
                pass
        if has_successor:
            ranks[node] = best
        else:
            ranks[node] = 0
        assigned[node] = True

        # Predecessors whose successors are all ranked become ready.
        for position in range(pointer[node], pointer[node + 1]):
            edge = incident[position]
            if heads[edge] == node:
                out_degree[tails[edge]] -= 1
                if out_degree[tails[edge]] == 0:
                    queue[queue_end] = tails[edge]
                    queue_end += 1
                else:
                    pass
            else:
                pass

    return ranks, queue_end == node_count


@nb.njit(cache=True)
def _slack(edge: int, ranks: np.ndarray, tails: np.ndarray, heads: np.ndarray, minlens: np.ndarray) -> int:
    """Return how much one edge exceeds its minimum length.

    :param edge: Edge index.
    :param ranks: Current ranks.
    :param tails: Tail node of every edge.
    :param heads: Head node of every edge.
    :param minlens: Minimum length of every edge.
    :return: Slack of the edge.
    """
    return ranks[heads[edge]] - ranks[tails[edge]] - minlens[edge]


@nb.njit(cache=True)
def _feasible_tree(node_count: int, tails: np.ndarray, heads: np.ndarray, minlens: np.ndarray,
                   pointer: np.ndarray, incident: np.ndarray, ranks: np.ndarray,
                   tree_edge: np.ndarray) -> bool:
    """Grow a spanning tree of tight edges, shifting ranks when it stalls.

    :param node_count: Number of nodes.
    :param tails: Tail node of every edge.
    :param heads: Head node of every edge.
    :param minlens: Minimum length of every edge.
    :param pointer: Incidence pointer array.
    :param incident: Incident edge indices.
    :param ranks: Ranks, modified in place.
    :param tree_edge: Tree membership of every edge, filled in place.
    :return: Whether the tree spans every node.
    """
    in_tree: np.ndarray = np.zeros(node_count, dtype=np.bool_)
    stack: np.ndarray = np.zeros(node_count, dtype=np.int64)
    in_tree[0] = True
    tree_size: int = 1
    spanning: bool = True
    growing: bool = True

    while growing:
        # Add every node reachable from the tree through tight edges.
        stack_size: int = 0
        node: int
        for node in range(node_count):
            if in_tree[node]:
                stack[stack_size] = node
                stack_size += 1
            else:
                pass
        while stack_size > 0:
            stack_size -= 1
            node = stack[stack_size]
            position: int
            for position in range(pointer[node], pointer[node + 1]):
                edge: int = incident[position]
                other: int = heads[edge] if tails[edge] == node else tails[edge]
                if not in_tree[other] and _slack(edge, ranks, tails, heads, minlens) == 0:
                    in_tree[other] = True
                    tree_edge[edge] = True
                    tree_size += 1
                    stack[stack_size] = other
                    stack_size += 1
                else:
                    pass

        if tree_size == node_count:
            growing = False
        else:
            # The tree stalls: the incident edge with the least slack is made
            # tight by shifting the whole tree, which keeps it feasible.
            best_edge: int = -1
            best_slack: int = 0
            edge = 0
            for edge in range(tails.shape[0]):
                if in_tree[tails[edge]] != in_tree[heads[edge]]:
                    current: int = _slack(edge, ranks, tails, heads, minlens)
                    if best_edge < 0 or current < best_slack:
                        best_edge = edge
                        best_slack = current
                    else:
                        pass
                else:
                    pass
            if best_edge < 0:
                # A disconnected graph has no spanning tree.
                spanning = False
                growing = False
            else:
                delta: int = best_slack if in_tree[tails[best_edge]] else -best_slack
                for node in range(node_count):
                    if in_tree[node]:
                        ranks[node] += delta
                    else:
                        pass
    return spanning


@nb.njit(cache=True)
def _tree_order(node_count: int, tails: np.ndarray, heads: np.ndarray, pointer: np.ndarray,
                incident: np.ndarray, tree_edge: np.ndarray, low: np.ndarray, lim: np.ndarray,
                parent: np.ndarray, parent_edge: np.ndarray, postorder: np.ndarray) -> None:
    """Number the tree in postorder from node zero.

    ``lim`` is the postorder number of a node and ``low`` the smallest number
    in its subtree, so membership in a subtree is an interval test.

    :param node_count: Number of nodes.
    :param tails: Tail node of every edge.
    :param heads: Head node of every edge.
    :param pointer: Incidence pointer array.
    :param incident: Incident edge indices.
    :param tree_edge: Tree membership of every edge.
    :param low: Smallest postorder number of each subtree, filled in place.
    :param lim: Postorder number of each node, filled in place.
    :param parent: Tree parent of each node, filled in place.
    :param parent_edge: Edge to the tree parent, filled in place.
    :param postorder: Nodes in postorder, filled in place.
    :return: None.
    """
    stack: np.ndarray = np.zeros(node_count, dtype=np.int64)
    cursor: np.ndarray = np.zeros(node_count, dtype=np.int64)
    visited: np.ndarray = np.zeros(node_count, dtype=np.bool_)
    node: int
    for node in range(node_count):
        cursor[node] = pointer[node]
        low[node] = node_count + 1
    parent[0] = -1
    parent_edge[0] = -1
    visited[0] = True
    stack[0] = 0
    stack_size: int = 1
    counter: int = 1

    # Iterative depth-first search: a node is numbered when all of its tree
    # children have been numbered.
    while stack_size > 0:
        node = stack[stack_size - 1]
        advanced: bool = False
        while cursor[node] < pointer[node + 1] and not advanced:
            edge: int = incident[cursor[node]]
            cursor[node] += 1
            if tree_edge[edge]:
                other: int = heads[edge] if tails[edge] == node else tails[edge]
                if not visited[other]:
                    visited[other] = True
                    parent[other] = node
                    parent_edge[other] = edge
                    stack[stack_size] = other
                    stack_size += 1
                    advanced = True
                else:
                    pass
            else:
                pass
        if not advanced:
            stack_size -= 1
            lim[node] = counter
            postorder[counter - 1] = node
            if low[node] > counter:
                low[node] = counter
            else:
                pass
            if parent[node] >= 0 and low[parent[node]] > low[node]:
                low[parent[node]] = low[node]
            else:
                pass
            counter += 1
        else:
            pass


@nb.njit(cache=True)
def _cut_values(node_count: int, tails: np.ndarray, weights: np.ndarray, pointer: np.ndarray,
                incident: np.ndarray, tree_edge: np.ndarray, parent_edge: np.ndarray,
                postorder: np.ndarray, cut: np.ndarray) -> None:
    """Compute the cut value of every tree edge from the leaves up.

    The cut value of a tree edge is the weight of the edges crossing the cut
    it defines in its own direction minus those crossing it backwards. It is
    derived locally from the cut values of the child tree edges.

    :param node_count: Number of nodes.
    :param tails: Tail node of every edge.
    :param weights: Weight of every edge.
    :param pointer: Incidence pointer array.
    :param incident: Incident edge indices.
    :param tree_edge: Tree membership of every edge.
    :param parent_edge: Edge to the tree parent of each node.
    :param postorder: Nodes in postorder.
    :param cut: Cut value of every edge, filled in place for tree edges.
    :return: None.
    """
    index: int
    for index in range(node_count):
        child: int = postorder[index]
        own_edge: int = parent_edge[child]
        if own_edge >= 0:
            child_is_tail: bool = tails[own_edge] == child
            value: int = weights[own_edge]
            position: int
            for position in range(pointer[child], pointer[child + 1]):
                edge: int = incident[position]
                if edge != own_edge:
                    is_out_edge: bool = tails[edge] == child
                    points_to_head: bool = is_out_edge == child_is_tail
                    if points_to_head:
                        value += weights[edge]
                    else:
                        value -= weights[edge]
                    # A tree edge other than the parent edge leads to a child,
                    # whose own cut value is already known.
                    if tree_edge[edge]:
                        if points_to_head:
                            value -= cut[edge]
                        else:
                            value += cut[edge]
                    else:
                        pass
                else:
                    pass
            cut[own_edge] = value
        else:
            pass


@nb.njit(cache=True)
def _ranks_from_tree(node_count: int, tails: np.ndarray, minlens: np.ndarray, parent: np.ndarray,
                     parent_edge: np.ndarray, postorder: np.ndarray, ranks: np.ndarray) -> None:
    """Recompute ranks so every tree edge is tight.

    Parents are processed before their children by walking the postorder
    backwards.

    :param node_count: Number of nodes.
    :param tails: Tail node of every edge.
    :param minlens: Minimum length of every edge.
    :param parent: Tree parent of each node.
    :param parent_edge: Edge to the tree parent of each node.
    :param postorder: Nodes in postorder.
    :param ranks: Ranks, modified in place.
    :return: None.
    """
    index: int
    for index in range(node_count - 1, -1, -1):
        node: int = postorder[index]
        edge: int = parent_edge[node]
        if edge >= 0:
            if tails[edge] == node:
                ranks[node] = ranks[parent[node]] - minlens[edge]
            else:
                ranks[node] = ranks[parent[node]] + minlens[edge]
        else:
            pass


@nb.njit(cache=True)
def solve_network_simplex(node_count: int, tails: np.ndarray, heads: np.ndarray, minlens: np.ndarray,
                          weights: np.ndarray, max_iterations: int) -> tuple[np.ndarray, bool]:
    """Minimize the weighted edge lengths subject to the minimum lengths.

    :param node_count: Number of nodes.
    :param tails: Tail node of every edge (int64).
    :param heads: Head node of every edge (int64).
    :param minlens: Minimum length of every edge, any sign (int64).
    :param weights: Non-negative weight of every edge (int64).
    :param max_iterations: Maximum number of tree exchanges.
    :return: Ranks normalized to a minimum of zero, and whether the solver ran.
        It does not run on a cyclic or disconnected graph, whose ranks are then
        only the feasible longest-path start (zero when cyclic).
    """
    edge_count: int = tails.shape[0]
    pointer: np.ndarray
    incident: np.ndarray
    pointer, incident = _build_incidence(node_count, tails, heads)
    ranks: np.ndarray
    acyclic: bool
    ranks, acyclic = _initial_ranks(node_count, tails, heads, minlens, pointer, incident)
    solved: bool = False

    if node_count == 0:
        solved = True
    elif not acyclic:
        ranks = np.zeros(node_count, dtype=np.int64)
    else:
        tree_edge: np.ndarray = np.zeros(edge_count, dtype=np.bool_)
        if _feasible_tree(node_count, tails, heads, minlens, pointer, incident, ranks, tree_edge):
            solved = True
            low: np.ndarray = np.zeros(node_count, dtype=np.int64)
            lim: np.ndarray = np.zeros(node_count, dtype=np.int64)
            parent: np.ndarray = np.zeros(node_count, dtype=np.int64)
            parent_edge: np.ndarray = np.zeros(node_count, dtype=np.int64)
            postorder: np.ndarray = np.zeros(node_count, dtype=np.int64)
            cut: np.ndarray = np.zeros(edge_count, dtype=np.int64)
            _tree_order(node_count, tails, heads, pointer, incident, tree_edge, low, lim, parent, parent_edge,
                        postorder)
            _cut_values(node_count, tails, weights, pointer, incident, tree_edge, parent_edge, postorder, cut)

            iteration: int = 0
            improving: bool = True
            while improving and iteration < max_iterations:
                # A tree edge with a negative cut value can leave the tree and
                # lower the objective.
                leaving: int = -1
                edge: int = 0
                while edge < edge_count and leaving < 0:
                    if tree_edge[edge] and cut[edge] < 0:
                        leaving = edge
                    else:
                        pass
                    edge += 1

                if leaving < 0:
                    improving = False
                else:
                    # The entering edge crosses the same cut in the opposite
                    # direction with the least slack, keeping ranks feasible.
                    tail_node: int = tails[leaving]
                    head_node: int = heads[leaving]
                    subtree_root: int = tail_node
                    flip: bool = False
                    if lim[tail_node] > lim[head_node]:
                        subtree_root = head_node
                        flip = True
                    else:
                        pass
                    subtree_low: int = low[subtree_root]
                    subtree_lim: int = lim[subtree_root]
                    entering: int = -1
                    entering_slack: int = 0
                    for edge in range(edge_count):
                        tail_inside: bool = subtree_low <= lim[tails[edge]] <= subtree_lim
                        head_inside: bool = subtree_low <= lim[heads[edge]] <= subtree_lim
                        if flip == tail_inside and flip != head_inside:
                            current: int = _slack(edge, ranks, tails, heads, minlens)
                            if entering < 0 or current < entering_slack:
                                entering = edge
                                entering_slack = current
                            else:
                                pass
                        else:
                            pass

                    if entering < 0:
                        improving = False
                    else:
                        tree_edge[leaving] = False
                        tree_edge[entering] = True
                        _tree_order(node_count, tails, heads, pointer, incident, tree_edge, low, lim, parent,
                                    parent_edge, postorder)
                        _cut_values(node_count, tails, weights, pointer, incident, tree_edge, parent_edge,
                                    postorder, cut)
                        _ranks_from_tree(node_count, tails, minlens, parent, parent_edge, postorder, ranks)
                        iteration += 1
        else:
            pass

    if node_count > 0:
        ranks = ranks - ranks.min()
    else:
        pass
    return ranks, solved
