# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Channel track assignment for orthogonal wires between layers.

Between two layers every bent wire needs one vertical segment. Drawing all of
them at the middle of the gap stacks them on top of each other, and wires
routed one by one then dodge each other with extra bends. Here every channel
gets its vertical segments ordered so that as few horizontals as possible
cross them, and spread over distinct tracks:

* a wire leaving an output port shares one vertical segment with every other
  wire leaving that same port in that channel, as a branched signal does;
* the order of the vertical segments minimizes the crossings with the
  horizontals entering and leaving the channel;
* segments whose vertical spans do not overlap may share a track.

The result is, for every edge between adjacent layers, the bend points between
its two endpoint ports in the edge property ``channel_route``, as a list of
``(x, y)`` pairs. Edges spanning several layers get no route: kept on their
long-edge dummies they cannot cross fewer wires than the layer order allows,
while the editor router can take them around the layers and cross less.
Edges reversed to break a cycle, self loops and edges inside one layer get no
route either.
"""

from __future__ import annotations

from typing import Any

from VeraGridEngine.Utils.SugiyamaLayered.Phases.cycle_breaking import FlatEdge
from VeraGridEngine.Utils.SugiyamaLayered.Phases.geometry import EdgeEndpointGeometry
from VeraGridEngine.Utils.SugiyamaLayered.Phases.long_edges import VirtualNode
from VeraGridEngine.Utils.SugiyamaLayered.model import SugiyamaEdge, SugiyamaNode
from VeraGridEngine.Utils.SugiyamaLayered.pipeline import LayoutContext, LayoutPhaseBase

# Two coordinates closer than this are the same line.
_SAME_LINE: float = 0.5


class _ChannelNet:
    """One vertical segment of a channel and the horizontals attached to it.

    A net collects every wire segment sharing that vertical: one segment, or
    all the segments leaving one output port in the channel.
    """

    __slots__ = ("_left_ys", "_right_ys", "_low", "_high")

    def __init__(self) -> None:
        """Create an empty net.

        :return: None.
        """
        self._left_ys: list[float] = list()
        self._right_ys: list[float] = list()
        self._low: float = float("inf")
        self._high: float = float("-inf")

    def add_segment(self, left_y: float, right_y: float) -> None:
        """Attach one wire segment crossing the channel.

        :param left_y: Height of the horizontal arriving from the left layer.
        :param right_y: Height of the horizontal leaving to the right layer.
        :return: None.
        """
        self._left_ys.append(left_y)
        self._right_ys.append(right_y)
        self._low = min(self._low, left_y, right_y)
        self._high = max(self._high, left_y, right_y)

    @property
    def low(self) -> float:
        """Top of the vertical span.

        :return: Smallest height.
        """
        return self._low

    @property
    def high(self) -> float:
        """Bottom of the vertical span.

        :return: Largest height.
        """
        return self._high

    def is_bent(self) -> bool:
        """Return whether the net needs a vertical segment at all.

        :return: Whether its horizontals are at different heights.
        """
        return self._high - self._low > _SAME_LINE

    def overlaps(self, other: _ChannelNet) -> bool:
        """Return whether two vertical spans would touch on one track.

        :param other: Other net.
        :return: Whether the spans overlap or touch.
        """
        return self._low <= other._high + _SAME_LINE and other._low <= self._high + _SAME_LINE

    def crossings_left_of(self, other: _ChannelNet) -> int:
        """Count the crossings caused by drawing this net left of another one.

        The other net's incoming horizontals pass this vertical, and this
        net's outgoing horizontals pass the other vertical.

        :param other: Net drawn to the right.
        :return: Number of crossings.
        """
        crossings: int = 0
        height: float
        for height in other._left_ys:
            if self._low + _SAME_LINE < height < self._high - _SAME_LINE:
                crossings += 1
            else:
                pass
        for height in self._right_ys:
            if other._low + _SAME_LINE < height < other._high - _SAME_LINE:
                crossings += 1
            else:
                pass
        return crossings


class _ChannelTracks:
    """Ordered nets of one channel and the track of every net."""

    __slots__ = ("_nets", "_net_index_by_key", "_track_of")

    def __init__(self) -> None:
        """Create an empty channel.

        :return: None.
        """
        self._nets: list[_ChannelNet] = list()
        self._net_index_by_key: dict[tuple[str, str], int] = dict()
        self._track_of: list[int] = list()

    def net_index(self, key: tuple[str, str]) -> int:
        """Return the net of a key, creating it when new.

        :param key: Net key: an output port or a single edge.
        :return: Net index.
        """
        index: int | None = self._net_index_by_key.get(key, None)
        if index is None:
            index = len(self._nets)
            self._net_index_by_key[key] = index
            self._nets.append(_ChannelNet())
        else:
            pass
        return index

    def net(self, index: int) -> _ChannelNet:
        """Return one net.

        :param index: Net index.
        :return: Net.
        """
        return self._nets[index]

    def track_count(self) -> int:
        """Return the number of tracks used.

        :return: Track count.
        """
        return max(self._track_of, default=-1) + 1

    def track(self, index: int) -> int:
        """Return the track of one net.

        :param index: Net index.
        :return: Track, counted from the left.
        """
        return self._track_of[index]

    def assign_tracks(self) -> None:
        """Order the bent nets to cross few horizontals and pack them on tracks.

        :return: None.
        """
        bent: list[int] = list()
        index: int
        for index in range(len(self._nets)):
            if self._nets[index].is_bent():
                bent.append(index)
            else:
                pass

        # Pairwise cost of drawing one net left of another; nets whose spans
        # do not overlap never interact.
        count: int = len(bent)
        cost: list[list[int]] = list()
        first: int
        second: int
        for first in range(count):
            row: list[int] = list()
            for second in range(count):
                if first != second and self._nets[bent[first]].overlaps(self._nets[bent[second]]):
                    row.append(self._nets[bent[first]].crossings_left_of(self._nets[bent[second]]))
                else:
                    row.append(0)
            cost.append(row)

        order: list[int] = _sift_order(cost)

        # A net takes the first track right of every earlier net it overlaps,
        # so non-overlapping nets share tracks and the channel stays narrow.
        self._track_of = list(-1 for _net in self._nets)
        position: int
        for position in range(count):
            net_index: int = bent[order[position]]
            track: int = 0
            earlier: int
            for earlier in range(position):
                earlier_index: int = bent[order[earlier]]
                if self._nets[earlier_index].overlaps(self._nets[net_index]):
                    track = max(track, self._track_of[earlier_index] + 1)
                else:
                    pass
            self._track_of[net_index] = track


def _sift_order(cost: list[list[int]]) -> list[int]:
    """Find a left-to-right order of items with few pairwise costs by sifting.

    Every item is moved to the position of the order that minimizes the total
    cost, until no move improves it. ``cost[a][b]`` is paid when ``a`` is left
    of ``b``. An item only moves when that strictly lowers the cost, so the
    search always ends.

    :param cost: Pairwise cost matrix.
    :return: Order of item indices.
    """
    count: int = len(cost)
    order: list[int] = list(range(count))
    improved: bool = True
    while improved:
        improved = False
        item: int
        for item in range(count):
            previous_position: int = order.index(item)
            order.remove(item)
            # Cost of inserting the item at each position: every item before
            # it pays cost[other][item], every item after it cost[item][other].
            current_cost: int = 0
            other: int
            for other in order:
                current_cost += cost[item][other]
            best_position: int = 0
            best_cost: int = current_cost
            previous_cost: int = current_cost
            position: int
            for position in range(len(order)):
                other = order[position]
                current_cost += cost[other][item] - cost[item][other]
                if current_cost < best_cost:
                    best_cost = current_cost
                    best_position = position + 1
                else:
                    pass
                if position + 1 == previous_position:
                    previous_cost = current_cost
                else:
                    pass
            if best_cost < previous_cost:
                order.insert(best_position, item)
                improved = True
            else:
                order.insert(previous_position, item)
    return order


def _channel_routing_enabled(context: LayoutContext) -> bool:
    """Return whether channel routes are computed.

    :param context: Shared pipeline context.
    :return: Whether the phase runs.
    """
    options: dict[str, Any] = context.option_resolver.resolve_for_element(context.graph.layout_options)
    value: Any = options.get("org.vera.sugiyama.layered.channelRouting", False)
    enabled: bool = False
    if isinstance(value, bool):
        enabled = value
    else:
        enabled = False
    return enabled


def _float_option(context: LayoutContext, option_id: str, default: float) -> float:
    """Read one numeric graph option.

    :param context: Shared pipeline context.
    :param option_id: Option identifier.
    :param default: Value when the option is absent or not numeric.
    :return: Option value.
    """
    options: dict[str, Any] = context.option_resolver.resolve_for_element(context.graph.layout_options)
    value: Any = options.get(option_id, default)
    result: float = default
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        result = float(value)
    else:
        result = default
    return result


class _ChannelBounds:
    """Horizontal free space of every channel, between a layer and the next."""

    __slots__ = ("_left", "_right")

    def __init__(self, context: LayoutContext, layer_of: dict[str, int], layer_count: int) -> None:
        """Measure the gap after every layer.

        :param context: Shared pipeline context after node placement.
        :param layer_of: Layer of every real and dummy node.
        :param layer_count: Number of layers.
        :return: None.
        """
        self._left: list[float] = list()
        self._right: list[float] = list()
        layer_index: int
        for layer_index in range(layer_count):
            self._left.append(float("-inf"))
            self._right.append(float("inf"))
        node_by_id: dict[str, SugiyamaNode] = context.graph.node_by_id()
        virtual_positions: dict[str, tuple[float, float]] = context.phase_state.virtual_positions
        node_id: str
        layer_id: int
        for node_id, layer_id in layer_of.items():
            node: SugiyamaNode | None = node_by_id.get(node_id, None)
            left_edge: float
            right_edge: float
            if node is not None and node.x is not None:
                left_edge = node.x
                right_edge = node.x + node.width
            else:
                position: tuple[float, float] = virtual_positions.get(node_id, (0.0, 0.0))
                left_edge = position[0]
                right_edge = position[0]
            self._left[layer_id] = max(self._left[layer_id], right_edge)
            if layer_id > 0:
                self._right[layer_id - 1] = min(self._right[layer_id - 1], left_edge)
            else:
                pass

    def left(self, layer_id: int) -> float:
        """Return the right edge of a layer, where its channel starts.

        :param layer_id: Layer left of the channel.
        :return: Channel start.
        """
        return self._left[layer_id]

    def right(self, layer_id: int) -> float:
        """Return the left edge of the next layer, where the channel ends.

        :param layer_id: Layer left of the channel.
        :return: Channel end.
        """
        return self._right[layer_id]


class _PathPoint:
    """One node of an edge path with the height where the edge touches it."""

    __slots__ = ("_node_id", "_y")

    def __init__(self, node_id: str, y: float) -> None:
        """Store the point.

        :param node_id: Real or dummy node.
        :param y: Height of the edge at that node.
        :return: None.
        """
        self._node_id: str = node_id
        self._y: float = y

    @property
    def node_id(self) -> str:
        """Real or dummy node.

        :return: Node identifier.
        """
        return self._node_id

    @property
    def y(self) -> float:
        """Height of the edge at that node.

        :return: Height.
        """
        return self._y


class ChannelRoutingPhase(LayoutPhaseBase):
    """Assign channel tracks and store the bend points of every forward edge."""

    __slots__ = ()

    name: str = "channel-routing"

    def run(self, context: LayoutContext) -> None:
        """Execute the channel-routing phase.

        :param context: Shared pipeline context after node placement.
        :return: None.
        """
        if _channel_routing_enabled(context) and len(context.phase_state.ordered_layers) > 1:
            self._route(context)
        else:
            pass

    def _route(self, context: LayoutContext) -> None:
        """Compute and store the channel routes.

        :param context: Shared pipeline context after node placement.
        :return: None.
        """
        layer_of: dict[str, int] = dict()
        layer_id: int
        nodes: list[str]
        node_id: str
        for layer_id, nodes in context.phase_state.ordered_layers.items():
            for node_id in nodes:
                layer_of[node_id] = layer_id
        layer_count: int = max(layer_of.values()) + 1

        # 1. Every forward edge as its chain of real and dummy nodes, with the
        #    height where the edge touches each of them.
        paths: dict[str, list[_PathPoint]] = self._edge_paths(context, layer_of)

        # 2. Every non-straight step of a path becomes a segment of a net in
        #    the channel it crosses. Steps leaving one output port share a net.
        flat_by_id: dict[str, FlatEdge] = dict()
        flat_edge: FlatEdge
        for flat_edge in context.phase_state.flat_edges:
            flat_by_id[flat_edge.edge_id] = flat_edge
        channels: list[_ChannelTracks] = list()
        for layer_id in range(layer_count):
            channels.append(_ChannelTracks())
        net_of_step: dict[tuple[str, int], int] = dict()
        edge_id: str
        path: list[_PathPoint]
        for edge_id, path in paths.items():
            step: int
            for step in range(len(path) - 1):
                channel_id: int = layer_of[path[step].node_id]
                key: tuple[str, str]
                if step == 0:
                    edge_entry: FlatEdge = flat_by_id[edge_id]
                    key = ("port", f"{edge_entry.source}|{edge_entry.source_port}")
                else:
                    key = ("edge", edge_id)
                net_index: int = channels[channel_id].net_index(key)
                channels[channel_id].net(net_index).add_segment(path[step].y, path[step + 1].y)
                net_of_step[(edge_id, step)] = net_index

        # 3. Order and pack the vertical segments of every channel, then spread
        #    the tracks around the middle of the free space.
        bounds: _ChannelBounds = _ChannelBounds(context, layer_of, layer_count)
        track_gap: float = _float_option(context, "org.vera.sugiyama.spacing.edgeEdge", 10.0)
        clearance: float = _float_option(context, "org.vera.sugiyama.spacing.edgeNode", 20.0)
        first_track_x: list[float] = list()
        track_step: list[float] = list()
        channel: _ChannelTracks
        for layer_id, channel in enumerate(channels):
            channel.assign_tracks()
            count: int = channel.track_count()
            start: float = bounds.left(layer_id) + clearance
            end: float = bounds.right(layer_id) - clearance
            step_x: float = track_gap
            if count > 1 and end - start < track_gap * (count - 1):
                step_x = max(0.0, (end - start) / (count - 1))
            else:
                pass
            middle: float = (start + end) / 2.0
            track_step.append(step_x)
            first_track_x.append(middle - step_x * (count - 1) / 2.0)

        # 4. Each bent step contributes one vertical: two bend points.
        edge: SugiyamaEdge
        for edge in context.graph.edges:
            route: list[tuple[float, float]] = list()
            path = paths.get(edge.identifier, list())
            for step in range(len(path) - 1):
                channel_id = layer_of[path[step].node_id]
                net_index = net_of_step[(edge.identifier, step)]
                # A straight step of a branched signal needs no vertical: it
                # runs through the shared trunk at its own height.
                if abs(path[step].y - path[step + 1].y) > _SAME_LINE:
                    track_x: float = (first_track_x[channel_id]
                                      + track_step[channel_id] * channels[channel_id].track(net_index))
                    route.append((track_x, path[step].y))
                    route.append((track_x, path[step + 1].y))
                else:
                    pass
            edge.set_property("channel_route", route)
        context.report.add_note("Channel tracks assigned to forward edges.")

    def _edge_paths(self, context: LayoutContext, layer_of: dict[str, int]) -> dict[str, list[_PathPoint]]:
        """Return the node chain of every forward edge joining adjacent layers.

        :param context: Shared pipeline context after node placement.
        :param layer_of: Layer of every real and dummy node.
        :return: Path points by edge identifier.
        """
        node_by_id: dict[str, SugiyamaNode] = context.graph.node_by_id()
        expanded_nodes: dict[str, VirtualNode] = context.phase_state.expanded_nodes
        virtual_positions: dict[str, tuple[float, float]] = context.phase_state.virtual_positions
        geometry: EdgeEndpointGeometry = EdgeEndpointGeometry(context.graph, context.phase_state.flat_edges)
        paths: dict[str, list[_PathPoint]] = dict()
        edge_id: str
        chain: list[str]
        for edge_id, chain in context.phase_state.edge_paths.items():
            forward: bool = (edge_id not in context.phase_state.reversed_edges and len(chain) >= 2
                             and chain[0] != chain[-1])
            adjacent: bool = forward and layer_of.get(chain[-1], 0) == layer_of.get(chain[0], 0) + 1
            if adjacent:
                points: list[_PathPoint] = list()
                node_id: str
                for node_id in chain:
                    node: SugiyamaNode | None = node_by_id.get(node_id, None)
                    virtual_node: VirtualNode | None = expanded_nodes.get(node_id, None)
                    if node is not None and node.y is not None and (virtual_node is None or not virtual_node.is_dummy):
                        points.append(_PathPoint(node_id, node.y + geometry.offset(edge_id, node_id, node.height)))
                    else:
                        points.append(_PathPoint(node_id, virtual_positions.get(node_id, (0.0, 0.0))[1]))
                paths[edge_id] = points
            else:
                pass
        return paths
