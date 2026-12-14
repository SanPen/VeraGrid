# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import webbrowser
import math
from typing import List, TYPE_CHECKING, Tuple, Union
from PySide6 import QtWidgets
from PySide6.QtWidgets import QMenu, QGraphicsSceneContextMenuEvent, QGraphicsSceneMouseEvent, QGraphicsRectItem
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QBrush, QColor, QPen
from VeraGrid.Gui.Diagrams.MapWidget.Injections.map_static_generator_graphics import (StaticGenerator)
from VeraGrid.Gui.Diagrams.MapWidget.Injections.map_external_grid_graphics import (ExternalGrid)
from VeraGrid.Gui.Diagrams.MapWidget.Injections.map_battery_graphics import Battery
from VeraGrid.Gui.Diagrams.MapWidget.Injections.map_generator_graphics import Generator
from VeraGrid.Gui.Diagrams.MapWidget.Injections.map_load_graphics import Load
from VeraGrid.Gui.Diagrams.MapWidget.Branches.map_line_container import MapLineContainer
from VeraGrid.Gui.Diagrams.MapWidget.Substation.node_template import NodeTemplate
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGrid.Gui.Diagrams.generic_graphics import GenericDiagramWidget, DraggableLabelItem, ACTIVE
from VeraGrid.Gui.gui_functions import add_menu_entry, translate_context_menu_text
from VeraGrid.Gui.messages import yes_no_question, info_msg
from VeraGrid.Gui.general_dialogues import InputNumberDialogue, CheckListDialogue, ElementsDialogue
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely, is_dialog_available
from VeraGrid.Gui.object_model import ObjectsModel
from VeraGrid.Gui.Diagrams.MapWidget.Substation.voltage_level_graphic_item import VoltageLevelGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget import schematic_widget
from VeraGridEngine.Devices.Parents.editable_device import GCProp
from VeraGridEngine.Devices.types import ALL_DEV_TYPES, INJECTION_DEVICE_TYPES, BRANCH_TYPES
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices import VoltageLevel
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGridEngine.enumerations import DeviceType

if TYPE_CHECKING:  # Only imports the below statements during type checking
    from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget


