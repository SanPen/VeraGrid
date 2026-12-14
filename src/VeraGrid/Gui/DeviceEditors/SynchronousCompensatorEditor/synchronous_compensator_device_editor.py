# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.DeviceEditors.SynchronousCompensatorEditor.synchronous_compensator_editor_gui import (
    Ui_SynchronousCompensatorEditorWidget,
)
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGridEngine.Devices.Injections.synchronous_compensator import SynchronousCompensator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class SynchronousCompensatorDeviceEditor(TemplateDeviceEditor):
    """Dedicated synchronous compensator editor extending ``TemplateDeviceEditor``."""

    def __init__(self, api_object: SynchronousCompensator, circuit: MultiCircuit) -> None:
        """Build the synchronous compensator device editor dialog."""
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.api_object: SynchronousCompensator = api_object
        self.setWindowTitle(self.tr("Synchronous compensator editor"))

        self.control_widget: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.ui: Ui_SynchronousCompensatorEditorWidget = Ui_SynchronousCompensatorEditorWidget()
        self.ui.setupUi(self.control_widget)
        self.ui.acceptButton.setIcon(QtGui.QIcon(":/Icons/icons/accept.png"))

        self.ui.isControlledCheckBox.setChecked(bool(api_object.is_controlled))
        self.ui.vsetSpinBox.setValue(float(api_object.Vset))
        self.ui.qsetSpinBox.setValue(float(api_object.Qset))
        self.ui.qminSpinBox.setValue(float(api_object.Qmin))
        self.ui.qmaxSpinBox.setValue(float(api_object.Qmax))
        self.ui.snomSpinBox.setValue(float(api_object.Snom))
        self.ui.hSpinBox.setValue(float(api_object.H))
        self.ui.r1SpinBox.setValue(float(api_object.R1))
        self.ui.x1SpinBox.setValue(float(api_object.X1))
        self.ui.r0SpinBox.setValue(float(api_object.R0))
        self.ui.x0SpinBox.setValue(float(api_object.X0))
        self.ui.r2SpinBox.setValue(float(api_object.R2))
        self.ui.x2SpinBox.setValue(float(api_object.X2))
        self.ui.acceptButton.clicked.connect(self._on_apply)

        tab_idx: int = self.tab_widget.addTab(self.control_widget, "Sync. Compensator")
        self.tab_widget.setTabIcon(tab_idx, QtGui.QIcon(":/Icons/icons/synchronous_compensator.png"))
        self.tab_widget.setCurrentIndex(tab_idx)

    def _on_apply(self) -> None:
        """Apply synchronous compensator parameters."""
        self.api_object.is_controlled = self.ui.isControlledCheckBox.isChecked()
        self.api_object.Vset = self.ui.vsetSpinBox.value()
        self.api_object.Qset = self.ui.qsetSpinBox.value()
        self.api_object.Qmin = self.ui.qminSpinBox.value()
        self.api_object.Qmax = self.ui.qmaxSpinBox.value()
        self.api_object.Snom = self.ui.snomSpinBox.value()
        self.api_object.H = self.ui.hSpinBox.value()
        self.api_object.R1 = self.ui.r1SpinBox.value()
        self.api_object.X1 = self.ui.x1SpinBox.value()
        self.api_object.R0 = self.ui.r0SpinBox.value()
        self.api_object.X0 = self.ui.x0SpinBox.value()
        self.api_object.R2 = self.ui.r2SpinBox.value()
        self.api_object.X2 = self.ui.x2SpinBox.value()
