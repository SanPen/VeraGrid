# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Distance relay reaches and fault-loop impedances."""

import cmath
import math
from PySide6 import QtCore, QtGui, QtWidgets
from VeraGrid.Gui.DeviceEditors.protection_chart_view import ProtectionChartView
from VeraGrid.Gui.DeviceEditors.ProtectionDistance.protection_distance_dialog_gui import Ui_ProtectionDistanceForm
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QScatterSeries, QValueAxis

from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.enumerations import DistanceCharacteristic
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import RelayFaultResult, evaluate_device_fault
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver


class ImpedanceChartView(ProtectionChartView):
    """Keep resistance and reactance on the same visual scale."""

    def __init__(self, chart: QChart, resistance_axis: QValueAxis, reactance_axis: QValueAxis,
                 parent: QtWidgets.QWidget) -> None:
        """Attach an impedance chart and keep its axes proportional.

        :param chart: Chart with resistance and reactance axes.
        :param resistance_axis: Horizontal resistance axis.
        :param reactance_axis: Vertical reactance axis.
        :param parent: Owning widget.
        :return: None.
        """
        ProtectionChartView.__init__(self, chart, parent)
        self.resistance_axis: QValueAxis = resistance_axis
        self.reactance_axis: QValueAxis = reactance_axis
        self.adjusting: bool = False
        chart.plotAreaChanged.connect(self.align_axes)

    def align_axes(self, area: QtCore.QRectF) -> None:
        """Expand one axis as needed to preserve an undistorted impedance plane.

        :param area: Current chart plot area.
        :return: None.
        """
        if self.adjusting or area.width() <= 0.0 or area.height() <= 0.0:
            pass
        else:
            self.adjusting = True
            r_span: float = self.resistance_axis.max() - self.resistance_axis.min()
            x_span: float = self.reactance_axis.max() - self.reactance_axis.min()
            aspect: float = area.width() / area.height()
            if r_span < x_span * aspect * (1.0 - 1e-6):
                center: float = (self.resistance_axis.min() + self.resistance_axis.max()) / 2.0
                self.resistance_axis.setRange(center - x_span * aspect / 2.0, center + x_span * aspect / 2.0)
            elif x_span < r_span / aspect * (1.0 - 1e-6):
                center = (self.reactance_axis.min() + self.reactance_axis.max()) / 2.0
                self.reactance_axis.setRange(center - r_span / aspect / 2.0, center + r_span / aspect / 2.0)
            else:
                pass
            self.adjusting = False


