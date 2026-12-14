# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import List, Tuple, Union, Any, TYPE_CHECKING, Callable, Dict
from PySide6.QtCore import Qt, QPointF, QRectF, QRect
from PySide6.QtGui import QPen, QCursor
from PySide6.QtWidgets import (QGraphicsRectItem, QGraphicsItem, QGraphicsEllipseItem, QGraphicsSceneMouseEvent,
                               QAbstractGraphicsShapeItem)
from VeraGridEngine.enumerations import TerminalType

from VeraGrid.Gui.Diagrams.generic_graphics import ACTIVE

if TYPE_CHECKING:  # Only imports the below statements during type checking
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
    from VeraGrid.Gui.OperatorsView.operator_schematic import OperatorSchematic
    from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics_template import LineGraphicTemplateItem
    from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.transformer3w_graphics import Transformer3WGraphicItem
    from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.transformerNw_graphics import TransformerNWGraphicItem
    from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.vsc_graphics_3term import VscGraphicItem3Term
    from VeraGrid.Gui.Diagrams.SchematicWidget.Substation.bus_graphics import BusGraphicItem
    from VeraGrid.Gui.Diagrams.SchematicWidget.Fluid.fluid_node_graphics import FluidNodeGraphicItem


class BaseTerminal:
    """
    Represents a connection point to a subsystem
    """

    def __init__(self,
                 name: str,
                 editor: SchematicWidget | OperatorSchematic,
                 parent: Union[None, BusGraphicItem, Transformer3WGraphicItem, TransformerNWGraphicItem,
                               FluidNodeGraphicItem] = None,
                 terminal_type: TerminalType = TerminalType.OTHER):
        """

        :param name:
        :param editor:
        :param parent:
        :param terminal_type:
        """
        self.terminal_type = terminal_type

        # terminal parent object
        self.parent: Union[BusGraphicItem, Transformer3WGraphicItem, TransformerNWGraphicItem,
                           FluidNodeGraphicItem] = parent

        # object -> callback
        self._hosting_connections: Dict[LineGraphicTemplateItem, Callable[[QPointF], None]] = dict()

        # editor
        self.editor: SchematicWidget = editor

        # Name:
        self.name = name

    def get_parent(self) -> Union[None, BusGraphicItem, Transformer3WGraphicItem, TransformerNWGraphicItem,
                                  VscGraphicItem3Term]:
        """
        Returns the parent object
        :return: Union[None, BusGraphicItem, Transformer3WGraphicItem]
        """
        return self.parent

    @property
    def hosting_connections(self):
        """
        Getter for hosting connections
        :return:
        """
        return self._hosting_connections

    def get_callback(self, graphic_obj: LineGraphicTemplateItem) -> Callable[[QPointF], None] | None:
        """
        Get the callback function of a graphic object
        :param graphic_obj: LineGraphicTemplateItem
        :return: Callback function
        """
        return self._hosting_connections.get(graphic_obj, None)

    def add_hosting_connection(self,
                               graphic_obj: LineGraphicTemplateItem,
                               callback: Callable[[QPointF], None]):
        """
        Add object graphically connected to the graphical bus
        :param graphic_obj: LineGraphicTemplateItem (or child of this)
        :param callback: callback function
        """
        self._hosting_connections[graphic_obj] = callback

    def delete_hosting_connection(self, graphic_obj: LineGraphicTemplateItem):
        """
        Delete object graphically connected to the graphical bus
        :param graphic_obj: LineGraphicTemplateItem (or child of this)
        """
        if graphic_obj in self._hosting_connections.keys():
            del self._hosting_connections[graphic_obj]
        else:
            print(f'No such hosting connection {self.name} -> {graphic_obj}')

    def reassign_terminal(self,
                          graphic_obj: LineGraphicTemplateItem,
                          another_terminal: "BaseTerminal") -> None:
        """
        Reassign one branch graphic from another terminal to this one.

        The branch graphic must update its endpoint port reference as well as
        the callback registration. Otherwise deleting the old host graphic
        leaves the branch visually attached to a dead terminal object.

        :param graphic_obj: Branch graphic being moved.
        :param another_terminal: Previously attached terminal.
        :return: ``None``.
        """
        if graphic_obj.get_terminal_from() is another_terminal:
            graphic_obj.set_from_port(self)
        elif graphic_obj.get_terminal_to() is another_terminal:
            graphic_obj.set_to_port(self)
        else:
            self.add_hosting_connection(
                graphic_obj=graphic_obj,
                callback=another_terminal.get_callback(graphic_obj=graphic_obj)
            )
            another_terminal.delete_hosting_connection(graphic_obj)

    def get_hosted_graphics(self) -> List[LineGraphicTemplateItem]:
        """
        Get hosted graphics
        :return:
        """
        return [graphic_obj for graphic_obj in self._hosting_connections.keys()]

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """
        Start a connection
        :param event: QGraphicsSceneMouseEvent
        """
        self.editor.start_connection(self)

    def remove_all_connections(self, delete_from_db: bool) -> None:
        """
        Removes all the terminal connections
        """
        for graphic_item, _ in self._hosting_connections.items():
            self.editor.remove_element(graphic_object=graphic_item,
                                       device=graphic_item.api_object,
                                       delete_from_db=delete_from_db)

        self.clear()

    def clear(self):
        """
        Clear the hosting connections
        """
        self._hosting_connections.clear()

    def __str__(self):

        if self.parent is None:
            return f"Terminal [{hex(id(self))}]"
        else:
            return f"Terminal {self.parent} [{hex(id(self))}]"

    def __repr__(self):
        return str(self)


