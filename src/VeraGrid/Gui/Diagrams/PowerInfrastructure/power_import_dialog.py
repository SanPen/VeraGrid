# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Options for importing OpenStreetMap power infrastructure."""

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QDialog, QRubberBand, QWidget

from VeraGrid.Gui.Diagrams.PowerInfrastructure.ui_power_import_dialog import Ui_PowerImportDialog
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_to_circuit import ConnectionAggressiveness
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class PowerImportDialog(QDialog):
    """Collect tile detail and waypoint reduction for the visible map."""

    edit_area_requested = Signal()

    def __init__(self, zoom: int, parent: QWidget | None = None, circuit: MultiCircuit | None = None) -> None:
        """Create the editable import form.

        :param zoom: Current map zoom, capped to the available vector zoom.
        :param parent: Parent map widget.
        :param circuit: Circuit providing line and cable templates.
        :return: None.
        """
        super().__init__(parent)
        self.setModal(False)
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.ui: Ui_PowerImportDialog = Ui_PowerImportDialog()
        self.ui.setupUi(self)
        self.ui.zoom_spinBox.setValue(zoom)
        self.ui.aggressiveness_comboBox.setItemData(0, ConnectionAggressiveness.SameOsmLine)
        self.ui.aggressiveness_comboBox.setItemData(1, ConnectionAggressiveness.Conservative)
        self.ui.aggressiveness_comboBox.setItemData(2, ConnectionAggressiveness.Nearest)
        self.ui.aggressiveness_comboBox.setItemData(0, self.tr('Connect nearby fragments only when they share an OSM line ID.'), Qt.ItemDataRole.ToolTipRole)
        self.ui.aggressiveness_comboBox.setItemData(1, self.tr('Also connect to a unique nearby compatible substation.'), Qt.ItemDataRole.ToolTipRole)
        self.ui.aggressiveness_comboBox.setItemData(2, self.tr('Connect to the nearest compatible substation or line endpoint, even for different OSM lines.'), Qt.ItemDataRole.ToolTipRole)
        self.ui.edit_area_button.clicked.connect(self.edit_area)

    def edit_area(self) -> None:
        """Request map area selection without closing a non-modal form.

        :return: None.
        """
        self.edit_area_requested.emit()
        if self.isModal():
            self.done(2)
        else:
            pass


class PowerAreaSelector(QWidget):
    """Capture a rectangle in the map viewport without moving map objects."""

    finished = Signal()

    def __init__(self, parent: QWidget) -> None:
        """Cover the viewport until a rectangle is drawn or cancelled.

        :param parent: Map viewport.
        :return: None.
        """
        super().__init__(parent)
        self.setGeometry(parent.rect())
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.origin: QPoint | None = None
        self.selection: QRect | None = None
        self.band: QRubberBand = QRubberBand(QRubberBand.Shape.Rectangle, self)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Begin drawing the area with the left mouse button.

        :param event: Mouse press.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = event.position().toPoint()
            self.band.setGeometry(QRect(self.origin, self.origin))
            self.band.show()
        else:
            pass

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Update the selection while the pointer moves.

        :param event: Mouse move.
        :return: None.
        """
        if self.origin is not None:
            self.band.setGeometry(QRect(self.origin, event.position().toPoint()).normalized())
        else:
            pass

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Finish a nonempty selection or retain the previous area.

        :param event: Mouse release.
        :return: None.
        """
        if event.button() == Qt.MouseButton.LeftButton and self.origin is not None:
            rectangle: QRect = QRect(self.origin, event.position().toPoint()).normalized().intersected(self.rect())
            if rectangle.width() > 1 and rectangle.height() > 1:
                self.selection = rectangle
            else:
                pass
            self.finished.emit()
        else:
            pass

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Cancel selection with Escape.

        :param event: Key press.
        :return: None.
        """
        if event.key() == Qt.Key.Key_Escape:
            self.finished.emit()
        else:
            super().keyPressEvent(event)
