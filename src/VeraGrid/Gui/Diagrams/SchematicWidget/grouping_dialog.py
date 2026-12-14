# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QSlider, QSpinBox, QVBoxLayout, QWidget


class GroupingDistanceDialog(QDialog):
    """Choose the spatial neighbourhood used for automatic bus grouping."""

    __slots__ = ('slider', 'distance')

    def __init__(self, parent: QWidget | None = None) -> None:
        """
        Create the distance control with the previous default.

        :param parent: Owning schematic widget.
        """
        super().__init__(parent)
        self.setWindowTitle(self.tr('Automatically group buses'))
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.addWidget(QLabel(self.tr('Neighbour distance (schematic units):'), self))
        self.slider: QSlider = QSlider(Qt.Orientation.Horizontal, self)
        self.slider.setRange(1, 1500)
        self.slider.setMaximumWidth(300)
        self.slider.setValue(300)
        layout.addWidget(self.slider)
        self.distance: QSpinBox = QSpinBox(self)
        self.distance.setRange(1, 1000000)
        self.distance.setValue(300)
        layout.addWidget(self.distance)
        self.slider.valueChanged.connect(self.distance.setValue)
        self.distance.valueChanged.connect(self.update_slider)
        buttons: QDialogButtonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                                       QDialogButtonBox.StandardButton.Cancel, parent=self)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def update_slider(self, value: int) -> None:
        """
        Synchronize the slider, extending its range for a manually entered value.

        :param value: Distance entered in the numeric control.
        """
        self.slider.setMaximum(max(1500, value))
        self.slider.setValue(value)
