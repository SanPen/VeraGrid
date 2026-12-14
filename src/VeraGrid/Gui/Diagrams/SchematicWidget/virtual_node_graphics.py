# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import TYPE_CHECKING

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QAction, QBrush, QColor, QCursor, QPen
from PySide6.QtWidgets import (QGraphicsEllipseItem, QGraphicsItem, QGraphicsTextItem, QGraphicsSceneContextMenuEvent,
                               QMenu)

from VeraGrid.Gui.Diagrams.generic_graphics import ACTIVE
from VeraGrid.Gui.Diagrams.SchematicWidget.terminal_item import RoundTerminalItem
from VeraGrid.Gui.gui_functions import add_menu_entry
from VeraGrid.Gui.dialog_lifecycle import is_dialog_available, is_scene_item_available, delete_qt_object_later
from VeraGridEngine.Devices.Diagrams.diagram_virtual_node import DiagramVirtualNode
from VeraGridEngine.Devices.Substation.bus import Bus

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget


class VirtualNodeGraphic(QGraphicsEllipseItem):
    """Movable diagram-only endpoint for connections leaving the schematic."""

    __slots__ = ('node', 'editor', 'terminal', 'label', 'api_object')

    def __init__(self, editor: SchematicWidget, node: DiagramVirtualNode) -> None:
        """Create the visual endpoint and its branch terminal.

        :param editor: Owning schematic.
        :param node: Persisted virtual endpoint.
        :return: None.
        """
        super().__init__(-20.0, -20.0, 40.0, 40.0)
        self.node: DiagramVirtualNode = node
        self.editor: SchematicWidget = editor
        self.api_object: None = None
        self.setPen(QPen(QColor(ACTIVE['text']), 2.0, Qt.PenStyle.DashLine))
        self.setBrush(QBrush(QColor(ACTIVE['background'])))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.terminal: RoundTerminalItem = RoundTerminalItem('virtual', editor=editor, parent=self, h=8, w=8)
        self.terminal.setPos(-4.0, -4.0)
        self.terminal.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.terminal.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.label: QGraphicsTextItem = QGraphicsTextItem(node.name, self)
        self.label.setDefaultTextColor(QColor(ACTIVE['text']))
        self.label.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.label.setPos(24.0, -12.0)
        self.setToolTip(node.name)
        self.setPos(node.x, node.y)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Persist the endpoint position and keep its branch anchors current.

        :param change: Graphics item change.
        :param value: New value.
        :return: Value accepted by Qt.
        """
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and isinstance(value, QPointF):
            self.node.x = value.x()
            self.node.y = value.y()
            if self.scene() is not None:
                self.editor.refresh_overview_connections()
            else:
                pass
        else:
            pass
        return super().itemChange(change, value)

    def get_represented_bus(self) -> Bus | None:
        """Resolve a bus node against the current circuit.

        :return: Represented bus, or None for a group or missing bus.
        """
        if len(self.node.bus_ids) == 1 and self.node.target_group_id is None:
            for bus in self.editor.circuit.get_buses():
                if bus.idtag == self.node.bus_ids[0]:
                    return bus
                else:
                    pass
            return None
        else:
            return None

    def expand_from_here(self) -> None:
        """Expand this bus and its vicinity in the current schematic.

        :return: None.
        """
        bus: Bus | None = self.get_represented_bus()
        if bus is not None:
            self.editor.expand_diagram_from_bus(root_bus=bus, anchor=self.pos())
        else:
            self.editor.gui.show_warning_toast(self.editor.tr('The represented bus is no longer available.'))

    def new_diagram_from_here(self) -> None:
        """Open the existing vicinity-diagram workflow for this bus.

        :return: None.
        """
        bus: Bus | None = self.get_represented_bus()
        if bus is not None:
            self.editor.gui.diagrams_tab.new_bus_branch_diagram_from_bus(root_bus=bus)
        else:
            self.editor.gui.show_warning_toast(self.editor.tr('The represented bus is no longer available.'))

    def open_source_diagram(self) -> None:
        """Navigate to the diagram containing the represented group.

        :return: None.
        """
        for widget in self.editor.gui.diagrams_tab.diagram_widgets_list:
            if is_dialog_available(widget) and widget.diagram.idtag == self.node.target_diagram_id:
                self.editor.gui.diagrams_tab.set_diagram_widget(widget)
                return
            else:
                pass
        self.editor.gui.show_warning_toast(self.editor.tr('The source diagram is no longer available.'))

    def show_context_menu(self, screen_pos: QPoint) -> None:
        """Show the actions appropriate for the represented endpoint.

        :param screen_pos: Menu position in screen coordinates.
        :return: None.
        """
        menu: QMenu = QMenu(self.editor)
        expand_action: QAction | None = None
        new_diagram_action: QAction | None = None
        source_action: QAction | None = None
        if self.node.target_group_id is not None:
            source_action = add_menu_entry(menu, text=self.editor.tr('Open source diagram'),
                                           icon_path=':/Icons/icons/schematic.png')
        elif len(self.node.bus_ids) == 1:
            expand_action = add_menu_entry(menu, text=self.editor.tr('Expand schematic'),
                                           icon_path=':/Icons/icons/grid_icon.png')
            new_diagram_action = add_menu_entry(menu, text=self.editor.tr('New diagram from here'),
                                                icon_path=':/Icons/icons/schematic.png')
        else:
            pass
        chosen: QAction | None
        if not menu.isEmpty():
            chosen = menu.exec(screen_pos)
        else:
            chosen = None
        delete_qt_object_later(menu)
        # The menu runs a nested event loop, during which the scene may be destroyed.
        if is_scene_item_available(self, self.editor):
            if chosen is not None and chosen == expand_action:
                self.expand_from_here()
            elif chosen is not None and chosen == new_diagram_action:
                self.new_diagram_from_here()
            elif chosen is not None and chosen == source_action:
                self.open_source_diagram()
            else:
                pass
        else:
            pass

    def contextMenuEvent(self, event: QGraphicsSceneContextMenuEvent) -> None:
        """Offer navigation actions for endpoints representing a single bus.

        :param event: Context-menu event.
        :return: None.
        """
        event.accept()
        self.show_context_menu(event.screenPos())
