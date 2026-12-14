# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import networkx as nx

from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.transformer3w import Transformer3W
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Branches.series_reactance import SeriesReactance
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.grouped_schematic_graph import build_grouped_schematic_graph, create_schematic_groups
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DeviceType


def test_create_groups_before_graphics() -> None:
    """Group buses by area without modifying circuit membership or locations.

    :return: None.
    """
    area: Area = Area(name='north')
    first: Bus = Bus(name='first', area=area)
    second: Bus = Bus(name='second', area=area)
    unassigned: Bus = Bus(name='unassigned')
    diagram: SchematicDiagram = SchematicDiagram(name='grouped')
    diagram.update_graphic_location(api_object=first, x=0, y=0, w=100, h=20)
    diagram.update_graphic_location(api_object=second, x=200, y=0, w=100, h=20)
    diagram.update_graphic_location(api_object=unassigned, x=400, y=0, w=100, h=20)

    # Grouping operates entirely on stored data and keeps missing associations visible.
    groups: list[DiagramGroup] = create_schematic_groups(diagram, DeviceType.AreaDevice)
    assert len(groups) == 1
    assert set(groups[0].bus_ids) == {first.idtag, second.idtag}
    assert groups[0].x == 150.0 and groups[0].y == 10.0
    assert diagram.query_point(first).x == 0
    assert not create_schematic_groups(diagram, DeviceType.AreaDevice)
    graph: nx.MultiDiGraph = build_grouped_schematic_graph(diagram)
    assert set(graph.nodes) == {('group', groups[0].idtag), ('device', unassigned.idtag)}


def test_grouped_overview_is_saved_and_copied() -> None:
    """Keep the grouped rendering choice when a diagram is copied or loaded.

    :return: None.
    """
    diagram: SchematicDiagram = SchematicDiagram(name='overview')
    diagram.grouped_overview = True
    assert diagram.copy().grouped_overview
    restored: SchematicDiagram = SchematicDiagram()
    restored.parse_data(data=diagram.get_data_dict(), obj_dict=dict(), logger=Logger())
    assert restored.grouped_overview
    legacy: SchematicDiagram = SchematicDiagram()
    legacy_data: dict = diagram.get_data_dict()
    legacy_data.pop('grouped_overview')
    legacy.parse_data(data=legacy_data, obj_dict=dict(), logger=Logger())
    assert not legacy.grouped_overview


def test_create_nested_groups_before_graphics() -> None:
    """Partition substation groups within their containing area.

    :return: None.
    """
    area: Area = Area(name='area')
    substation: Substation = Substation(name='station', area=area)
    first: Bus = Bus(name='first', substation=substation)
    second: Bus = Bus(name='second', area=area)
    diagram: SchematicDiagram = SchematicDiagram(name='nested')
    for bus in (first, second):
        diagram.update_graphic_location(api_object=bus)
    groups: list[DiagramGroup] = create_schematic_groups(diagram, DeviceType.AreaDevice,
                                                           DeviceType.SubstationDevice)
    assert len(groups) == 2
    assert groups[0].bus_ids == [first.idtag]
    assert groups[1].bus_ids == [second.idtag]
    assert groups[1].child_group_ids == [groups[0].idtag]
    assert diagram.get_group_bus_ids(groups[1]) == {first.idtag, second.idtag}


def test_grouped_graph_preserves_boundary_branches() -> None:
    """Project nested groups without losing parallel external branches.

    :return: None.
    """
    first: Bus = Bus(name='first')
    second: Bus = Bus(name='second')
    outside: Bus = Bus(name='outside')
    internal: Line = Line(name='internal', bus_from=first, bus_to=second)
    boundary: Line = Line(name='boundary', bus_from=first, bus_to=outside)
    parallel: Line = Line(name='parallel', bus_from=second, bus_to=outside)
    diagram: SchematicDiagram = SchematicDiagram(name='grouped')
    # Store circuit objects as diagram data before any graphics exist.
    for bus in (first, second, outside):
        diagram.update_graphic_location(api_object=bus, x=0, y=0, w=100, h=20)
    for branch in (internal, boundary, parallel):
        diagram.update_graphic_location(api_object=branch)
    child: DiagramGroup = DiagramGroup(name='child', bus_ids=[first.idtag], x=0, y=0)
    parent: DiagramGroup = DiagramGroup(name='parent', bus_ids=[second.idtag], x=0, y=0,
                                        child_group_ids=[child.idtag])
    assert diagram.add_group(child)
    assert diagram.add_group(parent)

    # Only the outer group and outside bus are visible, with both boundary lines.
    graph: nx.MultiDiGraph = build_grouped_schematic_graph(diagram)
    assert set(graph.nodes) == {('group', parent.idtag), ('device', outside.idtag)}
    assert set(key for _, _, key in graph.edges(keys=True)) == {boundary.idtag, parallel.idtag}
    parent.collapsed = False
    graph = build_grouped_schematic_graph(diagram)
    assert ('group', child.idtag) in graph
    assert ('device', second.idtag) in graph
    assert set(key for _, _, key in graph.edges(keys=True)) == {internal.idtag, boundary.idtag, parallel.idtag}


