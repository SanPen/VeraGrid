# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import math
from typing import Any, Dict, Iterable, List, TYPE_CHECKING, Tuple
from VeraGridEngine.Devices.Diagrams.base_diagram import BaseDiagram
from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.diagram_virtual_node import DiagramVirtualNode
from VeraGridEngine.Devices.Diagrams.graphic_location import GraphicLocation
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Diagrams.schematic_layout import (build_default_branch_route,
                                                              build_explicit_attachment_slot_key,
                                                              copy_layout_metadata, get_attachment,
                                                              get_attachment_record,
                                                              get_branch_route_points,
                                                              get_branch_route_record, get_dock,
                                                              get_dock_record,
                                                              is_canonical_attachment_slot,
                                                              parse_schematic_auto_route_style,
                                                              SchematicAttachmentRecord,
                                                              SchematicDockRecord,
                                                              SchematicExplicitAttachmentSlot,
                                                              SchematicRouteRecord,
                                                              parse_schematic_attachment_side,
                                                              parse_schematic_branch_endpoint,
                                                              parse_explicit_attachment_slot_key,
                                                              set_attachment, set_attachment_record,
                                                              set_branch_route_points,
                                                              set_branch_route_record,
                                                              set_dock, set_dock_record,
                                                              should_preserve_route_shape)
from VeraGridEngine.enumerations import (DeviceType,
                                         DiagramType,
                                         SchematicAttachmentOwnerKind,
                                         SchematicAttachmentSide,
                                         SchematicAutoRouteStyle,
                                         SchematicBranchEndpoint,
                                         SchematicRouteKind)

if TYPE_CHECKING:
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit
    from VeraGridEngine.Devices.Substation.bus import Bus
    from VeraGridEngine.Devices.types import ALL_DEV_TYPES
    from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
    from VeraGridEngine.Devices.Fluid.fluid_path import FluidPath

BRANCH_PARENT_DEVICE_TYPES: frozenset[DeviceType] = frozenset({
    DeviceType.LineDevice,
    DeviceType.DCLineDevice,
    DeviceType.Transformer2WDevice,
    DeviceType.WindingDevice,
    DeviceType.SwitchDevice,
    DeviceType.SeriesReactanceDevice,
    DeviceType.HVDCLineDevice,
    DeviceType.VscDevice,
    DeviceType.LccDevice,
    DeviceType.UpfcDevice,
    DeviceType.TcscDevice,
    DeviceType.SsscDevice,
    DeviceType.IpfcDevice,
})


def get_attachment_owner_kind(owner_device: ALL_DEV_TYPES | None) -> SchematicAttachmentOwnerKind | None:
    """
    Map node device types to persisted attachment slot prefixes.

    :param owner_device: Endpoint owner device.
    :return: Typed slot prefix such as ``BUS`` or ``FLUID``.
    """
    if owner_device is None:
        return None
    elif owner_device.device_type == DeviceType.BusDevice:
        return SchematicAttachmentOwnerKind.BUS
    elif owner_device.device_type == DeviceType.BusBarDevice:
        return SchematicAttachmentOwnerKind.BUS
    elif owner_device.device_type == DeviceType.FluidNodeDevice:
        return SchematicAttachmentOwnerKind.FLUID
    else:
        return None


def get_default_attachment_side(owner_kind: SchematicAttachmentOwnerKind | None,
                                endpoint: SchematicBranchEndpoint) -> SchematicAttachmentSide:
    """
    Choose the compatibility default side for one endpoint.

    :param owner_kind: Typed owner kind.
    :param endpoint: Typed branch endpoint.
    :return: Typed compatibility side.
    """
    if owner_kind == SchematicAttachmentOwnerKind.BUS:
        return SchematicAttachmentSide.BOTTOM
    elif endpoint == SchematicBranchEndpoint.FROM:
        return SchematicAttachmentSide.RIGHT
    elif endpoint == SchematicBranchEndpoint.TO:
        return SchematicAttachmentSide.LEFT
    else:
        return SchematicAttachmentSide.DEFAULT


def get_side_from_slot_tuple(
        slot_tuple: Tuple[SchematicAttachmentOwnerKind, SchematicAttachmentSide, int] | None
) -> SchematicAttachmentSide | None:
    """
    Convert one explicit slot tuple into a typed compatibility side.

    :param slot_tuple: Parsed explicit slot tuple.
    :return: Typed side when the tuple is present and valid.
    """
    if slot_tuple is None:
        return None
    else:
        return slot_tuple[1]


def build_explicit_attachment_slot(owner_kind: SchematicAttachmentOwnerKind,
                                   side: SchematicAttachmentSide,
                                   order: int) -> SchematicExplicitAttachmentSlot:
    """
    Build one typed explicit attachment slot for runtime use.

    :param owner_kind: Typed owner kind.
    :param side: Typed attachment side.
    :param order: One-based slot order.
    :return: Typed explicit attachment slot.
    """
    return SchematicExplicitAttachmentSlot(owner_kind=owner_kind, side=side, order=order)