class SubstationGraphicItem(NodeTemplate, QGraphicsRectItem):
    """
      Represents a block in the diagram
      Has an x and y and width and height
      width and height can only be adjusted with a tip in the lower right corner.

      - in and output ports
      - parameters
      - description
    """

    def __init__(self,
                 editor: GridMapWidget,
                 api_object: Substation,
                 lat: float,
                 lon: float,
                 size: float = 0.8,
                 draw_labels: bool = True):
        """

        :param editor:
        :param api_object:
        :param lat:
        :param lon:
        :param size:
        """
        # Correct way to call multiple inheritance
        super().__init__()

        # Explicitly call QGraphicsRectItem initialization
        QGraphicsRectItem.__init__(self)

        # Explicitly call NodeTemplate initialization
        NodeTemplate.__init__(self, api_object=api_object,
                              editor=editor,
                              draw_labels=draw_labels,
                              lat=lat,
                              lon=lon)

        self.size = size
        self.line_container = None
        self.editor: GridMapWidget = editor  # reassign for the types to be clear

        r2 = size / 2.0
        x, y = editor.to_x_y(lat=lat, lon=lon)  # upper left corner
        self.setRect(x - r2, y - r2, self.size, self.size)

        # Enable hover events for the item
        self.setAcceptHoverEvents(True)

        # Allow selecting the node
        self.setFlag(self.GraphicsItemFlag.ItemIsSelectable | self.GraphicsItemFlag.ItemIsMovable)

        self.setCursor(Qt.CursorShape.PointingHandCursor)

        # Create a pen with reduced line width
        self.change_pen_width(0.05 * size)

        # Create a pen with reduced line width
        self._color = QColor(self.api_object.color)
        self._color.setAlpha(128)
        self._hoover_color = QColor(self.api_object.color)
        self._hoover_color.setAlpha(180)
        self._border_color = QColor(self.api_object.color)  # No Alpha

        self.set_default_color()

        # list of voltage levels graphics
        self.voltage_level_graphics: List[VoltageLevelGraphicItem] = list()

        self.select_bus_dlg = None
        self._drag_offset: QPointF | None = None

        # Keep names legible at all map zoom levels and save manual displacements.
        self.label: DraggableLabelItem = DraggableLabelItem(self, moved_callback=self.save_label_offset)
        self.label.setFlag(self.GraphicsItemFlag.ItemIgnoresTransformations, True)
        self.label.setPlainText(self.api_object.name)
        self.label.setDefaultTextColor(QColor(ACTIVE['text']))
        self.label_background: QGraphicsRectItem = QGraphicsRectItem(self.label)
        self.label_background.setFlag(self.GraphicsItemFlag.ItemStacksBehindParent, True)
        self.label_background.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.label_background.setPen(QPen(QColor(ACTIVE['text'])))
        self.label_background.setBrush(QBrush(QColor(ACTIVE['background'])))
        self.label_background.setRect(self.label.boundingRect())
        location: MapLocation | None = self.editor.diagram.query_point(self.api_object)
        if isinstance(location, MapLocation):
            self.label.set_offset(QPointF(location.label_offset_x, location.label_offset_y))
        else:
            pass
        self.label.setVisible(self.editor.diagram.show_substation_names)
        self.label.set_anchor_position(self.rect().topRight())

    def save_label_offset(self) -> None:
        """Persist the label's manual displacement in this map diagram.

        :return: None.
        """
        location: MapLocation | None = self.editor.diagram.query_point(self.api_object)
        if isinstance(location, MapLocation):
            offset: QPointF = self.label.get_offset()
            location.label_offset_x = offset.x()
            location.label_offset_y = offset.y()
        else:
            pass

    @property
    def color(self) -> QColor:
        """

        :return: 
        """
        return self._color

    @color.setter
    def color(self, val: QColor):
        self._color = val

    @property
    def hover_color(self) -> QColor:
        """

        :return:
        """
        return self._hoover_color

    @hover_color.setter
    def hover_color(self, val: QColor):
        self._hoover_color = val

    @property
    def border_color(self) -> QColor:
        """

        :return:
        """
        return self._border_color

    @border_color.setter
    def border_color(self, val: QColor):
        self._border_color = val

    @property
    def api_object(self) -> Substation:
        """

        :return:
        """
        return self._api_object

    def open_device_editor(self) -> bool:
        """
        Open the generic device editor for this substation.

        :return: ``True`` when the editor was opened.
        """
        dialog = TemplateDeviceEditor(api_object=self.api_object, circuit=self.editor.circuit)
        exec_dialog_safely(dialog=dialog)
        return True

    def merge(self, se: "SubstationGraphicItem"):
        """
        Merge a substation into this one
        :param se: other SubstationGraphicItem
        """

        # merge the hosting connections
        for key, val in se._hosting_connections.items():
            self._hosting_connections[key] = val

        for vl_graphic in se.voltage_level_graphics:
            copy: VoltageLevelGraphicItem = vl_graphic.get_copy(new_parent=self)
            self.editor.graphics_manager.add_device(elm=vl_graphic.api_object, graphic=copy)

        self.sort_voltage_levels()

    def resolve_merge_voltages(self, substations: list[Substation]) -> bool:
        """Ask for missing voltages before changing any objects in a merge.

        :param substations: Recipient and selected source substations.
        :return: False if the user cancelled or the active circuit changed.
        """
        circuit = self.editor.circuit
        diagram = self.editor.diagram
        levels: list[VoltageLevel] = [level for level in circuit.voltage_levels if level.substation in substations]
        buses: list[Bus] = [bus for bus in circuit.buses
                            if bus.substation in substations or bus.voltage_level in levels]
        level_values: dict[str, float] = dict()
        bus_values: dict[str, float] = dict()
        default_voltage: float = max(0.001, self.editor.gui.diagrams_tab.get_default_voltage())
        for level in levels:
            if not math.isfinite(level.Vnom) or level.Vnom <= 0.0:
                associated: list[float] = [bus.Vnom for bus in buses if bus.voltage_level is level
                                           and math.isfinite(bus.Vnom) and bus.Vnom > 0.0]
                proposed: float = associated[0] if associated else default_voltage
                value, accepted = QtWidgets.QInputDialog.getDouble(
                    self.editor, self.tr('Missing nominal voltage'),
                    self.tr('Nominal voltage for voltage level {0} at {1} (also updates its buses):').format(
                        level.name, level.substation.name), proposed, 0.001, 1000000.0, 3)
                if not accepted or not is_dialog_available(self.editor) or self.editor.circuit is not circuit or self.editor.diagram is not diagram:
                    return False
                else:
                    level_values[level.idtag] = value
            else:
                pass
        for bus in buses:
            amended_level: float | None = (level_values.get(bus.voltage_level.idtag, None)
                                           if bus.voltage_level is not None else None)
            if amended_level is not None:
                bus_values[bus.idtag] = amended_level
            elif not math.isfinite(bus.Vnom) or bus.Vnom <= 0.0:
                level_value: float | None = None
                if bus.voltage_level is not None:
                    level_value = level_values.get(bus.voltage_level.idtag, None)
                    if level_value is None and math.isfinite(bus.voltage_level.Vnom) and bus.voltage_level.Vnom > 0.0:
                        level_value = bus.voltage_level.Vnom
                    else:
                        pass
                else:
                    pass
                if level_value is None:
                    value, accepted = QtWidgets.QInputDialog.getDouble(
                        self.editor, self.tr('Missing nominal voltage'),
                        self.tr('Nominal voltage for bus {0}:').format(bus.name),
                        default_voltage, 0.001, 1000000.0, 3)
                    if not accepted or not is_dialog_available(self.editor) or self.editor.circuit is not circuit or self.editor.diagram is not diagram:
                        return False
                    else:
                        level_value = value
                else:
                    pass
                bus_values[bus.idtag] = level_value
            else:
                pass
        # Commit only after every requested value has been accepted.
        for level in levels:
            value = level_values.get(level.idtag, None)
            if value is not None:
                level.Vnom = value
            else:
                pass
        for bus in buses:
            value = bus_values.get(bus.idtag, None)
            if value is not None:
                bus.Vnom = value
            else:
                pass
        return True

    def set_size(self, r: float):
        """

        :param r: radius in pixels
        :return:
        """
        if r != self.size:
            # Keep current center before updating dimensions.
            old_center = self.get_center_pos()
            rect = self.rect()
            rect.setWidth(r)
            rect.setHeight(r)

            # change the width and height while keeping the same center
            r2 = (self.size - r) / 2
            new_x = rect.x() + r2
            new_y = rect.y() + r2

            self.size = r

            # Set the new rectangle with the updated dimensions
            self.setRect(new_x, new_y, r, r)
            self.label.set_anchor_position(self.rect().topRight())

            # Resizing around the same center does not move the hosted endpoints.
            # Only trigger callbacks if a numeric drift moved the center.
            new_center = self.get_center_pos()
            if old_center != new_center:
                self.set_callbacks(new_center.x(), new_center.y())
            else:
                pass

            for vl_graphics in self.voltage_level_graphics:
                vl_graphics.center_on_substation()

            self.change_pen_width(0.05 * self.size)

            self.resize_voltage_levels()

    def resize_voltage_levels(self) -> None:
        """

        :return:
        """
        max_vl = 1.0  # 1 kV
        for vl_graphics in self.voltage_level_graphics:
            max_vl = max(max_vl, vl_graphics.api_object.Vnom)

        for vl_graphics in self.voltage_level_graphics:
            # radius here is the width, therefore we need to send W/2
            scale = vl_graphics.api_object.Vnom / max_vl * 0.5
            vl_graphics.set_size(r=self.size * scale)
            vl_graphics.center_on_substation()

    def set_api_object_color(self) -> None:
        """
        Gather the API object color and update this objects
        """
        self.color = QColor(self.api_object.color)
        self.color.setAlpha(128)

        self.hover_color = QColor(self.api_object.color)
        self.hover_color.setAlpha(180)

        self.border_color = QColor(self.api_object.color)  # No Alpha

        self.set_default_color()

    def move_to(self, lat: float, lon: float) -> Tuple[float, float]:
        """

        :param lat:
        :param lon:
        :return: x, y
        """
        x, y = self.editor.to_x_y(lat=lat, lon=lon)  # upper left corner

        self.setRect(
            x - self.rect().width() / 2,
            y - self.rect().height() / 2,
            self.rect().width(),
            self.rect().height()
        )
        self.label.set_anchor_position(self.rect().topRight())

        for vl in self.voltage_level_graphics:
            vl.center_on_substation()

        return x, y

    def register_voltage_level(self, vl: VoltageLevelGraphicItem):
        """

        :param vl:
        :return:
        """
        self.voltage_level_graphics.append(vl)
        vl.center_on_substation()

    def sort_voltage_levels(self) -> None:
        """
        Set the Z-order based on the voltage level voltage
        """
        max_vl = 1.0  # 1 kV
        for vl_graphics in self.voltage_level_graphics:
            max_vl = max(max_vl, vl_graphics.api_object.Vnom)

        for vl_graphics in self.voltage_level_graphics:
            scale = vl_graphics.api_object.Vnom / max_vl * 0.8
            vl_graphics.set_size(r=self.size * scale)
            vl_graphics.center_on_substation()

        sorted_objects = sorted(self.voltage_level_graphics, key=lambda x: -x.api_object.Vnom)
        for i, vl_graphics in enumerate(sorted_objects):
            vl_graphics.setZValue(i)

    def get_xc(self) -> float:
        return self.rect().x() + self.size / 2

    def get_yc(self) -> float:
        return self.rect().y() + self.size / 2

    def update_position_at_the_diagram(self) -> None:
        """
        Updates the element position in the diagram (to save)
        :return: 
        """
        lat, long = self.editor.to_lat_lon(self.get_xc(), self.get_yc())

        # if abs(self.lat - lat) > 1e-8:
        #     print(f"LAT MOVED: {self.lat}, new: {lat}")
        #
        # if abs(self.lon - long) > 1e-8:
        #     print(f"LON MOVED: {self.lon}, new: {long}")

        self.lat = lat
        self.lon = long

        self.editor.update_diagram_element(device=self.api_object,
                                           latitude=lat,
                                           longitude=long,
                                           graphic_object=self)

    def refresh(self, pos: QPointF):
        """
        This function refreshes the x, y coordinates of the graphic item
        Returns:

        """

        x = pos.x() - self.rect().width() / 2
        y = pos.y() - self.rect().height() / 2
        self.setRect(x, y, self.rect().width(), self.rect().height())
        self.label.set_anchor_position(self.rect().topRight())
        self.set_callbacks(pos.x(), pos.y())

        for vl_graphics in self.voltage_level_graphics:
            vl_graphics.center_on_substation()

        self.update_position_at_the_diagram()  # always update

    def refresh_from_top_left(self, x: float, y: float) -> None:
        """
        Refresh graphics from a target top-left corner position.

        :param x: top-left x in scene coordinates
        :param y: top-left y in scene coordinates
        """
        width = self.rect().width()
        height = self.rect().height()
        self.setRect(x, y, width, height)
        self.label.set_anchor_position(self.rect().topRight())

        xc = x + width / 2.0
        yc = y + height / 2.0
        self.set_callbacks(xc, yc)

        for vl_graphics in self.voltage_level_graphics:
            vl_graphics.center_on_substation()

        self.update_position_at_the_diagram()

    def get_center_pos(self) -> QPointF:
        """
        Get the center position
        :return: QPointF
        """
        x = self.rect().x() + self.rect().width() / 2
        y = self.rect().y() + self.rect().height() / 2
        return QPointF(x, y)

    def mouseMoveEvent(self, event: QtWidgets.QGraphicsSceneMouseEvent) -> None:
        """
        Event handler for mouse move events.
        """

        if self.hovered:
            if self._drag_offset is not None:
                scene_pos = event.scenePos()
                x = scene_pos.x() - self._drag_offset.x()
                y = scene_pos.y() - self._drag_offset.y()
                self.refresh_from_top_left(x=x, y=y)
            else:
                pass

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent):
        """
        Event handler for mouse press events.
        """
        super().mousePressEvent(event)
        # selected_items = self.editor.map.view.selected_items()
        # if len(selected_items) < 2:
        self.setSelected(True)

        event.setAccepted(True)
        self.editor.map.view.disable_move = True

        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = QPointF(event.scenePos().x() - self.rect().x(),
                                        event.scenePos().y() - self.rect().y())
        else:
            self._drag_offset = None

        if self.api_object is not None:
            self.editor.set_editor_model(api_object=self.api_object)

    def mouseDoubleClickEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """
        Open the substation editor on double click.

        :param event: Mouse event.
        :return: ``None``.
        """
        if self.api_object is not None:
            self.open_device_editor()
        else:
            pass

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent):
        """
        Event handler for mouse release events.
        """
        # super().mouseReleaseEvent(event)
        self.editor.disableMove = True
        self._drag_offset = None
        self.update_position_at_the_diagram()  # always update

    def hoverEnterEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """
        Event handler for when the mouse enters the item.
        """
        # self.editor.map.view.in_item = True
        self.color_widget(self.color, self.hover_color)
        self.hovered = True

    def hoverLeaveEvent(self, event: QtWidgets.QGraphicsSceneHoverEvent) -> None:
        """
        Event handler for when the mouse leaves the item.
        """
        self.hovered = False
        self.color_widget(self.color, self.border_color)

    def contextMenuEvent(self, event: QGraphicsSceneContextMenuEvent):
        """

        :param event:
        """
        menu = QMenu()

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Editor"),
                       icon_path=":/Icons/icons/edit.png",
                       function_ptr=self.edit)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Add voltage level"),
                       icon_path=":/Icons/icons/plus.png",
                       function_ptr=self.add_voltage_level)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Create line from here"),
                       icon_path=":/Icons/icons/plus.png",
                       function_ptr=self.create_new_line)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Merge selected substations here"),
                       icon_path=":/Icons/icons/fusion.png",
                       function_ptr=self.merge_selected_substations)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Set coordinates to DB"),
                       icon_path=":/Icons/icons/down.png",
                       function_ptr=self.move_to_api_coordinates)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Remove substation"),
                       icon_path=":/Icons/icons/delete_schematic.png",
                       function_ptr=self.delete)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Substation diagram"),
                       icon_path=":/Icons/icons/grid_icon.png",
                       function_ptr=self.new_substation_diagram)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Plot"),
                       icon_path=":/Icons/icons/plot.png",
                       function_ptr=self.plot)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Open in street view"),
                       icon_path=":/Icons/icons/map.png",
                       function_ptr=self.open_street_view)

        add_menu_entry(menu=menu,
                       text=translate_context_menu_text("Consolidate selected objects coordinates"),
                       function_ptr=self.editor.consolidate_object_coordinates,
                       icon_path=":/Icons/icons/assign_to_profile.png")

        menu.addSection(translate_context_menu_text("Add"))

        # Actions under the "Add" section
        add_menu_entry(menu, text=translate_context_menu_text("Load"),
                       icon_path=":/Icons/icons/add_load.png",
                       function_ptr=self.add_load)

        add_menu_entry(menu, text=translate_context_menu_text("Generator"),
                       icon_path=":/Icons/icons/add_gen.png",
                       function_ptr=self.add_generator)

        add_menu_entry(menu, text=translate_context_menu_text("Static generator"),
                       icon_path=":/Icons/icons/add_stagen.png",
                       function_ptr=self.add_static_generator)

        add_menu_entry(menu, text=translate_context_menu_text("Battery"),
                       icon_path=":/Icons/icons/add_batt.png",
                       function_ptr=self.add_battery)

        add_menu_entry(menu,
                       text=translate_context_menu_text("External grid"),
                       icon_path=":/Icons/icons/add_external_grid.png",
                       function_ptr=self.add_external_grid)

        menu.exec_(event.screenPos())

    def create_new_line(self):
        """
        Create a new line in the map wizard
        """
        self.editor.create_new_line_wizard()

    def add_function(self):
        """

        :return:
        """

        for dev_tpe in [DeviceType.LineDevice,
                        DeviceType.DCLineDevice,
                        DeviceType.HVDCLineDevice,
                        DeviceType.FluidPathDevice]:

            dev_dict = self.editor.graphics_manager.get_device_type_dict(device_type=dev_tpe)
            lines_info = []

            for idtag, graphic_object in dev_dict.items():
                substation_from_graphics = self.editor.graphics_manager.query(
                    elm=graphic_object.api_object.get_substation_from()
                )
                substation_to_graphics = self.editor.graphics_manager.query(
                    elm=graphic_object.api_object.get_substation_to()
                )
                lines_info.append((idtag, graphic_object, substation_from_graphics, substation_to_graphics))

            # Now, iterate over the collected information
            for idtag, graphic_object, substation_from_graphics, substation_to_graphics in lines_info:
                if substation_from_graphics == self:
                    graphic_object.insert_new_node_at_position(0)

                if substation_to_graphics == self:
                    graphic_object.insert_new_node_at_position(len(graphic_object.nodes_list))

        pass

    def remove_function_from_schematic(self) -> None:
        """
        Removes the substation from the schematic only. The substation will remain in the database.
        """
        ok = yes_no_question(
            self.tr(
                "Remove substation {substation_name} from the schematic only? It will remain in the database."
            ).format(substation_name=self.api_object.name),
            self.tr("Remove substation from schematic"))

        if ok:
            self.editor.remove_substation(api_object=self.api_object, delete_from_db=False, substation_buses=[],
                                          voltage_levels=[])

    def remove_function_from_schematic_and_db(self) -> None:
        """
        Removes the substation from both the schematic and the database. This action cannot be undone.
        """

        # Store the API object before deleting the graphic
        api_object = self.api_object

        # Get all buses connected to this substation
        substation_buses = [bus for bus in self.editor.circuit.buses if bus.substation == api_object]

        # Get all voltage levels associated with this substation
        voltage_levels = [vl for vl in self.editor.circuit.voltage_levels if vl.substation == api_object]

        # voltage_levels = api_object.voltage_levels

        delete_connections = True  # TODO: This option was defaulted, no input was given from the GUI

        devs = list()
        # find associated Branches in reverse order
        for obj in substation_buses:
            for branch_list in self.editor.circuit.get_branch_lists(add_vsc=True, add_hvdc=True, add_switch=True):
                for i in range(len(branch_list) - 1, -1, -1):
                    if branch_list[i].bus_from == obj:
                        devs.append(branch_list[i])
                    elif branch_list[i].bus_to == obj:
                        devs.append(branch_list[i])

            # find the associated injection devices
            for inj_list in self.editor.circuit.get_injection_devices_lists():
                for i in range(len(inj_list) - 1, -1, -1):
                    if inj_list[i].bus == obj:
                        devs.append(inj_list[i])

        # Show all devices that will be disconnected
        title = f"Devices to be {'deleted' if delete_connections else 'disconnected'} from {api_object.name}"

        self.show_devices_to_disconnect_dialog(devices=devs, buses=substation_buses,
                                               voltage_levels=voltage_levels, dialog_title=title)

        ok = yes_no_question(
            self.tr(
                "Remove substation {substation_name} from both the schematic and the database? "
                "This action cannot be undone."
            ).format(substation_name=self.api_object.name),
            self.tr("Remove substation from schematic and database"))

        if ok:
            self.editor.remove_substation(api_object=api_object, substation_buses=substation_buses,
                                          voltage_levels=voltage_levels, delete_from_db=True)

    def show_devices_to_disconnect_dialog(self,
                                          devices: List[ALL_DEV_TYPES],
                                          buses: List[Bus],
                                          voltage_levels: List[VoltageLevel],
                                          dialog_title: str):
        """
        Show a dialog with the list of all devices that will be disconnected

        :param devices: List of devices to be disconnected
        :param buses: List of buses associated with the substation
        :param voltage_levels: List of voltage levels associated with the substation
        :param dialog_title: Title for the dialog
        """
        # Combine all devices
        all_devices = devices + buses + voltage_levels

        if not all_devices:
            info_msg(self.tr('No devices to disconnect'), dialog_title)
            return

        # Create custom properties for name, type, and ID tag
        name_prop = GCProp(prop_name='name', tpe=str, units='', definition='Device name',
                           display=True, editable=False)

        type_prop = GCProp(prop_name='device_type', tpe=DeviceType, units='', definition='Device type',
                           display=True, editable=False)

        idtag_prop = GCProp(prop_name='idtag', tpe=str, units='', definition='ID tag',
                            display=True, editable=False)

        custom_props = [name_prop, type_prop, idtag_prop]

        # Create and show the dialog
        dialog = ElementsDialogue(name=dialog_title, elements=all_devices)

        # Replace the model with our custom one that only shows name, type, and idtag
        model = ObjectsModel(objects=all_devices,
                             time_index=None,
                             scn_idx=0,
                             property_list=custom_props,
                             parent=dialog.objects_table,
                             editable=False)

        dialog.objects_table.setModel(model)

        # Make the dialog modal so the user must acknowledge it before continuing
        dialog.setModal(True)
        exec_dialog_safely(dialog=dialog)

    def move_to_api_coordinates(self, question: bool = True):
        """
        Function to move the graphics to the Database location
        :return:
        """
        if question:
            ok = yes_no_question(
                self.tr("Move substation {substation_name} graphics to it's database coordinates?").format(
                    substation_name=self.api_object.name,
                ),
                self.tr("Move substation graphics"),
            )

            if ok:
                x, y = self.move_to(lat=self.api_object.latitude,
                                    lon=self.api_object.longitude)  # this moves the vl too
                self.set_callbacks(x, y)
        else:
            x, y = self.move_to(lat=self.api_object.latitude, lon=self.api_object.longitude)  # this moves the vl too
            self.set_callbacks(x, y)

    def merge_selected_substations(self):
        """
        Merge selected substations into this one
        """
        selected = self.editor.get_selected_substations()

        dlg = CheckListDialogue(
            objects_list=[f"{graphic_obj.api_object.device_type.value}: {graphic_obj.api_object.name}"
                          for graphic_obj in selected],
            title=f"Merge into {self.api_object.name}"
        )

        dlg.setModal(True)
        exec_dialog_safely(dialog=dlg)

        if dlg.is_accepted:
            selected_graphics: list[SubstationGraphicItem] = [selected[i] for i in dlg.selected_indices
                                                                if selected[i] is not self]
            if not selected_graphics:
                return
            else:
                pass
            involved: list[Substation] = [self.api_object]
            involved.extend(graphic.api_object for graphic in selected_graphics)
            if not self.resolve_merge_voltages(involved):
                return
            else:
                pass
            self.sort_voltage_levels()
            for graphic in selected_graphics:
                graphic.sort_voltage_levels()
            selected_buses = []
            deleted_api_objs: List[Substation] = list()

            # Collect all codes to merge
            merged_codes = ""

            for i in dlg.selected_indices:

                se_graphics = selected[i]
                if merged_codes == "":
                    merged_codes = se_graphics.api_object.code
                else:
                    if se_graphics.api_object.code != "":
                        merged_codes = merged_codes + ',' + se_graphics.api_object.code

                deleted_api_objs.append(se_graphics.api_object)

                if se_graphics != self:
                    self.merge(se=se_graphics)
                    sub = self.editor.graphics_manager.delete_device(se_graphics.api_object)
                    self.editor.diagram_scene.removeItem(sub)

            # Update the code of the base substation
            self.api_object.code = merged_codes  # Needed?

            # Find the base substation in the circuit's collection and update it
            for i, substation in enumerate(self.editor.circuit.substations):
                if substation == self.api_object:
                    self.editor.circuit.substations[i].code = merged_codes
                    break

            # re-index the stuff pointing at deleted api elements to this api object
            for vl in self.editor.circuit.voltage_levels:
                if vl.substation in deleted_api_objs:
                    print(f'{vl.substation.name} changed to {self.api_object.name} for {vl.name}')
                    vl.substation = self.api_object

            for bus in self.editor.circuit.buses:
                if bus.substation in deleted_api_objs:
                    print(f'{bus.substation.name} changed to {self.api_object.name} for {bus.name}')
                    bus.substation = self.api_object
                    selected_buses.append(bus)

            # delete connections that are from and to the same substation
            for tpe in [DeviceType.LineDevice, DeviceType.DCLineDevice, DeviceType.HVDCLineDevice]:
                for elm in self.editor.graphics_manager.get_device_type_list(tpe):
                    if elm.api_object.get_substation_from() == elm.api_object.get_substation_to():
                        self.editor.remove_branch_graphic(elm, delete_from_db=True)

            for substation in deleted_api_objs:
                if substation == self.api_object:
                    pass
                else:
                    self.editor.circuit.delete_substation(obj=substation)

            self.refresh(pos=self.get_pos())  # always update

            if len(selected_buses):

                dlg = CheckListDialogue(
                    objects_list=[f'Create schematic diagram for the recipient substation {self.api_object.name}',
                                  f'Unify buses and voltage levels with the same nominal voltage in recipient '
                                  f'substation {self.api_object.name}. This will reattach the following items to the '
                                  f'recipient substation: Lines, generators, loads, shunts, controllable shunts'],
                    title=f"Finishing merging proces in substation{self.api_object.name}"
                )
                dlg.setModal(True)
                exec_dialog_safely(dialog=dlg)

                if dlg.is_accepted:

                    if 1 in dlg.selected_indices:
                        recipient_buses = {}
                        removed_buses = []
                        for bus in self.editor.circuit.get_substation_buses(substation=self.api_object):
                            if bus.Vnom not in recipient_buses.keys():
                                recipient_buses[bus.Vnom] = bus
                            else:
                                removed_buses.append(bus)
                                selected_buses.remove(bus)
                                self.editor.graphics_manager.delete_device(device=bus.voltage_level)

                        for line in self.editor.circuit.lines:
                            if line.bus_from in removed_buses:
                                line.bus_from = recipient_buses[line.bus_from.Vnom]
                                line_graphic = self.editor.graphics_manager.query(elm=line)
                                line_graphic.calculate_total_length()

                            if line.bus_to in removed_buses:
                                line.bus_to = recipient_buses[line.bus_to.Vnom]
                                line_graphic = self.editor.graphics_manager.query(elm=line)
                                line_graphic.calculate_total_length()

                        for inj in self.editor.circuit.get_injection_devices_iter():
                            if inj.bus in removed_buses:
                                inj.bus = recipient_buses[inj.bus.Vnom]

                        for bus in removed_buses:
                            self.editor.circuit.delete_bus(obj=bus, delete_associated=False)
                            self.editor.circuit.delete_voltage_level(obj=bus.voltage_level)

                    if 0 in dlg.selected_indices:
                        diagram = schematic_widget.make_diagram_from_buses(circuit=self.editor.circuit,
                                                                           buses=selected_buses,
                                                                           name=self.api_object.name + " diagram")

                        diagram_widget = schematic_widget.SchematicWidget(
                            gui=self.editor.gui,
                            diagram=diagram,
                            default_bus_voltage=self.editor.diagram.default_bus_voltage,
                            time_index=self.editor.get_time_index()
                        )

                        self.editor.gui.diagrams_tab.add_diagram_widget_and_diagram(diagram_widget=diagram_widget,
                                                                       diagram=diagram)
                        self.editor.gui.diagrams_tab.set_diagrams_list_view()
                        self.editor.gui.diagrams_tab.set_diagram_widget(widget=diagram_widget)

                else:
                    self.editor.gui.show_info_toast(
                        message='Merge ended. There was no diagram produced. The buses and voltages were not unified.')

            else:
                self.editor.gui.show_info_toast(
                    message='The substation merged have no associated buses. No schematic can be produced.')

    def new_substation_diagram(self):
        """
        Function to create a new substation
        :return:
        """
        self.editor.new_substation_diagram(substation=self.api_object)

    def plot(self):
        """
        Plot the substations data
        """
        i = self.editor.circuit.get_substations().index(self.api_object)
        self.editor.plot_substation(i, self.api_object)

    def add_voltage_level(self) -> None:
        """
        Add Voltage Level
        """

        inpt = InputNumberDialogue(
            min_value=0.1,
            max_value=100000.0,
            default_value=self.editor.diagram.default_bus_voltage,
            title=self.tr("Add voltage level"),
            text=self.tr("Voltage (kV)"),
        )

        exec_dialog_safely(dialog=inpt)

        if inpt.is_accepted:
            kv = inpt.value
            vl = VoltageLevel(name=f'{self.api_object.name} @{kv} kV VL',
                              Vnom=kv,
                              substation=self.api_object)

            bus = Bus(name=f"{self.api_object.name} @{kv} kV bus",
                      Vnom=kv,
                      substation=self.api_object,
                      voltage_level=vl)

            self.editor.circuit.add_voltage_level(vl)
            self.editor.circuit.add_bus(obj=bus)
            self.editor.add_api_voltage_level(substation_graphics=self, api_object=vl)
            self.sort_voltage_levels()

    def get_pos(self) -> QPointF:
        """

        :return:
        """
        # Get the bounding rectangle of the ellipse item
        bounding_rect = self.boundingRect()

        # Calculate the center point of the bounding rectangle
        center_point = bounding_rect.center()

        return center_point

    def change_pen_width(self, width: float) -> None:
        """
        Change the pen width for the node.
        :param width: New pen width.
        """
        pen = self.pen()
        pen.setWidthF(width)
        self.setPen(pen)

    def color_widget(self, inner_color: QColor = None, border_color: QColor = None) -> None:
        """

        :param inner_color:
        :param border_color:
        :return:
        """
        # Example: color assignment
        brush = QBrush(inner_color)
        self.setBrush(brush)

        if border_color is not None:
            pen = self.pen()
            pen.setColor(border_color)
            self.setPen(pen)

    def set_default_color(self) -> None:
        """

        :return:
        """
        # Example: color assignment
        self.color_widget(self.color, self.border_color)

    def open_street_view(self):
        """
        Call open street maps
        :return:
        """
        # https://maps.google.com/?q=<lat>,<lng>
        url = f"https://www.google.com/maps/?q={self.lat},{self.lon}"
        webbrowser.open(url)

    def get_associated_widgets(self) -> List[GenericDiagramWidget]:
        """

        :return:
        """
        associated_buses = self.editor.circuit.get_substation_buses(substation=self.api_object)
        associated_lines_graphics: List[MapLineContainer] = list()
        for line in self.editor.circuit.lines:
            if line.bus_to in associated_buses or line.bus_from in associated_buses:
                associated_lines_graphics.append(self.editor.graphics_manager.query(elm=line))

        return self.voltage_level_graphics + associated_lines_graphics

    def get_associated_devices(self) -> List[ALL_DEV_TYPES]:
        """
        This function returns all the api_object devices associated with the selected graphic object.
        :return: List of the associated devices.
        """
        associated_vl = [vl.api_object for vl in self.voltage_level_graphics]
        associated_buses = self.editor.circuit.get_substation_buses(substation=self.api_object)
        associated_branches: List[BRANCH_TYPES] = list()
        associated_shunts: List[INJECTION_DEVICE_TYPES] = list()

        for branch in self.editor.circuit.get_branches():
            if branch.bus_to in associated_buses or branch.bus_from in associated_buses:
                associated_branches.append(branch)

        for inj in self.editor.circuit.get_injection_devices_iter():
            if inj.bus in associated_buses:
                associated_shunts.append(inj)

        return associated_vl + associated_branches + associated_shunts + associated_buses

    def delete(self):
        """

        :return:
        """

        self.editor.delete_with_dialogue(selected=[self], delete_from_db=False)

    def show_and_select_buses(self) -> List[Bus]:
        """

        :return:
        """
        return self.editor.gui.diagrams_tab.select_buses_from_substation(substation=self.api_object)

    def add_load(self, api_obj: Union[Load, None] = None):
        """
        Add load object to bus
        :param api_obj:
        :return:
        """
        if api_obj is None or type(api_obj) is bool:
            buses = self.show_and_select_buses()
            if len(buses) == 1:
                api_obj = self._editor.circuit.add_load(bus=buses[0])

                self.editor.add_api_load(
                    api_object=api_obj,
                    lat=self.lat,
                    lon=self.lon
                )
            else:
                self.editor.gui.show_error_toast("Select only one bus")

    def add_generator(self, api_obj: Union[Generator, None] = None):
        """
        Add generator
        :param api_obj: if None, a new generator is created
        """
        if api_obj is None or type(api_obj) is bool:
            buses = self.show_and_select_buses()
            if len(buses) == 1:
                api_obj = self._editor.circuit.add_generator(bus=buses[0])

                self.editor.add_api_generator(
                    api_object=api_obj,
                    lat=self.lat,
                    lon=self.lon
                )
            else:
                self.editor.gui.show_error_toast("Select only one bus")

    def add_static_generator(self, api_obj: Union[StaticGenerator, None] = None):
        """
        Add static generator
        :param api_obj: If none, a new static generator is created
        :return:
        """
        if api_obj is None or type(api_obj) is bool:
            buses = self.show_and_select_buses()
            if len(buses) == 1:
                api_obj = self._editor.circuit.add_static_generator(bus=buses[0])

                self.editor.add_api_static_generator(
                    api_object=api_obj,
                    lat=self.lat,
                    lon=self.lon
                )
            else:
                self.editor.gui.show_error_toast("Select only one bus")

    def add_battery(self, api_obj: Union[Battery, None] = None):
        """

        :param api_obj:
        :return:
        """
        if api_obj is None or type(api_obj) is bool:
            buses = self.show_and_select_buses()
            if len(buses) == 1:
                api_obj = self._editor.circuit.add_battery(bus=buses[0])

                self.editor.add_api_battery(
                    api_object=api_obj,
                    lat=self.lat,
                    lon=self.lon
                )
            else:
                self.editor.gui.show_error_toast("Select only one bus")

    def add_external_grid(self, api_obj: Union[ExternalGrid, None] = None):
        """

        :param api_obj:
        :return:
        """
        if api_obj is None or type(api_obj) is bool:
            buses = self.show_and_select_buses()
            if len(buses) == 1:
                api_obj = self._editor.circuit.add_external_grid(bus=buses[0])

                self.editor.add_api_external_grid(
                    api_object=api_obj,
                    lat=self.lat,
                    lon=self.lon
                )
            else:
                self.editor.gui.show_error_toast("Select only one bus")

    def add_injection_by_type(self, device_type: DeviceType) -> None:
        """
        Add an injection device to this substation by device type.

        :param device_type: Injection device type to add.
        :return: None.
        """
        if device_type == DeviceType.LoadDevice:
            self.add_load()
        elif device_type == DeviceType.GeneratorDevice:
            self.add_generator()
        elif device_type == DeviceType.StaticGeneratorDevice:
            self.add_static_generator()
        elif device_type == DeviceType.BatteryDevice:
            self.add_battery()
        elif device_type == DeviceType.ExternalGridDevice:
            self.add_external_grid()
        else:
            pass

    def edit(self) -> None:
        """
        Open the appropriate editor dialogue.

        :return: ``None``.
        """
        self.open_device_editor()
