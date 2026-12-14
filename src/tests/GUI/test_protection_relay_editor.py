# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""End-to-end editing and persistence of a protection relay curve."""

from pathlib import Path

import numpy as np
import pytest
from PySide6 import QtCore, QtGui, QtTest, QtWidgets
from PySide6.QtCharts import QLineSeries, QLogValueAxis, QScatterSeries, QValueAxis

from VeraGrid.Gui.DeviceEditors.protection_chart_view import ProtectionChartView
from VeraGrid.Gui.DeviceEditors.device_editor_factory import build_device_editor_dialog
from VeraGrid.Gui.DeviceEditors.RelayDeviceEditor.relay_device_editor import RelayDeviceEditor, CurveNumberDelegate
from VeraGrid.Gui.DeviceEditors.FuseDeviceEditor.fuse_device_editor import FuseDeviceEditor
from VeraGrid.Gui.DeviceEditors.ProtectionCoordination.protection_coordination_dialog import ProtectionCoordinationDialog
from VeraGrid.Gui.DeviceEditors.ProtectionCurve.protection_curve_dialog import ProtectionCurveDialog
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics_template import LineGraphicTemplateItem
from VeraGrid.Gui.dialog_lifecycle import delete_dialog_safely
from VeraGridEngine.Devices import (Bus, Line, Switch, MultiCircuit, OvercurrentRelayDevice, FuseDevice, RecloserDevice,
                                    ProtectionSequenceCase, ProtectionCoordinationPair,
                                    ProtectionDeviceGroup, ProtectionGroupMember,
                                    Generator, Battery)
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.enumerations import (DeviceType, ResultTypes, FaultType, SimulationTypes, ProtectionTimeMode,
                                         ProtectionCurvePreset, MethodShortCircuit, PhasesShortCircuit,
                                         DistanceCharacteristic, ProtectionResetMode, RecloseVoltageMode)
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver, PowerFlowOptions
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_options import ShortCircuitOptions
from VeraGridEngine.Devices.Events.short_cirtcuit_event import ShortCircuitEvent
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import (CoordinationPair,
                                                                                              ProtectionCoordinationDriver)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import (evaluate_fuse_fault,
                                                                                        evaluate_device_fault)
from VeraGridEngine.Simulations.ProtectionCoordination.recloser_sequence import (RecloserAction,
                                                                                 calculate_device_recloser_sequence)
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import current_curve_operating_time
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Session.session import SimulationSession
from VeraGridEngine.IO.veragrid.zip_interface import load_session_driver_objects
from VeraGridEngine.api import save_file


class _UnexpectedMessageCloser:
    """Capture unexpected modal errors so a GUI workflow test can fail cleanly."""

    __slots__ = ('timer', 'messages')

    def __init__(self) -> None:
        """Start monitoring modal message boxes.

        :return: None.
        """
        self.messages: list[str] = list()
        self.timer: QtCore.QTimer = QtCore.QTimer()
        self.timer.timeout.connect(self.close_message)
        self.timer.start(25)

    def close_message(self) -> None:
        """Record and close an unexpected application message box.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        if isinstance(dialog, QtWidgets.QMessageBox):
            self.messages.append(dialog.text())
            dialog.accept()
        else:
            pass


def close_protection_test_window(gui: VeraGridMainGUI) -> None:
    """Dispose completed worker threads and their GUI owner on the GUI thread.

    :param gui: Main window created by the test.
    :return: None.
    """
    for thread in gui.session.threads.values():
        assert thread.wait(10000)
        thread.deleteLater()
    gui.session.threads.clear()
    gui.circuit = MultiCircuit()
    gui.close()
    gui.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)


def test_crop_rejects_protected_bus_without_partial_deletion(qt_app: QtWidgets.QApplication) -> None:
    """Keep the whole circuit when a crop would remove a supervised bus.

    :param qt_app: Qt application fixture.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    supervision: Bus = grid.add_bus(Bus(name='supervision', Vnom=10.0))
    spare: Bus = grid.add_bus(Bus(name='spare', Vnom=10.0))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1)
    grid.add_line(line)
    recloser: RecloserDevice = RecloserDevice(device=line)
    recloser.voltage_reclose_bus = supervision
    grid.add_element(recloser)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    try:
        gui.circuit = grid
        gui.database_tab.setup_objects_tree()
        tree = gui.database_tab.ui.dataStructuresTreeView
        model = tree.model()
        bus_index: QtCore.QModelIndex = QtCore.QModelIndex()
        for group_row in range(model.rowCount()):
            group_index = model.index(group_row, 0)
            for device_row in range(model.rowCount(group_index)):
                candidate = model.index(device_row, 0, group_index)
                if candidate.data(QtCore.Qt.ItemDataRole.UserRole) == DeviceType.BusDevice:
                    bus_index = candidate
                else:
                    pass
        assert bus_index.isValid()
        tree.selectionModel().select(bus_index, QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)
        gui.database_tab.view_objects_data()
        table = gui.database_tab.ui.dataStructureTableView
        objects = gui.diagrams_tab.get_current_objects_model_view().get_objects_in_display_order()
        source_row: int = objects.index(source)
        table.selectionModel().select(table.model().index(source_row, 0),
                                      QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect
                                      | QtCore.QItemSelectionModel.SelectionFlag.Rows)
        target_row: int = objects.index(target)
        table.selectionModel().select(table.model().index(target_row, 0),
                                      QtCore.QItemSelectionModel.SelectionFlag.Select
                                      | QtCore.QItemSelectionModel.SelectionFlag.Rows)
        assert gui.database_tab.get_selected_table_buses()[0] == {source, target}
        gui.database_tab.crop_model_to_buses_selection()
        assert all(bus in grid.buses for bus in (source, target, supervision, spare))
        assert recloser.voltage_reclose_bus is supervision and line in grid.lines
    finally:
        close_protection_test_window(gui)


