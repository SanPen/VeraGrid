# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Port-aware crossing minimization for the Sugiyama layered pipeline.

Blocks have several ordered ports, so two wires entering the same block cross
when their sources are ordered against the port order. Every position used
here is therefore a port position: the index of the node in its layer plus
the relative height of the port on the node. Connected components stay
contiguous in every layer so they can be drawn as separate bands, and the
exclusive input and output layers keep their port order. With a flexible
interface order those layers may leave port order, but only when that saves
crossings, and only as far as needed.
"""

from __future__ import annotations

from typing import Any

from VeraGridEngine.Utils.SugiyamaLayered.Phases.cycle_breaking import FlatEdge
from VeraGridEngine.Utils.SugiyamaLayered.Phases.geometry import EdgeEndpointGeometry, component_bands
from VeraGridEngine.Utils.SugiyamaLayered.Phases.long_edges import VirtualNode
from VeraGridEngine.Utils.SugiyamaLayered.Phases.node_roles import node_layer_constraint, node_model_order
from VeraGridEngine.Utils.SugiyamaLayered.model import SugiyamaNode
from VeraGridEngine.Utils.SugiyamaLayered.options import CrossingMinimizationStrategy, LayerConstraint
from VeraGridEngine.Utils.SugiyamaLayered.pipeline import LayoutContext, LayoutPhaseBase


def _crossing_strategy(context: LayoutContext) -> CrossingMinimizationStrategy:
    """Return the configured crossing-minimization strategy.

    :param context: Shared pipeline context.
    :returns: Configured strategy.
    """
    options: dict[str, Any] = context.option_resolver.resolve_for_element(context.graph.layout_options)
    strategy_value: Any = options.get("org.vera.sugiyama.layered.crossingMinimization.strategy",
                                      CrossingMinimizationStrategy.LAYER_SWEEP)
    strategy: CrossingMinimizationStrategy = CrossingMinimizationStrategy.LAYER_SWEEP
    if isinstance(strategy_value, CrossingMinimizationStrategy):
        strategy = strategy_value
    else:
        strategy = CrossingMinimizationStrategy.LAYER_SWEEP
    return strategy


def _flexible_interface_order(context: LayoutContext) -> bool:
    """Return whether the interface layers may leave their port order.

    :param context: Shared pipeline context.
    :returns: Whether the input and output columns are reordered to save crossings.
    """
    options: dict[str, Any] = context.option_resolver.resolve_for_element(context.graph.layout_options)
    value: Any = options.get("org.vera.sugiyama.layered.crossingMinimization.flexibleInterfaceOrder", False)
    flexible: bool = False
    if isinstance(value, bool):
        flexible = value
    else:
        flexible = False
    return flexible


def _copy_layers(layers: dict[int, list[str]]) -> dict[int, list[str]]:
    """Return an independent copy of a layer ordering.

    :param layers: Layer ordering to copy.
    :returns: Copied ordering.
    """
    copied_layers: dict[int, list[str]] = dict()
    layer_id: int
    nodes: list[str]
    for layer_id, nodes in layers.items():
        copied_layers[layer_id] = list(nodes)
    return copied_layers


def _build_expanded_adjacency(
        expanded_edges: list[tuple[str, str, str, int]],
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Build successor and predecessor tables for the expanded graph.

    :param expanded_edges: Expanded segments ``(edge id, source, target, hop)``.
    :returns: Successor and predecessor tables.
    """
    successors: dict[str, set[str]] = dict()
    predecessors: dict[str, set[str]] = dict()
    source_id: str
    target_id: str
    for _, source_id, target_id, _ in expanded_edges:
        if source_id in successors:
            successors[source_id].add(target_id)
        else:
            successors[source_id] = set((target_id,))
        if target_id in predecessors:
            predecessors[target_id].add(source_id)
        else:
            predecessors[target_id] = set((source_id,))
    return successors, predecessors


def _build_order_in_layer(layers: dict[int, list[str]]) -> dict[str, int]:
    """Build the index of every node inside its layer.

    :param layers: Layer ordering.
    :returns: Index of every node.
    """
    order_in_layer: dict[str, int] = dict()
    nodes: list[str]
    for nodes in layers.values():
        index: int
        node_id: str
        for index, node_id in enumerate(nodes):
            order_in_layer[node_id] = index
    return order_in_layer


