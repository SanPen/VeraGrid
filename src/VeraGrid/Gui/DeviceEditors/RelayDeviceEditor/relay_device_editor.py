# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Device editor with phase and ground time-current curves."""

import math

from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCharts import QChart, QChartView, QLineSeries, QLogValueAxis, QScatterSeries, QValueAxis
from VeraGrid.Gui.DeviceEditors.protection_chart_view import ProtectionChartView
from VeraGrid.Gui.DeviceEditors.RelayDeviceEditor.relay_device_editor_gui import Ui_RelayDeviceEditorForm

from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.recloser import RecloserDevice
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.Devices.Protection.time_voltage_curve import TimeVoltageCurve
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import ProtectionCurvePreset
from VeraGridEngine.Simulations.ProtectionCoordination.curve_presets import protection_curve_preset
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import validate_reset_curve
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination import voltage_operating_time


class CurveNumberDelegate(QtWidgets.QStyledItemDelegate):
    """Edit curve points as finite numbers without rounding their text."""

    def createEditor(self, parent: QtWidgets.QWidget, option: QtWidgets.QStyleOptionViewItem,
                     index: QtCore.QModelIndex) -> QtWidgets.QLineEdit:
        """Create a numeric editor that also accepts scientific notation.

        :param parent: Editor parent.
        :param option: View style options.
        :param index: Edited model index.
        :return: Validated line editor.
        """
        editor: QtWidgets.QLineEdit = QtWidgets.QLineEdit(parent)
        validator: QtGui.QDoubleValidator = QtGui.QDoubleValidator(editor)
        locale: QtCore.QLocale = QtCore.QLocale.c()
        locale.setNumberOptions(QtCore.QLocale.NumberOption.RejectGroupSeparator)
        validator.setLocale(locale)
        validator.setNotation(QtGui.QDoubleValidator.Notation.ScientificNotation)
        editor.setValidator(validator)
        return editor

    def setModelData(self, editor: QtWidgets.QWidget, model: QtCore.QAbstractItemModel,
                     index: QtCore.QModelIndex) -> None:
        """Commit only a complete finite number, preserving its precision.

        :param editor: Validated cell editor.
        :param model: Table model.
        :param index: Edited cell.
        :return: None.
        """
        if isinstance(editor, QtWidgets.QLineEdit) and editor.hasAcceptableInput():
            value: str = editor.text()
            if math.isfinite(float(value)):
                model.setData(index, value, QtCore.Qt.ItemDataRole.EditRole)
            else:
                pass
        else:
            pass


def configure_curve_table(table: QtWidgets.QTableWidget, curve: TimeCurrentCurve | TimeVoltageCurve) -> None:
    """Populate a Designer table from a protection curve.

    :param curve: Existing curve.
    :param table: Designer-provided table.
    :return: None.
    """
    axis: str = table.tr('Voltage (p.u.)') if isinstance(curve, TimeVoltageCurve) else table.tr('Current / pickup')
    table.setColumnCount(2)
    table.setItemDelegate(CurveNumberDelegate(table))
    table.setHorizontalHeaderLabels([axis, table.tr('Time (s)')])
    table.horizontalHeader().setStretchLastSection(True)
    populate_curve_table(table, curve)


def populate_curve_table(table: QtWidgets.QTableWidget, curve: TimeCurrentCurve | TimeVoltageCurve) -> None:
    """Replace a curve table with editable points.

    :param table: Table to update.
    :param curve: Characteristic to display.
    :return: None.
    """
    points: list[list[float]] = curve.to_list()
    table.setRowCount(len(points))
    table.clearContents()
    for row, point in enumerate(points):
        table.setItem(row, 0, QtWidgets.QTableWidgetItem(str(point[0])))
        table.setItem(row, 1, QtWidgets.QTableWidgetItem(str(point[1])))


def populate_preset_selector(selector: QtWidgets.QComboBox) -> None:
    """Populate the selector with available tabulated reference curves.

    :param selector: Designer-provided preset selector.
    :return: None.
    """
    selector.addItem(selector.tr('Choose a preset'), None)
    for preset in ProtectionCurvePreset:
        selector.addItem(selector.tr(preset.value), preset)


def read_curve(table: QtWidgets.QTableWidget) -> TimeCurrentCurve:
    """Build a validated curve from a table.

    :param table: Current and time values.
    :return: Validated curve.
    """
    points: list[list[float]] = list()
    for row in range(table.rowCount()):
        current: QtWidgets.QTableWidgetItem | None = table.item(row, 0)
        time: QtWidgets.QTableWidgetItem | None = table.item(row, 1)
        if current is None or time is None:
            raise ValueError(table.tr('Each point needs a current and time.'))
        else:
            points.append([float(current.text()), float(time.text())])
    curve: TimeCurrentCurve = TimeCurrentCurve()
    curve.parse(points)
    return curve


