# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.Devices.Diagrams.diagram_virtual_node import DiagramVirtualNode
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DeviceType


def test_virtual_nodes_round_trip_and_copy() -> None:
    """Persist multi-bus virtual endpoints without sharing their mutable membership.

    :return: None.
    """
    first: Bus = Bus(name='first')
    second: Bus = Bus(name='second')
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    node: DiagramVirtualNode = DiagramVirtualNode(name='external group', bus_ids=[first.idtag, second.idtag],
                                                   x=120, y=240, target_diagram_id='diagram-id',
                                                   target_group_id='group-id')
    assert diagram.add_virtual_node(node)
    assert not diagram.add_virtual_node(DiagramVirtualNode(name='duplicate', bus_ids=[first.idtag], x=0, y=0))
    copied: SchematicDiagram = diagram.copy()
    copied.virtual_nodes[0].bus_ids.remove(first.idtag)
    assert len(node.bus_ids) == 2
    loaded: SchematicDiagram = SchematicDiagram()
    loaded.parse_data(diagram.get_data_dict(), {DeviceType.BusDevice.value: {first.idtag: first, second.idtag: second}},
                      Logger())
    assert loaded.virtual_nodes[0].get_data_dict() == node.get_data_dict()


def test_schematic_grid_defaults_for_legacy_and_invalid_data() -> None:
    """Older or malformed schematic settings cannot enable an invalid grid.

    :return: None.
    """
    source: SchematicDiagram = SchematicDiagram()
    data = source.get_data_dict()
    data.pop('orthogonal_grid_enabled')
    data.pop('orthogonal_grid_spacing')
    loaded: SchematicDiagram = SchematicDiagram()
    loaded.parse_data(data, dict(), Logger())
    assert not loaded.orthogonal_grid_enabled and loaded.orthogonal_grid_spacing == 20.0
    data['orthogonal_grid_enabled'] = True
    data['orthogonal_grid_spacing'] = 0
    loaded.parse_data(data, dict(), Logger())
    assert loaded.orthogonal_grid_enabled and loaded.orthogonal_grid_spacing == 20.0
