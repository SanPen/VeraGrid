# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Logarithmic time-current graph for a coordination pair."""

import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from VeraGrid.Gui.DeviceEditors.protection_chart_view import ProtectionChartView
from VeraGrid.Gui.DeviceEditors.ProtectionCurve.protection_curve_dialog_gui import Ui_ProtectionCurveForm
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QLogValueAxis, QScatterSeries

from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Simulations.ProtectionCoordination.time_current_characteristics import (
    ProtectionCharacteristic, ProtectionFaultPoint, coordination_characteristics, characteristic_currents,
    coordination_fault_points,
)
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver


class ProtectionCurveDialog(QtWidgets.QDialog):
    """Display device characteristics with logarithmic current and time axes."""

    def __init__(self, primary: OvercurrentRelayDevice | FuseDevice,
                 backup: OvercurrentRelayDevice | FuseDevice,
                 parent: QtWidgets.QWidget | None = None,
                 short_circuit: ShortCircuitDriver | None = None) -> None:
        """Create the plot from the configured primary and backup devices.

        :param primary: Device whose clearing curves are plotted.
        :param backup: Device whose trip curves are plotted.
        :param parent: Dialog owner.
        :param short_circuit: Optional solved study whose operating points are plotted.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ProtectionCurveForm = Ui_ProtectionCurveForm()
        self.ui.setupUi(self)
        reference: float
        characteristics: list[ProtectionCharacteristic]
        reference, characteristics = coordination_characteristics(primary, backup)
        currents: np.ndarray = characteristic_currents(characteristics)
        if short_circuit is None:
            fault_points: list[ProtectionFaultPoint] = list()
        else:
            fault_points = coordination_fault_points(short_circuit, primary, backup, reference)
        self.chart: QChart = QChart()
        self.chart.setTitle(self.tr('Primary clearing and backup trip'))
        lowest: float = float('inf')
        highest: float = 0.0
        for characteristic in characteristics:
            series: QLineSeries = QLineSeries()
            series.setName(characteristic.label)
            for current in currents:
                time: float | None = characteristic.operating_time(float(current))
                if time is not None and time > 0.0:
                    series.append(float(current), time)
                    lowest = min(lowest, time)
                    highest = max(highest, time)
                else:
                    pass
            if series.count() > 0:
                self.chart.addSeries(series)
            else:
                pass
        if len(self.chart.series()) == 0:
            raise ValueError('No positive operating times are available to plot')
        else:
            pass
        minimum_current: float = float(currents[0])
        maximum_current: float = float(currents[-1])
        self.fault_markers: list[tuple[int, QScatterSeries]] = list()
        for point in fault_points:
            marker: QScatterSeries = QScatterSeries()
            marker.setName(point.label)
            marker.setMarkerSize(10.0)
            marker.append(point.current, point.time)
            self.chart.addSeries(marker)
            self.fault_markers.append((point.fault_index, marker))
            minimum_current = min(minimum_current, point.current / 2.0)
            maximum_current = max(maximum_current, point.current * 2.0)
            lowest = min(lowest, point.time)
            highest = max(highest, point.time)
        self.current_axis: QLogValueAxis = QLogValueAxis()
        self.current_axis.setBase(10.0)
        self.current_axis.setTitleText(self.tr('Current referred to {voltage:g} kV (A)').format(voltage=reference))
        self.current_axis.setRange(minimum_current, maximum_current)
        self.time_axis: QLogValueAxis = QLogValueAxis()
        self.time_axis.setBase(10.0)
        self.time_axis.setTitleText(self.tr('Time (s)'))
        self.time_axis.setRange(lowest / 2.0, highest * 2.0)
        self.chart.addAxis(self.current_axis, QtCore.Qt.AlignmentFlag.AlignBottom)
        self.chart.addAxis(self.time_axis, QtCore.Qt.AlignmentFlag.AlignLeft)
        for item in self.chart.series():
            item.attachAxis(self.current_axis)
            item.attachAxis(self.time_axis)
        view: QChartView = ProtectionChartView(self.chart, self)
        view.setToolTip(self.ui.fault_filter.toolTip())
        view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        layout: QtWidgets.QVBoxLayout = self.ui.content_layout
        self.fault_filter: QtWidgets.QComboBox = self.ui.fault_filter
        self.fault_filter.addItem(self.tr('All fault markers'), -1)
        if short_circuit is not None:
            for index, fault in enumerate(short_circuit.grid.short_circuit_event):
                self.fault_filter.addItem(f'{fault.name} ({fault.idtag})', index)
        else:
            pass
        self.fault_filter.currentIndexChanged.connect(self.filter_fault_markers)
        layout.addWidget(view)

    def filter_fault_markers(self) -> None:
        """Show only markers for the selected fault, retaining every curve.

        :return: None.
        """
        selected: int = int(self.fault_filter.currentData())
        for fault_index, series in self.fault_markers:
            visible: bool = selected < 0 or fault_index == selected
            series.setVisible(visible)
            for marker in self.chart.legend().markers(series):
                marker.setVisible(visible)
        self.chart.update()
