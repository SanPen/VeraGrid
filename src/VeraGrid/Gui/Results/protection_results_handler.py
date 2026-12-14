# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Case-oriented navigation of protection study results."""
import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

from VeraGrid.Gui.results_model import ResultsModel
from VeraGrid.Gui.Results.protection_result_plots import ProtectionResultsPlot
from VeraGridEngine.enumerations import ResultTypes
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Protection.coordination_pair import ProtectionCoordinationPair
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import ProtectionCoordinationResults
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceResults


class ProtectionSplitterInitializer(QtCore.QObject):
    """Set the initial protection split when the tab has been laid out."""

    __slots__ = ('splitter', 'initialized', 'sizes')

    def __init__(self, splitter: QtWidgets.QSplitter, sizes: tuple[int, int] = (250, 750)) -> None:
        """Observe the splitter until its first display.

        :param splitter: Protection results splitter.
        :param sizes: Initial proportions for its two panes.
        :return: None.
        """
        QtCore.QObject.__init__(self, splitter)
        self.splitter: QtWidgets.QSplitter = splitter
        self.sizes: tuple[int, int] = sizes
        self.initialized: bool = False
        self.splitter.installEventFilter(self)

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        """Apply the initial split after Qt lays out the visible tab.

        :param watched: Object receiving the event.
        :param event: Qt event.
        :return: Whether the event was consumed.
        """
        if watched is self.splitter and event.type() == QtCore.QEvent.Type.Show and not self.initialized:
            self.initialized = True
            QtCore.QTimer.singleShot(0, self.apply_initial_sizes)
        else:
            pass
        return False

    def apply_initial_sizes(self) -> None:
        """Apply the requested proportions after the splitter is visible.

        :return: None.
        """
        self.splitter.setSizes(list(self.sizes))


