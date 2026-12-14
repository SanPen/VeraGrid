# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise the protection results browser against real study results."""
from pathlib import Path

import numpy as np
from PySide6 import QtCore, QtWidgets
from PySide6.QtCharts import QLineSeries, QScatterSeries

from VeraGrid.Gui.Results.protection_results_handler import ProtectionResultsHandler, ProtectionSplitterInitializer
from VeraGrid.Gui.Icons.icon_associations import SIMULATION_ICONS_DICT
from VeraGrid.Gui.Results.results_tab_ui import Ui_ResultsTabWidget
from VeraGridEngine.enumerations import DeviceType, SimulationTypes
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.veragrid.zip_interface import load_session_driver_objects
from VeraGridEngine.api import save_file
from VeraGrid.Session.session import SimulationSession
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import ProtectionCoordinationDriver, CoordinationPair
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_options import ShortCircuitOptions


def test_protection_case_tree_and_details() -> None:
    """Navigate actual sequence and coordination results by case.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(['test', '-platform', 'offscreen'])
    source: Path = Path(__file__).resolve().parents[3] / 'examples/protection/relay_coordination.veragrid'
    grid = FileOpen(str(source)).open()
    short_circuit: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), PowerFlowOptions(), None, None)
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(short_circuit)
    sequence.run()
    coordination: ProtectionCoordinationDriver = ProtectionCoordinationDriver(short_circuit)
    coordination.run()
    tree: QtWidgets.QTreeView = QtWidgets.QTreeView()
    table: QtWidgets.QTableView = QtWidgets.QTableView()
    browser: ProtectionResultsHandler = ProtectionResultsHandler(sequence.results, tree, table, grid)
    cases = browser.model.item(0)
    assert cases.rowCount() == len(sequence.results.case_names) > 0
    case = cases.child(0)
    browser.select(case.index())
    assert table.model().rowCount() == 6
    browser.select(case.child(0).index())
    assert table.model().columnCount() == 4
    assert table.model().rowCount() == sum(sequence.results.event_case_indices == 0)
    if table.model().rowCount() > 0:
        assert table.model().index(0, 1).data() == sequence.results.event_actions[0]
    browser.select(case.child(1).index())
    assert table.model().columnCount() == 2
    target_count = sum(sequence.results.event_case_indices[event] == 0 for event in sequence.results.target_event_indices)
    assert table.model().rowCount() == target_count
    browser.select(case.child(3).index())
    assert table.model().rowCount() == sum(sequence.results.switch_case_indices == 0)
    browser = ProtectionResultsHandler(coordination.results, tree, table, grid)
    cases = browser.model.item(0)
    assert cases.rowCount() > 0
    assert sum(cases.child(i).rowCount() for i in range(cases.rowCount())) == len(coordination.results.case_status)
    fault = cases.child(0)
    case = fault.child(0)
    assert fault.text() == grid.short_circuit_event[0].name
    assert ' | ' not in case.text()
    browser.select(case.child(0).index())
    assert table.model().rowCount() == 1
    assert table.model().headerData(0, QtCore.Qt.Orientation.Vertical) == '0: Result'
    browser.select(case.child(0).child(0).index())
    assert table.model().table.data[0, 8] == float(coordination.results.values_valid[0, 8])

    assert SIMULATION_ICONS_DICT[SimulationTypes.ProtectionCoordination_run].endswith('/protection.png')
    assert SIMULATION_ICONS_DICT[SimulationTypes.ProtectionSequence_run].endswith('/protection_sequence.png')
    assert app is not None


def test_fuse_report_is_scoped_to_the_selected_case(tmp_path: Path) -> None:
    """Show only the fuse belonging to the selected fault and pair.

    :param tmp_path: Temporary project directory.
    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(['test', '-platform', 'offscreen'])
    source: Path = Path(__file__).resolve().parents[3] / 'examples/protection/fuse_recloser.veragrid'
    grid = FileOpen(str(source)).open()
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), PowerFlowOptions(), None, None)
    driver: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault)
    driver.run()
    tree: QtWidgets.QTreeView = QtWidgets.QTreeView()
    table: QtWidgets.QTableView = QtWidgets.QTableView()
    browser: ProtectionResultsHandler = ProtectionResultsHandler(driver.results, tree, table, grid)
    case = browser.model.item(0).child(0).child(0)
    browser.select(case.child(1).index())
    assert table.model().rowCount() == 1
    assert table.model().headerData(0, QtCore.Qt.Orientation.Vertical) == '0: Lateral fuse'
    output: Path = tmp_path / 'fuse_results.veragrid'
    save_file(grid, str(output), drivers_to_save=[driver.get_save_data()])
    restored = FileOpen(str(output)).open()
    session: SimulationSession = SimulationSession()
    data = load_session_driver_objects(file_name_zip=str(output), session_name=driver.name, study_name=driver.tpe.value)
    logger = session.register_driver_from_disk_data(restored, driver.tpe.value, data)
    assert not logger.has_errors()
    loaded = session.get_driver(driver.tpe)
    browser = ProtectionResultsHandler(loaded.results, tree, table, restored)
    browser.select(browser.model.item(0).child(0).child(0).child(1).index())
    assert table.model().rowCount() == 1
    assert table.model().headerData(0, QtCore.Qt.Orientation.Vertical) == '0: Lateral fuse'
    assert app is not None