class BarTerminalItem(BaseTerminal, QGraphicsRectItem):
    """
    Represents a connection point to a subsystem
    """

    def __init__(self,
                 name: str,
                 editor: SchematicWidget | OperatorSchematic,
                 parent: Union[
                     None, BusGraphicItem, Transformer3WGraphicItem, TransformerNWGraphicItem,
                     FluidNodeGraphicItem] = None,
                 h=10.0,
                 w=10.0):
        """

        :param name:
        :param editor:
        :param parent:
        :param h:
        :param w:
        """
        BaseTerminal.__init__(self, name=name, editor=editor, parent=parent)
        QGraphicsRectItem.__init__(self, QRectF(-6.0, -6.0, h, w), parent)

        self.setCursor(QCursor(Qt.CursorShape.CrossCursor))

        # Properties:
        self.color = ACTIVE['color']
        self.pen_width = 2
        self.style = ACTIVE['style']
        self.setBrush(Qt.GlobalColor.darkGray)
        self.setPen(QPen(self.color, self.pen_width, self.style))

        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemSendsScenePositionChanges, True)

    @property
    def w(self) -> float:
        """
        Width
        """
        return self.rect().width()

    @property
    def h(self) -> float:
        """
        Height
        """
        return self.rect().height()

    @property
    def x(self) -> float:
        """
        x position
        """
        return self.pos().x()

    @property
    def y(self) -> float:
        """
        y position
        """
        return self.pos().y()

    @property
    def xc(self) -> float:
        """
        x-center
        :return:
        """
        return self.pos().x() - self.w / 2

    @property
    def yc(self) -> float:
        """
        Y-center
        :return:
        """
        return self.pos().y() - self.h / 2

    def update(self, rect: Union[QRectF, QRect] = ...):
        """

        :param rect:
        :return:
        """
        # TODO: Take into account that the parent may be rotated, try to use Qt's translation formulas
        self.process_callbacks(self.scenePos())

    def get_center_pos(self, value: QPointF):
        """

        :param value:
        :return:
        """
        h2 = self.h / 2.0
        w2 = self.w / 2.0
        center = QPointF(w2, h2)
        return value + center

    def process_callbacks(self, value: QPointF, scale: float = 1.0):
        """

        :param value:
        :param scale:
        :return:
        """
        w = self.rect().width()
        h2 = self.y + self.h / 2
        n = len(self._hosting_connections)
        dx = w / (n + 1)

        # Sort connections by the x position to avoid crossing lines
        sorted_connections = sorted(self._hosting_connections.items(), key=self._sort_connection_by_other_end_x)

        for i, (connection, call_back) in enumerate(sorted_connections):
            if call_back is not None:
                call_back(value + QPointF(float(i + 1) * dx, h2))

    def _sort_connection_by_other_end_x(self, item: Tuple["LineGraphicTemplateItem", Any]) -> float:
        """
        Return the x coordinate of the opposite end of one hosted connection.

        :param item: Hosted ``(connection, callback)`` pair.
        :return: X coordinate of the opposite endpoint.
        """
        connection: LineGraphicTemplateItem = item[0]
        if connection.get_terminal_to() is self:
            return connection.pos1.x() if connection.pos1 else 0.0
        else:
            return connection.pos2.x() if connection.pos2 else 0.0

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: Any) -> Any:
        """

        @param change:
        @param value: This is a QPointF object with the coordinates of the upper left corner of the TerminalItem
        @return:
        """
        if change == QGraphicsItem.GraphicsItemChange.ItemScenePositionHasChanged:
            self.process_callbacks(value)
            return value
        else:
            return super(BarTerminalItem, self).itemChange(change, value)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """
        Start a connection
        :param event: QGraphicsSceneMouseEvent
        """
        self.editor.start_connection(self)


