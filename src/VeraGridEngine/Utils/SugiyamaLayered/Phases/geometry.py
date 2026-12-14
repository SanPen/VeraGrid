# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

"""Port geometry shared by the port-aware layout phases.

A block diagram reads well when wires leave and enter blocks at their real
ports. Layering, ordering and placement therefore need the same answer to
"where on its node is this port", which lives here.
"""

from __future__ import annotations

from typing import Any

from VeraGridEngine.Utils.SugiyamaLayered.Phases.cycle_breaking import FlatEdge
from VeraGridEngine.Utils.SugiyamaLayered.Phases.long_edges import VirtualNode
from VeraGridEngine.Utils.SugiyamaLayered.model import SugiyamaGraph, SugiyamaNode, SugiyamaPort
from VeraGridEngine.Utils.SugiyamaLayered.options import LayerConstraint
from VeraGridEngine.Utils.SugiyamaLayered.Phases.node_roles import node_layer_constraint
from VeraGridEngine.Utils.SugiyamaLayered.pipeline import LayoutContext


def _port_index(port: SugiyamaPort) -> int:
    """Return the declared index of a port on its side.

    :param port: Port to inspect.
    :return: Port index, zero when absent.
    """
    value: Any = port.get_property("port_index", 0)
    index: int = 0
    if isinstance(value, int) and not isinstance(value, bool):
        index = value
    else:
        index = 0
    return index


def port_offset_y(node: SugiyamaNode, port: SugiyamaPort) -> float:
    """Return the vertical position of a port centre relative to the node top.

    An explicit ``offset_y`` property is the measured geometry of the drawn
    block and always wins. Otherwise ports of one role are spread evenly over
    the node height in index order, as :func:`_assign_port_positions` draws them.

    :param node: Node owning the port.
    :param port: Port to locate.
    :return: Offset from the node top, in layout units.
    """
    explicit: Any = port.get_property("offset_y", None)
    offset: float
    if isinstance(explicit, (int, float)) and not isinstance(explicit, bool):
        offset = float(explicit)
    else:
        role: Any = port.get_property("role", "")
        same_role_count: int = 0
        rank: int = 0
        own_index: int = _port_index(port)
        other: SugiyamaPort
        for other in node.ports:
            if other.get_property("role", "") == role:
                same_role_count += 1
                if _port_index(other) < own_index:
                    rank += 1
                else:
                    pass
            else:
                pass
        offset = node.height * (rank + 1) / (same_role_count + 1)
    return offset


class EdgeEndpointGeometry:
    """Port offsets of the original endpoints of every flat edge.

    Segments of an expanded edge only know their node pair. This lookup gives
    the port offset on a real endpoint, while dummy nodes, which are points,
    have offset zero.
    """

    __slots__ = ("_source_node", "_target_node", "_source_offset", "_target_offset")

    def __init__(self, graph: SugiyamaGraph, flat_edges: list[FlatEdge]) -> None:
        """Resolve the endpoint ports of every flat edge.

        :param graph: Graph owning nodes and ports.
        :param flat_edges: Node-level edges in their original direction.
        :return: None.
        """
        self._source_node: dict[str, str] = dict()
        self._target_node: dict[str, str] = dict()
        self._source_offset: dict[str, float] = dict()
        self._target_offset: dict[str, float] = dict()
        port_owner: dict[str, SugiyamaNode] = dict()
        port_by_id: dict[str, SugiyamaPort] = dict()
        node: SugiyamaNode
        port: SugiyamaPort
        for node in graph.children:
            for port in node.ports:
                port_owner[port.identifier] = node
                port_by_id[port.identifier] = port

        flat_edge: FlatEdge
        for flat_edge in flat_edges:
            self._source_node[flat_edge.edge_id] = flat_edge.source
            self._target_node[flat_edge.edge_id] = flat_edge.target
            self._source_offset[flat_edge.edge_id] = _endpoint_offset(flat_edge.source_port, port_owner, port_by_id)
            self._target_offset[flat_edge.edge_id] = _endpoint_offset(flat_edge.target_port, port_owner, port_by_id)

    def offset(self, edge_id: str, node_id: str, node_height: float) -> float:
        """Return the offset of the port where one edge touches one node.

        :param edge_id: Original edge identifier.
        :param node_id: Real or dummy node on the edge path.
        :param node_height: Height of that node, used for edges attached to the node itself.
        :return: Offset from the node top; zero for a dummy node.
        """
        offset: float = 0.0
        source_offset: float | None = self._source_offset.get(edge_id, None)
        target_offset: float | None = self._target_offset.get(edge_id, None)
        if self._source_node.get(edge_id, None) == node_id:
            offset = node_height / 2.0 if source_offset is None or source_offset < 0.0 else source_offset
        elif self._target_node.get(edge_id, None) == node_id:
            offset = node_height / 2.0 if target_offset is None or target_offset < 0.0 else target_offset
        else:
            offset = 0.0
        return offset