class ProtectionResultsHandler:
    """Connect a protection result's case tree to its details table."""

    __slots__ = ('results', 'tree', 'table', 'model', 'devices', 'plot', 'plot_case_index')

    def __init__(self, results: ProtectionCoordinationResults | ProtectionSequenceResults,
                 tree: QtWidgets.QTreeView, table: QtWidgets.QTableView, circuit: MultiCircuit,
                 plot_layout: QtWidgets.QLayout | None = None) -> None:
        """Build the study tree.

        :param results: Protection study results.
        :param tree: Case and report navigation tree.
        :param table: Table displaying the selected result.
        :param circuit: Circuit used to resolve device names.
        :param plot_layout: Optional Designer-owned plot layout.
        :return: None.
        """
        self.results: ProtectionCoordinationResults | ProtectionSequenceResults = results
        self.tree: QtWidgets.QTreeView = tree
        self.table: QtWidgets.QTableView = table
        self.devices, _ = circuit.get_all_elements_dict()
        self.plot_case_index: int = -1
        self.plot: ProtectionResultsPlot | None = None
        if plot_layout is not None:
            while plot_layout.count():
                item: QtWidgets.QLayoutItem | None = plot_layout.takeAt(0)
                item_widget: QtWidgets.QWidget | None = item.widget() if item is not None else None
                if item_widget is not None:
                    item_widget.deleteLater()
                else:
                    pass
            self.plot = ProtectionResultsPlot(plot_layout.parentWidget(), circuit)
            plot_layout.addWidget(self.plot.view)
            self.plot.clear()
        else:
            pass
        self.model: QtGui.QStandardItemModel = QtGui.QStandardItemModel(tree)
        cases: QtGui.QStandardItem = QtGui.QStandardItem('Cases')
        cases.setEditable(False)
        self.model.appendRow(cases)
        if isinstance(results, ProtectionSequenceResults):
            for index, name in enumerate(results.case_names):
                case: QtGui.QStandardItem = self.add_item(cases, f'{name} [{results.case_status[index]}]', (None, index))
                case.setToolTip(f'Fault: {results.case_fault_names[index]}')
                self.add_item(case, 'Events', (ResultTypes.ProtectionSequenceReport, index))
                self.add_item(case, 'Event targets', ('targets', index))
                self.add_item(case, 'Fault state', (ResultTypes.ProtectionSequenceFinalState, index))
                self.add_item(case, 'Switches', (ResultTypes.ProtectionSequenceSwitchStates, index))
                self.add_item(case, 'Protection devices', ('participants', index))
        else:
            fault_items: dict[str, QtGui.QStandardItem] = dict()
            for index, label in enumerate(results.case_labels):
                fault_id: str = results.case_fault_idtags[index]
                fault_item: QtGui.QStandardItem | None = fault_items.get(fault_id, None)
                if fault_item is None:
                    fault_name: str = self.device_name(fault_id)
                    if fault_name == fault_id:
                        fault_name = label.split(' | ')[0].rsplit(' (', 1)[0]
                    else:
                        pass
                    fault_item = QtGui.QStandardItem(fault_name)
                    fault_item.setEditable(False)
                    fault_item.setToolTip(f'Fault ID: {fault_id}')
                    cases.appendRow(fault_item)
                    fault_items[fault_id] = fault_item
                else:
                    pass
                pair_id: str = results.case_pair_idtags[index]
                pair_name: str = self.device_name(pair_id)
                if pair_name == pair_id:
                    pair_name = label.split(' | ')[-1].rsplit(' (', 1)[0]
                else:
                    pass
                case = self.add_item(fault_item, f'{pair_name} [{results.case_status[index]}]', (None, index))
                case.setToolTip(f'Pair ID: {pair_id}')
                for title, result_type in (('Coordination', ResultTypes.ProtectionCoordinationReport),
                                           ('Fuse operation', ResultTypes.ProtectionFusePhaseReport),
                                           ('Fuse phase coordination', ResultTypes.ProtectionFusePairReport),
                                           ('Negative-sequence current', ResultTypes.ProtectionNegativeSequenceReport),
                                           ('Voltage', ResultTypes.ProtectionVoltageReport),
                                           ('Reverse power', ResultTypes.ProtectionPowerReport),
                                           ('Negative-sequence voltage', ResultTypes.ProtectionNegativeVoltageReport),
                                           ('Directional overcurrent', ResultTypes.ProtectionDirectionalReport),
                                           ('Distance', ResultTypes.ProtectionDistanceReport),
                                           ('Distance zones', ResultTypes.ProtectionDistanceZonesReport),
                                           ('Pickup', ResultTypes.ProtectionSensitivityReport)):
                    report: QtGui.QStandardItem = self.add_item(case, title, (result_type, index))
                    if result_type != ResultTypes.ProtectionSensitivityReport:
                        self.add_item(report, 'Availability (1 = available)', (result_type, index, True))
                    else:
                        pass
            # Older reports may not contain the identifiers needed to associate fuse rows with cases.
            if (len(results.fuse_values) and not len(results.fuse_fault_idtags)) or (len(results.phase_pair_values) and not len(results.phase_pair_fault_idtags)) or not len(results.case_labels):
                historical: QtGui.QStandardItem = QtGui.QStandardItem('Historical reports')
                historical.setEditable(False)
                self.model.appendRow(historical)
                for result_types in results.available_results.values():
                    for result_type in result_types:
                        self.add_item(historical, result_type.value, (result_type, -1))
            else:
                pass
        tree.setModel(self.model)
        tree.expand(self.model.indexFromItem(cases))
        table.setModel(None)

    def add_item(self, parent: QtGui.QStandardItem, text: str, data: tuple) -> QtGui.QStandardItem:
        """Append a non-editable tree item with its selection metadata.

        :param parent: Parent tree item.
        :param text: Display text.
        :param data: Result type and case index.
        :return: New tree item.
        """
        item: QtGui.QStandardItem = QtGui.QStandardItem(text)
        item.setEditable(False)
        item.setData(data, QtCore.Qt.ItemDataRole.UserRole)
        parent.appendRow(item)
        return item

    def select(self, index: QtCore.QModelIndex) -> None:
        """Display the selected case or report.

        :param index: Selected tree index.
        :return: None.
        """
        selection: object = index.data(QtCore.Qt.ItemDataRole.UserRole)
        if not isinstance(selection, tuple):
            self.table.setModel(None)
            if self.plot is not None:
                self.plot.clear()
                self.plot_case_index = -1
            else:
                pass
        else:
            result_type, case_index = selection[:2]
            availability: bool = len(selection) == 3 and selection[2] is True
            # Keep the chart for this case while navigating its individual tables.
            if self.plot is not None and case_index != self.plot_case_index:
                if case_index < 0:
                    self.plot.clear()
                elif isinstance(self.results, ProtectionSequenceResults):
                    self.plot.show_timeline(self.results, case_index)
                else:
                    self.plot.show_coordination(self.results, case_index)
                self.plot_case_index = case_index
            else:
                pass
            if result_type is None:
                self.show_case(case_index)
            elif result_type == 'participants' and isinstance(self.results, ProtectionSequenceResults):
                rows: np.ndarray = np.flatnonzero(self.results.participant_case_indices == case_index)
                self.show_properties(['Protection device'], [[self.device_name(str(self.results.participant_device_idtags[row]))] for row in rows])
            elif result_type == 'targets' and isinstance(self.results, ProtectionSequenceResults):
                rows = np.flatnonzero(self.results.event_case_indices == case_index)
                target_rows: list[list[str]] = list()
                for position, row in enumerate(rows):
                    selected_targets: np.ndarray = np.flatnonzero(self.results.target_event_indices == row)
                    for target_index in selected_targets:
                        target_rows.append([str(position + 1), str(self.results.target_values[target_index])])
                    if not len(self.results.target_event_indices) and row < len(self.results.event_targets):
                        for target in str(self.results.event_targets[row]).split(', '):
                            if target:
                                target_rows.append([str(position + 1), target])
                            else:
                                pass
                    else:
                        pass
                self.show_properties(['Event', 'Target'], target_rows)
            elif result_type == ResultTypes.ProtectionSequenceReport and case_index >= 0 and isinstance(self.results, ProtectionSequenceResults):
                rows = np.flatnonzero(self.results.event_case_indices == case_index)
                values: list[list[str]] = list()
                for row in rows:
                    if row < len(self.results.event_actions):
                        action: str = str(self.results.event_actions[row])
                    else:
                        label: str = str(self.results.labels[row])
                        case_prefix: str = f'{self.results.case_names[case_index]} ({self.results.case_idtags[case_index][:8]}) | '
                        if label.startswith(case_prefix):
                            label = label[len(case_prefix):]
                        else:
                            pass
                        fault_prefix: str = str(self.results.case_fault_names[case_index]) + ' | '
                        if label.startswith(fault_prefix):
                            label = label[len(fault_prefix):]
                        else:
                            pass
                        action = label.split(' | ')[0]
                    values.append([f'{self.results.times[row]:g}', action, self.device_name(str(self.results.event_device_idtags[row])),
                                   self.device_name(str(self.results.event_switch_idtags[row]))])
                self.show_properties(['Time (s)', 'Action', 'Protection device', 'Switch'], values)
            elif isinstance(result_type, ResultTypes):
                result_table = self.results.mdl(result_type)
                if case_index >= 0 and isinstance(self.results, ProtectionSequenceResults):
                    if result_type == ResultTypes.ProtectionSequenceReport:
                        rows = np.flatnonzero(self.results.event_case_indices == case_index)
                    elif result_type == ResultTypes.ProtectionSequenceSwitchStates:
                        rows = np.flatnonzero(self.results.switch_case_indices == case_index)
                    else:
                        rows = np.array([case_index], dtype=int)
                    result_table = result_table.slice_rows(rows)
                    if result_type == ResultTypes.ProtectionSequenceSwitchStates:
                        result_table.index_c = np.array([self.device_name(str(self.results.switch_idtags[row])) for row in rows], dtype=str)
                    else:
                        result_table.index_c = np.array(['Fault'], dtype=str)
                elif case_index >= 0 and isinstance(self.results, ProtectionCoordinationResults):
                    fault_id: str = str(self.results.case_fault_idtags[case_index])
                    pair_id: str = str(self.results.case_pair_idtags[case_index])
                    if result_type == ResultTypes.ProtectionFusePhaseReport:
                        matches: np.ndarray = np.flatnonzero((self.results.fault_idtags == fault_id) & (self.results.pair_idtags == pair_id))
                        device_ids: list[str] = list()
                        if len(matches) and len(self.results.primary_device_idtags) == len(self.results.labels):
                            device_ids = [str(self.results.primary_device_idtags[matches[0]]), str(self.results.backup_device_idtags[matches[0]])]
                        else:
                            pass
                        if len(self.results.fuse_fault_idtags) == len(self.results.fuse_values):
                            rows = np.flatnonzero((self.results.fuse_fault_idtags == fault_id) & np.isin(self.results.fuse_device_idtags, device_ids))
                        else:
                            rows = np.array([], dtype=int)
                        result_table = result_table.slice_rows(rows)
                        result_table.index_c = np.array([self.device_name(str(self.results.fuse_device_idtags[row])) for row in rows], dtype=str)
                    elif result_type == ResultTypes.ProtectionFusePairReport:
                        if len(self.results.phase_pair_fault_idtags) == len(self.results.phase_pair_values):
                            rows = np.flatnonzero((self.results.phase_pair_fault_idtags == fault_id) & (self.results.phase_pair_pair_idtags == pair_id))
                        else:
                            rows = np.array([], dtype=int)
                        result_table = result_table.slice_rows(rows)
                        result_table.index_c = np.array(['ABC'[row % 3] for row in rows], dtype=str)
                    else:
                        rows = np.flatnonzero((self.results.fault_idtags == fault_id) & (self.results.pair_idtags == pair_id))
                        result_table = result_table.slice_rows(rows)
                        result_table.index_c = np.array(['Result' for row in rows], dtype=str)
                else:
                    pass
                if availability and isinstance(self.results, ProtectionCoordinationResults):
                    if result_type == ResultTypes.ProtectionCoordinationReport:
                        available: np.ndarray = self.results.values_valid
                    elif result_type == ResultTypes.ProtectionFusePhaseReport:
                        available = self.results.fuse_values_valid
                    elif result_type == ResultTypes.ProtectionFusePairReport:
                        available = self.results.phase_pair_values_valid
                    elif result_type == ResultTypes.ProtectionNegativeSequenceReport:
                        available = self.results.negative_values_valid
                    elif result_type == ResultTypes.ProtectionVoltageReport:
                        available = self.results.voltage_values_valid
                    elif result_type == ResultTypes.ProtectionPowerReport:
                        available = self.results.power_values_valid
                    elif result_type == ResultTypes.ProtectionNegativeVoltageReport:
                        available = self.results.negative_voltage_values_valid
                    elif result_type == ResultTypes.ProtectionDirectionalReport:
                        available = self.results.directional_values_valid
                    elif result_type == ResultTypes.ProtectionDistanceReport:
                        available = self.results.distance_values_valid
                    else:
                        available = self.results.distance_zone_values_valid
                    result_table.data_c = available[rows, :].astype(float)
                    if result_type in (ResultTypes.ProtectionCoordinationReport, ResultTypes.ProtectionFusePairReport):
                        result_table.data_c = np.column_stack((result_table.data_c, np.ones(len(rows), dtype=float)))
                    else:
                        pass
                else:
                    pass
                self.table.setModel(ResultsModel(result_table, parent=self.table))
                self.table.resizeColumnsToContents()
            else:
                self.table.setModel(None)

    def device_name(self, idtag: str) -> str:
        """Resolve a device ID, retaining it when the circuit no longer contains the device.

        :param idtag: Saved device identifier.
        :return: Device name or identifier.
        """
        device = self.devices.get(idtag, None)
        if device is None:
            return str(idtag)
        else:
            return device.name

    def show_case(self, index: int) -> None:
        """Show identifiers and execution diagnostics for a case.

        :param index: Case index.
        :return: None.
        """
        if isinstance(self.results, ProtectionSequenceResults):
            clearing_time: float = self.results.case_clearing_times[index]
            group_id: str = self.results.case_group_idtags[index]
            values: list[list[str]] = [
                ['Case', self.results.case_names[index]], ['Fault', self.results.case_fault_names[index]],
                ['Protection group', self.device_name(group_id) if group_id else 'All active devices'],
                ['Fault clearing time', f'{clearing_time:g} s' if self.results.case_temporary_fault[index] else 'Permanent fault'],
                ['Status', self.results.case_status[index]], ['Error', self.results.case_errors[index]]]
        else:
            pair_id: str = self.results.case_pair_idtags[index]
            pair = self.devices.get(pair_id, None)
            values = [['Fault', self.device_name(self.results.case_fault_idtags[index])],
                      ['Pair', self.device_name(pair_id)]]
            if isinstance(pair, ProtectionCoordinationPair):
                values.append(['Primary', pair.primary.name if pair.primary is not None else 'Not set'])
                values.append(['Backup', pair.backup.name if pair.backup is not None else 'Not set'])
            else:
                pass
            matches: np.ndarray = np.flatnonzero((self.results.fault_idtags == self.results.case_fault_idtags[index]) &
                                                 (self.results.pair_idtags == pair_id))
            if len(matches) == 1 and self.results.values_valid[matches[0], 8]:
                outcome: str = 'Coordinated' if self.results.values[matches[0], 8] else 'Not coordinated'
            else:
                outcome = 'Not determined'
            values.append(['Coordination', outcome])
            values.append(['Status', self.results.case_status[index]])
            values.append(['Error', self.results.case_errors[index]])
        self.show_properties(['Property', 'Value'], values)

    def show_properties(self, columns: list[str], rows: list[list[str]]) -> None:
        """Display textual case details without coercing them to numbers.

        :param columns: Column headings.
        :param rows: Textual table rows.
        :return: None.
        """
        model: QtGui.QStandardItemModel = QtGui.QStandardItemModel(self.table)
        model.setHorizontalHeaderLabels(columns)
        for row in rows:
            items: list[QtGui.QStandardItem] = [QtGui.QStandardItem(str(value)) for value in row]
            for item in items:
                item.setEditable(False)
            model.appendRow(items)
        self.table.setModel(model)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)
