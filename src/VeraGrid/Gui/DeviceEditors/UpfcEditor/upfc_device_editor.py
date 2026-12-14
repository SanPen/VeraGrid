# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.DeviceEditors.UpfcEditor.upfc_editor_gui import Ui_UpfcEditorWidget
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGridEngine.Devices.Branches.upfc import UPFC
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import UpfcControlMode


class UpfcDeviceEditor(TemplateDeviceEditor):
    """Dedicated UPFC editor extending ``TemplateDeviceEditor``."""

    def __init__(self, api_object: UPFC, circuit: MultiCircuit) -> None:
        """Build the UPFC device editor dialog."""
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.api_object: UPFC = api_object
        self.setWindowTitle(self.tr("UPFC editor"))

        self.control_widget: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.ui: Ui_UpfcEditorWidget = Ui_UpfcEditorWidget()
        self.ui.setupUi(self.control_widget)
        self.ui.acceptButton.setIcon(QtGui.QIcon(":/Icons/icons/accept.png"))

        for mode in UpfcControlMode:
            self.ui.controlModeComboBox.addItem(mode.value, mode)
        idx = self.ui.controlModeComboBox.findData(api_object.control_mode)
        if idx >= 0:
            self.ui.controlModeComboBox.setCurrentIndex(idx)
        else:
            pass
        self.ui.vshSpinBox.setValue(float(api_object.Vsh))
        self.ui.pfsetSpinBox.setValue(float(api_object.Pfset))
        self.ui.qfsetSpinBox.setValue(float(api_object.Qfset))
        self.ui.qshMinSpinBox.setValue(float(api_object.Qsh_min))
        self.ui.qshMaxSpinBox.setValue(float(api_object.Qsh_max))
        self.ui.vcrMaxSpinBox.setValue(float(api_object.Vcr_max))
        self.ui.vcrMagSpinBox.setValue(float(api_object.Vcr_mag))
        self.ui.vcrAngleSpinBox.setValue(float(api_object.Vcr_angle))
        self.ui.acceptButton.clicked.connect(self._on_apply)

        tab_idx: int = self.tab_widget.addTab(self.control_widget, "UPFC Control")
        self.tab_widget.setTabIcon(tab_idx, QtGui.QIcon(":/Icons/icons/upfc.png"))
        self.tab_widget.setCurrentIndex(tab_idx)

    def _on_apply(self) -> None:
        """Apply UPFC control parameters."""
        mode = self.ui.controlModeComboBox.currentData()
        if isinstance(mode, UpfcControlMode):
            self.api_object.control_mode = mode
        else:
            pass
        self.api_object.Vsh = self.ui.vshSpinBox.value()
        self.api_object.Pfset = self.ui.pfsetSpinBox.value()
        self.api_object.Qfset = self.ui.qfsetSpinBox.value()
        self.api_object.Qsh_min = self.ui.qshMinSpinBox.value()
        self.api_object.Qsh_max = self.ui.qshMaxSpinBox.value()
        self.api_object.Vcr_max = self.ui.vcrMaxSpinBox.value()
        self.api_object.Vcr_mag = self.ui.vcrMagSpinBox.value()
        self.api_object.Vcr_angle = self.ui.vcrAngleSpinBox.value()