def _endpoint_offset(port_id: str | None, port_owner: dict[str, SugiyamaNode],
                     port_by_id: dict[str, SugiyamaPort]) -> float:
    """Return the offset of one edge endpoint port.

    :param port_id: Endpoint port identifier, ``None`` when the edge attaches to the node.
    :param port_owner: Node owning each port.
    :param port_by_id: Port lookup.
    :return: Port offset, or ``-1.0`` when the edge attaches to the node itself.
    """
    offset: float = -1.0
    if port_id is None:
        offset = -1.0
    else:
        owner: SugiyamaNode | None = port_owner.get(port_id, None)
        port: SugiyamaPort | None = port_by_id.get(port_id, None)
        if owner is not None and port is not None:
            offset = port_offset_y(owner, port)
        else:
            offset = -1.0
    return offset


def component_bands(context: LayoutContext) -> dict[str, int]:
    """Rank the connected components as vertical bands.

    Components keep the order in which the model lists their first node.
    Isolated nodes share one last band, so they are drawn together, except
    isolated interface nodes, which stay in the first band with the other
    inputs and outputs.

    :param context: Shared pipeline context after the long-edge phase.
    :returns: Band of every real and dummy node.
    """
    position: dict[str, int] = dict()
    index: int
    node: SugiyamaNode
    for index, node in enumerate(context.graph.children):
        if node.identifier in position:
            pass
        else:
            position[node.identifier] = index

    keyed_components: list[tuple[int, int, int]] = list()
    component_index: int
    component: list[str]
    for component_index, component in enumerate(context.phase_state.components):
        first_position: int = min(list(position.get(node_id, 0) for node_id in component), default=0)
        isolated: int = 1 if len(component) == 1 else 0
        keyed_components.append((isolated, first_position, component_index))
    keyed_components.sort()

    rank_of_component: dict[int, int] = dict()
    rank: int
    isolated_rank: int = len(keyed_components)
    node_by_id: dict[str, SugiyamaNode] = context.graph.node_by_id()
    for rank, (isolated, _, component_index) in enumerate(keyed_components):
        if isolated == 0:
            rank_of_component[component_index] = rank
        elif node_layer_constraint(node_by_id.get(context.phase_state.components[component_index][0], None)) \
                is not LayerConstraint.NONE:
            # An unconnected input or output still belongs to the interface
            # column, in port order with the others.
            rank_of_component[component_index] = 0
        else:
            rank_of_component[component_index] = isolated_rank

    ranks: dict[str, int] = dict()
    node_id: str
    for component_index, component in enumerate(context.phase_state.components):
        for node_id in component:
            ranks[node_id] = rank_of_component[component_index]

    # A dummy node belongs to the component of the edge it splits.
    source_of_edge: dict[str, str] = dict()
    flat_edge: FlatEdge
    for flat_edge in context.phase_state.flat_edges:
        source_of_edge[flat_edge.edge_id] = flat_edge.source
    virtual_node: VirtualNode
    for node_id, virtual_node in context.phase_state.expanded_nodes.items():
        if virtual_node.is_dummy and virtual_node.original_edge_id is not None:
            ranks[node_id] = ranks.get(source_of_edge.get(virtual_node.original_edge_id, ""), 0)
        else:
            pass
    return ranks
