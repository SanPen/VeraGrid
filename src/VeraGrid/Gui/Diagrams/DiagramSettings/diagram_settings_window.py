# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QDialog

from VeraGrid.Gui.Diagrams.DiagramSettings.diagram_settings import Ui_DiagramSettingsWindow

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget


class DiagramSettingsWindow(QDialog):
    """Settings window owned by one schematic diagram."""

    def __init__(self, editor: "SchematicWidget") -> None:
        """Create controls bound to one schematic editor.

        :param editor: Schematic editor that receives every setting change.
        :return: None.
        """
        QDialog.__init__(self, parent=editor)
        self.editor: SchematicWidget = editor
        self.ui: Ui_DiagramSettingsWindow = Ui_DiagramSettingsWindow()
        self.ui.setupUi(self)
        self.ui.defaultBusVoltageSpinBox.setValue(editor.diagram.default_bus_voltage)
        self.ui.explosion_factor_doubleSpinBox.setValue(editor.expand_factor)
        self.ui.gridSpacingSpinBox.setValue(editor.diagram.orthogonal_grid_spacing)
        self.ui.defaultBusVoltageSpinBox.valueChanged.connect(self.set_default_bus_voltage)
        self.ui.explosion_factor_doubleSpinBox.valueChanged.connect(self.set_expansion_factor)
        self.ui.gridSpacingSpinBox.valueChanged.connect(self.set_grid_spacing)

    def set_grid_spacing(self, spacing: float) -> None:
        """Set the grid spacing in schematic coordinates.

        :param spacing: Distance between neighboring grid points.
        :return: None.
        """
        self.editor.diagram.orthogonal_grid_spacing = spacing
        self.editor.diagram_scene.update()

    def set_expansion_factor(self) -> None:
        """Set the distance-expansion factor for the owned schematic.

        :return: None.
        """
        self.editor.expand_factor = self.ui.explosion_factor_doubleSpinBox.value()

    def set_default_bus_voltage(self) -> None:
        """Set the voltage used when creating buses in the owned schematic.

        :return: None.
        """
        self.editor.default_bus_voltage = self.ui.defaultBusVoltageSpinBox.value()
        self.editor.diagram.default_bus_voltage = self.editor.default_bus_voltage