def test_protection_splitter_initializes_after_show_and_keeps_user_adjustments() -> None:
    """Set both initial proportions and retain manually chosen splits.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(['test', '-platform', 'offscreen'])
    window: QtWidgets.QWidget = QtWidgets.QWidget()
    ui: Ui_ResultsTabWidget = Ui_ResultsTabWidget()
    ui.setupUi(window)
    splitter: QtWidgets.QSplitter = ui.protectionResultsSplitter
    initializer: ProtectionSplitterInitializer = ProtectionSplitterInitializer(splitter)
    details: QtWidgets.QSplitter = ui.protectionDetailsSplitter
    details_initializer: ProtectionSplitterInitializer = ProtectionSplitterInitializer(details, sizes=(600, 400))
    splitter.setSizes([500, 500])
    details.setSizes([500, 500])
    window.resize(1600, 900)
    window.show()
    app.processEvents()
    ui.resultsTabWidget.setCurrentWidget(ui.protectionResultsTab)
    app.processEvents()
    app.processEvents()
    sizes: list[int] = splitter.sizes()
    assert abs(sizes[0] / sum(sizes) - 0.25) < 0.01
    details_sizes: list[int] = details.sizes()
    assert abs(details_sizes[0] / sum(details_sizes) - 0.6) < 0.01
    splitter.setSizes([400, 600])
    details.setSizes([300, 700])
    ui.resultsTabWidget.setCurrentIndex(0)
    ui.resultsTabWidget.setCurrentWidget(ui.protectionResultsTab)
    app.processEvents()
    app.processEvents()
    sizes = splitter.sizes()
    assert abs(sizes[0] / sum(sizes) - 0.4) < 0.01
    details_sizes = details.sizes()
    assert abs(details_sizes[0] / sum(details_sizes) - 0.3) < 0.01
    assert initializer.initialized and details_initializer.initialized
    window.close()


def test_selected_protection_case_plots(tmp_path: Path) -> None:
    """Plot actual fault-stage points and independent sequence events.

    :param tmp_path: Temporary project directory.
    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(['test', '-platform', 'offscreen'])
    source: Path = Path(__file__).resolve().parents[3] / 'examples/protection/relay_coordination.veragrid'
    grid = FileOpen(str(source)).open()
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), PowerFlowOptions(), None, None)
    coordination: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault)
    coordination.run()
    sequence: ProtectionSequenceDriver = ProtectionSequenceDriver(fault)
    sequence.run()
    window: QtWidgets.QWidget = QtWidgets.QWidget()
    ui: Ui_ResultsTabWidget = Ui_ResultsTabWidget()
    ui.setupUi(window)
    window.resize(1400, 900)
    details_initializer: ProtectionSplitterInitializer = ProtectionSplitterInitializer(
        ui.protectionDetailsSplitter, sizes=(600, 400))
    ui.resultsTabWidget.setCurrentWidget(ui.protectionResultsTab)
    window.show()
    app.processEvents()
    browser: ProtectionResultsHandler = ProtectionResultsHandler(coordination.results, ui.protectionResultsTreeView,
        ui.protectionResultsTableView, grid, ui.protectionChartLayout)
    case = browser.model.item(0).child(0).child(0)
    browser.select(case.child(0).index())
    app.processEvents()
    assert ui.protectionResultsTableView.model() is not None
    assert browser.plot is not None
    assert ui.protectionDetailsSplitter.orientation() == QtCore.Qt.Orientation.Vertical
    assert ui.protectionResultsTableView.isVisible() and browser.plot.view.isVisible()
    details_sizes: list[int] = ui.protectionDetailsSplitter.sizes()
    assert details_initializer.initialized and abs(details_sizes[0] / sum(details_sizes) - 0.6) < 0.02
    assert 'saved study curves' in browser.plot.view.chart().title()
    assert len(browser.plot.view.chart().series()) >= 3
    first_chart = browser.plot.view.chart()
    browser.select(case.child(1).index())
    assert browser.plot.view.chart() is first_chart
    assert ui.protectionResultsTableView.model() is not None
    for suffix in ('.png', '.svg'):
        image_path: Path = tmp_path / ('coordination' + suffix)
        assert browser.plot.save_image(str(image_path))
        assert image_path.stat().st_size > 0
    assert coordination.results.plot_stage_times_valid[0].any()
    marker_times: list[float] = sorted(series.at(0).y() for series in browser.plot.view.chart().series()
                                       if isinstance(series, QScatterSeries))
    assert marker_times
    output: Path = tmp_path / 'protection_plot_results.veragrid'
    save_file(grid, str(output), drivers_to_save=[coordination.get_save_data()])
    restored = FileOpen(str(output)).open()
    session: SimulationSession = SimulationSession()
    data = load_session_driver_objects(file_name_zip=str(output), session_name=coordination.name,
                                       study_name=coordination.tpe.value)
    logger = session.register_driver_from_disk_data(restored, coordination.tpe.value, data)
    assert not logger.has_errors()
    loaded = session.get_driver(coordination.tpe)
    browser = ProtectionResultsHandler(loaded.results, ui.protectionResultsTreeView,
        ui.protectionResultsTableView, restored, ui.protectionChartLayout)
    case = browser.model.item(0).child(0).child(0)
    browser.select(case.child(0).index())
    assert browser.plot is not None
    reloaded_times: list[float] = sorted(series.at(0).y() for series in browser.plot.view.chart().series()
                                         if isinstance(series, QScatterSeries))
    assert reloaded_times == marker_times
    original_curve_x: float = next(series.at(0).x() for series in browser.plot.view.chart().series()
                                   if isinstance(series, QLineSeries))
    devices, _ = restored.get_all_elements_dict()
    primary = devices[loaded.results.primary_device_idtags[0]]
    primary.phase_pickup *= 1.5
    browser.select(case.child(0).index())
    changed_curve_x: float = next(series.at(0).x() for series in browser.plot.view.chart().series()
                                  if isinstance(series, QLineSeries))
    changed_marker_times: list[float] = sorted(series.at(0).y() for series in browser.plot.view.chart().series()
                                               if isinstance(series, QScatterSeries))
    assert changed_curve_x == original_curve_x
    assert changed_marker_times == marker_times
    loaded.results.plot_curve_pair_idtags = np.array([], dtype=str)
    browser.select(browser.model.item(0).index())
    browser.select(case.child(0).index())
    assert 'current device settings; study curves unavailable' in browser.plot.view.chart().title()
    fallback_curve_x: float = next(series.at(0).x() for series in browser.plot.view.chart().series()
                                  if isinstance(series, QLineSeries))
    assert fallback_curve_x != original_curve_x
    browser.select(browser.model.item(0).index())
    browser.select(case.child(0).index())
    browser = ProtectionResultsHandler(sequence.results, ui.protectionResultsTreeView,
        ui.protectionResultsTableView, grid, ui.protectionChartLayout)
    case = browser.model.item(0).child(0)
    assert all(case.child(index).text() != 'Event timeline' for index in range(case.rowCount()))
    browser.select(case.child(0).index())
    assert ui.protectionResultsTableView.model() is not None
    assert browser.plot is not None
    assert 'sequence' in browser.plot.view.chart().title().lower()
    assert sum(series.count() for series in browser.plot.view.chart().series()) == sum(sequence.results.event_case_indices == 0) + 1
    window.close()
    assert app is not None


