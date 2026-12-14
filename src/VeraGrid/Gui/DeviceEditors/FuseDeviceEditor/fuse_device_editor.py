# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Fuse device and time-current curve editor."""

from PySide6 import QtGui, QtWidgets
from VeraGrid.Gui.DeviceEditors.FuseDeviceEditor.fuse_device_editor_gui import Ui_FuseDeviceEditorForm

from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGrid.Gui.DeviceEditors.RelayDeviceEditor.relay_device_editor import (configure_curve_table, populate_preset_selector,
                                                             populate_curve_table, read_curve)
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.Simulations.ProtectionCoordination.fuse_protection import validate_fuse_curves
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import ProtectionCurvePreset
from VeraGridEngine.Simulations.ProtectionCoordination.curve_presets import protection_curve_preset


class FuseDeviceEditor(TemplateDeviceEditor):
    """Edit a fuse and its tabulated time-current curve."""

    def __init__(self, api_object: FuseDevice, circuit: MultiCircuit) -> None:
        """Build the editor with the current fuse curve.

        :param api_object: Fuse being edited.
        :param circuit: Circuit containing the fuse.
        :return: None.
        """
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        self.setWindowIcon(QtGui.QIcon(':/Icons/icons/protection_fuse.png'))
        self.fuse: FuseDevice = api_object
        page: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.curve_ui: Ui_FuseDeviceEditorForm = Ui_FuseDeviceEditorForm()
        self.curve_ui.setupUi(page)
        self.curve_tabs: QtWidgets.QTabWidget = self.curve_ui.curve_tabs
        for index in range(self.curve_tabs.count()):
            tab_page: QtWidgets.QWidget | None = self.curve_tabs.widget(index)
            if tab_page is not None:
                tab_page.setToolTip(self.curve_tabs.toolTip())
            else:
                pass
        self.curve_table: QtWidgets.QTableWidget = self.curve_ui.curve_table
        self.clearing_table: QtWidgets.QTableWidget = self.curve_ui.clearing_table
        configure_curve_table(self.curve_table, api_object.curve)
        configure_curve_table(self.clearing_table, api_object.clearing_curve)
        self.preset_selector: QtWidgets.QComboBox = self.curve_ui.preset_selector
        populate_preset_selector(self.preset_selector)
        self.curve_ui.preset_button.clicked.connect(self.load_preset)
        self.curve_ui.add_button.clicked.connect(self.add_curve_point)
        self.curve_ui.remove_button.clicked.connect(self.remove_curve_point)
        self.curve_ui.apply_button.clicked.connect(self.apply_curve)
        self.curve_error: QtWidgets.QLabel = self.curve_ui.curve_error
        self.tab_widget.addTab(page, QtGui.QIcon(':/Icons/icons/protection_current_curve.png'),
                               self.tr('Time-current curves'))

    def add_curve_point(self) -> None:
        """Add a blank curve point.

        :return: None.
        """
        table: QtWidgets.QWidget | None = self.curve_tabs.currentWidget()
        if isinstance(table, QtWidgets.QTableWidget):
            table.insertRow(table.rowCount())
        else:
            pass

    def load_preset(self) -> None:
        """Load a reference preset into the fuse curve table.

        :return: None.
        """
        preset = self.preset_selector.currentData()
        table: QtWidgets.QWidget | None = self.curve_tabs.currentWidget()
        if isinstance(preset, ProtectionCurvePreset) and isinstance(table, QtWidgets.QTableWidget):
            populate_curve_table(table, protection_curve_preset(preset))
            self.curve_error.clear()
        else:
            self.curve_error.setText(self.tr('Choose a preset.'))

    def remove_curve_point(self) -> None:
        """Remove the current curve point.

        :return: None.
        """
        table: QtWidgets.QWidget | None = self.curve_tabs.currentWidget()
        if isinstance(table, QtWidgets.QTableWidget) and table.currentRow() >= 0:
            table.removeRow(table.currentRow())
        else:
            pass

    def apply_curve(self) -> None:
        """Validate the edited curve before updating the fuse.

        :return: None.
        """
        try:
            curve: TimeCurrentCurve = read_curve(self.curve_table)
            clearing: TimeCurrentCurve = read_curve(self.clearing_table)
            validate_fuse_curves(curve, clearing)
        except ValueError as error:
            self.curve_error.setText(str(error))
        else:
            self.fuse.curve = curve
            self.fuse.clearing_curve = clearing
            self.curve_error.clear()