class _Segment:
    """One expanded edge segment between two adjacent layers.

    :param upper: Node on the lower-index layer.
    :param lower: Node on the next layer.
    :param upper_fraction: Relative height of the port on ``upper``.
    :param lower_fraction: Relative height of the port on ``lower``.
    """

    __slots__ = ("upper", "lower", "upper_fraction", "lower_fraction")

    def __init__(self, upper: str, lower: str, upper_fraction: float, lower_fraction: float) -> None:
        """Store one segment.

        :param upper: Node on the lower-index layer.
        :param lower: Node on the next layer.
        :param upper_fraction: Relative height of the port on ``upper``.
        :param lower_fraction: Relative height of the port on ``lower``.
        :return: None.
        """
        self.upper: str = upper
        self.lower: str = lower
        self.upper_fraction: float = upper_fraction
        self.lower_fraction: float = lower_fraction


class _OrderingProblem:
    """Static data of the ordering problem: segments, components and fixed layers."""

    __slots__ = ("_layer_ids", "_segments_below", "_component_rank", "_interface_layers", "_fixed_layers",
                 "_static_key")

    def __init__(self, context: LayoutContext, layers: dict[int, list[str]], keep_interface_order: bool) -> None:
        """Collect segments, component ranks and fixed layers.

        :param context: Shared pipeline context after the long-edge phase.
        :param layers: Initial layer ordering.
        :param keep_interface_order: Whether the interface layers are fixed in port order;
            otherwise they are reordered like any other layer.
        :return: None.
        """
        expanded_nodes: dict[str, VirtualNode] = context.phase_state.expanded_nodes
        node_by_id: dict[str, SugiyamaNode] = context.graph.node_by_id()
        flat_edges: list[FlatEdge] = context.phase_state.flat_edges
        geometry: EdgeEndpointGeometry = EdgeEndpointGeometry(context.graph, flat_edges)
        layer_of: dict[str, int] = dict()
        layer_id: int
        nodes: list[str]
        node_id: str
        for layer_id, nodes in layers.items():
            for node_id in nodes:
                layer_of[node_id] = layer_id

        self._layer_ids: list[int] = sorted(layers)
        self._segments_below: dict[int, list[_Segment]] = dict()
        for layer_id in self._layer_ids:
            self._segments_below[layer_id] = list()

        # Only segments joining adjacent layers take part in crossings; self
        # loops are routed separately.
        edge_id: str
        source_id: str
        target_id: str
        for edge_id, source_id, target_id, _ in context.phase_state.expanded_edges:
            source_layer: int | None = layer_of.get(source_id, None)
            target_layer: int | None = layer_of.get(target_id, None)
            if source_layer is not None and target_layer is not None and target_layer == source_layer + 1:
                self._segments_below[source_layer].append(_Segment(
                    upper=source_id,
                    lower=target_id,
                    upper_fraction=_port_fraction(edge_id, source_id, geometry, expanded_nodes, node_by_id),
                    lower_fraction=_port_fraction(edge_id, target_id, geometry, expanded_nodes, node_by_id),
                ))
            else:
                pass

        self._component_rank: dict[str, int] = component_bands(context)
        self._interface_layers: set[int] = _fixed_layers(layers, node_by_id)
        self._fixed_layers: set[int] = set(self._interface_layers) if keep_interface_order else set()

        # Static key of every node: component band first, then model order.
        self._static_key: dict[str, tuple[int, int]] = dict()
        index: int
        for layer_id in self._layer_ids:
            for index, node_id in enumerate(layers[layer_id]):
                self._static_key[node_id] = (self._component_rank.get(node_id, 0),
                                             node_model_order(node_by_id.get(node_id, None), index))

    def layer_ids(self) -> list[int]:
        """Return the layer identifiers in flow order.

        :return: Sorted layer identifiers.
        """
        return self._layer_ids

    def has_interface_layers(self) -> bool:
        """Return whether some layer holds only interface nodes.

        :return: Whether there is an input or output column.
        """
        return len(self._interface_layers) > 0

    def is_fixed(self, layer_id: int) -> bool:
        """Return whether a layer keeps its model order.

        :param layer_id: Layer identifier.
        :return: Whether the layer is an exclusive input or output layer.
        """
        return layer_id in self._fixed_layers

    def component_rank(self, node_id: str) -> int:
        """Return the band of the component owning a node.

        :param node_id: Real or dummy node.
        :return: Component rank.
        """
        return self._component_rank.get(node_id, 0)

    def initial_order(self, layers: dict[int, list[str]]) -> dict[int, list[str]]:
        """Group every layer by component band, keeping the incoming order inside each band.

        Fixed layers are sorted by model order inside each band.

        :param layers: Incoming ordering.
        :return: Grouped ordering.
        """
        grouped: dict[int, list[str]] = dict()
        layer_id: int
        for layer_id in self._layer_ids:
            keyed: list[tuple[int, int, int, str]] = list()
            index: int
            node_id: str
            for index, node_id in enumerate(layers[layer_id]):
                static_key: tuple[int, int] = self._static_key[node_id]
                if layer_id in self._interface_layers:
                    keyed.append((static_key[0], static_key[1], index, node_id))
                else:
                    keyed.append((static_key[0], index, index, node_id))
            keyed.sort()
            grouped[layer_id] = list(entry[3] for entry in keyed)
        return grouped

    def crossings_below(self, layer_id: int, order_in_layer: dict[str, int]) -> int:
        """Count the port-level crossings between one layer and the next.

        Two segments cross when their port positions are ordered differently
        on the two layers. Segments sharing a port position do not cross.

        :param layer_id: Upper layer of the pair.
        :param order_in_layer: Current index of every node.
        :return: Number of crossings.
        """
        segments: list[_Segment] = self._segments_below.get(layer_id, list())
        upper_positions: list[float] = list()
        lower_positions: list[float] = list()
        segment: _Segment
        for segment in segments:
            upper_positions.append(order_in_layer[segment.upper] + segment.upper_fraction)
            lower_positions.append(order_in_layer[segment.lower] + segment.lower_fraction)
        crossings: int = 0
        first: int
        second: int
        for first in range(len(segments)):
            for second in range(first + 1, len(segments)):
                if (upper_positions[first] - upper_positions[second]) * \
                        (lower_positions[first] - lower_positions[second]) < 0.0:
                    crossings += 1
                else:
                    pass
        return crossings

    def total_crossings(self, layers: dict[int, list[str]]) -> int:
        """Count all port-level crossings of an ordering.

        :param layers: Ordering to evaluate.
        :return: Number of crossings.
        """
        order_in_layer: dict[str, int] = _build_order_in_layer(layers)
        total: int = 0
        layer_id: int
        for layer_id in self._layer_ids:
            total += self.crossings_below(layer_id, order_in_layer)
        return total

    def sweep_layer(self, layers: dict[int, list[str]], layer_id: int, downward: bool) -> None:
        """Reorder one free layer by the barycenter of its neighbour ports.

        Downward sweeps look at the previous layer and upward sweeps at the
        next one. A node without neighbours there keeps its position.

        :param layers: Ordering, modified in place.
        :param layer_id: Layer to reorder.
        :param downward: Whether the fixed neighbour layer is the previous one.
        :return: None.
        """
        order_in_layer: dict[str, int] = _build_order_in_layer(layers)
        sums: dict[str, float] = dict()
        counts: dict[str, int] = dict()
        segments: list[_Segment]
        if downward:
            segments = self._segments_below.get(layer_id - 1, list())
        else:
            segments = self._segments_below.get(layer_id, list())
        segment: _Segment
        for segment in segments:
            own: str
            neighbour_position: float
            if downward:
                own = segment.lower
                neighbour_position = order_in_layer[segment.upper] + segment.upper_fraction
            else:
                own = segment.upper
                neighbour_position = order_in_layer[segment.lower] + segment.lower_fraction
            sums[own] = sums.get(own, 0.0) + neighbour_position
            counts[own] = counts.get(own, 0) + 1

        keyed: list[tuple[int, float, int, str]] = list()
        index: int
        node_id: str
        for index, node_id in enumerate(layers[layer_id]):
            count: int = counts.get(node_id, 0)
            barycenter: float = sums[node_id] / count if count > 0 else float(index)
            keyed.append((self.component_rank(node_id), barycenter, index, node_id))
        keyed.sort()
        layers[layer_id] = list(entry[3] for entry in keyed)

    def local_crossings(self, layer_id: int, order_in_layer: dict[str, int]) -> int:
        """Count the crossings on both sides of one layer.

        :param layer_id: Layer whose neighbourhood is evaluated.
        :param order_in_layer: Current index of every node.
        :return: Number of crossings above and below the layer.
        """
        return (self.crossings_below(layer_id - 1, order_in_layer)
                + self.crossings_below(layer_id, order_in_layer))

    def transpose(self, layers: dict[int, list[str]]) -> None:
        """Swap adjacent nodes of one band while that removes crossings.

        :param layers: Ordering, modified in place.
        :return: None.
        """
        improved: bool = True
        passes: int = 0
        while improved and passes < 12:
            improved = False
            passes += 1
            layer_id: int
            for layer_id in self._layer_ids:
                if self.is_fixed(layer_id):
                    pass
                else:
                    nodes: list[str] = layers[layer_id]
                    position: int
                    for position in range(len(nodes) - 1):
                        first: str = nodes[position]
                        second: str = nodes[position + 1]
                        if self.component_rank(first) == self.component_rank(second):
                            order_in_layer: dict[str, int] = _build_order_in_layer(layers)
                            before: int = self.local_crossings(layer_id, order_in_layer)
                            nodes[position] = second
                            nodes[position + 1] = first
                            order_in_layer[first] = position + 1
                            order_in_layer[second] = position
                            after: int = self.local_crossings(layer_id, order_in_layer)
                            if after < before:
                                improved = True
                            else:
                                nodes[position] = first
                                nodes[position + 1] = second
                        else:
                            pass

    def restore_interface_order(self, layers: dict[int, list[str]]) -> None:
        """Move interface nodes back towards port order wherever that adds no crossing.

        A reordered column is only worth its crossings: every adjacent pair out
        of port order is swapped back when the swap keeps the crossing count,
        so the column leaves port order only where it pays.

        :param layers: Ordering, modified in place.
        :return: None.
        """
        improved: bool = True
        while improved:
            improved = False
            layer_id: int
            for layer_id in sorted(self._interface_layers):
                nodes: list[str] = layers[layer_id]
                position: int
                for position in range(len(nodes) - 1):
                    first: str = nodes[position]
                    second: str = nodes[position + 1]
                    same_band: bool = self.component_rank(first) == self.component_rank(second)
                    if same_band and self._static_key[second][1] < self._static_key[first][1]:
                        order_in_layer: dict[str, int] = _build_order_in_layer(layers)
                        before: int = self.local_crossings(layer_id, order_in_layer)
                        order_in_layer[first] = position + 1
                        order_in_layer[second] = position
                        after: int = self.local_crossings(layer_id, order_in_layer)
                        if after <= before:
                            nodes[position] = second
                            nodes[position + 1] = first
                            improved = True
                        else:
                            pass
                    else:
                        pass


