# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import TYPE_CHECKING
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QCursor, QFont, QFontMetrics, QPen, QTextOption
from PySide6.QtWidgets import (QGraphicsEllipseItem, QGraphicsItem, QGraphicsSceneContextMenuEvent,
                               QGraphicsSceneMouseEvent, QGraphicsTextItem, QMenu, QColorDialog, QInputDialog)
from VeraGrid.Gui.Diagrams.generic_graphics import ACTIVE
from VeraGrid.Gui.gui_functions import add_menu_entry
from VeraGrid.Gui.dialog_lifecycle import delete_qt_object_later, is_scene_item_available
from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.multi_circuit import MultiCircuit

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget


class GroupResizeHandle(QGraphicsEllipseItem):
    """Drag handle that resizes its group while keeping the circle centered."""

    def __init__(self, owner: DiagramGroupGraphic) -> None:
        """
        Create the resize handle.

        :param owner: Circle to resize.
        """
        super().__init__(-5, -5, 10, 10, owner)
        self.owner: DiagramGroupGraphic = owner
        self.setBrush(QBrush(QColor(ACTIVE['text'])))
        self.setCursor(QCursor(Qt.CursorShape.SizeFDiagCursor))
        self.setToolTip(owner.editor.tr('Drag to resize'))
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setVisible(False)

    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Resize from the drag position in the circle's local coordinates."""
        position: QPointF = self.owner.mapFromScene(self.owner.editor.snap_scene_position(event.scenePos()))
        diameter: float = max(80.0, 2.0 * (position.x() ** 2 + position.y() ** 2) ** 0.5)
        self.owner.resize_circle(diameter)
        event.accept()


