# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.DeviceEditors.SsscEditor.sssc_editor_gui import Ui_SsscEditorWidget
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGridEngine.Devices.Branches.sssc import SSSC
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class SsscDeviceEditor(TemplateDeviceEditor):
    """Dedicated SSSC editor extending ``TemplateDeviceEditor``."""

    def __init__(self, api_object: SSSC, circuit: MultiCircuit) -> None:
        """Build the SSSC device editor dialog."""
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.api_object: SSSC = api_object
        self.setWindowTitle(self.tr("SSSC editor"))

        self.control_widget: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.ui: Ui_SsscEditorWidget = Ui_SsscEditorWidget()
        self.ui.setupUi(self.control_widget)
        self.ui.acceptButton.setIcon(QtGui.QIcon(":/Icons/icons/accept.png"))

        self.ui.pfsetSpinBox.setValue(float(api_object.Pfset))
        self.ui.vcrMaxSpinBox.setValue(float(api_object.Vcr_max))
        self.ui.rSpinBox.setValue(float(api_object.R))
        self.ui.xSpinBox.setValue(float(api_object.X))
        self.ui.acceptButton.clicked.connect(self._on_apply)

        tab_idx: int = self.tab_widget.addTab(self.control_widget, "SSSC Control")
        self.tab_widget.setTabIcon(tab_idx, QtGui.QIcon(":/Icons/icons/sssc.png"))
        self.tab_widget.setCurrentIndex(tab_idx)

    def _on_apply(self) -> None:
        """Apply SSSC control parameters."""
        self.api_object.Pfset = self.ui.pfsetSpinBox.value()
        self.api_object.Vcr_max = self.ui.vcrMaxSpinBox.value()
        self.api_object.R = self.ui.rSpinBox.value()
        self.api_object.X = self.ui.xSpinBox.value()