def _minimize_crossings(problem: _OrderingProblem, initial: dict[int, list[str]]) -> tuple[int, dict[int, list[str]]]:
    """Run the layer sweeps from one initial ordering and keep the best ordering seen.

    :param problem: Ordering problem.
    :param initial: Initial ordering, not modified.
    :return: Crossings and layers of the best ordering.
    """
    layers: dict[int, list[str]] = _copy_layers(initial)
    best_layers: dict[int, list[str]] = _copy_layers(layers)
    best_crossings: int = problem.total_crossings(layers)
    layer_ids: list[int] = problem.layer_ids()
    sweep_index: int = 0
    # Alternate downward and upward sweeps; the best ordering seen is kept
    # because a sweep can make the total worse.
    while sweep_index < 16 and best_crossings > 0:
        layer_id: int
        for layer_id in layer_ids[1:]:
            if problem.is_fixed(layer_id):
                pass
            else:
                problem.sweep_layer(layers, layer_id, downward=True)
        for layer_id in reversed(layer_ids[:-1]):
            if problem.is_fixed(layer_id):
                pass
            else:
                problem.sweep_layer(layers, layer_id, downward=False)
        problem.transpose(layers)

        current_crossings: int = problem.total_crossings(layers)
        if current_crossings < best_crossings:
            best_crossings = current_crossings
            best_layers = _copy_layers(layers)
        else:
            pass
        sweep_index += 1
    return best_crossings, best_layers