class SchematicDiagram(BaseDiagram):
    """
    Diagram
    """

    __slots__ = ('_groups', '_grouped_overview', '_virtual_nodes', 'orthogonal_grid_enabled', 'orthogonal_grid_spacing')

    def __init__(self, idtag=None, name=''):
        """

        :param name: Diagram name
        """
        BaseDiagram.__init__(
            self,
            idtag=idtag,
            name=name,
            diagram_type=DiagramType.Schematic
        )
        self._groups: List[DiagramGroup] = list()
        self._virtual_nodes: List[DiagramVirtualNode] = list()
        self._grouped_overview: bool = False
        self.orthogonal_grid_enabled: bool = False
        self.orthogonal_grid_spacing: float = 20.0

    @property
    def grouped_overview(self) -> bool:
        """Return whether collapsed groups are rendered without their member graphics.

        :return: Whether this schematic uses a grouped overview.
        """
        return self._grouped_overview

    @grouped_overview.setter
    def grouped_overview(self, value: bool) -> None:
        """Set whether the schematic uses a grouped overview.

        :param value: Whether to render collapsed groups directly.
        :return: None.
        """
        self._grouped_overview = value

    @property
    def groups(self) -> Tuple[DiagramGroup, ...]:
        """Return the group collection without exposing its mutable container."""
        return tuple(self._groups)

    @property
    def virtual_nodes(self) -> Tuple[DiagramVirtualNode, ...]:
        """Return the diagram-owned external endpoint records.

        :return: Virtual nodes in this schematic.
        """
        return tuple(self._virtual_nodes)

    def add_virtual_node(self, node: DiagramVirtualNode) -> bool:
        """Add an external endpoint if its buses are not already represented.

        :param node: Virtual endpoint to add.
        :return: Whether the node was added.
        """
        ids: set[str] = {item.idtag for item in self._virtual_nodes}
        assigned: set[str] = {bus_id for item in self._virtual_nodes for bus_id in item.bus_ids}
        buses: set[str] = set(node.bus_ids)
        if node.idtag not in ids and buses and len(buses) == len(node.bus_ids) and not buses.intersection(assigned):
            self._virtual_nodes.append(node)
            return True
        else:
            return False

    def remove_virtual_node(self, node: DiagramVirtualNode) -> None:
        """Remove a diagram endpoint after its represented buses become visible.

        :param node: Virtual endpoint to remove.
        :return: None.
        """
        if node in self._virtual_nodes:
            self._virtual_nodes.remove(node)
        else:
            pass

    def add_virtual_nodes(self, nodes: List[DiagramVirtualNode]) -> List[DiagramVirtualNode]:
        """Add valid virtual endpoints using one membership lookup.

        :param nodes: Endpoints to add.
        :return: Endpoints accepted into this schematic.
        """
        ids: set[str] = {item.idtag for item in self._virtual_nodes}
        assigned: set[str] = {bus_id for item in self._virtual_nodes for bus_id in item.bus_ids}
        accepted: List[DiagramVirtualNode] = list()
        for node in nodes:
            buses: set[str] = set(node.bus_ids)
            if node.idtag not in ids and buses and len(buses) == len(node.bus_ids) and not buses.intersection(assigned):
                self._virtual_nodes.append(node)
                accepted.append(node)
                ids.add(node.idtag)
                assigned.update(buses)
            else:
                pass
        return accepted

    def add_boundary_branches(self, circuit: MultiCircuit) -> None:
        """Include circuit branches that cross the boundary of a partial schematic.

        :param circuit: Circuit containing their electrical connections.
        :return: None.
        """
        # Only add crossings: unrelated branches and deliberately absent buses remain absent.
        for branch_list in circuit.get_branch_lists(add_vsc=True, add_hvdc=True, add_switch=True):
            for branch in branch_list:
                if branch.bus_from is not None and branch.bus_to is not None:
                    buses: list[Bus] = [branch.bus_from, branch.bus_to]
                    if branch.device_type in (DeviceType.VscDevice, DeviceType.LccDevice) and branch.bus_dc_n is not None:
                        buses.append(branch.bus_dc_n)
                    else:
                        pass
                    present: list[bool] = [self.query_point(bus) is not None for bus in buses]
                    if any(present) and not all(present) and self.query_point(branch) is None:
                        self.set_point(branch, GraphicLocation(api_object=branch))
                    else:
                        pass
                else:
                    pass
        # Multi-winding transformers need their symbol and all winding records to show a boundary.
        for transformers in (circuit.get_transformers3w(), circuit.get_transformers_nw()):
            for transformer in transformers:
                if transformer.device_type == DeviceType.Transformer3WDevice:
                    terminals: list[Bus | None] = [transformer.bus1, transformer.bus2, transformer.bus3]
                    windings = [transformer.winding1, transformer.winding2, transformer.winding3]
                else:
                    terminals = list(transformer.buses)
                    windings = transformer.windings
                present: list[bool] = [bus is not None and self.query_point(bus) is not None for bus in terminals]
                if any(present) and not all(present):
                    if self.query_point(transformer) is None:
                        anchor: GraphicLocation | None = None
                        for bus in terminals:
                            if bus is not None:
                                location = self.query_point(bus)
                                if isinstance(location, GraphicLocation):
                                    anchor = location
                                else:
                                    pass
                            else:
                                pass
                        if anchor is not None:
                            self.set_point(transformer, GraphicLocation(api_object=transformer,
                                                                           x=anchor.x + 200.0, y=anchor.y))
                        else:
                            pass
                    else:
                        pass
                    for winding in windings:
                        if self.query_point(winding) is None:
                            self.set_point(winding, GraphicLocation(api_object=winding))
                        else:
                            pass
                else:
                    pass


    def ensure_virtual_nodes(self) -> None:
        """Represent missing bus endpoints of branches already present in a schematic.

        :return: None.
        """
        represented: set[str] = {bus_id for node in self.virtual_nodes for bus_id in node.bus_ids}
        next_offset: int = 0
        pending: list[DiagramVirtualNode] = list()
        # Missing terminals of a displayed multi-winding transformer share its visible anchor.
        for points in self.data.values():
            for location in points.locations.values():
                transformer = location.api_object
                if transformer is not None and transformer.device_type == DeviceType.Transformer3WDevice:
                    terminals: list[Bus | None] = [transformer.bus1, transformer.bus2, transformer.bus3]
                elif transformer is not None and transformer.device_type == DeviceType.TransformerNwDevice:
                    terminals = list(transformer.buses)
                else:
                    terminals = list()
                if isinstance(location, GraphicLocation):
                    for bus in terminals:
                        if (bus is not None and self.query_point(bus) is None and bus.idtag not in represented):
                            pending.append(DiagramVirtualNode(name=bus.name, bus_ids=[bus.idtag],
                                                              x=location.x + 300.0 * math.cos(next_offset * 2.4),
                                                              y=location.y + 300.0 * math.sin(next_offset * 2.4)))
                            represented.add(bus.idtag)
                            next_offset += 1
                        else:
                            pass
                else:
                    pass
        # Branch locations determine which external connections are intended to appear.
        for points in self.data.values():
            for location in points.locations.values():
                branch = location.api_object
                if branch is not None and branch.device_type in (DeviceType.BranchDevice, DeviceType.LineDevice,
                                                              DeviceType.DCLineDevice, DeviceType.Transformer2WDevice,
                                                              DeviceType.WindingDevice, DeviceType.HVDCLineDevice,
                                                              DeviceType.VscDevice, DeviceType.LccDevice, DeviceType.UpfcDevice,
                                                              DeviceType.SeriesReactanceDevice, DeviceType.SwitchDevice):
                    buses: list[Bus | None] = [branch.bus_from, branch.bus_to]
                    if branch.device_type in (DeviceType.VscDevice, DeviceType.LccDevice) and branch.is_3term():
                        buses.append(branch.bus_dc_n)
                    else:
                        pass
                    anchor: GraphicLocation | None = None
                    for bus in buses:
                        if bus is not None:
                            candidate = self.query_point(bus)
                            if isinstance(candidate, GraphicLocation):
                                anchor = candidate
                            else:
                                pass
                        else:
                            pass
                    if anchor is not None:
                        for bus in buses:
                            if (bus is not None and not bus.internal and self.query_point(bus) is None
                                    and bus.idtag not in represented):
                                node: DiagramVirtualNode = DiagramVirtualNode(name=bus.name, bus_ids=[bus.idtag],
                                                                               x=anchor.x + 300.0 * math.cos(next_offset * 2.4),
                                                                               y=anchor.y + 300.0 * math.sin(next_offset * 2.4))
                                pending.append(node)
                                represented.add(bus.idtag)
                                next_offset += 1
                            else:
                                pass
                    else:
                        pass
                else:
                    pass
        self.add_virtual_nodes(pending)

    def add_group(self, group: DiagramGroup) -> bool:
        """
        Add a group to this diagram.

        :param group: Group to add.
        :return: Whether the group was added.
        """
        ids: set[str] = {item.idtag for item in self._groups}
        assigned: set[str] = {child_id for item in self._groups for child_id in item.child_group_ids}
        existing_buses: set[str] = {bus_id for item in self._groups for bus_id in item.bus_ids}
        children: set[str] = set(group.child_group_ids)
        if (group.idtag not in ids and len(children) == len(group.child_group_ids)
                and children.issubset(ids) and not children.intersection(assigned)
                and not existing_buses.intersection(group.bus_ids) and len(set(group.bus_ids)) == len(group.bus_ids)):
            self._groups.append(group)
            return True
        else:
            return False

    def add_groups(self, groups: List[DiagramGroup]) -> List[DiagramGroup]:
        """Add valid groups while building membership lookups only once.

        :param groups: Groups in child-before-parent order.
        :return: Groups accepted into the diagram.
        """
        # Maintain the same uniqueness and parent rules as individual additions.
        ids: set[str] = {item.idtag for item in self._groups}
        assigned: set[str] = {child_id for item in self._groups for child_id in item.child_group_ids}
        existing_buses: set[str] = {bus_id for item in self._groups for bus_id in item.bus_ids}
        accepted: List[DiagramGroup] = list()
        for group in groups:
            children: set[str] = set(group.child_group_ids)
            buses: set[str] = set(group.bus_ids)
            if (group.idtag not in ids and len(children) == len(group.child_group_ids)
                    and children.issubset(ids) and not children.intersection(assigned)
                    and not existing_buses.intersection(buses) and len(buses) == len(group.bus_ids)):
                self._groups.append(group)
                accepted.append(group)
                ids.add(group.idtag)
                assigned.update(children)
                existing_buses.update(buses)
            else:
                pass
        return accepted

    def get_group_bus_ids(self, group: DiagramGroup) -> set[str]:
        """
        Resolve the buses in a group and all of its descendants.

        :param group: Root group.
        :return: Bus identifiers belonging to its subtree.
        """
        by_id: Dict[str, DiagramGroup] = {item.idtag: item for item in self._groups}
        pending: List[DiagramGroup] = [group]
        visited: set[str] = set()
        buses: set[str] = set()
        while pending:
            current: DiagramGroup = pending.pop()
            if current.idtag not in visited:
                visited.add(current.idtag)
                buses.update(current.bus_ids)
                for child_id in current.child_group_ids:
                    child: DiagramGroup | None = by_id.get(child_id, None)
                    if child is not None:
                        pending.append(child)
                    else:
                        pass
            else:
                pass
        return buses

    def remove_group(self, group: DiagramGroup) -> None:
        """
        Remove a group from this diagram if it is present.

        :param group: Group to remove.
        :return: None.
        """
        if group in self._groups:
            # Ungrouping an inner group promotes its immediate contents to its parent.
            for parent in self._groups:
                if group.idtag in parent.child_group_ids:
                    parent.child_group_ids.remove(group.idtag)
                    parent.child_group_ids.extend(group.child_group_ids)
                    parent.bus_ids.extend(group.bus_ids)
                else:
                    pass
            self._groups.remove(group)
        else:
            pass

    def copy(self, obj_dict: Dict[str, Dict[str, ALL_DEV_TYPES]] | None = None) -> "SchematicDiagram":
        """
        Copy the diagram and its independent group records.

        :param obj_dict: Optional device lookup for the copied diagram.
        :return: Diagram copy.
        """
        copied: SchematicDiagram = super().copy(obj_dict=obj_dict)
        copied._groups = [group.copy() for group in self._groups]
        copied._virtual_nodes = [node.copy() for node in self._virtual_nodes]
        copied._grouped_overview = self._grouped_overview
        copied.orthogonal_grid_enabled = self.orthogonal_grid_enabled
        copied.orthogonal_grid_spacing = self.orthogonal_grid_spacing
        return copied

    def get_data_dict(self) -> Dict[str, Any]:
        """Return the diagram and its group records for serialization."""
        data: Dict[str, Any] = super().get_data_dict()
        data['groups'] = [group.get_data_dict() for group in self.groups]
        data['virtual_nodes'] = [node.get_data_dict() for node in self.virtual_nodes]
        data['grouped_overview'] = self._grouped_overview
        data['orthogonal_grid_enabled'] = self.orthogonal_grid_enabled
        data['orthogonal_grid_spacing'] = self.orthogonal_grid_spacing
        return data

    def delete_device(self, device: ALL_DEV_TYPES) -> object | None:
        """
        Remove a bus from groups when its diagram location is deleted.

        :param device: Device being removed from this diagram.
        :return: Result of the underlying location removal.
        """
        if device is not None and device.device_type == DeviceType.BusDevice:
            for group in list(self.groups):
                if device.idtag in group.bus_ids:
                    group.bus_ids.remove(device.idtag)
                    if len(group.bus_ids) + len(group.child_group_ids) < 2:
                        # A diagram can be edited without an open widget, so materialize
                        # the remaining member's displacement before discarding its group.
                        dx: float = group.x - group.anchor_x if group.collapsed else 0.0
                        dy: float = group.y - group.anchor_y if group.collapsed else 0.0
                        for child in self._groups:
                            if child.idtag in group.child_group_ids:
                                child.x += dx
                                child.y += dy
                            else:
                                pass
                        for category, points_group in self.data.items():
                            for idtag, location in points_group.locations.items():
                                if isinstance(location, GraphicLocation):
                                    if category == DeviceType.BusDevice.value and idtag in group.bus_ids:
                                        location.x += dx
                                        location.y += dy
                                    elif 'dock' in location.layout_metadata:
                                        dock: Dict[str, Any] = get_dock(location)
                                        if dock.get('owner_device_id', None) in group.bus_ids:
                                            location.x += dx
                                            location.y += dy
                                            nexus_points: Any = dock.get('nexus_route_points', None)
                                            if isinstance(nexus_points, list):
                                                dock['nexus_route_points'] = [(point[0] + dx, point[1] + dy)
                                                                              for point in nexus_points]
                                                set_dock(location, dock)
                                            else:
                                                pass
                                        else:
                                            pass
                                    else:
                                        pass
                                else:
                                    pass
                        self.remove_group(group)
                    else:
                        pass
                else:
                    pass
        else:
            pass
        return super().delete_device(device)

    def parse_data(self, data: Dict[str, Any], obj_dict: Dict[str, Dict[str, ALL_DEV_TYPES]],
                   logger: Logger) -> None:
        """
        Restore groups after the ordinary device locations have been resolved.

        :param data: Serialized diagram.
        :param obj_dict: Circuit objects indexed by device type and identifier.
        :param logger: Destination for missing member warnings.
        """
        super().parse_data(data=data, obj_dict=obj_dict, logger=logger)
        self._grouped_overview = data.get('grouped_overview', False)
        enabled: object = data.get('orthogonal_grid_enabled', False)
        spacing: object = data.get('orthogonal_grid_spacing', 20.0)
        self.orthogonal_grid_enabled = enabled if isinstance(enabled, bool) else False
        if isinstance(spacing, (int, float)) and not isinstance(spacing, bool) and math.isfinite(spacing) and 1 <= spacing <= 1000:
            self.orthogonal_grid_spacing = float(spacing)
        else:
            self.orthogonal_grid_spacing = 20.0
        self._groups = list()
        self._virtual_nodes = list()
        buses: Dict[str, ALL_DEV_TYPES] = obj_dict.get(DeviceType.BusDevice.value, dict())
        for record in data.get('virtual_nodes', list()):
            node: DiagramVirtualNode = DiagramVirtualNode(name=record['name'], bus_ids=record['bus_ids'],
                                                          x=record['x'], y=record['y'], idtag=record['idtag'],
                                                          target_diagram_id=record.get('target_diagram_id', None),
                                                          target_group_id=record.get('target_group_id', None))
            if self.add_virtual_node(node):
                for bus_id in node.bus_ids:
                    if buses.get(bus_id, None) is None:
                        logger.add_warning('Virtual node could not find bus', device=bus_id, comment=node.name)
                    else:
                        pass
            else:
                logger.add_warning('Invalid virtual node', device=node.idtag, comment=node.name)
        for record in data.get('groups', list()):
            group: DiagramGroup = DiagramGroup(name=record['name'], bus_ids=record['bus_ids'],
                                               x=record['x'], y=record['y'],
                                               diameter=record.get('diameter', 120.0),
                                               collapsed=record.get('collapsed', True),
                                               idtag=record['idtag'],
                                               anchor_x=record.get('anchor_x', record['x']),
                                               anchor_y=record.get('anchor_y', record['y']),
                                               color=record.get('color', None),
                                               child_group_ids=record.get('child_group_ids', None))
            self._groups.append(group)
            for bus_id in group.bus_ids:
                if buses.get(bus_id, None) is None:
                    logger.add_warning('Diagram group could not find bus', device=bus_id,
                                       device_class=DeviceType.BusDevice.value, comment=group.name)
                else:
                    pass

        # Validate links after all records are loaded, regardless of file order.
        groups_by_id: Dict[str, DiagramGroup] = {group.idtag: group for group in self._groups}
        parents: Dict[str, str] = dict()
        for group in self._groups:
            valid_children: List[str] = list()
            for child_id in group.child_group_ids:
                child: DiagramGroup | None = groups_by_id.get(child_id, None)
                ancestor: str | None = group.idtag
                seen: set[str] = set()
                while ancestor is not None and ancestor not in seen and ancestor != child_id:
                    seen.add(ancestor)
                    ancestor = parents.get(ancestor, None)
                if child is None or child_id in parents or ancestor == child_id:
                    logger.add_warning('Invalid diagram group child', device=child_id, comment=group.name)
                else:
                    parents[child_id] = group.idtag
                    valid_children.append(child_id)
            group.child_group_ids = valid_children

    def update_xy(self, api_object: ALL_DEV_TYPES, x: int, y: int) -> None:
        """
        Update the element xy position
        :param api_object: Any DB object
        :param x: x position in px
        :param y: y position in px
        """
        location = self.query_point(api_object)
        if location:
            location.x = x
            location.y = y

    def update_graphic_location(self,
                                api_object: ALL_DEV_TYPES,
                                x: float = 0.0,
                                y: float = 0.0,
                                w: float = 0.0,
                                h: float = 0.0,
                                r: float = 0.0,
                                draw_labels: bool = True) -> GraphicLocation:
        """
        Update basic schematic geometry while preserving any route and attachment metadata already persisted.
        """
        location = self._get_or_create_graphic_location(api_object)
        location.x = x
        location.y = y
        location.w = w
        location.h = h
        location.r = r
        location.draw_labels = draw_labels
        location.api_object = api_object
        return location

    def copy_layout_state(self,
                          source_api_object: ALL_DEV_TYPES,
                          target_api_object: ALL_DEV_TYPES,
                          include_geometry: bool = False) -> GraphicLocation | None:
        """
        Copy persisted schematic route and attachment state from one device to another.
        """
        source_location = self.query_point(source_api_object)

        if source_location is None:
            return None

        copied_location = source_location.copy()
        copied_location.api_object = target_api_object

        if not include_geometry:
            copied_location.x = 0.0
            copied_location.y = 0.0
            copied_location.w = 0.0
            copied_location.h = 0.0
            copied_location.r = 0.0

        self.set_point(device=target_api_object, location=copied_location)
        return copied_location

    def _get_or_create_graphic_location(self, api_object: ALL_DEV_TYPES) -> GraphicLocation:
        """
        Return an existing schematic location or create a placeholder entry for compatibility-layer updates.
        """
        location: GraphicLocation = self.query_point(api_object)

        if location is None:
            location = GraphicLocation(api_object=api_object)
            self.set_point(device=api_object, location=location)

        return location

    def get_layout_metadata(self, api_object: ALL_DEV_TYPES) -> Dict[str, Any]:
        """
        Return a defensive copy of the persisted schematic layout metadata for this device.
        """
        location = self._get_or_create_graphic_location(api_object)
        return copy_layout_metadata(location)

    def get_branch_route_points(self, api_object: ALL_DEV_TYPES) -> List[Tuple[float, float]]:
        """
        Return route points using the compatibility layer that understands both legacy and structured storage.
        """
        location = self._get_or_create_graphic_location(api_object)
        return get_branch_route_points(location)

    def should_preserve_branch_route_shape(self, api_object: ALL_DEV_TYPES) -> bool:
        """
        Determine whether a branch should keep its persisted interior route elbows.

        :param api_object: Branch API object.
        :return: ``True`` when persisted route elbows should be preserved.
        """
        location = self._get_or_create_graphic_location(api_object)
        route_record: SchematicRouteRecord | None = get_branch_route_record(location=location)

        if route_record is None:
            return False
        else:
            route_payload: Dict[str, Any] = {
                "points": list(route_record.points),
                "kind": route_record.kind.value if route_record.kind is not None else "",
                "locked": route_record.locked,
            }
            return should_preserve_route_shape(route=route_payload)

    def set_branch_route_points(self,
                                api_object: ALL_DEV_TYPES,
                                points: Iterable[Tuple[float, float]],
                                kind: SchematicRouteKind | str | None = SchematicRouteKind.AUTO_POLYLINE,
                                locked: bool | None = False,
                                route_style: SchematicAutoRouteStyle | str | None = None) -> Dict[str, Any]:
        """
        Persist route points through the compatibility layer while keeping legacy polyline storage in sync.

        :param api_object: Branch API object.
        :param points: Route points.
        :param kind: Route kind enum.
        :param locked: Locked-state flag.
        :param route_style: Automatic route-style enum.
        :return: Updated layout metadata.
        """
        location = self._get_or_create_graphic_location(api_object)
        return set_branch_route_points(location=location,
                                       points=points,
                                       kind=kind,
                                       locked=locked,
                                       route_style=route_style)

    def sync_branch_route_points(self,
                                 api_object: ALL_DEV_TYPES,
                                 points: Iterable[Tuple[float, float]]) -> Dict[str, Any]:
        """
        Update route points while preserving existing route kind and lock state.
        """
        location = self._get_or_create_graphic_location(api_object)
        return set_branch_route_points(location=location,
                                       points=points,
                                       kind=None,
                                       locked=None,
                                       route_style=None)

    def get_branch_route_record(self, api_object: ALL_DEV_TYPES) -> SchematicRouteRecord | None:
        """
        Return the typed route record for one branch.

        :param api_object: Branch API object.
        :return: Typed route record or ``None`` when no structured route has been stored.
        """
        location: GraphicLocation = self._get_or_create_graphic_location(api_object)
        return get_branch_route_record(location=location)

    def get_branch_auto_route_style(self, api_object: ALL_DEV_TYPES) -> SchematicAutoRouteStyle:
        """
        Return the persisted automatic route style for one branch.

        :param api_object: Branch API object.
        :return: Branch-specific automatic route-style enum.
        """
        route_record: SchematicRouteRecord | None = self.get_branch_route_record(api_object=api_object)

        if route_record is None:
            return SchematicAutoRouteStyle.STRAIGHT
        elif route_record.route_style is None:
            return SchematicAutoRouteStyle.STRAIGHT
        else:
            return route_record.route_style

    def set_branch_auto_route_style(self,
                                    api_object: ALL_DEV_TYPES,
                                    route_style: SchematicAutoRouteStyle | str | None) -> SchematicAutoRouteStyle:
        """
        Persist the automatic route style for one branch.

        :param api_object: Branch API object.
        :param route_style: Requested route-style enum.
        :return: Effective branch-specific route-style enum.
        """
        location: GraphicLocation = self._get_or_create_graphic_location(api_object)
        route_record: SchematicRouteRecord | None = get_branch_route_record(location=location)

        if route_record is None:
            route_record = SchematicRouteRecord()
        else:
            pass

        route_record.route_style = parse_schematic_auto_route_style(route_style=route_style)

        if route_record.route_style is None:
            route_record.route_style = SchematicAutoRouteStyle.STRAIGHT
        else:
            pass

        set_branch_route_record(location=location, route_record=route_record)
        return route_record.route_style

    def upgrade_legacy_branch_layout(self,
                                     api_object: ALL_DEV_TYPES,
                                     start: Tuple[float, float],
                                     end: Tuple[float, float]) -> Dict[str, Any]:
        """
        Fill missing structured branch layout metadata for legacy diagrams.
        """
        location = self._get_or_create_graphic_location(api_object)
        attachment_records: Dict[SchematicBranchEndpoint, SchematicAttachmentRecord] = (
            self.sync_branch_attachment_records(api_object=api_object)
        )
        route_points: List[Tuple[float, float]] = get_branch_route_points(location=location)
        route_record: SchematicRouteRecord | None = get_branch_route_record(location=location)

        if len(route_points) >= 2:
            if route_record is None:
                self.set_branch_route_points(api_object=api_object,
                                             points=route_points,
                                             kind=SchematicRouteKind.MANUAL_POLYLINE,
                                             locked=False)
            else:
                pass
        else:
            from_order: int | None = None
            to_order: int | None = None

            if SchematicBranchEndpoint.FROM in attachment_records:
                from_order = attachment_records[SchematicBranchEndpoint.FROM].order
            else:
                pass

            if SchematicBranchEndpoint.TO in attachment_records:
                to_order = attachment_records[SchematicBranchEndpoint.TO].order
            else:
                pass

            synthesized_route = build_default_branch_route(start=start,
                                                           end=end,
                                                           start_order=from_order,
                                                           end_order=to_order,
                                                           route_style=self.get_branch_auto_route_style(api_object))
            self.set_branch_route_points(api_object=api_object,
                                         points=synthesized_route,
                                         kind=SchematicRouteKind.AUTO_POLYLINE,
                                         locked=False)

        return self.get_layout_metadata(api_object=api_object)

    def get_attachment_record(self,
                              api_object: ALL_DEV_TYPES,
                              endpoint: SchematicBranchEndpoint | str) -> SchematicAttachmentRecord:
        """
        Return one typed attachment record for runtime logic.

        :param api_object: Branch API object.
        :param endpoint: Runtime endpoint enum or persisted string.
        :return: Typed attachment record.
        """
        location = self._get_or_create_graphic_location(api_object)
        return get_attachment_record(location=location, endpoint=endpoint)

    def set_attachment_record(self,
                              api_object: ALL_DEV_TYPES,
                              endpoint: SchematicBranchEndpoint | str,
                              attachment_record: SchematicAttachmentRecord) -> Dict[str, Any]:
        """
        Persist one typed attachment record through the compatibility layer.

        :param api_object: Branch API object.
        :param endpoint: Runtime endpoint enum or persisted string.
        :param attachment_record: Typed attachment record.
        :return: Updated layout metadata.
        """
        location = self._get_or_create_graphic_location(api_object)
        return set_attachment_record(location=location, endpoint=endpoint, attachment_record=attachment_record)

    def get_attachment(self, api_object: ALL_DEV_TYPES, endpoint: str) -> Dict[str, Any]:
        """
        Return persisted attachment metadata for a branch endpoint or dockable child.
        """
        location = self._get_or_create_graphic_location(api_object)
        return get_attachment(location=location, endpoint=endpoint)

    def set_attachment(self, api_object: ALL_DEV_TYPES, endpoint: str, attachment: Dict[str, Any]) -> Dict[str, Any]:
        """
        Persist attachment metadata through the compatibility layer.
        """
        location = self._get_or_create_graphic_location(api_object)
        return set_attachment(location=location, endpoint=endpoint, attachment=attachment)

    def get_dock_record(self, api_object: ALL_DEV_TYPES) -> SchematicDockRecord:
        """
        Return one typed dock record for runtime logic.

        :param api_object: Injection API object.
        :return: Typed dock record.
        """
        location = self._get_or_create_graphic_location(api_object)
        return get_dock_record(location=location)

    def set_dock_record(self, api_object: ALL_DEV_TYPES, dock_record: SchematicDockRecord) -> Dict[str, Any]:
        """
        Persist one typed dock record through the compatibility layer.

        :param api_object: Injection API object.
        :param dock_record: Typed dock record.
        :return: Updated layout metadata.
        """
        location = self._get_or_create_graphic_location(api_object)
        return set_dock_record(location=location, dock_record=dock_record)

    def get_dock(self, api_object: ALL_DEV_TYPES) -> Dict[str, Any]:
        """
        Return persisted dock metadata for a bus-connected child device.
        """
        location = self._get_or_create_graphic_location(api_object)
        return get_dock(location=location)

    def set_dock(self, api_object: ALL_DEV_TYPES, dock: Dict[str, Any]) -> Dict[str, Any]:
        """
        Persist dock metadata through the compatibility layer.
        """
        location = self._get_or_create_graphic_location(api_object)
        return set_dock(location=location, dock=dock)

    def sync_attachment(self,
                        api_object: ALL_DEV_TYPES,
                        endpoint: SchematicBranchEndpoint | str,
                        owner_device: ALL_DEV_TYPES | None) -> Dict[str, Any]:
        """
        Update endpoint ownership metadata while preserving any future slot-routing fields already stored.
        """
        endpoint_value: SchematicBranchEndpoint | None = parse_schematic_branch_endpoint(endpoint=endpoint)

        if endpoint_value is None:
            return dict()
        else:
            self.sync_attachment_record(api_object=api_object,
                                        endpoint=endpoint_value,
                                        owner_device=owner_device)

        return self.get_attachment(api_object=api_object, endpoint=endpoint_value.value)

    def sync_attachment_record(self,
                               api_object: ALL_DEV_TYPES,
                               endpoint: SchematicBranchEndpoint,
                               owner_device: ALL_DEV_TYPES | None) -> SchematicAttachmentRecord:
        """
        Update one typed endpoint attachment record for runtime logic.

        :param api_object: Branch API object.
        :param endpoint: Typed branch endpoint.
        :param owner_device: Endpoint owner device.
        :return: Typed attachment record.
        """
        # Import branch base lazily to keep the diagram layer light and avoid circular imports
        # during module initialization. The check is only needed when attachment metadata is updated.

        attachment_record: SchematicAttachmentRecord = self.get_attachment_record(api_object=api_object,
                                                                                  endpoint=endpoint)

        # Synchronize owner metadata first so the attachment always follows the connected device.
        if owner_device is None:
            attachment_record.owner_device_id = ""
            attachment_record.owner_device_type = ""
        else:
            attachment_record.owner_device_id = owner_device.idtag
            attachment_record.owner_device_type = owner_device.device_type.value

        if attachment_record.anchor_x is None or attachment_record.anchor_y is None:
            pass
        else:
            self.set_attachment_record(api_object=api_object,
                                       endpoint=endpoint,
                                       attachment_record=attachment_record)
            return self.get_attachment_record(api_object=api_object, endpoint=endpoint)

        # Choose the compatibility side only when no explicit coordinate anchor has been stored yet.
        owner_kind: SchematicAttachmentOwnerKind | None = get_attachment_owner_kind(owner_device=owner_device)
        default_side: SchematicAttachmentSide = get_default_attachment_side(owner_kind=owner_kind, endpoint=endpoint)

        if attachment_record.side is None:
            attachment_record.side = default_side
        else:
            pass

        if attachment_record.slot_side is None and attachment_record.explicit_slot is None:
            attachment_record.slot_side = attachment_record.side
        else:
            pass

        if attachment_record.terminal_side is None and attachment_record.explicit_terminal is None:
            attachment_record.terminal_side = attachment_record.side
        else:
            pass

        if attachment_record.order is not None:
            attachment_record.order = int(attachment_record.order)
        else:
            if api_object.device_type in BRANCH_PARENT_DEVICE_TYPES and owner_device is not None:
                inferred_order: int = api_object.get_bus_pos(owner_device)

                if inferred_order != 0:
                    attachment_record.order = inferred_order
                else:
                    attachment_record.order = None
            else:
                attachment_record.order = None

        explicit_slot: Tuple[SchematicAttachmentOwnerKind, SchematicAttachmentSide, int] | None = (
            None if attachment_record.explicit_slot is None
            else (attachment_record.explicit_slot.owner_kind,
                  attachment_record.explicit_slot.side,
                  attachment_record.explicit_slot.order)
        )
        explicit_terminal_key: Tuple[SchematicAttachmentOwnerKind, SchematicAttachmentSide, int] | None = (
            None if attachment_record.explicit_terminal is None
            else (attachment_record.explicit_terminal.owner_kind,
                  attachment_record.explicit_terminal.side,
                  attachment_record.explicit_terminal.order)
        )
        explicit_slot_side: SchematicAttachmentSide | None = get_side_from_slot_tuple(slot_tuple=explicit_slot)
        explicit_terminal_side: SchematicAttachmentSide | None = get_side_from_slot_tuple(
            slot_tuple=explicit_terminal_key
        )

        if not attachment_record.auto_slot:
            if explicit_slot_side is not None:
                attachment_record.side = explicit_slot_side
            elif explicit_terminal_side is not None:
                attachment_record.side = explicit_terminal_side
            elif attachment_record.slot_side is not None and is_canonical_attachment_slot(
                    slot_key=attachment_record.slot_side):
                attachment_record.side = attachment_record.slot_side
            elif attachment_record.terminal_side is not None and is_canonical_attachment_slot(
                    slot_key=attachment_record.terminal_side):
                attachment_record.side = attachment_record.terminal_side
            else:
                pass

            if attachment_record.side is None:
                attachment_record.side = default_side
            else:
                pass

            if explicit_slot is None:
                attachment_record.slot_side = attachment_record.side
            else:
                pass

            if explicit_terminal_key is None:
                if explicit_slot is not None and attachment_record.explicit_slot is not None:
                    attachment_record.explicit_terminal = attachment_record.explicit_slot
                else:
                    attachment_record.terminal_side = attachment_record.side
            else:
                pass

            self.set_attachment_record(api_object=api_object,
                                       endpoint=endpoint,
                                       attachment_record=attachment_record)
            return self.get_attachment_record(api_object=api_object, endpoint=endpoint)
        else:
            pass

        if owner_kind is not None and isinstance(attachment_record.order, int) and attachment_record.order > 0:
            if is_canonical_attachment_slot(slot_key=attachment_record.slot_side):
                attachment_record.explicit_slot = None
                attachment_record.slot_side = None
                attachment_record.explicit_slot = build_explicit_attachment_slot(owner_kind=owner_kind,
                                                                                 side=attachment_record.side,
                                                                                 order=attachment_record.order)
            elif explicit_slot is not None:
                attachment_record.explicit_slot = build_explicit_attachment_slot(owner_kind=owner_kind,
                                                                                 side=attachment_record.side,
                                                                                 order=attachment_record.order)
            else:
                pass

            if is_canonical_attachment_slot(slot_key=attachment_record.terminal_side):
                attachment_record.explicit_terminal = build_explicit_attachment_slot(owner_kind=owner_kind,
                                                                                     side=attachment_record.side,
                                                                                     order=attachment_record.order)
                attachment_record.terminal_side = None
            elif explicit_terminal_key is not None:
                attachment_record.explicit_terminal = build_explicit_attachment_slot(owner_kind=owner_kind,
                                                                                     side=attachment_record.side,
                                                                                     order=attachment_record.order)
            else:
                pass
        else:
            if is_canonical_attachment_slot(slot_key=attachment_record.slot_side):
                attachment_record.slot_side = attachment_record.side
                attachment_record.explicit_slot = None
            elif explicit_slot is not None:
                pass
            else:
                pass

            if is_canonical_attachment_slot(slot_key=attachment_record.terminal_side):
                if explicit_slot is not None and attachment_record.explicit_slot is not None:
                    attachment_record.explicit_terminal = attachment_record.explicit_slot
                    attachment_record.terminal_side = None
                else:
                    attachment_record.terminal_side = attachment_record.side
                    attachment_record.explicit_terminal = None
            elif explicit_terminal_key is not None:
                pass
            else:
                pass

        self.set_attachment_record(api_object=api_object,
                                   endpoint=endpoint,
                                   attachment_record=attachment_record)
        return self.get_attachment_record(api_object=api_object, endpoint=endpoint)

    def sync_branch_attachments(self, api_object: ALL_DEV_TYPES) -> Dict[str, Dict[str, Any]]:
        """
        Synchronize the standard 'from' and 'to' attachment ownership records for branch-like devices.
        """
        attachment_records: Dict[SchematicBranchEndpoint, SchematicAttachmentRecord] = (
            self.sync_branch_attachment_records(api_object=api_object)
        )
        attachments: Dict[str, Dict[str, Any]] = dict()
        endpoint_value: SchematicBranchEndpoint

        for endpoint_value in attachment_records:
            attachments[endpoint_value.value] = self.get_attachment(api_object=api_object,
                                                                    endpoint=endpoint_value.value)

        return attachments

    def sync_branch_attachment_records(self,
                                       api_object: ALL_DEV_TYPES) -> Dict[SchematicBranchEndpoint,
    SchematicAttachmentRecord]:
        """
        Synchronize the standard typed attachment records for branch-like devices.

        :param api_object: Branch API object.
        :return: Typed endpoint attachment records.
        """
        # Import concrete branch families lazily so diagram persistence does not force eager initialization
        # of the full engine graph while tests import isolated schematic modules.

        if api_object.device_type not in BRANCH_PARENT_DEVICE_TYPES and api_object.device_type != DeviceType.FluidPathDevice:
            return dict()
        else:
            obj_from, obj_to, ok = api_object.get_from_and_to_objects()

            if not ok:
                return dict()
            else:
                return {
                    SchematicBranchEndpoint.FROM: self.sync_attachment_record(api_object=api_object,
                                                                              endpoint=SchematicBranchEndpoint.FROM,
                                                                              owner_device=obj_from),
                    SchematicBranchEndpoint.TO: self.sync_attachment_record(api_object=api_object,
                                                                            endpoint=SchematicBranchEndpoint.TO,
                                                                            owner_device=obj_to),
                }

    def sync_injection_dock(self,
                            api_object: ALL_DEV_TYPES,
                            owner_device: ALL_DEV_TYPES | None,
                            side: SchematicAttachmentSide | str = SchematicAttachmentSide.BOTTOM) -> Dict[str, Any]:
        """
        Synchronize dock metadata for a bus-connected child while preserving future docking fields.
        """
        self.sync_injection_dock_record(api_object=api_object,
                                        owner_device=owner_device,
                                        side=side)
        return self.get_dock(api_object=api_object)

    def sync_injection_dock_record(self,
                                   api_object: ALL_DEV_TYPES,
                                   owner_device: ALL_DEV_TYPES | None,
                                   side: SchematicAttachmentSide | str = SchematicAttachmentSide.BOTTOM
                                   ) -> SchematicDockRecord:
        """
        Synchronize one typed dock record for runtime logic.

        :param api_object: Injection API object.
        :param owner_device: Owning bus or fluid node.
        :param side: Typed default side.
        :return: Typed dock record.
        """
        dock_record: SchematicDockRecord = self.get_dock_record(api_object=api_object)
        default_side: SchematicAttachmentSide | None = parse_schematic_attachment_side(side=side)

        if default_side is None:
            default_side = SchematicAttachmentSide.BOTTOM
        else:
            pass

        if owner_device is None:
            dock_record.owner_device_id = ""
            dock_record.owner_device_type = ""
        else:
            dock_record.owner_device_id = owner_device.idtag
            dock_record.owner_device_type = owner_device.device_type.value

        if dock_record.side is None:
            dock_record.side = default_side
        else:
            pass

        dock_record.offset = float(dock_record.offset)

        if dock_record.order is None and owner_device is not None:
            if owner_device.device_type == DeviceType.BusDevice or owner_device.device_type == DeviceType.BusBarDevice:
                # Bus-connected injections keep their electrical slot order.
                dock_record.order = api_object.get_bus_pos(owner_device)
            else:
                # Fluid-node children do not expose bus ordering, so keep one stable default slot.
                dock_record.order = 0
        elif dock_record.order is None:
            dock_record.order = 0
        else:
            dock_record.order = int(dock_record.order)

        self.set_dock_record(api_object=api_object, dock_record=dock_record)
        return self.get_dock_record(api_object=api_object)
