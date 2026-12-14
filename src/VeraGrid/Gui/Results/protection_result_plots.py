# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Plots for selected protection study cases."""
from pathlib import Path

import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCharts import QCategoryAxis, QChart, QChartView, QLineSeries, QLogValueAxis, QScatterSeries, QValueAxis
from PySide6.QtSvg import QSvgGenerator

from VeraGrid.Gui.DeviceEditors.protection_chart_view import ProtectionChartView
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import ProtectionCoordinationResults
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceResults
from VeraGridEngine.Simulations.ProtectionCoordination.relay_trip_sequence import RelayTripAction
from VeraGridEngine.Simulations.ProtectionCoordination.time_current_characteristics import coordination_characteristics, characteristic_currents


class ProtectionResultsPlot(QtCore.QObject):
    """Render the selected case using the application's themed protection charts."""

    __slots__ = ('view', 'devices', 'hover_points')

    def __init__(self, parent: QtWidgets.QWidget, circuit: MultiCircuit) -> None:
        """Create a reusable chart view and resolve device names.

        :param parent: Plot page.
        :param circuit: Circuit containing the studied devices.
        :return: None.
        """
        QtCore.QObject.__init__(self, parent)
        self.view: ProtectionChartView = ProtectionChartView(QChart(), parent)
        self.setParent(self.view)
        self.view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        self.devices, _ = circuit.get_all_elements_dict()
        self.hover_points: dict[QScatterSeries, list[tuple[QtCore.QPointF, str]]] = dict()

    def clear(self) -> None:
        """Clear the previous case when no case is selected.

        :return: None.
        """
        self.hover_points.clear()
        chart: QChart = QChart()
        chart.setTitle(self.tr('Select a protection case'))
        self.show_chart(chart)

    def save_image(self, file_name: str) -> bool:
        """Export the visible chart as a PNG or SVG image.

        :param file_name: Destination with a PNG or SVG extension.
        :return: Whether the image was written successfully.
        """
        path: Path = Path(file_name)
        if path.suffix.lower() == '.png':
            saved: bool = self.view.grab().save(str(path), 'PNG')
        elif path.suffix.lower() == '.svg':
            size: QtCore.QSize = self.view.size()
            generator: QSvgGenerator = QSvgGenerator()
            generator.setFileName(str(path))
            generator.setSize(size)
            generator.setViewBox(QtCore.QRect(QtCore.QPoint(0, 0), size))
            painter: QtGui.QPainter = QtGui.QPainter(generator)
            if painter.isActive():
                try:
                    self.view.render(painter)
                finally:
                    painter.end()
                saved = path.is_file() and path.stat().st_size > 0
            else:
                saved = False
        else:
            saved = False
        return saved

    def show_chart(self, chart: QChart) -> None:
        """Replace the chart and apply the active palette to its new axes.

        :param chart: Finished chart.
        :return: None.
        """
        previous: QChart = self.view.chart()
        self.view.setChart(chart)
        previous.deleteLater()
        self.view.apply_theme()

    def name(self, idtag: str) -> str:
        """Resolve a stored device identifier to a display name.

        :param idtag: Device identifier.
        :return: Device name, or the identifier if the device was removed.
        """
        device = self.devices.get(idtag, None)
        if device is None:
            return str(idtag)
        else:
            return device.name

    def show_coordination(self, results: ProtectionCoordinationResults, case_index: int) -> None:
        """Plot the selected pair's saved characteristics and fault-stage points.

        :param results: Saved coordination results.
        :param case_index: Selected case index.
        :return: None.
        """
        chart: QChart = QChart()
        self.hover_points.clear()
        fault_id: str = results.case_fault_idtags[case_index]
        pair_id: str = results.case_pair_idtags[case_index]
        matches: np.ndarray = np.flatnonzero((results.fault_idtags == fault_id) & (results.pair_idtags == pair_id))
        if len(matches) != 1:
            chart.setTitle(self.tr('No unique successful result for this case; rerun the study'))
            self.show_chart(chart)
            return
        else:
            pass
        row: int = int(matches[0])
        if row >= len(results.primary_device_idtags) or row >= len(results.backup_device_idtags):
            chart.setTitle(self.tr('Device identifiers were not saved; rerun this study'))
            self.show_chart(chart)
            return
        else:
            pass
        device_ids: tuple[str, str] = (results.primary_device_idtags[row], results.backup_device_idtags[row])
        stored_curves: np.ndarray = np.flatnonzero(results.plot_curve_pair_idtags == pair_id)
        curves: list[tuple[str, bool, np.ndarray, np.ndarray]] = list()
        reference: float = 0.0
        if len(stored_curves):
            reference = float(results.plot_curve_voltages[stored_curves[0]])
            for curve_index in stored_curves:
                points: np.ndarray = np.flatnonzero(results.plot_curve_indices == curve_index)
                curves.append((str(results.plot_curve_names[curve_index]), bool(results.plot_curve_primary[curve_index]),
                               results.plot_curve_currents[points], results.plot_curve_times[points]))
            curve_source: str = self.tr('saved study curves')
        else:
            # Older sessions did not save curves; make the live-settings fallback explicit.
            primary = self.devices.get(device_ids[0], None)
            backup = self.devices.get(device_ids[1], None)
            if not isinstance(primary, (OvercurrentRelayDevice, FuseDevice)) or not isinstance(backup, (OvercurrentRelayDevice, FuseDevice)):
                chart.setTitle(self.tr('Study curves were not saved and a device is no longer available'))
                self.show_chart(chart)
                return
            else:
                pass
            try:
                reference, characteristics = coordination_characteristics(primary, backup)
                currents: np.ndarray = characteristic_currents(characteristics)
                for characteristic in characteristics:
                    sampled_currents: list[float] = list()
                    sampled_times: list[float] = list()
                    for current in currents:
                        time: float | None = characteristic.operating_time(float(current))
                        if time is not None and np.isfinite(time) and time > 0.0:
                            sampled_currents.append(float(current))
                            sampled_times.append(time)
                        else:
                            pass
                    curves.append((characteristic.label, characteristic.primary,
                                   np.array(sampled_currents, dtype=float), np.array(sampled_times, dtype=float)))
            except ValueError as error:
                chart.setTitle(str(error))
                self.show_chart(chart)
                return
            curve_source = self.tr('current device settings; study curves unavailable')
        x_values: list[float] = list()
        y_values: list[float] = list()
        for label, primary_curve, curve_currents, curve_times in curves:
            series: QLineSeries = QLineSeries()
            series.setName(label.replace(' primary clearing', ' clearing').replace(' backup trip', ' trip'))
            color: QtGui.QColor = QtGui.QColor('#2185d0' if primary_curve else '#d99119')
            pen: QtGui.QPen = QtGui.QPen(color, 2.0)
            if 'ground' in label or 'minimum melting' in label:
                pen.setStyle(QtCore.Qt.PenStyle.DashLine)
            else:
                pass
            series.setPen(pen)
            for current, curve_time in zip(curve_currents, curve_times):
                if np.isfinite(current) and np.isfinite(curve_time) and current > 0.0 and curve_time > 0.0:
                    series.append(float(current), float(curve_time))
                    x_values.append(float(current))
                    y_values.append(float(curve_time))
                else:
                    pass
            if series.count():
                chart.addSeries(series)
            else:
                series.deleteLater()
        curve_count: int = len(chart.series())
        for offset, device_id in enumerate(device_ids):
            if row < len(results.plot_voltage_bases) and results.plot_voltage_bases[row, offset] > 0.0 and reference > 0.0:
                scale: float = float(results.plot_voltage_bases[row, offset]) / reference
                fuse_rows: np.ndarray = np.flatnonzero((results.fuse_fault_idtags == fault_id) & (results.fuse_device_idtags == device_id))
                device_name: str = self.tr('Primary') if offset == 0 else self.tr('Backup')
                if len(fuse_rows):
                    for fuse_row in fuse_rows:
                        for phase in range(3):
                            for field, text in ((1, 'melting'), (2, 'clearing')):
                                column: int = 3 * phase + field
                                if results.fuse_values_valid[fuse_row, 3 * phase] and results.fuse_values_valid[fuse_row, column]:
                                    self.add_point(chart, f'{device_name} {"ABC"[phase]} {text}',
                                                   float(results.fuse_values[fuse_row, 3 * phase]) * scale,
                                                   float(results.fuse_values[fuse_row, column]), x_values, y_values,
                                                   QtGui.QColor('#2185d0' if offset == 0 else '#d99119'))
                                else:
                                    pass
                else:
                    for stage, label in enumerate(('phase', 'ground', 'negative sequence')):
                        time_column: int = offset * 3 + stage
                        if results.plot_stage_times_valid[row, time_column]:
                            if stage < 2:
                                current: float = float(results.values[row, offset * 2 + stage])
                                valid: bool = bool(results.values_valid[row, offset * 2 + stage])
                            else:
                                current = float(results.negative_values[row, offset * 2])
                                valid = bool(results.negative_values_valid[row, offset * 2])
                            if valid:
                                self.add_point(chart, f'{device_name} {label}', current * scale,
                                               float(results.plot_stage_times[row, time_column]), x_values, y_values,
                                               QtGui.QColor('#2185d0' if offset == 0 else '#d99119'))
                            else:
                                pass
                        else:
                            pass
            else:
                pass
        if not x_values or reference <= 0.0:
            chart.setTitle(self.tr('No positive current and time values to plot'))
        else:
            if results.values_valid[row, 6] and results.values_valid[row, 7]:
                margin: str = self.tr('margin {actual:.3g} s; required {required:.3g} s').format(
                    actual=results.values[row, 6], required=results.values[row, 7])
            else:
                margin = self.tr('margin not determined')
            title: str = self.tr('Time-current coordination · {margin} · {source}').format(margin=margin, source=curve_source)
            if len(chart.series()) == curve_count:
                title += self.tr(' · no saved operating points')
            else:
                pass
            chart.setTitle(title)
            chart.legend().setAlignment(QtCore.Qt.AlignmentFlag.AlignBottom)
            axis_x: QLogValueAxis = QLogValueAxis()
            axis_x.setBase(10.0)
            axis_x.setTitleText(self.tr('Current referred to {voltage:g} kV (A)').format(voltage=reference))
            axis_x.setRange(min(x_values) / 1.5, max(x_values) * 1.5)
            axis_y: QLogValueAxis = QLogValueAxis()
            axis_y.setBase(10.0)
            axis_y.setTitleText(self.tr('Time (s)'))
            axis_y.setRange(min(y_values) / 1.5, max(y_values) * 1.5)
            chart.addAxis(axis_x, QtCore.Qt.AlignmentFlag.AlignBottom)
            chart.addAxis(axis_y, QtCore.Qt.AlignmentFlag.AlignLeft)
            for chart_series in chart.series():
                chart_series.attachAxis(axis_x)
                chart_series.attachAxis(axis_y)
        self.show_chart(chart)

    def add_point(self, chart: QChart, label: str, current: float, time: float,
                  x_values: list[float], y_values: list[float], color: QtGui.QColor) -> None:
        """Add a valid saved operating point to a logarithmic plot.

        :param chart: Chart receiving the point.
        :param label: Legend text.
        :param current: Referred current in amperes.
        :param time: Saved operating or clearing time in seconds.
        :param x_values: Horizontal axis bounds accumulator.
        :param y_values: Vertical axis bounds accumulator.
        :param color: Colour matching the corresponding protection device.
        :return: None.
        """
        if np.isfinite(current) and np.isfinite(time) and current > 0.0 and time > 0.0:
            marker: QScatterSeries = QScatterSeries()
            marker.setName(label)
            marker.setMarkerSize(9.0)
            marker.setColor(color)
            marker.setBorderColor(color)
            point: QtCore.QPointF = QtCore.QPointF(current, time)
            marker.append(point)
            marker.hovered.connect(self.point_hovered)
            self.hover_points[marker] = [(point, f'{label}\n{current:g} A\n{time:g} s')]
            chart.addSeries(marker)
            for legend_marker in chart.legend().markers(marker):
                legend_marker.setVisible(False)
            x_values.append(current)
            y_values.append(time)
        else:
            pass

    def show_timeline(self, results: ProtectionSequenceResults, case_index: int) -> None:
        """Plot discrete events for one independent sequence case.

        :param results: Saved sequence results.
        :param case_index: Selected case index.
        :return: None.
        """
        chart: QChart = QChart()
        self.hover_points.clear()
        rows: np.ndarray = np.flatnonzero(results.event_case_indices == case_index)
        if len(rows) == 0 and results.case_status[case_index] not in ('success', 'legacy'):
            chart.setTitle(self.tr('No events recorded for this case'))
            self.show_chart(chart)
            return
        else:
            pass
        lanes: dict[str, int] = dict()
        lane_labels: dict[str, str] = dict()
        lanes['fault'] = 0
        lane_labels['fault'] = self.tr('Fault')
        actions: dict[str, QScatterSeries] = dict()
        inception: QScatterSeries = QScatterSeries()
        inception.setName(self.tr('fault inception'))
        inception.setMarkerSize(11.0)
        inception.hovered.connect(self.point_hovered)
        origin: QtCore.QPointF = QtCore.QPointF(0.0, 0.5)
        inception.append(origin)
        self.hover_points[inception] = [(origin, self.tr('Fault inception\n0 s'))]
        chart.addSeries(inception)
        for row in rows:
            if row < len(results.event_actions):
                action: str = str(results.event_actions[row])
            else:
                label: str = str(results.labels[row])
                case_prefix: str = f'{results.case_names[case_index]} ({results.case_idtags[case_index][:8]}) | '
                if label.startswith(case_prefix):
                    label = label[len(case_prefix):]
                else:
                    pass
                fault_prefix: str = str(results.case_fault_names[case_index]) + ' | '
                if label.startswith(fault_prefix):
                    label = label[len(fault_prefix):]
                else:
                    pass
                action = label.split(' | ')[0]
            switch_action: bool = action in (RelayTripAction.OPEN.value, RelayTripAction.CLOSE.value,
                                               RelayTripAction.FUSE_A.value, RelayTripAction.FUSE_B.value,
                                               RelayTripAction.FUSE_C.value)
            device_id: str = str(results.event_switch_idtags[row] if switch_action else results.event_device_idtags[row])
            if device_id:
                lane: str = self.name(device_id)
                lane_key: str = str(device_id)
            elif action == RelayTripAction.FAULT_CLEAR.value:
                lane = self.tr('Fault')
                lane_key = 'fault'
            else:
                lane = self.tr('Unknown device')
                lane_key = 'unknown'
            if lane_key not in lanes:
                lanes[lane_key] = len(lanes)
                lane_labels[lane_key] = lane
            else:
                pass
            series: QScatterSeries | None = actions.get(action, None)
            if series is None:
                series = QScatterSeries()
                series.setName(action)
                series.setMarkerSize(11.0)
                series.hovered.connect(self.point_hovered)
                actions[action] = series
                self.hover_points[series] = list()
                chart.addSeries(series)
            else:
                pass
            point: QtCore.QPointF = QtCore.QPointF(float(results.times[row]), float(lanes[lane_key]) + 0.5)
            series.append(point)
            targets: np.ndarray = np.flatnonzero(results.target_event_indices == row)
            target_text: str = ', '.join(str(results.target_values[index]) for index in targets)
            if not target_text and row < len(results.event_targets):
                target_text = str(results.event_targets[row])
            else:
                pass
            tooltip: str = f'{lane}\n{action}\n{results.times[row]:g} s'
            if target_text:
                tooltip += f'\n{target_text}'
            else:
                pass
            self.hover_points[series].append((point, tooltip))
        axis_x: QValueAxis = QValueAxis()
        axis_x.setTitleText(self.tr('Time from fault inception (s)'))
        latest: float = float(np.max(results.times[rows])) if len(rows) else 0.0
        axis_x.setRange(0.0, latest * 1.1 if latest > 0.0 else 1.0)
        axis_y: QCategoryAxis = QCategoryAxis()
        axis_y.setRange(0.0, float(len(lanes)))
        lane_names: set[str] = set()
        for lane_key, index in lanes.items():
            lane_name: str = lane_labels[lane_key]
            if lane_name in lane_names:
                lane_name = f'{lane_name} ({lane_key[:8]})'
            else:
                pass
            lane_names.add(lane_name)
            axis_y.append(lane_name, float(index + 1))
        chart.setTitle(self.tr('Protection operation sequence'))
        chart.addAxis(axis_x, QtCore.Qt.AlignmentFlag.AlignBottom)
        chart.addAxis(axis_y, QtCore.Qt.AlignmentFlag.AlignLeft)
        for chart_series in chart.series():
            chart_series.attachAxis(axis_x)
            chart_series.attachAxis(axis_y)
        self.show_chart(chart)

    @QtCore.Slot(QtCore.QPointF, bool)
    def point_hovered(self, point: QtCore.QPointF, active: bool) -> None:
        """Show event details when hovering over a timeline marker.

        :param point: Hovered point.
        :param active: Whether the pointer is over the marker.
        :return: None.
        """
        sender: QtCore.QObject | None = self.sender()
        if active and isinstance(sender, QScatterSeries):
            entries: list[tuple[QtCore.QPointF, str]] = self.hover_points.get(sender, list())
            texts: list[str] = [text for stored, text in entries if stored == point]
            if texts:
                QtWidgets.QToolTip.showText(QtGui.QCursor.pos(), '\n\n'.join(texts), self.view)
            else:
                pass
        else:
            QtWidgets.QToolTip.hideText()
