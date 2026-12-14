# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.DeviceEditors.TcscEditor.tcsc_editor_gui import Ui_TcscEditorWidget
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGridEngine.Devices.Branches.tcsc import TCSC
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import TcscControlMode


class TcscDeviceEditor(TemplateDeviceEditor):
    """Dedicated TCSC editor extending ``TemplateDeviceEditor``."""

    def __init__(self, api_object: TCSC, circuit: MultiCircuit) -> None:
        """Build the TCSC device editor dialog."""
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.api_object: TCSC = api_object
        self.setWindowTitle(self.tr("TCSC editor"))

        self.control_widget: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.ui: Ui_TcscEditorWidget = Ui_TcscEditorWidget()
        self.ui.setupUi(self.control_widget)
        self.ui.acceptButton.setIcon(QtGui.QIcon(":/Icons/icons/accept.png"))

        for mode in TcscControlMode:
            self.ui.controlModeComboBox.addItem(mode.value, mode)
        idx = self.ui.controlModeComboBox.findData(api_object.control_mode)
        if idx >= 0:
            self.ui.controlModeComboBox.setCurrentIndex(idx)
        else:
            pass
        self.ui.pfsetSpinBox.setValue(float(api_object.Pfset))
        self.ui.rSpinBox.setValue(float(api_object.R))
        self.ui.xSpinBox.setValue(float(api_object.X))
        self.ui.xminSpinBox.setValue(float(api_object.X_min))
        self.ui.xmaxSpinBox.setValue(float(api_object.X_max))
        self.ui.acceptButton.clicked.connect(self._on_apply)

        tab_idx: int = self.tab_widget.addTab(self.control_widget, "TCSC Control")
        self.tab_widget.setTabIcon(tab_idx, QtGui.QIcon(":/Icons/icons/tcsc.png"))
        self.tab_widget.setCurrentIndex(tab_idx)

    def _on_apply(self) -> None:
        """Apply TCSC control parameters."""
        mode = self.ui.controlModeComboBox.currentData()
        if isinstance(mode, TcscControlMode):
            self.api_object.control_mode = mode
        else:
            pass
        self.api_object.Pfset = self.ui.pfsetSpinBox.value()
        self.api_object.R = self.ui.rSpinBox.value()
        self.api_object.X = self.ui.xSpinBox.value()
        self.api_object.X_min = self.ui.xminSpinBox.value()
        self.api_object.X_max = self.ui.xmaxSpinBox.value()
