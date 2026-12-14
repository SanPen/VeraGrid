# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import Any

import networkx as nx

from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.graphic_location import GraphicLocation
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.Branches.transformer3w import Transformer3W
from VeraGridEngine.Devices.Branches.transformerNw import TransformerNW
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Branches.lcc import LCC
from VeraGridEngine.enumerations import DeviceType


def get_bus_group_association(bus: Bus, group_by: DeviceType) -> EditableDevice | None:
    """Resolve a bus association using the circuit's normal fallback rules.

    :param bus: Bus to classify.
    :param group_by: Association type.
    :return: Associated object, or None when it is not assigned.
    """
    if group_by == DeviceType.AreaDevice:
        return bus.get_area()
    elif group_by == DeviceType.ZoneDevice:
        return bus.get_zone()
    elif group_by == DeviceType.CountryDevice:
        return bus.get_country()
    elif group_by == DeviceType.RegionDevice:
        substation: Substation | None = bus.get_substation()
        return substation.region if substation is not None else None
    elif group_by == DeviceType.SubstationDevice:
        return bus.get_substation()
    elif group_by == DeviceType.VoltageLevelDevice:
        return bus.get_voltage_level()
    else:
        return None


def create_schematic_groups(diagram: SchematicDiagram, group_by: DeviceType,
                            subgroup_by: DeviceType | None = None) -> list[DiagramGroup]:
    """Group unassigned schematic buses by an existing circuit association.

    Buses without the selected association remain ungrouped. Existing groups
    and circuit devices are left intact.

    :param diagram: Schematic whose locations provide group membership and geometry.
    :param group_by: Area, zone, country, region, substation, or voltage level.
    :param subgroup_by: Optional association for nested groups within each parent.
    :return: The groups added to the schematic.
    """
    # Resolve membership before creating groups, so each bus is assigned once.
    grouped_ids: set[str] = {bus_id for group in diagram.groups for bus_id in group.bus_ids}
    bus_locations = diagram.query_by_type(device_type=DeviceType.BusDevice)
    members: dict[str, list[GraphicLocation]] = dict()
    associations: dict[str, EditableDevice] = dict()
    if bus_locations is not None:
        for location in bus_locations.locations.values():
            bus: Any = location.api_object
            association: EditableDevice | None = None
            if isinstance(bus, Bus) and bus.idtag not in grouped_ids:
                association = get_bus_group_association(bus, group_by)
                if association is not None and isinstance(location, GraphicLocation):
                    bucket: list[GraphicLocation] | None = members.get(association.idtag, None)
                    if bucket is None:
                        bucket = list()
                        members[association.idtag] = bucket
                        associations[association.idtag] = association
                    else:
                        pass
                    bucket.append(location)
                else:
                    pass
            else:
                pass
    else:
        pass

    # Center each group on its members without changing their stored coordinates.
    created: list[DiagramGroup] = list()
    for association_id, locations in members.items():
        association = associations[association_id]
        center_x: float = sum(location.x + location.w * 0.5 for location in locations) / len(locations)
        center_y: float = sum(location.y + location.h * 0.5 for location in locations) / len(locations)
        # Partition child groups inside each parent, even when an association spans parents.
        direct_bus_ids: list[str] = list()
        child_ids: list[str] = list()
        child_members: dict[str, list[GraphicLocation]] = dict()
        child_names: dict[str, str] = dict()
        for location in locations:
            bus = location.api_object
            child_association: EditableDevice | None = (get_bus_group_association(bus, subgroup_by)
                                                          if isinstance(bus, Bus) and subgroup_by is not None else None)
            if child_association is None:
                direct_bus_ids.append(bus.idtag)
            else:
                child_bucket: list[GraphicLocation] | None = child_members.get(child_association.idtag, None)
                if child_bucket is None:
                    child_bucket = list()
                    child_members[child_association.idtag] = child_bucket
                    child_names[child_association.idtag] = child_association.name
                else:
                    pass
                child_bucket.append(location)
        for child_id, child_locations in child_members.items():
            child_x: float = sum(location.x + location.w * 0.5 for location in child_locations) / len(child_locations)
            child_y: float = sum(location.y + location.h * 0.5 for location in child_locations) / len(child_locations)
            child: DiagramGroup = DiagramGroup(name=child_names[child_id],
                                               bus_ids=[location.api_object.idtag for location in child_locations],
                                               x=child_x, y=child_y)
            created.append(child)
            child_ids.append(child.idtag)
        group: DiagramGroup = DiagramGroup(name=association.name, bus_ids=direct_bus_ids,
                                           child_group_ids=child_ids, x=center_x, y=center_y)
        created.append(group)
    return diagram.add_groups(created)