class ProtectionDistanceDialog(QtWidgets.QDialog):
    """Plot distance relay reaches and measured loop impedances."""

    def __init__(self, primary: OvercurrentRelayDevice | FuseDevice,
                 backup: OvercurrentRelayDevice | FuseDevice,
                 parent: QtWidgets.QWidget | None = None,
                 short_circuit: ShortCircuitDriver | None = None) -> None:
        """Create impedance-plane plots for each distance relay in a pair.

        :param primary: Primary protection device.
        :param backup: Backup protection device.
        :param parent: Owning widget.
        :param short_circuit: Solved fault study, if available.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ProtectionDistanceForm = Ui_ProtectionDistanceForm()
        self.ui.setupUi(self)
        self.charts: list[QChart] = list()
        self.fault_markers: list[tuple[int, QScatterSeries, QChart]] = list()
        devices: list[tuple[OvercurrentRelayDevice, bool]] = list()
        for device, clearing in ((primary, True), (backup, False)):
            if isinstance(device, OvercurrentRelayDevice) and device.distance_enabled:
                devices.append((device, clearing))
            else:
                pass
        if not devices:
            raise ValueError('Neither protection device has an enabled distance element')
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
            tabs.addTab(self.build_device_chart(device, clearing, short_circuit),
                        self.tr('Primary') if clearing else self.tr('Backup'))

    def build_device_chart(self, device: OvercurrentRelayDevice, clearing: bool,
                           short_circuit: ShortCircuitDriver | None) -> QChartView:
        """Plot one relay's ground and phase reaches with its fault loops.

        :param device: Relay to display.
        :param clearing: True for a primary relay.
        :param short_circuit: Solved fault study, if available.
        :return: Interactive chart view.
        """
        chart: QChart = QChart()
        role: str = self.tr('primary') if clearing else self.tr('backup')
        direction: str = self.tr('reverse') if device.distance_reverse else self.tr('forward')
        chart.setTitle(f'{device.name} | {role} | {direction}')
        self.charts.append(chart)
        z1: complex = cmath.rect(device.distance_z1_magnitude, math.radians(device.distance_z1_angle))
        minimum_r: float = 0.0
        maximum_r: float = 0.0
        minimum_x: float = 0.0
        maximum_x: float = 0.0
        zones: tuple[tuple[int, bool, float, float, bool, DistanceCharacteristic], ...] = (
            (1, True, device.distance_ground_reach, device.distance_phase_reach, device.distance_reverse,
             device.distance_characteristic),
            (2, device.distance_zone2_enabled, device.distance_zone2_ground_reach,
             device.distance_zone2_phase_reach, device.distance_zone2_reverse, device.distance_zone2_characteristic),
            (3, device.distance_zone3_enabled, device.distance_zone3_ground_reach,
             device.distance_zone3_phase_reach, device.distance_zone3_reverse, device.distance_zone3_characteristic))
        for zone, enabled, ground_reach, phase_reach, reverse, characteristic in zones:
            if enabled:
                sign: float = -1.0 if reverse != device.distance_reverse else 1.0
                for label, multiplier in ((self.tr('Ground'), ground_reach), (self.tr('Phase'), phase_reach)):
                    nominal_reach: complex = z1 * multiplier
                    if (characteristic == DistanceCharacteristic.Mho
                            or (nominal_reach.real >= 0.0 and nominal_reach.imag >= -1e-8)):
                        reach: complex = nominal_reach * sign
                        series: QLineSeries = QLineSeries()
                        series.setName(self.tr('Zone {zone} {label} reach').format(zone=zone, label=label))
                        if characteristic == DistanceCharacteristic.Mho:
                            center: complex = reach / 2.0
                            radius: float = abs(reach) / 2.0
                            boundary: list[complex] = [center + cmath.rect(radius, 2.0 * math.pi * index / 128.0)
                                                       for index in range(129)]
                        else:
                            boundary = [0j, complex(reach.real, 0.0), reach, complex(0.0, reach.imag), 0j]
                        for point in boundary:
                            series.append(point.real, point.imag)
                            minimum_r = min(minimum_r, point.real)
                            maximum_r = max(maximum_r, point.real)
                            minimum_x = min(minimum_x, point.imag)
                            maximum_x = max(maximum_x, point.imag)
                        chart.addSeries(series)
                    else:
                        pass
            else:
                pass
        if short_circuit is not None:
            for fault_index, fault in enumerate(short_circuit.grid.short_circuit_event):
                result: RelayFaultResult = evaluate_device_fault(short_circuit, device, fault_index)
                for loop_index, (loop, impedance) in enumerate(zip(('AG', 'BG', 'CG', 'AB', 'BC', 'CA'),
                                                                     result.distance_impedances)):
                    if impedance is not None:
                        active: list[str] = list()
                        for zone, times in enumerate((result.distance_times, result.distance_zone2_times,
                                                      result.distance_zone3_times), start=1):
                            time: float | None = times[loop_index]
                            if time is not None:
                                active.append(self.tr('Z{zone}: {time:g} s').format(zone=zone, time=time))
                            else:
                                pass
                        status: str = ', '.join(active) if active else self.tr('no trip')
                        marker: QScatterSeries = QScatterSeries()
                        marker.setName(f'{fault.name} | {loop} | {status}')
                        marker.setMarkerSize(10.0)
                        marker.append(impedance.real, impedance.imag)
                        chart.addSeries(marker)
                        self.fault_markers.append((fault_index, marker, chart))
                        minimum_r = min(minimum_r, impedance.real)
                        maximum_r = max(maximum_r, impedance.real)
                        minimum_x = min(minimum_x, impedance.imag)
                        maximum_x = max(maximum_x, impedance.imag)
                    else:
                        pass
        else:
            pass
        r_padding: float = max((maximum_r - minimum_r) * 0.1, 1e-6)
        x_padding: float = max((maximum_x - minimum_x) * 0.1, 1e-6)
        r_axis: QValueAxis = QValueAxis()
        r_axis.setTitleText(self.tr('Resistance (Ω)'))
        r_axis.setRange(minimum_r - r_padding, maximum_r + r_padding)
        x_axis: QValueAxis = QValueAxis()
        x_axis.setTitleText(self.tr('Reactance (Ω)'))
        x_axis.setRange(minimum_x - x_padding, maximum_x + x_padding)
        chart.addAxis(r_axis, QtCore.Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(x_axis, QtCore.Qt.AlignmentFlag.AlignLeft)
        for chart_series in chart.series():
            chart_series.attachAxis(r_axis)
            chart_series.attachAxis(x_axis)
        view: QChartView = ImpedanceChartView(chart, r_axis, x_axis, self)
        view.setToolTip(self.ui.fault_filter.toolTip())
        view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        return view

    def filter_fault_markers(self) -> None:
        """Show markers belonging to the selected fault on every chart.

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