def test_relay_editor_curves_roundtrip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Edit both curves, reject invalid data atomically, and reload the project.

    :param qt_app: Qt application fixture.
    :param tmp_path: Temporary directory for the project.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_from: Bus = grid.add_bus(Bus(name='from', Vnom=20.0))
    bus_to: Bus = grid.add_bus(Bus(name='to', Vnom=20.0))
    line: Line = Line(bus_from=bus_from, bus_to=bus_to, name='feeder')
    grid.add_line(line)
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, name='feeder relay')
    grid.add_element(relay)
    dialog: QtWidgets.QDialog = build_device_editor_dialog(api_object=relay, circuit=grid)
    assert isinstance(dialog, RelayDeviceEditor)
    assert dialog.curve_selector.count() == 7
    assert dialog.curve_ui.curve_splitter.count() == 2
    enabled_row: int = dialog.properties_model.attributes.index('negative_enabled')
    pickup_row: int = dialog.properties_model.attributes.index('negative_pickup')
    limit_row: int = dialog.properties_model.attributes.index('negative_i2t')
    assert dialog.properties_model.setData(dialog.properties_model.index(enabled_row, 0), QtCore.Qt.CheckState.Checked,
                                           QtCore.Qt.ItemDataRole.CheckStateRole)
    assert dialog.properties_model.setData(dialog.properties_model.index(pickup_row, 0), 35.0,
                                           QtCore.Qt.ItemDataRole.EditRole)
    assert dialog.properties_model.setData(dialog.properties_model.index(limit_row, 0), 2.5,
                                           QtCore.Qt.ItemDataRole.EditRole)
    voltage_enabled_row: int = dialog.properties_model.attributes.index('undervoltage_enabled')
    voltage_pickup_row: int = dialog.properties_model.attributes.index('undervoltage_pickup')
    assert dialog.properties_model.setData(dialog.properties_model.index(voltage_enabled_row, 0),
                                           QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
    assert dialog.properties_model.setData(dialog.properties_model.index(voltage_pickup_row, 0), 0.85,
                                           QtCore.Qt.ItemDataRole.EditRole)
    reverse_row: int = dialog.properties_model.attributes.index('reverse_power_enabled')
    reverse_pickup_row: int = dialog.properties_model.attributes.index('reverse_power_pickup')
    assert dialog.properties_model.setData(dialog.properties_model.index(reverse_row, 0),
                                           QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
    assert dialog.properties_model.setData(dialog.properties_model.index(reverse_pickup_row, 0), 42.0,
                                           QtCore.Qt.ItemDataRole.EditRole)
    negative_voltage_row: int = dialog.properties_model.attributes.index('negative_voltage_enabled')
    negative_voltage_pickup_row: int = dialog.properties_model.attributes.index('negative_voltage_pickup')
    assert dialog.properties_model.setData(dialog.properties_model.index(negative_voltage_row, 0),
                                           QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
    assert dialog.properties_model.setData(dialog.properties_model.index(negative_voltage_pickup_row, 0), 0.04,
                                           QtCore.Qt.ItemDataRole.EditRole)
    directional_row: int = dialog.properties_model.attributes.index('directional_enabled')
    assert dialog.properties_model.setData(dialog.properties_model.index(directional_row, 0),
                                           QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
    distance_row: int = dialog.properties_model.attributes.index('distance_enabled')
    distance_reach_row: int = dialog.properties_model.attributes.index('distance_z1_magnitude')
    assert dialog.properties_model.setData(dialog.properties_model.index(distance_row, 0),
                                           QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
    assert dialog.properties_model.setData(dialog.properties_model.index(distance_reach_row, 0), 1.5,
                                           QtCore.Qt.ItemDataRole.EditRole)
    zone_row: int = dialog.properties_model.attributes.index('distance_zone2_enabled')
    zone_delay_row: int = dialog.properties_model.attributes.index('distance_zone2_delay')
    assert dialog.properties_model.setData(dialog.properties_model.index(zone_row, 0),
                                           QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
    assert dialog.properties_model.setData(dialog.properties_model.index(zone_delay_row, 0), 0.35,
                                           QtCore.Qt.ItemDataRole.EditRole)
    zone_shape_row: int = dialog.properties_model.attributes.index('distance_zone2_characteristic')
    assert dialog.properties_model.setData(dialog.properties_model.index(zone_shape_row, 0),
                                           DistanceCharacteristic.Mho, QtCore.Qt.ItemDataRole.EditRole)
    phase_mode_row: int = dialog.properties_model.attributes.index('phase_mode')
    assert dialog.properties_model.setData(dialog.properties_model.index(phase_mode_row, 0),
                                           ProtectionTimeMode.IEEEVery, QtCore.Qt.ItemDataRole.EditRole)
    reset_row: int = dialog.properties_model.attributes.index('phase_reset_mode')
    assert dialog.properties_model.setData(dialog.properties_model.index(reset_row, 0),
                                           ProtectionResetMode.Electromechanical, QtCore.Qt.ItemDataRole.EditRole)
    reset_time_row: int = dialog.properties_model.attributes.index('phase_reset_time')
    assert dialog.properties_model.setData(dialog.properties_model.index(reset_time_row, 0), 3.0,
                                           QtCore.Qt.ItemDataRole.EditRole)
    dialog.add_curve_point()
    dialog.phase_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1'))
    dialog.phase_table.setItem(0, 1, QtWidgets.QTableWidgetItem('2'))
    assert all(isinstance(axis, QLogValueAxis) for axis in dialog.curve_chart.axes())
    preview_lines = [series for series in dialog.curve_chart.series() if isinstance(series, QLineSeries)]
    assert preview_lines[0].at(0) == QtCore.QPointF(1.0, 2.0)
    assert not relay.phase_curve.to_list()
    dialog.curve_selector.setCurrentIndex(1)
    dialog.add_curve_point()
    dialog.ground_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1'))
    dialog.ground_table.setItem(0, 1, QtWidgets.QTableWidgetItem('-1'))
    assert not dialog.curve_chart.series()
    dialog.apply_curves()
    assert relay.phase_curve.to_list() == []
    assert dialog.curve_error.text()
    dialog.ground_table.setItem(0, 1, QtWidgets.QTableWidgetItem('3'))
    dialog.apply_curves()
    assert relay.phase_curve.to_list() == [[1.0, 2.0]]
    assert relay.ground_curve.to_list() == [[1.0, 3.0]]
    dialog.directional_inner_table.insertRow(0)
    dialog.directional_inner_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1.5'))
    dialog.directional_inner_table.setItem(0, 1, QtWidgets.QTableWidgetItem('0.4'))
    dialog.undervoltage_table.insertRow(0)
    dialog.undervoltage_table.setItem(0, 0, QtWidgets.QTableWidgetItem('0.8'))
    dialog.undervoltage_table.setItem(0, 1, QtWidgets.QTableWidgetItem('0.15'))
    dialog.curve_selector.setCurrentIndex(dialog.curve_selector.findText('Undervoltage'))
    assert all(isinstance(axis, QValueAxis) for axis in dialog.curve_chart.axes())
    voltage_steps = [series for series in dialog.curve_chart.series() if isinstance(series, QLineSeries)]
    assert len(voltage_steps) == 1
    assert voltage_steps[0].at(0) == QtCore.QPointF(0.0, 0.15)
    assert voltage_steps[0].at(1) == QtCore.QPointF(0.8, 0.15)
    assert not relay.undervoltage_curve.to_list()
    dialog.apply_curves()
    assert relay.undervoltage_curve.to_list() == [[0.8, 0.15]]
    dialog.phase_reset_table.insertRow(0)
    dialog.phase_reset_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1.0'))
    dialog.phase_reset_table.setItem(0, 1, QtWidgets.QTableWidgetItem('2.0'))
    dialog.apply_curves()
    assert dialog.curve_error.text() and not relay.phase_reset_curve.to_list()
    dialog.phase_reset_table.item(0, 0).setText('0.1')
    dialog.apply_curves()
    assert not dialog.curve_error.text() and relay.phase_reset_curve.to_list() == [[0.1, 2.0]]
    output: Path = tmp_path / 'relay.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    loaded: OvercurrentRelayDevice = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert loaded.device.idtag == line.idtag
    assert loaded.phase_curve.to_list() == [[1.0, 2.0]]
    assert loaded.phase_mode == ProtectionTimeMode.IEEEVery
    assert loaded.phase_reset_mode == ProtectionResetMode.Electromechanical
    assert loaded.phase_reset_time == pytest.approx(3.0)
    assert loaded.phase_reset_curve.to_list() == [[0.1, 2.0]]
    assert loaded.ground_curve.to_list() == [[1.0, 3.0]]
    assert loaded.negative_enabled and loaded.negative_pickup == pytest.approx(35.0)
    assert loaded.negative_i2t == pytest.approx(2.5)
    assert loaded.undervoltage_enabled and loaded.undervoltage_pickup == pytest.approx(0.85)
    assert loaded.undervoltage_curve.to_list() == [[0.8, 0.15]]
    assert loaded.reverse_power_enabled and loaded.reverse_power_pickup == pytest.approx(42.0)
    assert loaded.negative_voltage_enabled and loaded.negative_voltage_pickup == pytest.approx(0.04)
    assert loaded.directional_enabled and loaded.directional_inner_curve.to_list() == [[1.5, 0.4]]
    assert loaded.distance_enabled and loaded.distance_z1_magnitude == pytest.approx(1.5)
    assert loaded.distance_zone2_enabled and loaded.distance_zone2_delay == pytest.approx(0.35)
    assert loaded.distance_zone2_characteristic == DistanceCharacteristic.Mho
    dialog.close()


def test_curve_presets_drive_recloser_and_fuse_after_roundtrip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Select and edit presets, then run and reload an actual fault coordination study.

    :param qt_app: Qt application fixture.
    :param tmp_path: Output directory for the saved project.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    switch: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    switch.reducible = False
    grid.add_switch(switch)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, fault_type=FaultType.LG, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    flow.run()
    assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    phase_current: float = abs(fault.results.If0[1, 0] + fault.results.If1[1, 0] + fault.results.If2[1, 0])
    phase_current *= grid.Sbase * 1000.0 / (np.sqrt(3.0) * source.Vnom)
    recloser: RecloserDevice = RecloserDevice(device=switch, name='recloser')
    recloser.breaker = switch
    recloser.breaker_time = 0.02
    recloser.reclose_count = 1
    recloser.phase_mode = ProtectionTimeMode.Inverse
    recloser.phase_pickup = phase_current / 4.5
    fuse: FuseDevice = FuseDevice(device=switch, name='fuse', rated_current=phase_current / 4.0, delay=0.1)
    grid.add_element(recloser)
    grid.add_element(fuse)
    relay_editor = build_device_editor_dialog(api_object=recloser, circuit=grid)
    assert isinstance(relay_editor, RelayDeviceEditor)
    assert relay_editor.curve_selector.count() == 9
    for index in range(relay_editor.curve_stack.count()):
        table = relay_editor.curve_stack.widget(index)
        assert isinstance(table, QtWidgets.QTableWidget)
        assert isinstance(table.itemDelegate(), CurveNumberDelegate)
    relay_editor.load_preset()
    assert relay_editor.curve_error.text() and not recloser.phase_curve.to_list()
    relay_editor.preset_selector.setCurrentIndex(list(ProtectionCurvePreset).index(ProtectionCurvePreset.Fast) + 1)
    relay_editor.load_preset()
    assert relay_editor.phase_table.rowCount() == 5 and not recloser.phase_curve.to_list()
    relay_editor.curve_selector.setCurrentIndex(2)
    relay_editor.preset_selector.setCurrentIndex(list(ProtectionCurvePreset).index(ProtectionCurvePreset.Delayed) + 1)
    relay_editor.load_preset()
    relay_editor.apply_curves()
    assert not relay_editor.curve_error.text()
    assert current_curve_operating_time(recloser.phase_curve, 4.5) == pytest.approx(0.05)
    assert current_curve_operating_time(recloser.phase_delayed_curve, 4.5) == pytest.approx(0.2)
    assert not recloser.ground_curve.to_list() and not recloser.ground_delayed_curve.to_list()
    fuse_editor = build_device_editor_dialog(api_object=fuse, circuit=grid)
    assert isinstance(fuse_editor, FuseDeviceEditor)
    assert isinstance(fuse_editor.curve_table.itemDelegate(), CurveNumberDelegate)
    assert isinstance(fuse_editor.clearing_table.itemDelegate(), CurveNumberDelegate)
    fuse_editor.preset_selector.setCurrentIndex(list(ProtectionCurvePreset).index(ProtectionCurvePreset.FuseK) + 1)
    fuse_editor.load_preset()
    assert fuse_editor.curve_table.rowCount() == 6 and not fuse.curve.to_list()
    fuse_editor.curve_table.item(3, 1).setText('1.35')
    fuse_editor.apply_curve()
    assert not fuse_editor.curve_error.text()
    assert evaluate_fuse_fault(fault, fuse, 0).clearing_time == pytest.approx(1.45)
    assert evaluate_device_fault(fault, recloser, 0).clearing_time == pytest.approx(0.07)
    assert evaluate_device_fault(fault, recloser, 0, shot_index=1).clearing_time == pytest.approx(0.22)
    events = calculate_device_recloser_sequence(recloser, [phase_current, phase_current], [0.0, 0.0])
    assert [event.action for event in events] == [RecloserAction.OPEN, RecloserAction.CLOSE,
                                                  RecloserAction.OPEN, RecloserAction.LOCKOUT]
    assert [event.time for event in events] == pytest.approx([0.07, 0.57, 0.79, 0.79])
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault, [CoordinationPair(fuse, recloser, 0.3)])
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.coordination_results[0].margin == pytest.approx(0.05 - 1.45)
    assert study.coordination_results[0].coordinated is False
    chart: ProtectionCurveDialog = ProtectionCurveDialog(fuse, recloser, short_circuit=fault)
    assert any('recloser phase fast' in series.name() for series in chart.chart.series())
    output: Path = tmp_path / 'preset_curves.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    restored_recloser: RecloserDevice = restored.get_elements_by_type(DeviceType.RecloserDevice)[0]
    restored_fuse: FuseDevice = restored.get_elements_by_type(DeviceType.FuseDevice)[0]
    restored_flow: PowerFlowDriver = PowerFlowDriver(restored, options)
    restored_flow.run()
    restored_fault: ShortCircuitDriver = ShortCircuitDriver(restored, ShortCircuitOptions(), options,
                                                            restored_flow.results, None)
    restored_fault.run()
    assert not restored_fault.logger.has_errors(), str(restored_fault.logger)
    assert evaluate_fuse_fault(restored_fault, restored_fuse, 0).clearing_time == pytest.approx(1.45)
    assert evaluate_device_fault(restored_fault, restored_recloser, 0, shot_index=1).clearing_time == pytest.approx(0.22)
    fuse_editor.curve_tabs.setCurrentWidget(fuse_editor.clearing_table)
    for row in range(fuse_editor.curve_table.rowCount()):
        fuse_editor.add_curve_point()
        fuse_editor.clearing_table.setItem(row, 0, QtWidgets.QTableWidgetItem(
            fuse_editor.curve_table.item(row, 0).text()))
        fuse_editor.clearing_table.setItem(row, 1, QtWidgets.QTableWidgetItem(
            str(float(fuse_editor.curve_table.item(row, 1).text()) * 2.0)))
    first_melt: float = float(fuse_editor.curve_table.item(0, 1).text())
    fuse_editor.clearing_table.item(0, 1).setText(str(first_melt * 0.5))
    fuse_editor.apply_curve()
    assert fuse_editor.curve_error.text() and not fuse.clearing_curve.to_list()
    fuse_editor.clearing_table.item(0, 1).setText(str(first_melt * 2.0))
    fuse_editor.apply_curve()
    assert not fuse_editor.curve_error.text()
    assert evaluate_fuse_fault(fault, fuse, 0).clearing_time == pytest.approx(2.8)
    supervision_row: int = relay_editor.properties_model.attributes.index('voltage_reclose_enabled')
    bus_row: int = relay_editor.properties_model.attributes.index('voltage_reclose_bus')
    mode_row: int = relay_editor.properties_model.attributes.index('voltage_reclose_mode')
    assert relay_editor.properties_model.setData(relay_editor.properties_model.index(supervision_row, 0),
                                                QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
    assert relay_editor.properties_model.setData(relay_editor.properties_model.index(bus_row, 0), target,
                                                QtCore.Qt.ItemDataRole.EditRole)
    assert relay_editor.properties_model.setData(relay_editor.properties_model.index(mode_row, 0),
                                                RecloseVoltageMode.AllPhases, QtCore.Qt.ItemDataRole.EditRole)
    envelope_path: Path = tmp_path / 'fuse_envelope.veragrid'
    assert not FileSave(grid, str(envelope_path)).save().has_errors()
    envelope_grid: MultiCircuit = FileOpen(str(envelope_path)).open()
    envelope_fuse: FuseDevice = envelope_grid.get_elements_by_type(DeviceType.FuseDevice)[0]
    assert envelope_fuse.clearing_curve.to_list() == fuse.clearing_curve.to_list()
    envelope_recloser: RecloserDevice = envelope_grid.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert envelope_recloser.voltage_reclose_enabled
    assert envelope_recloser.voltage_reclose_bus.idtag == target.idtag
    assert envelope_recloser.voltage_reclose_mode == RecloseVoltageMode.AllPhases
    envelope_chart: ProtectionCurveDialog = ProtectionCurveDialog(fuse, recloser, short_circuit=fault)
    envelope_lines = [series for series in envelope_chart.chart.series() if isinstance(series, QLineSeries)]
    assert any('fuse primary clearing' in series.name() for series in envelope_lines)
    assert any('fuse minimum melting' in series.name() for series in envelope_lines)
    assert any('minimum melting' in marker.name() for _, marker in envelope_chart.fault_markers)
    delete_dialog_safely(envelope_chart)
    delete_dialog_safely(chart)
    delete_dialog_safely(fuse_editor)
    delete_dialog_safely(relay_editor)


def test_dialog_to_coordination_report(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Select a pair in the dialog and evaluate it against a solved fault.

    :param qt_app: Qt application fixture.
    :param tmp_path: Project output directory.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / 'data' / 'grids' / 'IEEE39_1W.gridcal'
    grid: MultiCircuit = FileOpen(str(path)).open()
    options: PowerFlowOptions = PowerFlowOptions()
    power_flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    power_flow.run()
    grid.add_short_circuit_event(ShortCircuitEvent(name='fault one', device=grid.buses[16], fault_type=FaultType.LLLG))
    grid.add_short_circuit_event(ShortCircuitEvent(name='fault two', device=grid.buses[17], fault_type=FaultType.LLLG))
    short_circuit: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                          power_flow.results, None)
    short_circuit.run()
    assert not short_circuit.logger.has_errors(), str(short_circuit.logger)
    branch: Line = grid.lines[0]
    primary: FuseDevice = FuseDevice(device=branch, name='primary', rated_current=0.01)
    primary.curve.parse([[1.0, 0.2], [2.0, 0.2]])
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=branch, name='backup',
                                                             phase_pickup=0.01, phase_delay=0.7)
    grid.add_element(primary)
    grid.add_element(backup)
    dialogue: ProtectionCoordinationDialog = ProtectionCoordinationDialog([primary, backup], short_circuit=short_circuit)
    dialogue.margin.setValue(0.3)
    dialogue.add_pair()
    dialogue.pair_list.setCurrentRow(0)
    dialogue.plot_pair()
    assert len(dialogue.curve_dialogs) == 1
    curve_dialog: ProtectionCurveDialog = dialogue.curve_dialogs[0]
    line_series = [series for series in curve_dialog.chart.series() if isinstance(series, QLineSeries)]
    markers = [series for series in curve_dialog.chart.series() if isinstance(series, QScatterSeries)]
    assert len(line_series) == 2
    assert len(markers) == 8
    assert curve_dialog.current_axis.base() == 10.0
    assert curve_dialog.time_axis.base() == 10.0
    assert all(series.count() > 10 for series in line_series)
    primary_points: np.ndarray = np.array([(point.x(), point.y()) for point in line_series[0].points()])
    backup_points: np.ndarray = np.array([(point.x(), point.y()) for point in line_series[1].points()])
    assert np.any(np.isclose(primary_points[:, 0], 0.01) & np.isclose(primary_points[:, 1], 0.2))
    assert np.any(np.isclose(backup_points[:, 0], 0.01) & np.isclose(backup_points[:, 1], 0.7))
    curve_dialog.fault_filter.setCurrentIndex(1)
    assert [marker.isVisible() for marker in markers] == [True, True, True, False, False, False, True, False]
    curve_dialog.fault_filter.setCurrentIndex(0)
    assert all(marker.isVisible() for marker in markers)
    resistance: float = branch.R
    branch.R = resistance + 0.01
    dialogue.plot_pair()
    assert len(dialogue.curve_dialogs) == 1
    assert 'snapshot changed' in dialogue.message.text().lower()
    branch.R = resistance
    dialogue.accept_pairs()
    assert dialogue.result() == QtWidgets.QDialog.DialogCode.Accepted
    study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(short_circuit, dialogue.pairs)
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    report = study.results.mdl(ResultTypes.ProtectionCoordinationReport)
    assert report.data.shape == (2, 10)
    assert report.data[0, 8] == 1.0
    fuse_report = study.results.mdl(ResultTypes.ProtectionFusePhaseReport)
    assert fuse_report.data.shape == (2, 9)
    assert np.allclose(fuse_report.data[0, [1, 4, 7]], [0.2, 0.2, 0.2])
    for phase, marker in enumerate(markers[:3]):
        assert marker.points()[0].x() == pytest.approx(fuse_report.data[0, 3 * phase])
        assert marker.points()[0].y() == pytest.approx(fuse_report.data[0, 3 * phase + 2])
    assert markers[6].points()[0].x() == pytest.approx(report.data[0, 2])
    assert markers[6].points()[0].y() == pytest.approx(report.data[0, 5])
    output: Path = tmp_path / 'protection_results.veragrid'
    save_file(grid, str(output), drivers_to_save=[power_flow.get_save_data(), short_circuit.get_save_data(),
                                                   study.get_save_data()])
    stored = load_session_driver_objects(file_name_zip=str(output), session_name=study.name,
                                         study_name=study.tpe.value)
    session: SimulationSession = SimulationSession()
    power_data = load_session_driver_objects(file_name_zip=str(output), session_name=power_flow.name,
                                             study_name=power_flow.tpe.value)
    power_logger = session.register_driver_from_disk_data(grid=grid, study_name=power_flow.tpe.value,
                                                          data_dict=power_data)
    assert not power_logger.has_errors(), [(entry.device_property, entry.value, entry.expected_value)
                                            for entry in power_logger.entries]
    restored_power = session.get_results(SimulationTypes.PowerFlow_run)
    assert restored_power.snapshot_signature.tolist() == power_flow.results.snapshot_signature.tolist()
    rebuilt_fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, restored_power, None)
    rebuilt_fault.run()
    assert not rebuilt_fault.logger.has_errors(), str(rebuilt_fault.logger)
    assert evaluate_fuse_fault(rebuilt_fault, primary, 0).clearing_time == pytest.approx(0.2)
    fault_data = load_session_driver_objects(file_name_zip=str(output), session_name=short_circuit.name,
                                              study_name=short_circuit.tpe.value)
    fault_logger = session.register_driver_from_disk_data(grid=grid, study_name=short_circuit.tpe.value,
                                                           data_dict=fault_data)
    assert not fault_logger.has_errors(), [(entry.device_property, entry.value, entry.expected_value)
                                           for entry in fault_logger.entries]
    restored_fault = session.get_results(SimulationTypes.ShortCircuit_run)
    assert restored_fault.snapshot_signature.tolist() == short_circuit.results.snapshot_signature.tolist()
    assert restored_fault.sequence_prefault_signature.tolist() == short_circuit.results.sequence_prefault_signature.tolist()
    assert restored_fault.fault_solved.tolist() == short_circuit.results.fault_solved.tolist()
    restored_driver = session.get_driver(SimulationTypes.ShortCircuit_run)
    assert isinstance(restored_driver, ShortCircuitDriver)
    assert evaluate_fuse_fault(restored_driver, primary, 0).clearing_time == pytest.approx(0.2)
    logger = session.register_driver_from_disk_data(grid=grid, study_name=study.tpe.value, data_dict=stored)
    assert not logger.has_errors(), str(logger)
    loaded = session.get_driver(SimulationTypes.ProtectionCoordination_run)
    assert isinstance(loaded, ProtectionCoordinationDriver)
    assert loaded.results.grading_version.tolist() == [3]
    loaded_report = loaded.results.mdl(ResultTypes.ProtectionCoordinationReport)
    assert loaded_report.data.shape == report.data.shape
    assert loaded_report.data[0, 6] == report.data[0, 6]
    assert loaded_report.index_c.tolist() == report.index_c.tolist()
    loaded_fuse_report = loaded.results.mdl(ResultTypes.ProtectionFusePhaseReport)
    assert np.allclose(loaded_fuse_report.data, fuse_report.data, equal_nan=True)
    assert loaded_fuse_report.index_c.tolist() == fuse_report.index_c.tolist()
    negative_report = study.results.mdl(ResultTypes.ProtectionNegativeSequenceReport)
    loaded_negative = loaded.results.mdl(ResultTypes.ProtectionNegativeSequenceReport)
    assert np.allclose(loaded_negative.data, negative_report.data, equal_nan=True)
    assert loaded_negative.index_c.tolist() == negative_report.index_c.tolist()
    pickup = study.results.mdl(ResultTypes.ProtectionSensitivityReport)
    loaded_pickup = loaded.results.mdl(ResultTypes.ProtectionSensitivityReport)
    assert loaded_pickup.data.tolist() == pickup.data.tolist()
    assert loaded_pickup.index_c.tolist() == pickup.index_c.tolist()
    legacy_data = stored.copy()
    assert legacy_data.pop('grading_version', None) is not None
    legacy_session: SimulationSession = SimulationSession()
    legacy_logger = legacy_session.register_driver_from_disk_data(grid=grid, study_name=study.tpe.value,
                                                                   data_dict=legacy_data)
    assert not legacy_logger.has_errors(), str(legacy_logger)
    legacy = legacy_session.get_driver(SimulationTypes.ProtectionCoordination_run)
    assert isinstance(legacy, ProtectionCoordinationDriver)
    legacy_report = legacy.results.mdl(ResultTypes.ProtectionCoordinationReport)
    assert 'rerun the study' in legacy_report.title
    assert np.all(legacy_report.data[:, [4, 6, 8]] == 0.0)
    legacy_pickup = legacy.results.mdl(ResultTypes.ProtectionSensitivityReport)
    assert legacy_pickup.data[:, 0].tolist() == [0.0, 0.0]
    assert legacy_pickup.data[:, 1].tolist() == pickup.data[:, 1].tolist()
    previous_data = stored.copy()
    previous_data['grading_version'] = np.array([2], dtype=int)
    previous_session: SimulationSession = SimulationSession()
    previous_logger = previous_session.register_driver_from_disk_data(grid=grid, study_name=study.tpe.value,
                                                                       data_dict=previous_data)
    assert not previous_logger.has_errors(), str(previous_logger)
    previous = previous_session.get_driver(SimulationTypes.ProtectionCoordination_run)
    assert isinstance(previous, ProtectionCoordinationDriver)
    previous_report = previous.results.mdl(ResultTypes.ProtectionCoordinationReport)
    assert 'rerun the study' in previous_report.title
    assert np.all(previous_report.data[:, [4, 6, 8]] == 0.0)
    other_fuse: FuseDevice = FuseDevice(device=branch, name='second fuse', rated_current=0.01)
    other_fuse.curve.parse([[1.0, 0.6], [2.0, 0.6]])
    grid.add_element(other_fuse)
    phase_dialog: ProtectionCoordinationDialog = ProtectionCoordinationDialog([primary, other_fuse])
    phase_dialog.add_pair()
    phase_study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(short_circuit, phase_dialog.pairs)
    phase_study.run()
    assert not phase_study.logger.has_errors(), str(phase_study.logger)
    phase_report = phase_study.results.mdl(ResultTypes.ProtectionFusePairReport)
    assert phase_report.data.shape == (6, 8)
    phase_output: Path = tmp_path / 'fuse_pair_results.veragrid'
    save_file(grid, str(phase_output), drivers_to_save=[phase_study.get_save_data()])
    phase_data = load_session_driver_objects(file_name_zip=str(phase_output), session_name=phase_study.name,
                                              study_name=phase_study.tpe.value)
    phase_session: SimulationSession = SimulationSession()
    phase_logger = phase_session.register_driver_from_disk_data(grid=grid, study_name=phase_study.tpe.value,
                                                                 data_dict=phase_data)
    assert not phase_logger.has_errors(), str(phase_logger)
    loaded_phase = phase_session.get_driver(SimulationTypes.ProtectionCoordination_run)
    assert isinstance(loaded_phase, ProtectionCoordinationDriver)
    restored_phase = loaded_phase.results.mdl(ResultTypes.ProtectionFusePairReport)
    assert np.allclose(restored_phase.data, phase_report.data, equal_nan=True)
    assert restored_phase.index_c.tolist() == phase_report.index_c.tolist()
    delete_dialog_safely(phase_dialog)
    delete_dialog_safely(dialogue)
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)


def test_main_window_runs_fuse_pole_sequence(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Run a phase fault and observe a single fuse pole opening through the UI.

    :param qt_app: Qt application fixture.
    :param tmp_path: Output directory for saved study data.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_battery(source, Battery(active=False))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    switch: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    switch.reducible = False
    grid.add_switch(switch)
    backup_switch: Switch = Switch(bus_from=source, bus_to=target, r=0.04, x=0.4)
    backup_switch.reducible = False
    grid.add_switch(backup_switch)
    fuse: FuseDevice = FuseDevice(device=switch, breaker=switch, rated_current=1.0, delay=0.05)
    fuse.curve.parse([[1.0, 0.2]])
    grid.add_element(fuse)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=backup_switch, breaker=backup_switch,
                                                             phase_pickup=1e9, name='backup relay')
    grid.add_element(backup)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, method=MethodShortCircuit.phases,
                                                   fault_type=FaultType.LG, phases=PhasesShortCircuit.a,
                                                   r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver3Ph = PowerFlowDriver3Ph(grid, options)
    flow.run()
    assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, flow.results)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    output: Path = tmp_path / 'phase_prefault.veragrid'
    save_file(grid, str(output), drivers_to_save=[flow.get_save_data(), fault.get_save_data()])
    session: SimulationSession = SimulationSession()
    saved_flow = load_session_driver_objects(file_name_zip=str(output), session_name=flow.name,
                                               study_name=flow.tpe.value)
    logger = session.register_driver_from_disk_data(grid, flow.tpe.value, saved_flow)
    assert not logger.has_errors(), [(entry.device_property, entry.value, entry.expected_value) for entry in logger.entries]
    restored_flow = session.get_results(SimulationTypes.PowerFlow3ph_run)
    assert restored_flow.snapshot_signature.tolist() == flow.results.snapshot_signature.tolist()
    restored_fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, None, restored_flow)
    restored_fault.run()
    assert not restored_fault.logger.has_errors(), str(restored_fault.logger)
    assert evaluate_fuse_fault(restored_fault, fuse, 0).clearing_time == pytest.approx(0.25)
    saved_fault = load_session_driver_objects(file_name_zip=str(output), session_name=fault.name,
                                              study_name=fault.tpe.value)
    logger = session.register_driver_from_disk_data(grid, fault.tpe.value, saved_fault)
    assert not logger.has_errors(), str(logger)
    loaded_fault = session.get_driver(SimulationTypes.ShortCircuit_run)
    assert isinstance(loaded_fault, ShortCircuitDriver)
    assert loaded_fault.results.fault_solved.tolist() == [1]
    assert evaluate_fuse_fault(loaded_fault, fuse, 0).clearing_time == pytest.approx(0.25)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    try:
        gui.circuit = grid
        gui.session.register(fault)
        case: ProtectionSequenceCase = ProtectionSequenceCase(name='Fuse permanent', fault=grid.short_circuit_event[0])
        grid.add_element(case)
        gui.protection_sequence_action.trigger()
        for attempt in range(2000):
            QtTest.QTest.qWait(25)
            sequence = gui.session.get_driver(SimulationTypes.ProtectionSequence_run)
            if (sequence is not None and SimulationTypes.ProtectionSequence_run in gui.available_results_dict
                    and not gui.session.is_this_running(SimulationTypes.ProtectionSequence_run)):
                break
            else:
                pass
        assert isinstance(sequence, ProtectionSequenceDriver)
        assert not gui.session.is_this_running(SimulationTypes.ProtectionSequence_run)
        report = sequence.results.mdl(ResultTypes.ProtectionSequenceReport)
        assert report.data[:, 0].tolist() == [0.25]
        assert 'fuse phase A open' in report.index_c[0]
        final_switches = sequence.results.mdl(ResultTypes.ProtectionSequenceSwitchStates)
        assert final_switches.data.tolist() == [[0.0, 1.0, 1.0], [1.0, 1.0, 1.0]]
        schematic: SchematicWidget = gui.diagrams_tab.add_complete_bus_branch_diagram_now('Protection sequence')
        schematic.grid_colour_function(SimulationTypes.ProtectionSequence_run, None)
        fuse_graphic = schematic.graphics_manager.query(switch)
        backup_graphic = schematic.graphics_manager.query(backup_switch)
        assert isinstance(fuse_graphic, LineGraphicTemplateItem)
        assert isinstance(backup_graphic, LineGraphicTemplateItem)
        assert fuse_graphic._route_item.pen().color().name() == '#d07700'
        assert fuse_graphic._route_item.pen().style() == QtCore.Qt.PenStyle.DashLine
        assert 'A open, B closed, C closed' in fuse_graphic.toolTip()
        assert backup_graphic._route_item.pen().color().name() == '#16833d'
        assert switch.phase_a_closed and switch.phase_b_closed and switch.phase_c_closed
        case.temporary_fault = True
        case.clearing_time = 0.1
        gui.protection_sequence_action.trigger()
        for attempt in range(2000):
            QtTest.QTest.qWait(25)
            temporary = gui.session.get_driver(SimulationTypes.ProtectionSequence_run)
            if (temporary is not None and temporary is not sequence
                    and not gui.session.is_this_running(SimulationTypes.ProtectionSequence_run)):
                break
            else:
                pass
        assert isinstance(temporary, ProtectionSequenceDriver)
        assert temporary.results.case_status.tolist() == ['success']
        temporary_report = temporary.results.mdl(ResultTypes.ProtectionSequenceReport)
        assert temporary_report.data[:, 0].tolist() == [0.1]
        assert 'fault clears' in temporary_report.index_c[0]
        assert temporary.results.mdl(ResultTypes.ProtectionSequenceFinalState).data.tolist() == [[1.0, 0.0, 0.0]]
    finally:
        close_protection_test_window(gui)


def test_later_trip_targets_survive_study_roundtrip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Save and restore the targets which operate while a breaker opens.

    :param qt_app: Qt application fixture.
    :param tmp_path: Output directory for saved study data.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='fault', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                       r0=0.01, x0=0.1, r2=0.01, x2=0.1))
    breaker: Switch = Switch(bus_from=source, bus_to=target, r=0.02, x=0.2)
    breaker.reducible = False
    grid.add_switch(breaker)
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=breaker, breaker=breaker, phase_pickup=1.0,
                                                            phase_delay=0.15, ground_enabled=True,
                                                            ground_pickup=1.0, ground_delay=0.18, breaker_time=0.1)
    relay.negative_enabled = True
    relay.negative_pickup = 1.0
    relay.negative_delay = 0.1
    grid.add_element(relay)
    grid.add_short_circuit_event(ShortCircuitEvent(device=target, fault_type=FaultType.LG, r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    flow.run()
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault, [relay], 0)
    sequence.run()
    report = sequence.results.mdl(ResultTypes.ProtectionSequenceReport)
    assert report.data[:, 0].tolist() == pytest.approx([0.1, 0.15, 0.18, 0.2])
    assert 'negative sequence (46)' in report.index_c[0]
    assert 'target' in report.index_c[1] and 'phase time' in report.index_c[1]
    assert 'target' in report.index_c[2] and 'ground time' in report.index_c[2]
    output: Path = tmp_path / 'later_targets.veragrid'
    save_file(grid, str(output), drivers_to_save=[sequence.get_save_data()])
    data = load_session_driver_objects(file_name_zip=str(output), session_name=sequence.name,
                                       study_name=sequence.tpe.value)
    session: SimulationSession = SimulationSession()
    logger = session.register_driver_from_disk_data(grid, sequence.tpe.value, data)
    assert not logger.has_errors(), str(logger)
    loaded = session.get_driver(SimulationTypes.ProtectionSequence_run)
    assert isinstance(loaded, ProtectionSequenceDriver)
    restored = loaded.results.mdl(ResultTypes.ProtectionSequenceReport)
    assert restored.index_c.tolist() == report.index_c.tolist()
    assert restored.data[:, 0].tolist() == pytest.approx(report.data[:, 0].tolist())
    assert loaded.results.switch_idtags.tolist() == [breaker.idtag]
    assert loaded.results.case_status.tolist() == ['legacy']
    assert loaded.results.case_names.tolist() == ['Legacy sequence']


def test_main_window_runs_coordination(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Launch coordination from the actual menu and inspect its registered results.

    :param qt_app: Qt application fixture.
    :param tmp_path: Project output directory.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / 'data' / 'grids' / 'IEEE39_1W.gridcal'
    grid: MultiCircuit = FileOpen(str(path)).open()
    breaker: Switch = Switch(name='breaker', bus_from=grid.buses[0], bus_to=grid.buses[1])
    grid.add_switch(breaker)
    options: PowerFlowOptions = PowerFlowOptions()
    power_flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    power_flow.run()
    grid.add_short_circuit_event(ShortCircuitEvent(device=grid.buses[16], fault_type=FaultType.LLLG))
    short_circuit: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options,
                                                          power_flow.results, None)
    short_circuit.run()
    assert not short_circuit.logger.has_errors(), str(short_circuit.logger)
    index: int = int(np.argmax(np.abs(short_circuit.results.If1[:, 0])))
    branch = grid.get_branches(add_hvdc=False, add_vsc=False, add_switch=True)[index]
    grid.add_element(OvercurrentRelayDevice(device=branch, name='primary', phase_pickup=0.01, phase_delay=0.2,
                                            breaker=breaker, breaker_time=0.05))
    grid.add_element(OvercurrentRelayDevice(device=branch, name='backup', phase_pickup=0.01, phase_delay=0.7,
                                            breaker=breaker, breaker_time=0.05))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    try:
        gui.circuit = grid
        gui.session.register(short_circuit)
        gui.database_tab.setup_objects_tree()
        tree = gui.database_tab.ui.dataStructuresTreeView
        tree_model = tree.model()
        pair_index: QtCore.QModelIndex = QtCore.QModelIndex()
        for group_row in range(tree_model.rowCount()):
            group_index: QtCore.QModelIndex = tree_model.index(group_row, 0)
            for device_row in range(tree_model.rowCount(group_index)):
                candidate: QtCore.QModelIndex = tree_model.index(device_row, 0, group_index)
                if candidate.data(QtCore.Qt.ItemDataRole.UserRole) == DeviceType.ProtectionCoordinationPairDevice:
                    pair_index = candidate
                else:
                    pass
        assert pair_index.isValid()
        tree.selectionModel().select(pair_index, QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)
        gui.database_tab.view_objects_data()
        assert gui.database_tab.ui.dataStructureTableView.model().rowCount() == 0
        assert gui.protection_coordination_action in gui.ui.menuSimulations.actions()
        short_circuit_menu = gui.short_circuit_menu_button.menu()
        assert short_circuit_menu is not None
        assert short_circuit_menu.actions() == [gui.ui.actionShort_Circuit, gui.protection_coordination_action,
                                                 gui.protection_sequence_action]
        assert gui.short_circuit_menu_button.popupMode() == QtWidgets.QToolButton.ToolButtonPopupMode.MenuButtonPopup
        assert not gui.protection_coordination_action.icon().isNull()
        relays = grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
        grid.add_element(ProtectionCoordinationPair(name='primary → backup', primary=relays[0], backup=relays[1]))
        gui.database_tab.view_objects_data()
        gui.protection_coordination_action.trigger()
        for attempt in range(2000):
            QtTest.QTest.qWait(25)
            driver = gui.session.get_driver(SimulationTypes.ProtectionCoordination_run)
            if (driver is not None
                    and SimulationTypes.ProtectionCoordination_run in gui.available_results_dict
                    and driver.results.mdl(ResultTypes.ProtectionCoordinationReport).data.shape == (1, 10)
                    and not gui.session.is_this_running(SimulationTypes.ProtectionCoordination_run)):
                break
            else:
                pass
        assert isinstance(driver, ProtectionCoordinationDriver)
        assert not driver.logger.has_errors(), str(driver.logger)
        assert driver.results.mdl(ResultTypes.ProtectionCoordinationReport).data.shape == (1, 10)
        assert gui.database_tab.ui.dataStructureTableView.model().rowCount() == 1
        assert len(grid.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)) == 1
        output: Path = tmp_path / 'coordination.veragrid'
        assert not FileSave(grid, str(output)).save().has_errors()
        restored: MultiCircuit = FileOpen(str(output)).open()
        restored_relays = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
        reopened: ProtectionCoordinationDialog = ProtectionCoordinationDialog(restored_relays, circuit=restored)
        assert len(reopened.pairs) == 1
        assert reopened.pairs[0].primary.name == 'primary'
        assert reopened.pairs[0].backup.name == 'backup'
        saved_pair = restored.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)[0]
        saved_id: str = saved_pair.idtag
        reopened.pair_list.setCurrentRow(0)
        reopened.margin.setValue(0.45)
        reopened.update_pair()
        reopened.reject()
        assert saved_pair.minimum_margin == pytest.approx(0.3)
        reopened = ProtectionCoordinationDialog(restored_relays, circuit=restored)
        reopened.pair_list.setCurrentRow(0)
        reopened.primary.setCurrentIndex(1)
        reopened.backup.setCurrentIndex(0)
        reopened.margin.setValue(0.45)
        reopened.update_pair()
        assert saved_pair.minimum_margin == pytest.approx(0.3)
        reopened.accept_pairs()
        assert saved_pair.idtag == saved_id
        assert saved_pair.minimum_margin == pytest.approx(0.45)
        assert saved_pair.primary.name == 'backup' and saved_pair.backup.name == 'primary'
        assert saved_pair.name == 'backup → primary'
        updated_path: Path = tmp_path / 'updated_coordination.veragrid'
        assert not FileSave(restored, str(updated_path)).save().has_errors()
        updated: MultiCircuit = FileOpen(str(updated_path)).open()
        updated_pair = updated.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)[0]
        assert updated_pair.idtag == saved_id and updated_pair.minimum_margin == pytest.approx(0.45)
        assert updated_pair.primary.name == 'backup' and updated_pair.backup.name == 'primary'
        assert updated_pair.name == 'backup → primary'
        updated_dialog: ProtectionCoordinationDialog = ProtectionCoordinationDialog(
            updated.get_elements_by_type(DeviceType.OvercurrentRelayDevice), circuit=updated)
        updated_flow: PowerFlowDriver = PowerFlowDriver(updated, options)
        updated_flow.run()
        updated_fault: ShortCircuitDriver = ShortCircuitDriver(updated, ShortCircuitOptions(), options,
                                                               updated_flow.results, None)
        updated_fault.run()
        assert not updated_fault.logger.has_errors(), str(updated_fault.logger)
        updated_study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(updated_fault, updated_dialog.pairs)
        updated_study.run()
        assert not updated_study.logger.has_errors(), str(updated_study.logger)
        updated_report = updated_study.results.mdl(ResultTypes.ProtectionCoordinationReport)
        assert updated_report.data[0, 7] == pytest.approx(0.45)
        assert 'backup | primary' in updated_report.index_c[0]
        updated_dialog.close()
        unexpected: _UnexpectedMessageCloser = _UnexpectedMessageCloser()
        grid.add_element(ProtectionSequenceCase(name='Sequence', fault=grid.short_circuit_event[0]))
        gui.protection_sequence_action.trigger()
        for attempt in range(2000):
            QtTest.QTest.qWait(25)
            sequence = gui.session.get_driver(SimulationTypes.ProtectionSequence_run)
            if (sequence is not None and SimulationTypes.ProtectionSequence_run in gui.available_results_dict
                    and not gui.session.is_this_running(SimulationTypes.ProtectionSequence_run)):
                break
            else:
                pass
        assert isinstance(sequence, ProtectionSequenceDriver)
        assert not gui.session.is_this_running(SimulationTypes.ProtectionSequence_run)
        unexpected.timer.stop()
        assert not unexpected.messages, unexpected.messages
        assert SimulationTypes.ProtectionSequence_run in gui.available_results_dict
        trace = sequence.results.mdl(ResultTypes.ProtectionSequenceReport)
        assert trace.data[:, 0].tolist() == [0.2, 0.25]
        assert 'phase time' in trace.index_c[0]
        final_state = sequence.results.mdl(ResultTypes.ProtectionSequenceFinalState)
        assert final_state.data.tolist() == [[1.0, 1.0, 1.0]]
        assert ResultTypes.ProtectionSequenceFinalState in sequence.results.available_results[ResultTypes.SystemResults]
        assert breaker.active
        trace_path: Path = tmp_path / 'sequence.veragrid'
        save_file(grid, str(trace_path), drivers_to_save=[sequence.get_save_data()])
        data = load_session_driver_objects(file_name_zip=str(trace_path), session_name=sequence.name,
                                           study_name=sequence.tpe.value)
        restored_session: SimulationSession = SimulationSession()
        logger = restored_session.register_driver_from_disk_data(grid, sequence.tpe.value, data)
        assert not logger.has_errors(), str(logger)
        loaded_sequence = restored_session.get_driver(SimulationTypes.ProtectionSequence_run)
        assert isinstance(loaded_sequence, ProtectionSequenceDriver)
        assert loaded_sequence.results.mdl(ResultTypes.ProtectionSequenceReport).data[:, 0].tolist() == [0.2, 0.25]
        assert loaded_sequence.results.mdl(ResultTypes.ProtectionSequenceReport).index_c.tolist() == trace.index_c.tolist()
        assert loaded_sequence.results.mdl(ResultTypes.ProtectionSequenceFinalState).data.tolist() == [[1.0, 1.0, 1.0]]
        assert loaded_sequence.results.mdl(ResultTypes.ProtectionSequenceSwitchStates).data.tolist() == [[0.0, 0.0, 0.0]]
        assert loaded_sequence.results.switch_idtags.tolist() == [breaker.idtag]
    finally:
        close_protection_test_window(gui)


