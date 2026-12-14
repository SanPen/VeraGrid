# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.DeviceEditors.StatcomEditor.statcom_editor_gui import Ui_StatcomEditorWidget
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGridEngine.Devices.Injections.statcom import STATCOM
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class StatcomDeviceEditor(TemplateDeviceEditor):
    """Dedicated STATCOM editor extending ``TemplateDeviceEditor``."""

    def __init__(self, api_object: STATCOM, circuit: MultiCircuit) -> None:
        """Build the STATCOM device editor dialog."""
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.api_object: STATCOM = api_object
        self.setWindowTitle(self.tr("STATCOM editor"))

        self.control_widget: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.ui: Ui_StatcomEditorWidget = Ui_StatcomEditorWidget()
        self.ui.setupUi(self.control_widget)
        self.ui.acceptButton.setIcon(QtGui.QIcon(":/Icons/icons/accept.png"))

        self.ui.isControlledCheckBox.setChecked(bool(api_object.is_controlled))
        self.ui.vsetSpinBox.setValue(float(api_object.Vset))
        self.ui.qsetSpinBox.setValue(float(api_object.Qset))
        self.ui.qminSpinBox.setValue(float(api_object.Qmin))
        self.ui.qmaxSpinBox.setValue(float(api_object.Qmax))
        self.ui.snomSpinBox.setValue(float(api_object.Snom))
        self.ui.acceptButton.clicked.connect(self._on_apply)

        tab_idx: int = self.tab_widget.addTab(self.control_widget, "STATCOM Control")
        self.tab_widget.setTabIcon(tab_idx, QtGui.QIcon(":/Icons/icons/statcom.png"))
        self.tab_widget.setCurrentIndex(tab_idx)

    def _on_apply(self) -> None:
        """Apply STATCOM control parameters."""
        self.api_object.is_controlled = self.ui.isControlledCheckBox.isChecked()
        self.api_object.Vset = self.ui.vsetSpinBox.value()
        self.api_object.Qset = self.ui.qsetSpinBox.value()
        self.api_object.Qmin = self.ui.qminSpinBox.value()
        self.api_object.Qmax = self.ui.qmaxSpinBox.value()
        self.api_object.Snom = self.ui.snomSpinBox.value()