def read_voltage_curve(table: QtWidgets.QTableWidget) -> TimeVoltageCurve:
    """Build a validated voltage characteristic from an editor table.

    :param table: Voltage and time values.
    :return: Validated curve.
    """
    points: list[list[float]] = list()
    for row in range(table.rowCount()):
        voltage: QtWidgets.QTableWidgetItem | None = table.item(row, 0)
        time: QtWidgets.QTableWidgetItem | None = table.item(row, 1)
        if voltage is None or time is None:
            raise ValueError(table.tr('Each point needs a voltage and time.'))
        else:
            points.append([float(voltage.text()), float(time.text())])
    curve: TimeVoltageCurve = TimeVoltageCurve()
    curve.parse(points)
    return curve


class RelayDeviceEditor(TemplateDeviceEditor):
    """Edit relay properties and its two tabulated time-current curves."""

    def __init__(self, api_object: OvercurrentRelayDevice, circuit: MultiCircuit) -> None:
        """Build the curve tables from the current relay settings.

        :param api_object: Relay being edited.
        :param circuit: Circuit containing the relay.
        :return: None.
        """
        TemplateDeviceEditor.__init__(self, api_object=api_object, circuit=circuit)
        icon_name: str = 'protection_recloser' if isinstance(api_object, RecloserDevice) else 'protection_relay'
        self.setWindowIcon(QtGui.QIcon(f':/Icons/icons/{icon_name}.png'))
        self.relay: OvercurrentRelayDevice = api_object
        page: QtWidgets.QWidget = QtWidgets.QWidget(self.tab_widget)
        self.curve_ui: Ui_RelayDeviceEditorForm = Ui_RelayDeviceEditorForm()
        self.curve_ui.setupUi(page)
        self.curve_stack: QtWidgets.QStackedWidget = self.curve_ui.curve_stack
        self.curve_selector: QtWidgets.QComboBox = self.curve_ui.curve_selector
        self.phase_table: QtWidgets.QTableWidget = self.curve_ui.phase_table
        self.ground_table: QtWidgets.QTableWidget = self.curve_ui.ground_table
        configure_curve_table(self.phase_table, api_object.phase_curve)
        configure_curve_table(self.ground_table, api_object.ground_curve)
        self.phase_delayed_table: QtWidgets.QTableWidget | None = None
        self.ground_delayed_table: QtWidgets.QTableWidget | None = None
        if isinstance(api_object, RecloserDevice):
            self.phase_delayed_table = self.curve_ui.phase_delayed_table
            self.ground_delayed_table = self.curve_ui.ground_delayed_table
            configure_curve_table(self.phase_delayed_table, api_object.phase_delayed_curve)
            configure_curve_table(self.ground_delayed_table, api_object.ground_delayed_curve)
        else:
            self.curve_stack.removeWidget(self.curve_ui.phase_delayed_table)
            self.curve_stack.removeWidget(self.curve_ui.ground_delayed_table)
        self.directional_inner_table: QtWidgets.QTableWidget = self.curve_ui.directional_inner_table
        self.phase_reset_table: QtWidgets.QTableWidget = self.curve_ui.phase_reset_table
        self.ground_reset_table: QtWidgets.QTableWidget = self.curve_ui.ground_reset_table
        self.undervoltage_table: QtWidgets.QTableWidget = self.curve_ui.undervoltage_table
        self.overvoltage_table: QtWidgets.QTableWidget = self.curve_ui.overvoltage_table
        configure_curve_table(self.directional_inner_table, api_object.directional_inner_curve)
        configure_curve_table(self.phase_reset_table, api_object.phase_reset_curve)
        configure_curve_table(self.ground_reset_table, api_object.ground_reset_curve)
        configure_curve_table(self.undervoltage_table, api_object.undervoltage_curve)
        configure_curve_table(self.overvoltage_table, api_object.overvoltage_curve)
        is_recloser: bool = isinstance(api_object, RecloserDevice)
        for table, label, icon in (
                (self.phase_table, self.tr('Phase fast') if is_recloser else self.tr('Phase'), 'protection_current_curve'),
                (self.ground_table, self.tr('Ground fast') if is_recloser else self.tr('Ground'), 'protection_current_curve'),
                (self.curve_ui.phase_delayed_table, self.tr('Phase delayed'), 'clock'),
                (self.curve_ui.ground_delayed_table, self.tr('Ground delayed'), 'clock'),
                (self.directional_inner_table, self.tr('Directional inner'), 'protection_directional'),
                (self.phase_reset_table, self.tr('Phase reset'), 'redo'),
                (self.ground_reset_table, self.tr('Ground reset'), 'redo'),
                (self.undervoltage_table, self.tr('Undervoltage'), 'protection_voltage_curve'),
                (self.overvoltage_table, self.tr('Overvoltage'), 'protection_voltage_curve')):
            if self.curve_stack.indexOf(table) >= 0:
                self.curve_selector.addItem(QtGui.QIcon(f':/Icons/icons/{icon}.png'), label)
                table.setToolTip(self.curve_selector.toolTip())
                table.itemChanged.connect(self.update_curve_plot)
                table.model().rowsInserted.connect(self.update_curve_plot)
                table.model().rowsRemoved.connect(self.update_curve_plot)
            else:
                pass
        self.curve_chart: QChart = QChart()
        self.curve_chart.legend().hide()
        self.curve_view: ProtectionChartView = ProtectionChartView(self.curve_chart, page)
        self.curve_view.setToolTip(self.tr('Preview of the selected table, including unapplied edits. '
                                           'Analytical timing modes are not shown.'))
        self.curve_view.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
        self.curve_view.setRubberBand(QChartView.RubberBand.RectangleRubberBand)
        self.curve_ui.plot_layout.addWidget(self.curve_view)
        self.curve_ui.curve_splitter.setSizes([550, 450])
        self.curve_selector.currentIndexChanged.connect(self.curve_stack.setCurrentIndex)
        self.curve_selector.currentIndexChanged.connect(self.update_curve_plot)
        self.update_curve_plot()
        self.preset_selector: QtWidgets.QComboBox = self.curve_ui.preset_selector
        populate_preset_selector(self.preset_selector)
        self.curve_ui.preset_button.clicked.connect(self.load_preset)
        self.curve_ui.add_button.clicked.connect(self.add_curve_point)
        self.curve_ui.remove_button.clicked.connect(self.remove_curve_point)
        self.curve_ui.apply_button.clicked.connect(self.apply_curves)
        self.curve_error: QtWidgets.QLabel = self.curve_ui.curve_error
        self.tab_widget.addTab(page, QtGui.QIcon(':/Icons/icons/protection_current_curve.png'),
                               self.tr('Protection curves'))

    def update_curve_plot(self) -> None:
        """Preview the selected table, including edits that have not yet been applied.

        :return: None.
        """
        self.curve_chart.removeAllSeries()
        for axis in self.curve_chart.axes():
            self.curve_chart.removeAxis(axis)
            axis.deleteLater()
        table: QtWidgets.QWidget | None = self.curve_stack.currentWidget()
        is_voltage: bool = table is self.undervoltage_table or table is self.overvoltage_table
        points: list[list[float]] = list()
        if isinstance(table, QtWidgets.QTableWidget):
            try:
                if is_voltage:
                    voltage_curve: TimeVoltageCurve = read_voltage_curve(table)
                    points = voltage_curve.to_list()
                else:
                    current_curve: TimeCurrentCurve = read_curve(table)
                    points = current_curve.to_list()
            except ValueError:
                self.curve_chart.setTitle(self.tr('Enter valid curve points to preview'))
            else:
                self.curve_chart.setTitle(self.tr('Tabulated characteristic') if points else self.tr('No curve points'))
        else:
            self.curve_chart.setTitle(self.tr('Choose a curve'))
        if is_voltage:
            x_axis: QValueAxis | QLogValueAxis = QValueAxis()
            y_axis: QValueAxis | QLogValueAxis = QValueAxis()
            x_axis.setTitleText(self.tr('Voltage (p.u.)'))
            x_axis.setRange(0.0, max(1.2, points[-1][0] * 1.1) if points else 1.2)
            y_axis.setRange(0.0, max(1.0, max(point[1] for point in points) * 1.1) if points else 1.0)
        else:
            x_axis = QLogValueAxis()
            y_axis = QLogValueAxis()
            x_axis.setBase(10.0)
            y_axis.setBase(10.0)
            x_axis.setTitleText(self.tr('Current / pickup'))
            if points:
                x_axis.setRange(points[0][0] * 0.8, points[-1][0] * 1.2)
                y_axis.setRange(min(point[1] for point in points) * 0.8,
                                max(point[1] for point in points) * 1.2)
            else:
                x_axis.setRange(0.1, 10.0)
                y_axis.setRange(0.1, 10.0)
        y_axis.setTitleText(self.tr('Time (s)'))
        self.curve_chart.addAxis(x_axis, QtCore.Qt.AlignmentFlag.AlignBottom)
        self.curve_chart.addAxis(y_axis, QtCore.Qt.AlignmentFlag.AlignLeft)
        if points:
            markers: QScatterSeries = QScatterSeries()
            markers.setMarkerSize(8.0)
            for current, time in points:
                markers.append(current, time)
            self.curve_chart.addSeries(markers)
            markers.attachAxis(x_axis)
            markers.attachAxis(y_axis)
            if is_voltage:
                edges: list[float] = [0.0]
                edges.extend(point[0] for point in points if point[0] > 0.0)
                edges.append(max(1.2, points[-1][0] * 1.1))
                for left, right in zip(edges[:-1], edges[1:]):
                    time_value: float | None = voltage_operating_time(voltage_curve, (left + right) / 2.0,
                                                                        table is self.undervoltage_table, 0.0, 0.0)
                    if time_value is not None:
                        step: QLineSeries = QLineSeries()
                        step.append(left, time_value)
                        step.append(right, time_value)
                        self.curve_chart.addSeries(step)
                        step.attachAxis(x_axis)
                        step.attachAxis(y_axis)
                    else:
                        pass
            else:
                line: QLineSeries = QLineSeries()
                for current, time in points:
                    line.append(current, time)
                self.curve_chart.addSeries(line)
                line.attachAxis(x_axis)
                line.attachAxis(y_axis)
        else:
            pass
        self.curve_view.apply_theme()

    def add_curve_point(self) -> None:
        """Add a blank point to the selected curve table.

        :return: None.
        """
        table: QtWidgets.QWidget | None = self.curve_stack.currentWidget()
        if isinstance(table, QtWidgets.QTableWidget):
            table.insertRow(table.rowCount())
        else:
            pass

    def load_preset(self) -> None:
        """Load a reference preset into the selected curve table.

        :return: None.
        """
        preset = self.preset_selector.currentData()
        table: QtWidgets.QWidget | None = self.curve_stack.currentWidget()
        if not isinstance(preset, ProtectionCurvePreset):
            self.curve_error.setText(self.tr('Choose a preset.'))
        elif table is self.phase_reset_table or table is self.ground_reset_table:
            self.curve_error.setText(self.tr('Operating presets cannot be applied to reset curves.'))
        elif table is self.undervoltage_table or table is self.overvoltage_table:
            self.curve_error.setText(self.tr('Current presets cannot be applied to voltage curves.'))
        elif isinstance(table, QtWidgets.QTableWidget):
            populate_curve_table(table, protection_curve_preset(preset))
            self.update_curve_plot()
            self.curve_error.clear()
        else:
            self.curve_error.setText(self.tr('Choose a curve.'))

    def remove_curve_point(self) -> None:
        """Remove the current row from the selected curve table.

        :return: None.
        """
        table: QtWidgets.QWidget | None = self.curve_stack.currentWidget()
        if isinstance(table, QtWidgets.QTableWidget) and table.currentRow() >= 0:
            table.removeRow(table.currentRow())
        else:
            pass

    def apply_curves(self) -> None:
        """Validate both tables before applying either curve to the relay.

        :return: None.
        """
        try:
            phase: TimeCurrentCurve = read_curve(self.phase_table)
            ground: TimeCurrentCurve = read_curve(self.ground_table)
            directional_inner: TimeCurrentCurve = read_curve(self.directional_inner_table)
            phase_reset: TimeCurrentCurve = read_curve(self.phase_reset_table)
            ground_reset: TimeCurrentCurve = read_curve(self.ground_reset_table)
            validate_reset_curve(phase_reset)
            validate_reset_curve(ground_reset)
            undervoltage: TimeVoltageCurve = read_voltage_curve(self.undervoltage_table)
            overvoltage: TimeVoltageCurve = read_voltage_curve(self.overvoltage_table)
            if isinstance(self.relay, RecloserDevice):
                if self.phase_delayed_table is None or self.ground_delayed_table is None:
                    raise ValueError(self.tr('Delayed curve tables are unavailable.'))
                else:
                    phase_delayed: TimeCurrentCurve | None = read_curve(self.phase_delayed_table)
                    ground_delayed: TimeCurrentCurve | None = read_curve(self.ground_delayed_table)
            else:
                phase_delayed = None
                ground_delayed = None
        except ValueError as error:
            self.curve_error.setText(str(error))
        else:
            self.relay.phase_curve = phase
            self.relay.ground_curve = ground
            self.relay.directional_inner_curve = directional_inner
            self.relay.phase_reset_curve = phase_reset
            self.relay.ground_reset_curve = ground_reset
            self.relay.undervoltage_curve = undervoltage
            self.relay.overvoltage_curve = overvoltage
            if isinstance(self.relay, RecloserDevice) and phase_delayed is not None and ground_delayed is not None:
                self.relay.phase_delayed_curve = phase_delayed
                self.relay.ground_delayed_curve = ground_delayed
            else:
                pass
            self.curve_error.setText('')