def test_voltage_curve_dialog_with_fault_markers(qt_app: QtWidgets.QApplication) -> None:
    """Plot stepped voltage relays and their actual solved-fault operating points.

    :param qt_app: Qt application fixture.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    grid.add_generator(source, Generator(r0=0.01, x0=0.2, r1=0.01, x1=0.2, r2=0.01, x2=0.2))
    line: Line = Line(bus_from=source, bus_to=target, r=0.01, x=0.1,
                      r0=0.01, x0=0.1, r2=0.01, x2=0.1)
    grid.add_line(line)
    grid.add_short_circuit_event(ShortCircuitEvent(name='target fault', device=target, fault_type=FaultType.LG,
                                                   r_fault=0.05))
    grid.add_short_circuit_event(ShortCircuitEvent(name='source fault', device=source, fault_type=FaultType.LG,
                                                   r_fault=0.05))
    options: PowerFlowOptions = PowerFlowOptions(control_q=False)
    flow: PowerFlowDriver = PowerFlowDriver(grid, options)
    flow.run()
    assert flow.results.converged
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), options, flow.results, None)
    fault.run()
    assert not fault.logger.has_errors(), str(fault.logger)
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_enabled=False, breaker_time=0.05)
    primary.terminal_to = True
    primary.undervoltage_enabled = True
    primary.negative_voltage_enabled = True
    primary.negative_voltage_pickup = 0.001
    primary.negative_voltage_delay = 0.2
    primary.undervoltage_curve.parse([[0.2, 0.1], [1.2, 0.3]])
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, phase_enabled=False, name='backup')
    backup.overvoltage_enabled = True
    backup.negative_voltage_enabled = True
    backup.negative_voltage_pickup = 0.002
    backup.negative_voltage_delay = 0.6
    backup.overvoltage_curve.parse([[0.1, 0.8], [1.1, 0.4]])
    dialogue: ProtectionCoordinationDialog = ProtectionCoordinationDialog([primary, backup], short_circuit=fault)
    dialogue.add_pair()
    dialogue.pair_list.setCurrentRow(0)
    dialogue.plot_voltage_pair()
    assert len(dialogue.voltage_curve_dialogs) == 1, dialogue.message.text()
    chart = dialogue.voltage_curve_dialogs[0]
    lines = [series for series in chart.chart.series() if isinstance(series, QLineSeries)]
    markers = [series for series in chart.chart.series() if isinstance(series, QScatterSeries)]
    assert len(lines) == 2 and len(markers) == 4
    assert np.allclose([(point.x(), point.y()) for point in lines[0].points()],
                       [(0.0, 0.15), (0.2, 0.15), (0.2, 0.35), (1.2, 0.35)])
    primary_result = evaluate_device_fault(fault, primary, 0)
    assert markers[0].points()[0].x() == pytest.approx(primary_result.minimum_voltage_pu)
    assert markers[0].points()[0].y() == pytest.approx(primary_result.undervoltage_time + 0.05)
    assert chart.negative_chart is not None
    negative_lines = [series for series in chart.negative_chart.series() if isinstance(series, QLineSeries)]
    negative_markers = [series for series in chart.negative_chart.series() if isinstance(series, QScatterSeries)]
    assert len(negative_lines) == 2 and len(negative_markers) == 4
    assert negative_lines[0].points()[0].x() == pytest.approx(0.001)
    assert negative_lines[0].points()[0].y() == pytest.approx(0.25)
    assert negative_markers[0].points()[0].x() == pytest.approx(primary_result.negative_voltage_pu)
    assert negative_markers[0].points()[0].y() == pytest.approx(primary_result.negative_voltage_time + 0.05)
    chart.fault_filter.setCurrentIndex(1)
    assert [marker.isVisible() for marker in markers] == [True, False, True, False]
    assert [marker.isVisible() for marker in negative_markers] == [True, False, True, False]
    primary.undervoltage_enabled = False
    backup.overvoltage_enabled = False
    dialogue.plot_voltage_pair()
    assert len(dialogue.voltage_curve_dialogs) == 2, dialogue.message.text()
    assert dialogue.voltage_curve_dialogs[1].negative_chart is not None
    primary.directional_enabled = True
    primary.directional_low_current = 1.0
    primary.directional_high_current = 30.0
    primary.directional_magnitude = 70.0
    primary.directional_delay = 0.2
    backup.directional_enabled = True
    backup.directional_low_current = 1.0
    dialogue.plot_directional_pair()
    assert len(dialogue.directional_dialogs) == 1, dialogue.message.text()
    directional = dialogue.directional_dialogs[0]
    assert len(directional.charts) == 2
    primary_chart = directional.charts[0]
    directional_lines = [series for series in primary_chart.series() if isinstance(series, QLineSeries)]
    directional_markers = [series for series in primary_chart.series() if isinstance(series, QScatterSeries)]
    assert len(directional_lines) == 3 and len(directional_markers) == 6
    assert directional_lines[0].points()[0].x() == pytest.approx(-1.0)
    assert directional_lines[1].points()[0].x() == pytest.approx(-30.0)
    assert directional_lines[2].points()[0].x() == pytest.approx(70.0)
    primary_result = evaluate_device_fault(fault, primary, 0)
    first_marker = directional_markers[0]
    assert abs(complex(first_marker.points()[0].x(), first_marker.points()[0].y())) == pytest.approx(
        primary_result.directional_currents_a[0])
    assert 'trip 0.2 s' in first_marker.name()
    directional.fault_filter.setCurrentIndex(1)
    assert [marker.isVisible() for marker in directional_markers] == [True, True, True, False, False, False]
    primary.distance_enabled = True
    primary.distance_z1_magnitude = 1.0
    primary.distance_z1_angle = 60.0
    primary.distance_ground_reach = 0.5
    primary.distance_phase_reach = 1.0
    primary.distance_reverse = True
    primary.distance_zone2_enabled = True
    primary.distance_zone2_ground_reach = 1.5
    primary.distance_zone2_phase_reach = 1.75
    primary.distance_zone2_reverse = False
    primary.distance_zone2_characteristic = DistanceCharacteristic.Mho
    primary.distance_zone3_enabled = True
    primary.distance_zone3_reverse = True
    backup.distance_enabled = True
    dialogue.plot_distance_pair()
    assert len(dialogue.distance_dialogs) == 1, dialogue.message.text()
    distance = dialogue.distance_dialogs[0]
    assert len(distance.charts) == 2
    primary_distance = distance.charts[0]
    reaches = [series for series in primary_distance.series() if isinstance(series, QLineSeries)]
    distance_markers = [series for series in primary_distance.series() if isinstance(series, QScatterSeries)]
    assert len(reaches) == 6 and len(distance_markers) > 0
    assert reaches[0].points()[1].x() == pytest.approx(0.25)
    assert reaches[0].points()[2].y() == pytest.approx(np.sqrt(3.0) / 4.0)
    assert reaches[1].points()[1].x() == pytest.approx(0.5)
    assert reaches[2].count() == 129
    assert reaches[2].points()[0].x() + reaches[2].points()[64].x() == pytest.approx(-0.75)
    assert 'Zone 2' in reaches[2].name()
    primary_result = evaluate_device_fault(fault, primary, 0)
    ag_marker = next(marker for marker in distance_markers if marker.name().startswith('target fault | AG |'))
    assert ag_marker.points()[0].x() == pytest.approx(primary_result.distance_impedances[0].real)
    assert ag_marker.points()[0].y() == pytest.approx(primary_result.distance_impedances[0].imag)
    distance.fault_filter.setCurrentIndex(1)
    assert all(series.isVisible() == (index == 0) for index, series, chart in distance.fault_markers)
    delete_dialog_safely(dialogue)


def test_protection_curve_numeric_editing(qt_app: QtWidgets.QApplication) -> None:
    """Edit relay and fuse curves using numeric-only table editors.

    :param qt_app: Qt application fixture.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(name='Relay')
    fuse: FuseDevice = FuseDevice(name='Fuse')
    relay_dialog: RelayDeviceEditor = RelayDeviceEditor(relay, grid)
    fuse_dialog: FuseDeviceEditor = FuseDeviceEditor(fuse, grid)
    for dialog, table in ((relay_dialog, relay_dialog.phase_table), (fuse_dialog, fuse_dialog.curve_table)):
        tab_index: int = dialog.tab_widget.count() - 1
        assert not dialog.tab_widget.tabIcon(tab_index).isNull()
        dialog.tab_widget.setCurrentIndex(tab_index)
        dialog.show()
        table.insertRow(0)
        table.setItem(0, 0, QtWidgets.QTableWidgetItem('1'))
        table.setItem(0, 1, QtWidgets.QTableWidgetItem('2'))
        table.setCurrentCell(0, 0)
        table.editItem(table.item(0, 0))
        qt_app.processEvents()
        editor = qt_app.focusWidget()
        assert isinstance(editor, QtWidgets.QLineEdit)
        editor.selectAll()
        QtTest.QTest.keyClicks(editor, 'abc')
        assert editor.text() == '1'
        editor.selectAll()
        QtTest.QTest.keyClicks(editor, '1e-12')
        QtTest.QTest.keyClick(editor, QtCore.Qt.Key.Key_Return)
        qt_app.processEvents()
        assert float(table.item(0, 0).text()) == 1e-12
        assert table.item(0, 0).text() == '1e-12'
        table.editItem(table.item(0, 1))
        qt_app.processEvents()
        editor = qt_app.focusWidget()
        assert isinstance(editor, QtWidgets.QLineEdit)
        editor.selectAll()
        QtTest.QTest.keyClicks(editor, '1e')
        table.setFocus()
        qt_app.processEvents()
        assert float(table.item(0, 1).text()) == 2.0
        if isinstance(dialog, RelayDeviceEditor):
            dialog.apply_curves()
            assert relay.phase_curve.to_list() == [[1e-12, 2.0]]
        else:
            dialog.apply_curve()
            assert fuse.curve.to_list() == [[1e-12, 2.0]]
        dialog.close()
    delete_dialog_safely(relay_dialog)
    delete_dialog_safely(fuse_dialog)