class DiagramGroupGraphic(QGraphicsEllipseItem):
    """Movable circle displaying one persisted schematic group."""

    def __init__(self, editor: SchematicWidget, group: DiagramGroup) -> None:
        """
        Create a graphical view of the engine group.

        :param editor: Owning schematic.
        :param group: Persistent group data.
        """
        radius: float = group.diameter * 0.5
        super().__init__(-radius, -radius, group.diameter, group.diameter)
        self.editor: SchematicWidget = editor
        self.group: DiagramGroup = group
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.label: QGraphicsTextItem = QGraphicsTextItem(self)
        self.label.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        self.resize_handle: GroupResizeHandle = GroupResizeHandle(self)
        self.resize_handle.setPos(radius * 0.7071067811865476, radius * 0.7071067811865476)
        self.recolour_mode()
        self.refresh_label()
        self.setPos(group.x, group.y)

    def recolour_mode(self) -> None:
        """Apply the current schematic theme to the circle and label."""
        fill: QColor = QColor(self.group.color) if self.group.color is not None else QColor(ACTIVE['background'])
        if self.group.color is not None and fill.isValid():
            text_color: QColor = QColor('black') if fill.lightness() > 128 else QColor('white')
        else:
            fill = QColor(ACTIVE['background'])
            text_color = QColor(ACTIVE['text'])
        self.setPen(QPen(text_color, 2.0))
        self.setBrush(QBrush(fill))
        self.label.setDefaultTextColor(text_color)
        self.resize_handle.setBrush(QBrush(text_color))

    def set_result_colour(self, fill: QColor, tooltip: str) -> None:
        """
        Apply a simulation result fill color and tooltip while keeping the label legible.

        :param fill: Result color for the group circle.
        :param tooltip: Tooltip text summarizing group simulation results.
        :return: None.
        """
        text_color: QColor = QColor('black') if fill.lightness() > 128 else QColor('white')
        self.setPen(QPen(text_color, 2.0))
        self.setBrush(QBrush(fill))
        self.label.setDefaultTextColor(text_color)
        self.resize_handle.setBrush(QBrush(text_color))
        self.setToolTip(tooltip)

    def resize_circle(self, diameter: float) -> None:
        """
        Persist the diameter and update the circle and attached branches.

        :param diameter: Circle diameter in scene coordinates.
        """
        self.group.diameter = max(80.0, diameter)
        radius: float = self.group.diameter * 0.5
        self.setRect(-radius, -radius, self.group.diameter, self.group.diameter)
        self.resize_handle.setPos(radius * 0.7071067811865476, radius * 0.7071067811865476)
        self.refresh_label()
        self.editor.refresh_group_branches(self.group)

    def refresh_label(self) -> None:
        """Keep the label inside the circle and expose the full name as a tooltip."""
        width: float = self.group.diameter * 0.8
        font: QFont = self.label.font()
        font.setPointSizeF(max(7.0, self.group.diameter / 12.0))
        self.label.setFont(font)
        metrics: QFontMetrics = QFontMetrics(self.label.font())
        name: str = metrics.elidedText(self.group.name, Qt.TextElideMode.ElideRight, int(width - 8.0))
        # Flat groups need no hierarchy lookup, which matters for large overviews.
        if self.group.child_group_ids:
            bus_count: int = len(self.editor.diagram.get_group_bus_ids(self.group))
        else:
            bus_count = len(self.group.bus_ids)
        self.label.setPlainText(f'{name}\n{bus_count} buses')
        self.label.setTextWidth(width)
        options: QTextOption = self.label.document().defaultTextOption()
        options.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.document().setDefaultTextOption(options)
        self.label.setPos(-width * 0.5, -self.label.boundingRect().height() * 0.5)
        self.setToolTip(self.group.name)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: object) -> object:
        """Keep engine geometry and boundary branches synchronized while moving."""
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and isinstance(value, QPointF):
            self.group.x = value.x()
            self.group.y = value.y()
            if self.scene() is not None:
                self.editor.refresh_group_branches(self.group)
            else:
                pass
        elif change == QGraphicsItem.GraphicsItemChange.ItemSelectedHasChanged:
            self.resize_handle.setVisible(bool(value))
        else:
            pass
        return super().itemChange(change, value)

    def is_current_in_diagram(self, diagram: SchematicDiagram, circuit: MultiCircuit) -> bool:
        """Check that this group still belongs to the original live diagram.

        :param diagram: Diagram captured before a nested event loop.
        :param circuit: Circuit captured before a nested event loop.
        :return: Whether actions may still update this group.
        """
        if is_scene_item_available(self, self.editor):
            return self.editor.diagram is diagram and self.editor.circuit is circuit and self.group in diagram.groups
        else:
            return False

    def contextMenuEvent(self, event: QGraphicsSceneContextMenuEvent) -> None:
        """Offer ungrouping and creation of a separate schematic."""
        selected_groups: int = sum(1 for graphic in self.editor._group_graphics.values()
                                   if graphic.isVisible() and graphic.isSelected())
        if self.isSelected() and selected_groups + len(self.editor.get_selected_buses()) >= 2:
            self.editor.show_diagram_context_menu(global_position=event.screenPos())
            return
        else:
            pass
        editor: SchematicWidget = self.editor
        diagram: SchematicDiagram = editor.diagram
        circuit: MultiCircuit = editor.circuit
        menu: QMenu = QMenu(editor)
        rename_action = add_menu_entry(menu=menu, text=self.editor.tr('Rename'),
                                       icon_path=':/Icons/icons/schematic_group_rename.png')
        color_action = add_menu_entry(menu=menu, text=self.editor.tr('Change colour'),
                                      icon_path=':/Icons/icons/schematic_group_colour.png')
        theme_action = add_menu_entry(menu=menu, text=self.editor.tr('Use theme colour'),
                                      icon_path=':/Icons/icons/schematic_group_theme.png')
        diagram_action = add_menu_entry(menu=menu, text=self.editor.tr('New diagram from group'),
                                        icon_path=':/Icons/icons/schematic_group_diagram.png')
        ungroup_action = add_menu_entry(menu=menu, text=self.editor.tr('Ungroup'),
                                        icon_path=':/Icons/icons/schematic_ungroup.png')
        chosen = menu.exec(event.screenPos())
        delete_qt_object_later(menu)
        if not self.is_current_in_diagram(diagram, circuit):
            return
        else:
            pass
        if chosen is rename_action:
            name, accepted = QInputDialog.getText(self.editor, self.editor.tr('Rename group'),
                                                  self.editor.tr('Group name:'), text=self.group.name)
            if accepted and name.strip() and self.is_current_in_diagram(diagram, circuit):
                self.group.name = name.strip()
                self.refresh_label()
            else:
                pass
        elif chosen is color_action:
            color: QColor = QColorDialog.getColor(self.brush().color(), self.editor, self.editor.tr('Group colour'))
            if color.isValid() and self.is_current_in_diagram(diagram, circuit):
                self.group.color = color.name(QColor.NameFormat.HexRgb)
                self.recolour_mode()
            else:
                pass
        elif chosen is theme_action:
            self.group.color = None
            self.recolour_mode()
        elif chosen is diagram_action:
            self.editor.new_schematic_from_group(self.group)
        elif chosen is ungroup_action:
            self.editor.expand_diagram_group(self.group, remove=True)
        else:
            pass