def build_grouped_schematic_graph(diagram: SchematicDiagram) -> nx.MultiDiGraph:
    """Project collapsed groups and their boundary branches before creating graphics.

    Each graph node is keyed by ``(kind, idtag)`` and has either a ``group``
    or ``device`` attribute. Parallel boundary branches retain their IDs and
    attributes; branches wholly inside a collapsed group are omitted.

    :param diagram: Schematic with persisted bus groups and device locations.
    :return: Group-level graph independent of Qt graphics.
    """
    source: nx.MultiDiGraph
    devices: list[Any]
    source, devices = diagram.build_graph()
    result: nx.MultiDiGraph = nx.MultiDiGraph()

    # A three-terminal converter is a node with three links, not a two-terminal branch.
    bus_indices: dict[str, int] = {device.idtag: index for index, device in enumerate(devices)
                                   if isinstance(device, Bus)}
    for converter_type in (DeviceType.VscDevice, DeviceType.LccDevice):
        converter_locations = diagram.query_by_type(device_type=converter_type)
        if converter_locations is not None:
            for location in converter_locations.locations.values():
                converter: Any = location.api_object
                if isinstance(converter, (VSC, LCC)) and converter.is_3term():
                    from_index: int | None = bus_indices.get(converter.bus_from.idtag, None)
                    to_index: int | None = bus_indices.get(converter.bus_to.idtag, None)
                    dc_index: int | None = bus_indices.get(converter.bus_dc_n.idtag, None)
                    if from_index is not None and to_index is not None and dc_index is not None:
                        if source.has_edge(from_index, to_index, converter.idtag):
                            source.remove_edge(from_index, to_index, converter.idtag)
                        else:
                            pass
                        converter_index: int = len(devices)
                        devices.append(converter)
                        source.add_node(converter_index)
                        for terminal_index in (from_index, to_index, dc_index):
                            source.add_edge(terminal_index, converter_index, key=f'{converter.idtag}:{terminal_index}',
                                            branch_id=converter.idtag, kind=converter_type.value)
                    else:
                        pass
                else:
                    pass
        else:
            pass

    # The outermost collapsed ancestor owns each hidden bus in a nested group.
    parents: dict[str, DiagramGroup] = dict()
    for group in diagram.groups:
        for child_id in group.child_group_ids:
            parents[child_id] = group
    owners: dict[str, DiagramGroup] = dict()
    for group in diagram.groups:
        current: DiagramGroup | None = group
        visible_owner: DiagramGroup | None = None
        visited: set[str] = set()
        while current is not None and current.idtag not in visited:
            visited.add(current.idtag)
            if current.collapsed:
                visible_owner = current
            else:
                pass
            current = parents.get(current.idtag, None)
        if visible_owner is not None:
            for bus_id in group.bus_ids:
                owners[bus_id] = visible_owner
        else:
            pass

    # Keep ungrouped nodes, including multi-terminal and fluid nodes, explicit.
    node_keys: dict[int, tuple[str, str]] = dict()
    for index, device in enumerate(devices):
        owner: DiagramGroup | None = owners.get(device.idtag, None) if isinstance(device, Bus) else None
        if owner is not None:
            key: tuple[str, str] = ('group', owner.idtag)
            result.add_node(key, group=owner)
        else:
            key = ('device', device.idtag)
            result.add_node(key, device=device)
        node_keys[index] = key

    # An internal multi-winding transformer is represented by its owning group;
    # a transformer spanning groups stays explicit to retain its topology.
    virtual_bus_ids: set[str] = {bus_id for virtual in diagram.virtual_nodes for bus_id in virtual.bus_ids}
    for index, device in enumerate(devices):
        if isinstance(device, (Transformer3W, TransformerNW, VSC, LCC)):
            neighbours: set[tuple[str, str]] = {node_keys[neighbour] for neighbour in source.neighbors(index)}
            neighbours.update(node_keys[neighbour] for neighbour in source.predecessors(index))
            if isinstance(device, Transformer3W):
                terminals: tuple[Bus | None, ...] = (device.bus1, device.bus2, device.bus3)
            elif isinstance(device, TransformerNW):
                terminals = device.buses
            else:
                terminals = (device.bus_from, device.bus_to, device.bus_dc_n)
            has_virtual: bool = any(bus is not None and bus.idtag in virtual_bus_ids for bus in terminals)
            if len(neighbours) == 1 and not has_virtual:
                owner_key: tuple[str, str] = next(iter(neighbours))
                if owner_key[0] == 'group':
                    result.remove_node(node_keys[index])
                    node_keys[index] = owner_key
                else:
                    pass
            else:
                pass
        else:
            pass

    # Preserve each original boundary edge so parallel circuits remain distinct.
    for source_index, target_index, edge_key, attributes in source.edges(keys=True, data=True):
        source_key: tuple[str, str] = node_keys[source_index]
        target_key: tuple[str, str] = node_keys[target_index]
        if source_key != target_key or source_key[0] != 'group':
            result.add_edge(source_key, target_key, key=edge_key)
            result.edges[source_key, target_key, edge_key].update(attributes)
        else:
            pass

    # Add diagram-only endpoints that are intentionally absent from the circuit graph.
    bus_keys: dict[str, tuple[str, str]] = {device.idtag: node_keys[index]
                                             for index, device in enumerate(devices) if isinstance(device, Bus)}
    for index, device in enumerate(devices):
        if isinstance(device, (Transformer3W, TransformerNW)) and device.bus0 is not None:
            bus_keys[device.bus0.idtag] = node_keys[index]
        else:
            pass
    for virtual in diagram.virtual_nodes:
        virtual_key: tuple[str, str] = ('virtual', virtual.idtag)
        for bus_id in virtual.bus_ids:
            if bus_id not in bus_keys:
                bus_keys[bus_id] = virtual_key
                result.add_node(virtual_key, virtual=virtual)
            else:
                pass
    for points in diagram.data.values():
        for location in points.locations.values():
            branch: Any = location.api_object
            if isinstance(branch, BranchParent) and branch.bus_from is not None and branch.bus_to is not None:
                from_key: tuple[str, str] | None = bus_keys.get(branch.bus_from.idtag, None)
                to_key: tuple[str, str] | None = bus_keys.get(branch.bus_to.idtag, None)
                dc_key: tuple[str, str] | None = None
                if isinstance(branch, (VSC, LCC)) and branch.is_3term():
                    dc_key = bus_keys.get(branch.bus_dc_n.idtag, None)
                else:
                    pass
                if (from_key is not None and to_key is not None and dc_key is not None
                        and (from_key[0] == 'virtual' or to_key[0] == 'virtual' or dc_key[0] == 'virtual')):
                    if result.has_edge(from_key, to_key, branch.idtag):
                        result.remove_edge(from_key, to_key, branch.idtag)
                    else:
                        pass
                    converter_key: tuple[str, str] = ('device', branch.idtag)
                    result.add_node(converter_key, device=branch)
                    for index, endpoint_key in enumerate((from_key, to_key, dc_key)):
                        result.add_edge(endpoint_key, converter_key, key=f'{branch.idtag}:{index}',
                                        branch_id=branch.idtag, kind=branch.device_type.value)
                elif (from_key is not None and to_key is not None
                      and (from_key[0] == 'virtual' or to_key[0] == 'virtual')):
                    result.add_edge(from_key, to_key, key=branch.idtag,
                                    branch_id=branch.idtag, kind=branch.device_type.value)
                else:
                    pass
            else:
                pass
    return result