def test_protection_charts_follow_palette_changes(qt_app: QtWidgets.QApplication) -> None:
    """Keep every protection chart readable when the application theme changes.

    :param qt_app: Qt application fixture.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(name='source', Vnom=10.0))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=10.0))
    branch: Line = grid.add_line(Line(name='feeder', bus_from=source, bus_to=target))
    primary: OvercurrentRelayDevice = OvercurrentRelayDevice(name='primary', device=branch)
    backup: OvercurrentRelayDevice = OvercurrentRelayDevice(name='backup', device=branch)
    for relay in (primary, backup):
        relay.phase_curve.parse([[1.0, 2.0], [2.0, 1.0]])
        relay.phase_mode = ProtectionTimeMode.Inverse
        relay.undervoltage_enabled = True
        relay.negative_voltage_enabled = True
        relay.directional_enabled = True
        relay.distance_enabled = True
    editor: RelayDeviceEditor = RelayDeviceEditor(primary, grid)
    editor.tab_widget.setCurrentIndex(editor.tab_widget.count() - 1)
    editor.show()
    dialogue: ProtectionCoordinationDialog = ProtectionCoordinationDialog([primary, backup])
    dialogue.show()
    dialogue.add_pair()
    dialogue.pair_list.setCurrentRow(0)
    dialogue.plot_pair()
    dialogue.plot_voltage_pair()
    dialogue.plot_directional_pair()
    dialogue.plot_distance_pair()
    qt_app.processEvents()
    views: list[ProtectionChartView] = editor.findChildren(ProtectionChartView)
    views.extend(dialogue.findChildren(ProtectionChartView))
    assert len(views) == 8
    original_palette: QtGui.QPalette = qt_app.palette()
    original_stylesheet: str = qt_app.styleSheet()
    qt_app.setStyleSheet('')
    dark_palette: QtGui.QPalette = QtGui.QPalette(original_palette)
    dark_palette.setColor(QtGui.QPalette.ColorRole.Window, QtGui.QColor('#242526'))
    dark_palette.setColor(QtGui.QPalette.ColorRole.Base, QtGui.QColor('#151617'))
    dark_palette.setColor(QtGui.QPalette.ColorRole.Text, QtGui.QColor('#f2f3f4'))
    views[1].chart().series()[-1].setVisible(False)
    visibility: list[list[bool]] = [[series.isVisible() for series in view.chart().series()] for view in views]
    try:
        qt_app.setPalette(dark_palette)
        qt_app.processEvents()
        for view, expected in zip(views, visibility):
            chart = view.chart()
            assert chart.backgroundBrush().color() == dark_palette.color(QtGui.QPalette.ColorRole.Window)
            assert chart.plotAreaBackgroundBrush().color() == dark_palette.color(QtGui.QPalette.ColorRole.Base)
            assert chart.titleBrush().color() == dark_palette.color(QtGui.QPalette.ColorRole.Text)
            assert all(axis.labelsBrush().color() == dark_palette.color(QtGui.QPalette.ColorRole.Text)
                       for axis in chart.axes())
            assert [series.isVisible() for series in chart.series()] == expected
        editor.phase_table.item(0, 1).setText('3')
        assert all(axis.labelsBrush().color() == dark_palette.color(QtGui.QPalette.ColorRole.Text)
                   for axis in editor.curve_chart.axes())
        qt_app.setPalette(original_palette)
        qt_app.processEvents()
        for view in views:
            assert view.chart().backgroundBrush().color() == original_palette.color(QtGui.QPalette.ColorRole.Window)
            assert all(axis.labelsBrush().color() == original_palette.color(QtGui.QPalette.ColorRole.Text)
                       for axis in view.chart().axes())
    finally:
        qt_app.setStyleSheet(original_stylesheet)
        qt_app.setPalette(original_palette)
        delete_dialog_safely(dialogue)
        delete_dialog_safely(editor)


def test_main_window_runs_declared_batches_without_prior_fault_study(qt_app: QtWidgets.QApplication) -> None:
    """Run both stored protection batches directly and inspect the case selector.

    :param qt_app: Qt application fixture.
    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[3] / 'examples/protection/fuse_recloser.veragrid'
    grid: MultiCircuit = FileOpen(str(path)).open()
    group: ProtectionDeviceGroup = ProtectionDeviceGroup(name='Database group')
    grid.add_element(group)
    member: ProtectionGroupMember = ProtectionGroupMember(group=group)
    grid.add_element(member)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    unexpected: _UnexpectedMessageCloser = _UnexpectedMessageCloser()
    try:
        gui.circuit = grid
        gui.database_tab.setup_objects_tree()
        tree = gui.database_tab.ui.dataStructuresTreeView
        tree_model = tree.model()
        case_index: QtCore.QModelIndex = QtCore.QModelIndex()
        member_index: QtCore.QModelIndex = QtCore.QModelIndex()
        for group_row in range(tree_model.rowCount()):
            group_index = tree_model.index(group_row, 0)
            for row in range(tree_model.rowCount(group_index)):
                candidate = tree_model.index(row, 0, group_index)
                if candidate.data(QtCore.Qt.ItemDataRole.UserRole) == DeviceType.ProtectionSequenceCaseDevice:
                    case_index = candidate
                elif candidate.data(QtCore.Qt.ItemDataRole.UserRole) == DeviceType.ProtectionGroupMemberDevice:
                    member_index = candidate
                else:
                    pass
        assert case_index.isValid() and member_index.isValid()
        tree.selectionModel().select(case_index, QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)
        gui.database_tab.view_objects_data()
        assert gui.database_tab.ui.dataStructureTableView.model().rowCount() == 3
        objects_model, objects, selected_type = gui.database_tab.get_selected_objects_model()
        assert objects_model is not None
        empty, choices = objects_model._get_delegate_objects_dict(objects_model.attributes.index('fault'))
        assert not empty and grid.short_circuit_event[0] in choices[DeviceType.ShortCircuitEvent]
        empty, choices = objects_model._get_delegate_objects_dict(objects_model.attributes.index('group'))
        assert not empty and group in choices[DeviceType.ProtectionDeviceGroupDevice]
        group_column: int = objects_model.attributes.index('group')
        assert objects_model.setData(objects_model.index(0, group_column), group, QtCore.Qt.ItemDataRole.EditRole)
        assert grid.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice)[0].group is group
        assert objects_model.setData(objects_model.index(0, group_column), None, QtCore.Qt.ItemDataRole.EditRole)
        tree.selectionModel().select(member_index, QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)
        objects_model, objects, selected_type = gui.database_tab.get_selected_objects_model()
        assert objects_model is not None
        empty, choices = objects_model._get_delegate_objects_dict(objects_model.attributes.index('device'))
        recloser = grid.get_elements_by_type(DeviceType.RecloserDevice)[0]
        assert not empty and recloser in choices[DeviceType.RecloserDevice]
        device_column: int = objects_model.attributes.index('device')
        assert objects_model.setData(objects_model.index(0, device_column), recloser, QtCore.Qt.ItemDataRole.EditRole)
        assert member.device is recloser
        assert gui.session.short_circuit[0] is None
        gui.protection_sequence_action.trigger()
        for attempt in range(2000):
            QtTest.QTest.qWait(25)
            sequence = gui.session.get_driver(SimulationTypes.ProtectionSequence_run)
            if (sequence is not None and SimulationTypes.ProtectionSequence_run in gui.available_results_dict
                    and not gui.session.is_this_running(SimulationTypes.ProtectionSequence_run)):
                break
            else:
                pass
        assert isinstance(sequence, ProtectionSequenceDriver)
        assert sequence.results.case_status.tolist() == ['success', 'success', 'success']
        assert gui.session.short_circuit[0] is sequence.short_circuit
        active_diagram: SchematicWidget = gui.diagrams_tab.get_selected_diagram_widget()
        study_index: int = active_diagram.results_combo.findData(SimulationTypes.ProtectionSequence_run)
        assert study_index >= 0
        active_diagram.results_combo.setCurrentIndex(study_index)
        gui.fill_combinations_tree(sequence)
        model = gui.diagrams_tab.ui.combinationsTreeView.model()
        assert model.rowCount() == 4
        assert model.index(3, 0).data(QtCore.Qt.ItemDataRole.UserRole) == sequence.results.case_idtags[2]
        schematic: SchematicWidget = gui.diagrams_tab.add_complete_bus_branch_diagram_now('Batch cases')
        fuse_switch = next(switch for switch in grid.switch_devices if switch.name == 'Fuse switch')
        fuse_graphic = schematic.graphics_manager.query(fuse_switch)
        assert isinstance(fuse_graphic, LineGraphicTemplateItem)
        selection = gui.diagrams_tab.ui.combinationsTreeView.selectionModel()
        selection.select(model.index(1, 0), QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)
        schematic.grid_colour_function(SimulationTypes.ProtectionSequence_run, None)
        assert fuse_graphic._route_item.pen().color().name() == '#d07700'
        selection.select(model.index(3, 0), QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)
        schematic.grid_colour_function(SimulationTypes.ProtectionSequence_run, None)
        assert fuse_graphic._route_item.pen().color().name() == '#16833d'
        results_tree = gui.results_tab.ui.results_treeView.model()
        study_item = next(results_tree.item(row) for row in range(results_tree.rowCount())
                          if results_tree.item(row).data(QtCore.Qt.ItemDataRole.UserRole) == SimulationTypes.ProtectionSequence_run)
        assert study_item.rowCount() == 0
        study_index = results_tree.indexFromItem(study_item)
        gui.results_tab.ui.results_treeView.setCurrentIndex(study_index)
        gui.results_tab.results_tree_view_click(study_index)
        browser = gui.results_tab.protection_results_handler
        assert browser is not None and browser.plot is not None
        temporary_case = browser.model.item(0).child(2)
        browser.select(temporary_case.child(0).index())
        assert gui.results_tab.ui.protectionResultsTableView.model().rowCount() == int(np.count_nonzero(sequence.results.event_case_indices == 2))
        assert 'sequence' in browser.plot.view.chart().title().lower()
        gui.show()
        qt_app.processEvents()
        time_axis = browser.plot.view.chart().axes(QtCore.Qt.Orientation.Horizontal)[0]
        original_span: float = time_axis.max() - time_axis.min()
        gui.results_tab.ui.protectionPlotZoomInButton.click()
        assert time_axis.max() - time_axis.min() < original_span
        gui.results_tab.ui.protectionPlotResetButton.click()
        assert np.isclose(time_axis.max() - time_axis.min(), original_span)
        gui.protection_coordination_action.trigger()
        for attempt in range(2000):
            QtTest.QTest.qWait(25)
            coordination = gui.session.get_driver(SimulationTypes.ProtectionCoordination_run)
            if (coordination is not None and SimulationTypes.ProtectionCoordination_run in gui.available_results_dict
                    and not gui.session.is_this_running(SimulationTypes.ProtectionCoordination_run)):
                break
            else:
                pass
        assert isinstance(coordination, ProtectionCoordinationDriver)
        assert coordination.short_circuit is sequence.short_circuit
        assert coordination.results.case_status.tolist() == ['success', 'success']
        assert not unexpected.messages, unexpected.messages
    finally:
        unexpected.timer.stop()
        close_protection_test_window(gui)
