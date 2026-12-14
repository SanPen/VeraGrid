# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtCore, QtGui, QtWidgets


class PopupResizeGrip(QtWidgets.QWidget):
    """
    Visible bottom-right grip that resizes its top-level popup directly.
    """

    __slots__ = (
        "_resize_from_top",
        "_resize_start_global_pos",
        "_resize_start_local_pos",
        "_resize_start_position",
        "_resize_start_size",
        "_resizing",
    )

    def __init__(self, parent: QtWidgets.QWidget) -> None:
        """
        Constructor.

        :param parent: Parent popup.
        :return: None.
        """
        QtWidgets.QWidget.__init__(self, parent)

        self._resize_from_top: bool = False
        self._resize_start_global_pos: QtCore.QPoint = QtCore.QPoint()
        self._resize_start_local_pos: QtCore.QPoint = QtCore.QPoint()
        self._resize_start_position: QtCore.QPoint = QtCore.QPoint()
        self._resize_start_size: QtCore.QSize = QtCore.QSize()
        self._resizing: bool = False

        self.setFixedSize(18, 18)
        self.setCursor(QtCore.Qt.CursorShape.SizeFDiagCursor)
        self.setToolTip(self.tr("Resize"))

    def set_resize_from_top(self, value: bool) -> None:
        """
        Select whether vertical resizing is anchored from the top edge.

        :param value: True to resize upward from the top edge.
        :return: None.
        """
        self._resize_from_top = value
        if value:
            self.setCursor(QtCore.Qt.CursorShape.SizeBDiagCursor)
        else:
            self.setCursor(QtCore.Qt.CursorShape.SizeFDiagCursor)

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        """
        Start resizing the parent popup.

        :param event: Mouse press event.
        :return: None.
        """
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._resizing = True
            self._resize_start_global_pos = event.globalPosition().toPoint()
            self._resize_start_local_pos = event.position().toPoint()
            self._resize_start_position = self.window().pos()
            self._resize_start_size = self.window().size()
            self.grabMouse()
            event.accept()
        else:
            QtWidgets.QWidget.mousePressEvent(self, event)

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:
        """
        Resize the parent popup while dragging.

        :param event: Mouse move event.
        :return: None.
        """
        if self._resizing:
            delta: QtCore.QPoint = event.globalPosition().toPoint() - self._resize_start_global_pos
            if delta.x() == 0 and delta.y() == 0:
                delta = event.position().toPoint() - self._resize_start_local_pos
            else:
                pass
            popup: QtWidgets.QWidget = self.window()
            requested_height: int
            requested_width: int = self._resize_start_size.width() + delta.x()
            if self._resize_from_top:
                requested_height = self._resize_start_size.height() - delta.y()
            else:
                requested_height = self._resize_start_size.height() + delta.y()

            requested_size: QtCore.QSize = QtCore.QSize(
                requested_width,
                requested_height,
            )
            minimum_size: QtCore.QSize = popup.minimumSize().expandedTo(popup.minimumSizeHint())
            bounded_size: QtCore.QSize = requested_size.expandedTo(minimum_size).boundedTo(popup.maximumSize())

            if self._resize_from_top:
                y_position: int = self._resize_start_position.y() + self._resize_start_size.height() - bounded_size.height()
                popup.move(self._resize_start_position.x(), y_position)
            else:
                pass

            popup.resize(bounded_size)
            event.accept()
        else:
            QtWidgets.QWidget.mouseMoveEvent(self, event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:
        """
        Finish resizing the parent popup.

        :param event: Mouse release event.
        :return: None.
        """
        if self._resizing:
            self._resizing = False
            self.releaseMouse()
            event.accept()
        else:
            QtWidgets.QWidget.mouseReleaseEvent(self, event)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        """
        Paint the diagonal resize mark.

        :param event: Paint event.
        :return: None.
        """
        del event
        painter: QtGui.QPainter = QtGui.QPainter(self)
        pen: QtGui.QPen = QtGui.QPen(QtGui.QColor(120, 120, 120))
        pen.setWidth(1)
        painter.setPen(pen)

        offset: int
        for offset in (4, 8, 12):
            painter.drawLine(self.width() - offset, self.height() - 2, self.width() - 2, self.height() - offset)
