# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from PySide6 import QtGui, QtWidgets


class PaletteComboBox(QtWidgets.QComboBox):
    """Show the palette preview in the closed box and names in its list."""

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:
        """Paint the selected icon without its text.

        :param event: Paint event from Qt.
        :return: None.
        """
        painter: QtWidgets.QStylePainter = QtWidgets.QStylePainter(self)
        option: QtWidgets.QStyleOptionComboBox = QtWidgets.QStyleOptionComboBox()
        self.initStyleOption(option)
        option.currentText = ''
        painter.drawComplexControl(QtWidgets.QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QtWidgets.QStyle.ControlElement.CE_ComboBoxLabel, option)
