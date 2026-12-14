# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Directional overcurrent regions and solved phase-current points."""

import math
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from VeraGrid.Gui.DeviceEditors.protection_chart_view import ProtectionChartView
from VeraGrid.Gui.DeviceEditors.ProtectionDirectional.protection_directional_dialog_gui import Ui_ProtectionDirectionalForm
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QScatterSeries, QValueAxis

from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent_relay import BranchTerminal, OvercurrentRelay
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import (
    RelayFaultResult, evaluate_device_fault, relay_for_branch, terminal_phase_phasors)
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver


def directional_boundary(angle: float, offset: float, extent: float) -> tuple[tuple[float, float], ...]:
    """Clip a directional trip line to a symmetric current plane.

    :param angle: Tilt angle in degrees.
    :param offset: Resistive trip setting in amperes.
    :param extent: Positive bound of each current axis.
    :return: Two endpoints, or an empty tuple if the line lies outside the plot.
    """
    direction: tuple[float, float] = (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    lower: float = -math.inf
    upper: float = math.inf
    for origin, component in ((-offset, direction[0]), (0.0, direction[1])):
        if abs(component) < 1e-14:
            if abs(origin) > extent:
                return ()
            else:
                pass
        else:
            first: float = (-extent - origin) / component
            second: float = (extent - origin) / component
            lower = max(lower, min(first, second))
            upper = min(upper, max(first, second))
    if lower > upper:
        return ()
    else:
        return ((-offset + lower * direction[0], lower * direction[1]),
                (-offset + upper * direction[0], upper * direction[1]))


class ProtectionDirectionalDialog(QtWidgets.QDialog):
    """Plot each relay's directional current plane separately."""

    def __init__(self, primary: OvercurrentRelayDevice | FuseDevice,
                 backup: OvercurrentRelayDevice | FuseDevice,
                 parent: QtWidgets.QWidget | None = None,
                 short_circuit: ShortCircuitDriver | None = None) -> None:
        """Build directional characteristics and optional fault markers.

        :param primary: Primary protection device.
        :param backup: Backup protection device.
        :param parent: Owning widget.
        :param short_circuit: Solved fault study, if available.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ProtectionDirectionalForm = Ui_ProtectionDirectionalForm()
        self.ui.setupUi(self)
        self.charts: list[QChart] = list()
        self.fault_markers: list[tuple[int, QScatterSeries, QChart]] = list()
        devices: list[tuple[OvercurrentRelayDevice, bool]] = list()
        for device, clearing in ((primary, True), (backup, False)):
            if isinstance(device, OvercurrentRelayDevice) and device.directional_enabled:
                devices.append((device, clearing))
            else:
                pass
        if not devices:
            raise ValueError('Neither protection device has an enabled directional element')
        else:
            pass
        self.fault_filter: QtWidgets.QComboBox = self.ui.fault_filter
        self.fault_filter.addItem(self.tr('All fault markers'), -1)
        if short_circuit is not None:
            for index, fault in enumerate(short_circuit.grid.short_circuit_event):
                self.fault_filter.addItem(f'{fault.name} ({fault.idtag})', index)
        else:
            pass
        self.fault_filter.currentIndexChanged.connect(self.filter_fault_markers)
        tabs: QtWidgets.QTabWidget = self.ui.chart_tabs
        for device, clearing in devices:
            view: QChartView = self.build_device_chart(device, clearing, short_circuit)
            tabs.addTab(view, self.tr('Primary') if clearing else self.tr('Backup'))

    def build_device_chart(self, device: OvercurrentRelayDevice, clearing: bool,
                           short_circuit: ShortCircuitDriver | None) -> QChartView:
        """Create a current-plane chart for one directional relay.

        :param device: Relay to display.
        :param clearing: True for a primary relay.
        :param short_circuit: Solved fault study, if available.
        :return: Interactive chart view.
        """
        if 0.0 < device.directional_high_current <= device.directional_low_current:
            raise ValueError('The directional high-current setting must exceed the low-current setting')
        else:
            pass
        chart: QChart = QChart()
        role: str = self.tr('primary') if clearing else self.tr('backup')
        blocking: str = self.tr('P1 blocking enabled') if device.directional_power_blocking else self.tr('P1 blocking disabled')
        chart.setTitle(f'{device.name} | {role} | {blocking}')
        self.charts.append(chart)
        points: list[tuple[int, str, complex, float | None]] = list()
        extent: float = max(1.0, device.directional_low_current, device.directional_high_current,
                            device.directional_magnitude)
        if short_circuit is not None:
            if not isinstance(device.device, BranchParent):
                raise ValueError('The relay requires a monitored branch')
            else:
                terminal: BranchTerminal = BranchTerminal.TO if device.terminal_to else BranchTerminal.FROM
                mapping: OvercurrentRelay = relay_for_branch(short_circuit, device.device, terminal, None, None,
                                                             allow_no_current=True)
                for fault_index, fault in enumerate(short_circuit.grid.short_circuit_event):
                    result: RelayFaultResult = evaluate_device_fault(short_circuit, device, fault_index)
                    voltages: tuple[complex, ...]
                    currents: tuple[complex, ...]
                    voltages, currents = terminal_phase_phasors(short_circuit, device, mapping, fault_index)
                    for phase, (voltage, current) in enumerate(zip(voltages, currents)):
                        if abs(voltage) > 1e-10:
                            rotated: complex = current * np.conj(voltage) / abs(voltage) * mapping.current_base_a
                            points.append((fault_index, 'ABC'[phase], rotated, result.directional_times[phase]))
                            extent = max(extent, abs(rotated))
                        else:
                            pass
        else:
            pass
        extent *= 1.15
        for label, angle, offset, enabled in (
                (self.tr('Low trip line'), device.directional_low_angle, device.directional_low_current, True),
                (self.tr('High trip line'), device.directional_high_angle, device.directional_high_current,
                 device.directional_high_current > 0.0)):
            if enabled:
                boundary: tuple[tuple[float, float], ...] = directional_boundary(angle, offset, extent)
                if len(boundary) == 2:
                    series: QLineSeries = QLineSeries()
                    series.setName(label)
                    for x, y in boundary:
                        series.append(x, y)
                    chart.addSeries(series)
                else:
                    pass
            else:
                pass
        if device.directional_magnitude > 0.0:
            circle: QLineSeries = QLineSeries()
            circle.setName(self.tr('Magnitude boundary'))
            for index in range(129):
                angle = 2.0 * math.pi * index / 128.0
                circle.append(device.directional_magnitude * math.cos(angle),
                              device.directional_magnitude * math.sin(angle))
            chart.addSeries(circle)
        else:
            pass
        if short_circuit is not None:
            for fault_index, phase, current, operating_time in points:
                status: str = self.tr('no trip') if operating_time is None else self.tr('trip {time:g} s').format(time=operating_time)
                marker: QScatterSeries = QScatterSeries()
                marker.setName(f'{short_circuit.grid.short_circuit_event[fault_index].name} | {phase} | {status}')
                marker.setMarkerSize(10.0)
                marker.append(current.real, current.imag)
                chart.addSeries(marker)
                self.fault_markers.append((fault_index, marker, chart))
        else:
            pass
        x_axis: QValueAxis = QValueAxis()
        x_axis.setTitleText(self.tr('Current in phase with voltage (A)'))
        x_axis.setRange(-extent, extent)
        y_axis: QValueAxis = QValueAxis()
        y_axis.setTitleText(self.tr('Quadrature current (A)'))
        y_axis.setRange(-extent, extent)
        chart.addAxis(x_axis, QtCore.Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(y_axis, QtCore.Qt.AlignmentFlag.AlignLeft)
        for chart_series in chart.series():
            chart_series.attachAxis(x_axis)
            chart_series.attachAxis(y_axis)
        view: QChartView = ProtectionChartView(chart, self)
        view.setToolTip(self.ui.fault_filter.toolTip())
        view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        return view

    def filter_fault_markers(self) -> None:
        """Display only markers for the chosen fault across both relays.

        :return: None.
        """
        selected: int = int(self.fault_filter.currentData())
        for fault_index, series, chart in self.fault_markers:
            visible: bool = selected < 0 or fault_index == selected
            series.setVisible(visible)
            for marker in chart.legend().markers(series):
                marker.setVisible(visible)
        for chart in self.charts:
            chart.update()
