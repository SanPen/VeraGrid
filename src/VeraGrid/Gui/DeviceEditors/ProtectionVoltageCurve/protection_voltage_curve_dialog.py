# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Voltage-time coordination graph for a protection pair."""

from PySide6 import QtCore, QtGui, QtWidgets
from VeraGrid.Gui.DeviceEditors.protection_chart_view import ProtectionChartView
from VeraGrid.Gui.DeviceEditors.ProtectionVoltageCurve.protection_voltage_curve_dialog_gui import Ui_ProtectionVoltageCurveForm
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QScatterSeries, QValueAxis

from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.time_voltage_curve import TimeVoltageCurve
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import (
    RelayFaultResult, evaluate_device_fault, voltage_operating_time)
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver


class ProtectionVoltageCurveDialog(QtWidgets.QDialog):
    """Display stepped voltage characteristics and solved-fault operating points."""

    def __init__(self, primary: OvercurrentRelayDevice | FuseDevice,
                 backup: OvercurrentRelayDevice | FuseDevice,
                 parent: QtWidgets.QWidget | None = None,
                 short_circuit: ShortCircuitDriver | None = None) -> None:
        """Create a graph of primary clearing and backup operating times.

        :param primary: Primary protection device.
        :param backup: Backup protection device.
        :param parent: Owning widget.
        :param short_circuit: Solved fault study, when available.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ProtectionVoltageCurveForm = Ui_ProtectionVoltageCurveForm()
        self.ui.setupUi(self)
        self.chart: QChart = QChart()
        self.chart.setTitle(self.tr('Primary clearing and backup trip'))
        self.fault_markers: list[tuple[int, QScatterSeries]] = list()
        self.negative_fault_markers: list[tuple[int, QScatterSeries]] = list()
        self.negative_chart: QChart | None = None
        elements: list[tuple[OvercurrentRelayDevice, bool, bool, TimeVoltageCurve, float, float]] = list()
        negative_elements: list[tuple[OvercurrentRelayDevice, bool]] = list()
        for device, clearing in ((primary, True), (backup, False)):
            if isinstance(device, OvercurrentRelayDevice):
                if device.negative_voltage_enabled:
                    negative_elements.append((device, clearing))
                else:
                    pass
                if device.undervoltage_enabled:
                    elements.append((device, clearing, True, device.undervoltage_curve,
                                     device.undervoltage_pickup, device.undervoltage_delay))
                else:
                    pass
                if device.overvoltage_enabled:
                    elements.append((device, clearing, False, device.overvoltage_curve,
                                     device.overvoltage_pickup, device.overvoltage_delay))
                else:
                    pass
            else:
                pass
        if len(elements) == 0 and len(negative_elements) == 0:
            raise ValueError('Neither protection device has an enabled voltage element')
        else:
            pass
        # Include observed fault voltages in the same per-unit axis as the thresholds.
        observed: list[tuple[int, OvercurrentRelayDevice, bool, RelayFaultResult]] = list()
        maximum_voltage: float = 1.2
        if short_circuit is not None:
            for device, clearing in ((primary, True), (backup, False)):
                if isinstance(device, OvercurrentRelayDevice) and (device.undervoltage_enabled or device.overvoltage_enabled
                                                                    or device.negative_voltage_enabled):
                    for index, fault in enumerate(short_circuit.grid.short_circuit_event):
                        result: RelayFaultResult = evaluate_device_fault(short_circuit, device, index)
                        observed.append((index, device, clearing, result))
                        if result.maximum_voltage_pu is not None:
                            maximum_voltage = max(maximum_voltage, result.maximum_voltage_pu * 1.1)
                        else:
                            pass
                else:
                    pass
        else:
            pass
        for device, clearing, undervoltage, curve, pickup, delay in elements:
            points: list[list[float]] = curve.to_list()
            thresholds: list[float] = [point[0] for point in points] if points else [pickup]
            maximum_voltage = max(maximum_voltage, thresholds[-1] * 1.1)
        maximum_time: float = 0.0
        for device, clearing, undervoltage, curve, pickup, delay in elements:
            points = curve.to_list()
            thresholds = [point[0] for point in points] if points else [pickup]
            edges: list[float] = [0.0]
            for threshold in thresholds:
                if threshold > 0.0:
                    edges.append(threshold)
                else:
                    pass
            edges.append(maximum_voltage)
            role: str = self.tr('primary clearing') if clearing else self.tr('backup trip')
            stage: str = '27' if undervoltage else '59'
            series: QLineSeries = QLineSeries()
            series.setName(f'{device.name} {stage} {role}')
            for index in range(len(edges) - 1):
                left: float = edges[index]
                right: float = edges[index + 1]
                time: float | None = voltage_operating_time(curve, (left + right) / 2.0, undervoltage, pickup, delay)
                if time is not None:
                    plotted_time: float = time + device.breaker_time if clearing else time
                    series.append(left, plotted_time)
                    series.append(right, plotted_time)
                    maximum_time = max(maximum_time, plotted_time)
                else:
                    pass
            if series.count() > 0:
                self.chart.addSeries(series)
            else:
                pass
        for index, device, clearing, result in observed:
            for stage, voltage, time in (('27', result.minimum_voltage_pu, result.undervoltage_time),
                                          ('59', result.maximum_voltage_pu, result.overvoltage_time)):
                if voltage is not None and time is not None:
                    plotted_time = time + device.breaker_time if clearing else time
                    marker: QScatterSeries = QScatterSeries()
                    fault_name: str = (
                        short_circuit.grid.short_circuit_event[index].name
                        if short_circuit is not None and short_circuit.grid is not None else ""
                    )
                    marker.setName(f'{fault_name} | {device.name} {stage}')
                    marker.setMarkerSize(10.0)
                    marker.append(voltage, plotted_time)
                    self.chart.addSeries(marker)
                    self.fault_markers.append((index, marker))
                    maximum_time = max(maximum_time, plotted_time)
                else:
                    pass
        self.voltage_axis: QValueAxis = QValueAxis()
        self.voltage_axis.setTitleText(self.tr('Phase voltage (p.u.)'))
        self.voltage_axis.setRange(0.0, maximum_voltage)
        self.time_axis: QValueAxis = QValueAxis()
        self.time_axis.setTitleText(self.tr('Time (s)'))
        self.time_axis.setRange(0.0, maximum_time * 1.1 if maximum_time > 0.0 else 1.0)
        self.chart.addAxis(self.voltage_axis, QtCore.Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(self.time_axis, QtCore.Qt.AlignmentFlag.AlignLeft)
        for chart_series in self.chart.series():
            chart_series.attachAxis(self.voltage_axis)
            chart_series.attachAxis(self.time_axis)
        view: QChartView = ProtectionChartView(self.chart, self)
        view.setToolTip(self.ui.fault_filter.toolTip())
        view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        layout: QtWidgets.QVBoxLayout = self.ui.content_layout
        self.fault_filter: QtWidgets.QComboBox = self.ui.fault_filter
        self.fault_filter.addItem(self.tr('All fault markers'), -1)
        if short_circuit is not None and short_circuit.grid is not None:
            for index, fault in enumerate(short_circuit.grid.short_circuit_event):
                self.fault_filter.addItem(f'{fault.name} ({fault.idtag})', index)
        else:
            pass
        self.fault_filter.currentIndexChanged.connect(self.filter_fault_markers)
        if negative_elements:
            negative_view: QChartView = self.build_negative_voltage_chart(negative_elements, observed, short_circuit)
            if elements:
                tabs: QtWidgets.QTabWidget = QtWidgets.QTabWidget(self)
                tabs.addTab(view, self.tr('Phase voltage'))
                tabs.addTab(negative_view, self.tr('Negative-sequence voltage'))
                layout.addWidget(tabs)
            else:
                layout.addWidget(negative_view)
        else:
            layout.addWidget(view)

    def build_negative_voltage_chart(self, elements: list[tuple[OvercurrentRelayDevice, bool]],
                                     observed: list[tuple[int, OvercurrentRelayDevice, bool, RelayFaultResult]],
                                     short_circuit: ShortCircuitDriver | None) -> QChartView:
        """Plot 47 pickup and solved negative-sequence voltage on a separate axis.

        :param elements: Relays and whether they are primary devices.
        :param observed: Evaluated relay results for each fault.
        :param short_circuit: Solved study providing fault names, if available.
        :return: Interactive chart view.
        """
        self.negative_chart = QChart()
        self.negative_chart.setTitle(self.tr('Negative-sequence voltage: primary clearing and backup trip'))
        maximum_voltage: float = max(device.negative_voltage_pickup * 2.0 for device, clearing in elements)
        maximum_time: float = 0.0
        for index, device, clearing, result in observed:
            if result.negative_voltage_pu is not None:
                maximum_voltage = max(maximum_voltage, result.negative_voltage_pu * 1.1)
            else:
                pass
        for device, clearing in elements:
            role: str = self.tr('primary clearing') if clearing else self.tr('backup trip')
            time: float = device.negative_voltage_delay + device.breaker_time if clearing else device.negative_voltage_delay
            series: QLineSeries = QLineSeries()
            series.setName(f'{device.name} 47 {role}')
            series.append(device.negative_voltage_pickup, time)
            series.append(maximum_voltage, time)
            self.negative_chart.addSeries(series)
            maximum_time = max(maximum_time, time)
        for index, device, clearing, result in observed:
            if result.negative_voltage_pu is not None and result.negative_voltage_time is not None and short_circuit is not None:
                time = result.negative_voltage_time + device.breaker_time if clearing else result.negative_voltage_time
                marker: QScatterSeries = QScatterSeries()
                marker.setName(f'{short_circuit.grid.short_circuit_event[index].name} | {device.name} 47')
                marker.setMarkerSize(10.0)
                marker.append(result.negative_voltage_pu, time)
                self.negative_chart.addSeries(marker)
                self.negative_fault_markers.append((index, marker))
                maximum_time = max(maximum_time, time)
            else:
                pass
        voltage_axis: QValueAxis = QValueAxis()
        voltage_axis.setTitleText(self.tr('Negative-sequence voltage (p.u.)'))
        voltage_axis.setRange(0.0, maximum_voltage)
        time_axis: QValueAxis = QValueAxis()
        time_axis.setTitleText(self.tr('Time (s)'))
        time_axis.setRange(0.0, maximum_time * 1.1 if maximum_time > 0.0 else 1.0)
        self.negative_chart.addAxis(voltage_axis, QtCore.Qt.AlignmentFlag.AlignBottom)
        self.negative_chart.addAxis(time_axis, QtCore.Qt.AlignmentFlag.AlignLeft)
        for chart_series in self.negative_chart.series():
            chart_series.attachAxis(voltage_axis)
            chart_series.attachAxis(time_axis)
        view: QChartView = ProtectionChartView(self.negative_chart, self)
        view.setToolTip(self.ui.fault_filter.toolTip())
        view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        return view

    def filter_fault_markers(self) -> None:
        """Show only the selected fault's operating points.

        :return: None.
        """
        selected: int = int(self.fault_filter.currentData())
        for fault_index, series in self.fault_markers:
            visible: bool = selected < 0 or fault_index == selected
            series.setVisible(visible)
            for marker in self.chart.legend().markers(series):
                marker.setVisible(visible)
        self.chart.update()
        if self.negative_chart is not None:
            for fault_index, series in self.negative_fault_markers:
                visible = selected < 0 or fault_index == selected
                series.setVisible(visible)
                for marker in self.negative_chart.legend().markers(series):
                    marker.setVisible(visible)
            self.negative_chart.update()
        else:
            pass