def _port_fraction(edge_id: str, node_id: str, geometry: EdgeEndpointGeometry,
                   expanded_nodes: dict[str, VirtualNode], node_by_id: dict[str, SugiyamaNode]) -> float:
    """Return the relative height, in ``[0, 1]``, of the port where an edge touches a node.

    :param edge_id: Original edge identifier.
    :param node_id: Real or dummy node.
    :param geometry: Endpoint port geometry.
    :param expanded_nodes: Expanded node lookup.
    :param node_by_id: Real node lookup.
    :returns: Relative port height; one half for a dummy node.
    """
    fraction: float = 0.5
    virtual_node: VirtualNode | None = expanded_nodes.get(node_id, None)
    node: SugiyamaNode | None = node_by_id.get(node_id, None)
    if virtual_node is not None and not virtual_node.is_dummy and node is not None and node.height > 0.0:
        fraction = min(1.0, max(0.0, geometry.offset(edge_id, node_id, node.height) / node.height))
    else:
        fraction = 0.5
    return fraction


def _fixed_layers(layers: dict[int, list[str]], node_by_id: dict[str, SugiyamaNode]) -> set[int]:
    """Return the exclusive input and output layers, which keep their model order.

    :param layers: Layer ordering.
    :param node_by_id: Real node lookup.
    :returns: Identifiers of the layers holding only pinned nodes.
    """
    fixed: set[int] = set()
    layer_id: int
    nodes: list[str]
    for layer_id, nodes in layers.items():
        pinned_count: int = 0
        node_id: str
        for node_id in nodes:
            if node_layer_constraint(node_by_id.get(node_id, None)) is not LayerConstraint.NONE:
                pinned_count += 1
            else:
                pass
        if len(nodes) > 0 and pinned_count == len(nodes):
            fixed.add(layer_id)
        else:
            pass
    return fixed


