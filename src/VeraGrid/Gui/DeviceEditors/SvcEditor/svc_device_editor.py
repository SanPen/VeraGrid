# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.DeviceEditors.SvcEditor.svc_editor_gui import Ui_SvcEditorWidget
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGridEngine.Devices.Injections.svc import SVC
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class SvcDeviceEditor(TemplateDeviceEditor):
    """Dedicated SVC editor extending ``TemplateDeviceEditor``."""

    def __init__(self, api_object: SVC, circuit: MultiCircuit) -> None:
        """Build the SVC device editor dialog."""
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.api_object: SVC = api_object
        self.setWindowTitle(self.tr("SVC editor"))

        self.control_widget: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.ui: Ui_SvcEditorWidget = Ui_SvcEditorWidget()
        self.ui.setupUi(self.control_widget)
        self.ui.acceptButton.setIcon(QtGui.QIcon(":/Icons/icons/accept.png"))

        self.ui.isControlledCheckBox.setChecked(bool(api_object.is_controlled))
        self.ui.vsetSpinBox.setValue(float(api_object.Vset))
        self.ui.bsetSpinBox.setValue(float(api_object.Bset))
        self.ui.bminSpinBox.setValue(float(api_object.Bmin))
        self.ui.bmaxSpinBox.setValue(float(api_object.Bmax))
        self.ui.acceptButton.clicked.connect(self._on_apply)

        tab_idx: int = self.tab_widget.addTab(self.control_widget, "SVC Control")
        self.tab_widget.setTabIcon(tab_idx, QtGui.QIcon(":/Icons/icons/svc.png"))
        self.tab_widget.setCurrentIndex(tab_idx)

    def _on_apply(self) -> None:
        """Apply SVC control parameters."""
        self.api_object.is_controlled = self.ui.isControlledCheckBox.isChecked()
        self.api_object.Vset = self.ui.vsetSpinBox.value()
        self.api_object.Bset = self.ui.bsetSpinBox.value()
        self.api_object.Bmin = self.ui.bminSpinBox.value()
        self.api_object.Bmax = self.ui.bmaxSpinBox.value()