def test_explicit_pairs_keep_distinct_plot_cases() -> None:
    """Navigate two API-created pairs that share the same fault.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(['test', '-platform', 'offscreen'])
    source: Path = Path(__file__).resolve().parents[3] / 'examples/protection/relay_coordination.veragrid'
    grid = FileOpen(str(source)).open()
    fault: ShortCircuitDriver = ShortCircuitDriver(grid, ShortCircuitOptions(), PowerFlowOptions(), None, None)
    database_study: ProtectionCoordinationDriver = ProtectionCoordinationDriver(fault)
    database_study.run()
    relays = grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    first: CoordinationPair = CoordinationPair(relays[0], relays[1], 0.3)
    second: CoordinationPair = CoordinationPair(relays[1], relays[0], 0.3)
    driver: ProtectionCoordinationDriver = ProtectionCoordinationDriver(database_study.short_circuit, [first, second])
    driver.run()
    assert first.idtag != second.idtag
    window: QtWidgets.QWidget = QtWidgets.QWidget()
    ui: Ui_ResultsTabWidget = Ui_ResultsTabWidget()
    ui.setupUi(window)
    browser: ProtectionResultsHandler = ProtectionResultsHandler(driver.results, ui.protectionResultsTreeView,
        ui.protectionResultsTableView, grid, ui.protectionChartLayout)
    fault_item = browser.model.item(0).child(0)
    first_case = fault_item.child(0)
    second_case = fault_item.child(1)
    browser.select(first_case.child(0).index())
    assert browser.plot is not None
    first_labels: list[str] = [series.name() for series in browser.plot.view.chart().series()
                               if isinstance(series, QLineSeries)]
    browser.select(second_case.child(0).index())
    second_labels: list[str] = [series.name() for series in browser.plot.view.chart().series()
                                if isinstance(series, QLineSeries)]
    assert any(relays[0].name in name and 'clearing' in name for name in first_labels)
    assert any(relays[1].name in name and 'clearing' in name for name in second_labels)
    window.close()
    assert app is not None