def test_grouped_graph_keeps_transformer_topology() -> None:
    """Hide internal transformers and retain those connecting different groups.

    :return: None.
    """
    buses: list[Bus] = [Bus(name=f'bus {index}') for index in range(3)]
    transformer: Transformer3W = Transformer3W(bus1=buses[0], bus2=buses[1], bus3=buses[2])
    diagram: SchematicDiagram = SchematicDiagram(name='transformer')
    for bus in buses:
        diagram.update_graphic_location(api_object=bus)
    diagram.update_graphic_location(api_object=transformer)
    for winding in (transformer.winding1, transformer.winding2, transformer.winding3):
        diagram.update_graphic_location(api_object=winding)
    group: DiagramGroup = DiagramGroup(name='group', bus_ids=[bus.idtag for bus in buses], x=0, y=0)
    assert diagram.add_group(group)
    graph: nx.MultiDiGraph = build_grouped_schematic_graph(diagram)
    assert set(graph.nodes) == {('group', group.idtag)}
    assert graph.number_of_edges() == 0
    group.bus_ids.remove(buses[2].idtag)
    graph = build_grouped_schematic_graph(diagram)
    assert ('device', transformer.idtag) in graph
    assert graph.number_of_edges() == 3


def test_grouped_graph_preserves_three_terminal_converter() -> None:
    """Keep all converter terminals when two buses share a collapsed group.

    :return: None.
    """
    buses: list[Bus] = [Bus(name=f'bus {index}', is_dc=index < 2) for index in range(3)]
    converter: VSC = VSC(bus_from=buses[0], bus_to=buses[2], bus_dc_n=buses[1])
    diagram: SchematicDiagram = SchematicDiagram(name='converter')
    for bus in buses:
        diagram.update_graphic_location(api_object=bus)
    diagram.update_graphic_location(api_object=converter)
    group: DiagramGroup = DiagramGroup(name='dc', bus_ids=[buses[0].idtag, buses[1].idtag], x=0, y=0)
    assert diagram.add_group(group)
    graph: nx.MultiDiGraph = build_grouped_schematic_graph(diagram)
    assert ('device', converter.idtag) in graph
    assert graph.number_of_edges() == 3
    assert graph.number_of_edges(('group', group.idtag), ('device', converter.idtag)) == 2


def test_grouped_graph_preserves_series_reactance() -> None:
    """Keep series reactances connecting collapsed and visible buses.

    :return: None.
    """
    first: Bus = Bus(name='first')
    second: Bus = Bus(name='second')
    branch: SeriesReactance = SeriesReactance(bus_from=first, bus_to=second)
    diagram: SchematicDiagram = SchematicDiagram(name='series reactance')
    diagram.update_graphic_location(api_object=first)
    diagram.update_graphic_location(api_object=second)
    diagram.update_graphic_location(api_object=branch)
    group: DiagramGroup = DiagramGroup(name='group', bus_ids=[first.idtag], x=0, y=0)
    assert diagram.add_group(group)
    graph: nx.MultiDiGraph = build_grouped_schematic_graph(diagram)
    assert set(key for _, _, key in graph.edges(keys=True)) == {branch.idtag}


def test_grouped_graph_accepts_disconnected_branches() -> None:
    """Ignore an incomplete branch until its second endpoint is assigned.

    :return: None.
    """
    bus: Bus = Bus(name='bus', is_dc=True)
    branch: DcLine = DcLine(bus_from=bus, bus_to=None)
    diagram: SchematicDiagram = SchematicDiagram(name='incomplete')
    diagram.update_graphic_location(api_object=bus)
    diagram.update_graphic_location(api_object=branch)
    graph: nx.MultiDiGraph = build_grouped_schematic_graph(diagram)
    assert ('device', bus.idtag) in graph
    assert graph.number_of_edges() == 0