class CrossingMinimizationPhase(LayoutPhaseBase):
    """Reduce port-level edge crossings by layer sweeps and adjacent transpositions."""

    __slots__ = ()
    name: str = "crossing-minimization"

    def run(self, context: LayoutContext) -> None:
        """Execute the crossing-minimization phase.

        :param context: Shared pipeline context.
        :returns: ``None``.
        """
        expanded_layers: dict[int, list[str]] = context.phase_state.expanded_layers
        successors: dict[str, set[str]]
        predecessors: dict[str, set[str]]
        successors, predecessors = _build_expanded_adjacency(context.phase_state.expanded_edges)
        best_layers: dict[int, list[str]] = _copy_layers(expanded_layers)
        best_crossings: int = 0

        if len(expanded_layers) > 0:
            problem: _OrderingProblem = _OrderingProblem(context, expanded_layers, keep_interface_order=True)
            initial: dict[int, list[str]] = problem.initial_order(expanded_layers)
            best_layers = _copy_layers(initial)
            best_crossings = problem.total_crossings(initial)

            if _crossing_strategy(context) is CrossingMinimizationStrategy.NONE:
                context.report.add_note("Crossing minimization disabled by strategy option.")
            else:
                best_crossings, best_layers = _minimize_crossings(problem, initial)

                # The interface columns leave port order only when that saves
                # crossings, and then return to it wherever it costs nothing.
                if _flexible_interface_order(context) and problem.has_interface_layers() and best_crossings > 0:
                    flexible_problem: _OrderingProblem = _OrderingProblem(context, expanded_layers,
                                                                          keep_interface_order=False)
                    flexible_crossings: int
                    flexible_layers: dict[int, list[str]]
                    flexible_crossings, flexible_layers = _minimize_crossings(flexible_problem, initial)
                    if flexible_crossings < best_crossings:
                        flexible_problem.restore_interface_order(flexible_layers)
                        best_crossings = flexible_problem.total_crossings(flexible_layers)
                        best_layers = flexible_layers
                        context.report.add_note("Interface order relaxed to save crossings.")
                    else:
                        pass
                else:
                    pass
                context.report.add_note(f"Port-level crossing minimization kept {best_crossings} crossing(s).")
        else:
            pass

        context.phase_state.ordered_layers.clear()
        context.phase_state.ordered_layers.update(best_layers)
        context.phase_state.expanded_successors.clear()
        context.phase_state.expanded_successors.update(successors)
        context.phase_state.expanded_predecessors.clear()
        context.phase_state.expanded_predecessors.update(predecessors)
        context.phase_state.order_in_layer.clear()
        context.phase_state.order_in_layer.update(_build_order_in_layer(best_layers))