class RoundTerminalItem(BaseTerminal, QGraphicsEllipseItem):
    """
    Represents a connection point to a subsystem
    """

    def __init__(self,
                 name: str,
                 editor: SchematicWidget | OperatorSchematic,
                 parent: Union[Transformer3WGraphicItem, TransformerNWGraphicItem, VscGraphicItem3Term,
                               BusGraphicItem],
                 terminal_type: TerminalType = TerminalType.OTHER,
                 h=10.0,
                 w=10.0):
        """

        :param name:
        :param editor:
        :param parent:
        :param terminal_type:
        :param h:
        :param w:
        """
        BaseTerminal.__init__(self, name=name, editor=editor, parent=parent, terminal_type=terminal_type)
        QGraphicsEllipseItem.__init__(self, QRectF(0, 0, h, w), parent)

        self.setCursor(QCursor(Qt.CursorShape.CrossCursor))

        # Properties:
        self.color = ACTIVE['color']
        self.pen_width = 2
        self.style = ACTIVE['style']
        self.setBrush(Qt.GlobalColor.darkGray)
        self.setPen(QPen(self.color, self.pen_width, self.style))

        h2 = self.h / 2.0
        w2 = self.w / 2.0
        self.center = QPointF(w2, h2)

        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemSendsScenePositionChanges, True)

    @property
    def w(self) -> float:
        """
        Width
        """
        return self.rect().width()

    @property
    def h(self) -> float:
        """
        Height
        """
        return self.rect().height()

    @property
    def x(self) -> float:
        """
        x position
        """
        return self.pos().x()

    @property
    def y(self) -> float:
        """
        y position
        """
        return self.pos().y()

    @property
    def xc(self) -> float:
        """
        x-center
        :return:
        """
        return self.pos().x() - self.w / 2.0

    @property
    def yc(self) -> float:
        """
        Y-center
        :return:
        """
        return self.pos().y() - self.h / 2.0

    def update(self, rect: Union[QRectF, QRect] = ...):
        """

        :param rect:
        :return:
        """
        # TODO: Take into account that the parent may be rotated, try to use Qt's translation formulas
        self.process_callbacks(self.scenePos())

    def get_center_pos(self, value: QPointF):
        """

        :param value:
        :return:
        """
        return self.mapToScene(self.rect().center())

    def process_callbacks(self, value: QPointF):
        """
        Send the callbacks, usually setEndPos or setStartPos functions from the line template
        :param value: Parent position
        """
        scene_center: QPointF = self.mapToScene(self.rect().center())

        for i, (connection, call_back) in enumerate(self._hosting_connections.items()):
            if call_back is not None:
                call_back(scene_center)

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: QPointF) -> QPointF:
        """

        @param change:
        @param value: This is a QPointF object with the coordinates of the upper left corner of the TerminalItem
        @return:
        """
        if change == QGraphicsItem.GraphicsItemChange.ItemScenePositionHasChanged:
            self.process_callbacks(value)
            return value
        else:
            return super(RoundTerminalItem, self).itemChange(change, value)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """
        Start a connection
        :param event: QGraphicsSceneMouseEvent
        """
        self.editor.start_connection(self)


class HandleItem(QGraphicsEllipseItem):
    """
    A handle that can be moved by the mouse: Element to resize the boxes
    """

    def __init__(self, parent: BarTerminalItem = None, callback: Callable = None) -> None:
        """

        @param parent:
        """
        QGraphicsEllipseItem.__init__(self, QRectF(-4, -4, 8, 8), parent)

        self.callback = callback

        self.setBrush(Qt.GlobalColor.red)
        self.setFlag(self.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(self.GraphicsItemFlag.ItemSendsScenePositionChanges, True)
        self.setCursor(QCursor(Qt.CursorShape.SizeFDiagCursor))

    def itemChange(self, change: QGraphicsItem.GraphicsItemChange, value: Any):
        """

        @param change:
        @param value:
        @return:
        """
        if change == self.GraphicsItemChange.ItemPositionChange:
            parent_item: QGraphicsItem | None = self.parentItem()
            if (self.scene() is not None and self.scene().mouseGrabberItem() is self
                    and isinstance(parent_item, BarTerminalItem)):
                snapped: QPointF = parent_item.editor.snap_scene_position(parent_item.mapToScene(value))
                value = parent_item.mapFromScene(snapped)
            else:
                pass
            x, y = value.x(), value.y()

            # This cannot be a signal because this is not a QObject
            if self.callback is not None:
                res = self.callback(x, y)
                if res:
                    x, y = res
                    value = QPointF(x, y)
            return value

        # Call superclass method:
        return super(HandleItem, self).itemChange(change, value)
