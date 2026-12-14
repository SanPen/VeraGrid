# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Layer assignment phase for the Sugiyama layered pipeline.

The network-simplex strategy assigns the layers that minimize the total
weighted edge length, so blocks sit next to the blocks they exchange signals
with. Nodes pinned to the ``FIRST`` or ``LAST`` layer (the inputs and outputs
of a block diagram) get exclusive outer columns, enforced as constraints of
the same optimization so their neighbours still move next to them.
"""

from __future__ import annotations

from collections import deque

import numpy as np

from VeraGridEngine.Utils.SugiyamaLayered.model import SugiyamaNode
from VeraGridEngine.Utils.SugiyamaLayered.network_simplex import solve_network_simplex
from VeraGridEngine.Utils.SugiyamaLayered.options import LayerConstraint, LayeringStrategy
from VeraGridEngine.Utils.SugiyamaLayered.Phases.node_roles import node_layer_constraint, node_model_order
from VeraGridEngine.Utils.SugiyamaLayered.pipeline import LayoutContext, LayoutPhaseBase


def _layering_strategy(context: LayoutContext) -> LayeringStrategy:
    """Return the configured layering strategy.

    :param context: Pipeline execution context.
    :returns: Configured strategy.
    """
    options: dict[str, object] = context.option_resolver.resolve_for_element(context.graph.layout_options)
    strategy_value: object = options.get("org.vera.sugiyama.layered.layering.strategy",
                                         LayeringStrategy.NETWORK_SIMPLEX)
    strategy: LayeringStrategy = LayeringStrategy.NETWORK_SIMPLEX
    if isinstance(strategy_value, LayeringStrategy):
        strategy = strategy_value
    else:
        strategy = LayeringStrategy.NETWORK_SIMPLEX
    return strategy


def _topological_order(node_ids: list[str], successors: dict[str, set[str]],
                       predecessors: dict[str, set[str]], node_by_id: dict[str, SugiyamaNode]) -> list[str]:
    """Compute a deterministic topological order of the acyclic graph.

    Ready nodes are emitted by model order and then insertion order, so the
    later phases start from an order that follows the model.

    :param node_ids: Node identifiers in insertion order.
    :param successors: Successors of every node.
    :param predecessors: Predecessors of every node.
    :param node_by_id: Node lookup.
    :returns: Ordered node identifiers; nodes left on a cycle are appended last.
    """
    position: dict[str, int] = dict()
    indegree: dict[str, int] = dict()
    index: int
    node_id: str
    for index, node_id in enumerate(node_ids):
        position[node_id] = index
        indegree[node_id] = len(predecessors.get(node_id, set()))

    ready: list[tuple[int, int, str]] = list()
    for node_id in node_ids:
        if indegree[node_id] == 0:
            ready.append((node_model_order(node_by_id.get(node_id, None), position[node_id]),
                          position[node_id], node_id))
        else:
            pass
    ready.sort()
    queue: deque[str] = deque(entry[2] for entry in ready)
    order: list[str] = list()
    emitted: set[str] = set()

    # Kahn's algorithm: a node is emitted once all of its predecessors are.
    while len(queue) > 0:
        current_id: str = queue.popleft()
        order.append(current_id)
        emitted.add(current_id)
        released: list[tuple[int, str]] = list()
        successor_id: str
        for successor_id in successors.get(current_id, set()):
            indegree[successor_id] -= 1
            if indegree[successor_id] == 0:
                released.append((position[successor_id], successor_id))
            else:
                pass
        released.sort()
        for _, successor_id in released:
            queue.append(successor_id)

    # Incomplete acyclic data must not drop nodes from the later phases.
    for node_id in node_ids:
        if node_id in emitted:
            pass
        else:
            order.append(node_id)
    return order


def _longest_path_layers(order: list[str], predecessors: dict[str, set[str]]) -> dict[str, int]:
    """Assign every node the length of the longest path reaching it.

    :param order: Topological order of the nodes.
    :param predecessors: Predecessors of every node.
    :returns: Layer of every node.
    """
    layer_of: dict[str, int] = dict()
    node_id: str
    for node_id in order:
        layer: int = 0
        predecessor_id: str
        for predecessor_id in predecessors.get(node_id, set()):
            candidate: int = layer_of.get(predecessor_id, 0) + 1
            if candidate > layer:
                layer = candidate
            else:
                pass
        layer_of[node_id] = layer
    return layer_of


class _PinnedNodes:
    """Nodes pinned to the exclusive first and last layers.

    A pin is only honoured when it agrees with the edge directions: a node
    pinned first must have no predecessor and a node pinned last no
    successor, otherwise the pin is ignored.
    """

    __slots__ = ("_first", "_last")

    def __init__(self, node_ids: list[str], node_by_id: dict[str, SugiyamaNode],
                 successors: dict[str, set[str]], predecessors: dict[str, set[str]]) -> None:
        """Collect the honoured pins.

        :param node_ids: Node identifiers.
        :param node_by_id: Node lookup.
        :param successors: Successors of every node in the acyclic graph.
        :param predecessors: Predecessors of every node in the acyclic graph.
        :return: None.
        """
        self._first: set[str] = set()
        self._last: set[str] = set()
        node_id: str
        for node_id in node_ids:
            constraint: LayerConstraint = node_layer_constraint(node_by_id.get(node_id, None))
            if constraint is LayerConstraint.FIRST and len(predecessors.get(node_id, set())) == 0:
                self._first.add(node_id)
            elif constraint is LayerConstraint.LAST and len(successors.get(node_id, set())) == 0:
                self._last.add(node_id)
            else:
                pass

    def is_first(self, node_id: str) -> bool:
        """Return whether a node is pinned to the first layer.

        :param node_id: Node identifier.
        :return: Whether the node is pinned first.
        """
        return node_id in self._first

    def is_last(self, node_id: str) -> bool:
        """Return whether a node is pinned to the last layer.

        :param node_id: Node identifier.
        :return: Whether the node is pinned last.
        """
        return node_id in self._last

    def has_first(self) -> bool:
        """Return whether any node is pinned to the first layer.

        :return: Whether a first layer exists.
        """
        return len(self._first) > 0

    def has_last(self) -> bool:
        """Return whether any node is pinned to the last layer.

        :return: Whether a last layer exists.
        """
        return len(self._last) > 0


def _edge_multiplicity(context: LayoutContext) -> dict[tuple[str, str], int]:
    """Count the oriented edges between every ordered node pair.

    Parallel wires between two blocks are each drawn, so each one weighs in
    the edge-length objective.

    :param context: Pipeline execution context.
    :returns: Number of edges per (source, target) pair, self loops excluded.
    """
    multiplicity: dict[tuple[str, str], int] = dict()
    entry: dict[str, str | bool | None]
    for entry in context.phase_state.oriented_edges:
        source_id: str = str(entry["source"])
        target_id: str = str(entry["target"])
        if source_id == target_id:
            pass
        else:
            key: tuple[str, str] = (source_id, target_id)
            multiplicity[key] = multiplicity.get(key, 0) + 1
    return multiplicity


def _network_simplex_layers(node_ids: list[str], multiplicity: dict[tuple[str, str], int],
                            pinned: _PinnedNodes) -> dict[str, int] | None:
    """Assign layers minimizing the weighted total edge length.

    A virtual source node ``S`` and, when needed, a virtual sink ``T`` make the
    problem connected and express the exclusive outer layers:

    * ``S -> v`` with length 1 keeps every unpinned node right of the first
      layer; pinned-first nodes get length 0 and a dominant weight that pulls
      them onto ``S``'s layer.
    * ``v -> T`` with length 1 keeps every unpinned node left of the last
      layer; pinned-last nodes get length 0 and a dominant weight.

    :param node_ids: Node identifiers.
    :param multiplicity: Number of edges per ordered node pair.
    :param pinned: Nodes pinned to the outer layers.
    :returns: Layer of every node, or ``None`` when the solver could not run.
    """
    index_of: dict[str, int] = dict()
    index: int
    node_id: str
    for index, node_id in enumerate(node_ids):
        index_of[node_id] = index
    source_index: int = len(node_ids)
    sink_index: int = len(node_ids) + 1
    node_count: int = len(node_ids) + (2 if pinned.has_last() else 1)
    edge_count: int = len(multiplicity) + len(node_ids) + (len(node_ids) if pinned.has_last() else 0)
    tails: np.ndarray = np.zeros(edge_count, dtype=np.int64)
    heads: np.ndarray = np.zeros(edge_count, dtype=np.int64)
    minlens: np.ndarray = np.zeros(edge_count, dtype=np.int64)
    weights: np.ndarray = np.zeros(edge_count, dtype=np.int64)
    dominant_weight: int = sum(multiplicity.values()) + 1
    edge: int = 0

    # Real edges: one layer apart at least, weighted by how many wires they hold.
    pair: tuple[str, str]
    count: int
    for pair, count in multiplicity.items():
        tails[edge] = index_of[pair[0]]
        heads[edge] = index_of[pair[1]]
        minlens[edge] = 1
        weights[edge] = count
        edge += 1

    # Virtual source edges: the first layer and the connectivity of the problem.
    for node_id in node_ids:
        tails[edge] = source_index
        heads[edge] = index_of[node_id]
        if pinned.is_first(node_id):
            minlens[edge] = 0
            weights[edge] = dominant_weight
        else:
            minlens[edge] = 1 if pinned.has_first() else 0
            weights[edge] = 0
        edge += 1

    # Virtual sink edges: the exclusive last layer.
    if pinned.has_last():
        for node_id in node_ids:
            tails[edge] = index_of[node_id]
            heads[edge] = sink_index
            if pinned.is_last(node_id):
                minlens[edge] = 0
                weights[edge] = dominant_weight
            else:
                minlens[edge] = 1
                weights[edge] = 0
            edge += 1
    else:
        pass

    ranks: np.ndarray
    solved: bool
    ranks, solved = solve_network_simplex(node_count, tails, heads, minlens, weights, 50 * edge_count + 100)
    layer_of: dict[str, int] | None = None
    if solved:
        layer_of = dict()
        for node_id in node_ids:
            layer_of[node_id] = int(ranks[index_of[node_id]] - ranks[source_index])
    else:
        layer_of = None
    return layer_of


def _pin_outer_layers(layer_of: dict[str, int], pinned: _PinnedNodes) -> None:
    """Place pinned nodes exactly on the exclusive outer layers.

    The optimization already favours these layers; this step makes them
    exact for every strategy. Pinned-first nodes have no predecessor and
    pinned-last nodes no successor, so no edge changes direction.

    :param layer_of: Layer of every node, modified in place.
    :param pinned: Nodes pinned to the outer layers.
    :return: None.
    """
    node_id: str
    shift: int = 1 if pinned.has_first() else 0
    inner_minimum: int | None = None
    for node_id, layer in layer_of.items():
        if pinned.is_first(node_id) or pinned.is_last(node_id):
            pass
        elif inner_minimum is None or layer < inner_minimum:
            inner_minimum = layer
        else:
            pass
    inner_offset: int = 0 if inner_minimum is None else inner_minimum

    # Unpinned nodes start right after the first layer.
    inner_maximum: int = shift - 1
    for node_id in list(layer_of):
        if pinned.is_first(node_id) or pinned.is_last(node_id):
            pass
        else:
            layer_of[node_id] = layer_of[node_id] - inner_offset + shift
            if layer_of[node_id] > inner_maximum:
                inner_maximum = layer_of[node_id]
            else:
                pass

    for node_id in list(layer_of):
        if pinned.is_first(node_id):
            layer_of[node_id] = 0
        elif pinned.is_last(node_id):
            layer_of[node_id] = inner_maximum + 1
        else:
            pass


def _place_isolated_nodes(layer_of: dict[str, int], successors: dict[str, set[str]],
                          predecessors: dict[str, set[str]], pinned: _PinnedNodes) -> None:
    """Put unconnected unpinned nodes on the first inner layer.

    Nothing constrains their layer, so they are kept at the left, where the
    reader starts, instead of wherever the optimization left them.

    :param layer_of: Layer of every node, modified in place.
    :param successors: Successors of every node.
    :param predecessors: Predecessors of every node.
    :param pinned: Nodes pinned to the outer layers.
    :return: None.
    """
    first_inner_layer: int = 1 if pinned.has_first() else 0
    node_id: str
    for node_id in list(layer_of):
        isolated: bool = len(successors.get(node_id, set())) == 0 and len(predecessors.get(node_id, set())) == 0
        if isolated and not pinned.is_first(node_id) and not pinned.is_last(node_id):
            layer_of[node_id] = first_inner_layer
        else:
            pass


def _normalize_layers(layer_of: dict[str, int]) -> dict[str, int]:
    """Compact the used layer ids into a dense zero-based range.

    :param layer_of: Layer assignment to normalize.
    :returns: Dense layer assignment.
    """
    used_layers: list[int] = sorted(set(layer_of.values()))
    remap: dict[int, int] = dict()
    layer_index: int
    layer_value: int
    for layer_index, layer_value in enumerate(used_layers):
        remap[layer_value] = layer_index
    normalized_layers: dict[str, int] = dict()
    node_id: str
    original_layer: int
    for node_id, original_layer in layer_of.items():
        normalized_layers[node_id] = remap[original_layer]
    return normalized_layers


def _ensure_adjacency(node_ids: list[str], adjacency: dict[str, set[str]]) -> dict[str, set[str]]:
    """Return an adjacency table holding an entry for every node.

    :param node_ids: Node identifiers present in the graph.
    :param adjacency: Adjacency produced by the cycle-breaking phase, possibly empty.
    :returns: Adjacency with one set per node.
    """
    complete: dict[str, set[str]] = dict()
    node_id: str
    for node_id in node_ids:
        complete[node_id] = adjacency.get(node_id, set())
    return complete


class LayeringPhase(LayoutPhaseBase):
    """Assign graph nodes to discrete layers."""

    __slots__ = ()
    name: str = "layering"

    def run(self, context: LayoutContext) -> None:
        """Compute the layer assignment for the current graph.

        :param context: Pipeline execution context.
        :returns: ``None``.
        """
        node_ids: list[str] = list()
        seen: set[str] = set()
        node: SugiyamaNode
        for node in context.graph.children:
            # Identifiers are the node keys of every phase; a repeated one is
            # the same node and is laid out once.
            if node.identifier in seen:
                pass
            else:
                seen.add(node.identifier)
                node_ids.append(node.identifier)
        node_by_id: dict[str, SugiyamaNode] = context.graph.node_by_id()
        strategy: LayeringStrategy = _layering_strategy(context)
        successors: dict[str, set[str]] = _ensure_adjacency(node_ids, context.phase_state.dag_successors)
        predecessors: dict[str, set[str]] = _ensure_adjacency(node_ids, context.phase_state.dag_predecessors)
        order: list[str] = _topological_order(node_ids, successors, predecessors, node_by_id)
        pinned: _PinnedNodes = _PinnedNodes(node_ids, node_by_id, successors, predecessors)

        layer_of: dict[str, int] | None = None
        if strategy in (LayeringStrategy.NETWORK_SIMPLEX, LayeringStrategy.INTERACTIVE):
            layer_of = _network_simplex_layers(node_ids, _edge_multiplicity(context), pinned)
        else:
            layer_of = None

        if layer_of is None:
            # Longest path is the requested strategy, or the fallback when the
            # acyclic data is incomplete.
            layer_of = _longest_path_layers(order, predecessors)
        else:
            pass

        _pin_outer_layers(layer_of, pinned)
        _place_isolated_nodes(layer_of, successors, predecessors, pinned)
        normalized_layer_of: dict[str, int] = _normalize_layers(layer_of)

        context.phase_state.topological_order.clear()
        context.phase_state.topological_order.extend(order)
        context.phase_state.layer_of.clear()
        context.phase_state.layer_of.update(normalized_layer_of)
        context.report.add_note(f"Layering ({strategy.name}) assigned {len(set(normalized_layer_of.values()))} "
                                f"layer(s) to {len(node_ids)} node(s).")
