import numpy as np
from pathlib import Path
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Gui.object_model import DeviceSelectorDelegate
from VeraGrid.Gui.results_model import ResultsModel
from VeraGrid.Gui.CatalogueElementsDialogue.catalogue_elements_dialogue import CatalogueElementsSelectionDialogue
from VeraGrid.Gui.DeviceEditors.HarmonicSpectrumEditor.harmonic_spectrum_editor import HarmonicSpectrumEditor
from VeraGridEngine.api import open_file, save_file
from VeraGridEngine.Devices import Bus, Generator, HarmonicSpectrum, Line, Load, MultiCircuit
from VeraGridEngine.enumerations import DeviceType, PrpCat, ResultTypes, SimulationTypes
from VeraGridEngine.Templates.Infrastructure.harmonic_spectra import get_harmonic_spectrum_templates
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_results import Harmonics3phaseResults
from VeraGridEngine.Simulations.results_table import ResultsTable
from tests.GUI.test_opf_to_power_flow_copy_gui import wait_for_simulation


def test_spectrum_database_edit_and_project_roundtrip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Create a spectrum through the database, assign it to a load, and reopen it.

    :param qt_app: Shared Qt application.
    :param tmp_path: Temporary project directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(name='source', Vnom=20.0, is_slack=True))
    bus: Bus = grid.add_bus(Bus(name='load bus', Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=bus, r=0.01, x=0.05))
    grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    load: Load = grid.add_load(bus=bus, api_obj=Load(P=3.0, Q=0.3))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit = grid
    gui.database_tab.setup_objects_tree()
    filter_index: int = gui.database_tab.ui.dbFilterComboBox.findData(PrpCat.Harmonics)
    assert filter_index >= 0
    gui.database_tab.ui.dbFilterComboBox.setCurrentIndex(filter_index)
    generator_model = gui.database_tab.create_objects_model(grid.generators, DeviceType.GeneratorDevice)
    assert {'name', 'harmonic_spectrum', 'R1', 'X1', 'R2', 'X2', 'R0', 'X0'}.issubset(generator_model.attributes)
    for prop in grid.generators[0].property_list:
        if prop.name in ('harmonic_spectrum', 'conn', 'R1', 'X1', 'R2', 'X2', 'R0', 'X0'):
            assert PrpCat.Harmonics in prop.category
        else:
            pass
    gui.database_tab.ui.dbFilterComboBox.setCurrentIndex(gui.database_tab.ui.dbFilterComboBox.findData(PrpCat.All))
    tree = gui.database_tab.ui.dataStructuresTreeView
    model = tree.model()
    spectrum_index: QtCore.QModelIndex = QtCore.QModelIndex()
    for group in range(model.rowCount()):
        parent: QtCore.QModelIndex = model.index(group, 0)
        for row in range(model.rowCount(parent)):
            index: QtCore.QModelIndex = model.index(row, 0, parent)
            if index.data(QtCore.Qt.ItemDataRole.UserRole) == DeviceType.HarmonicSpectrumDevice:
                spectrum_index = index
            else:
                pass
    assert spectrum_index.isValid()
    tree.setCurrentIndex(spectrum_index)
    gui.database_tab.view_objects_data()
    gui.database_tab.add_objects()
    assert len(grid.harmonic_spectra) == 1
    spectrum_model = gui.database_tab.create_objects_model(grid.harmonic_spectra, DeviceType.HarmonicSpectrumDevice)
    assert 'entries' not in spectrum_model.attributes
    editor: HarmonicSpectrumEditor = HarmonicSpectrumEditor(grid.harmonic_spectra[0])
    for row, values in enumerate((('5', '0.2', '30'), ('7', '0.1', '-90'))):
        editor.add_row()
        for column, value in enumerate(values):
            editor.table.item(row, column).setText(value)
    editor.ui.acceptButton.click()
    load_model = gui.database_tab.create_objects_model([load], DeviceType.LoadDevice)
    spectrum_column: int = load_model.attributes.index('harmonic_spectrum')
    assert isinstance(gui.database_tab.ui.dataStructureTableView.itemDelegateForColumn(spectrum_column), DeviceSelectorDelegate)
    assert load_model.setData(load_model.index(0, spectrum_column), grid.harmonic_spectra[0])
    filename: str = str(tmp_path / 'spectrum.veragrid')
    save_file(grid, filename)
    restored: MultiCircuit = open_file(filename)
    assert restored.loads[0].harmonic_spectrum is restored.harmonic_spectra[0]
    assert restored.harmonic_spectra[0].entries == '5,0.2,30;7,0.1,-90'
    gui.circuit = restored
    gui.settings_window.harmonics_ui.harmonics_use_spectra_checkBox.setChecked(True)
    gui.harmonics_3ph_action.trigger()
    wait_for_simulation(gui, qt_app, SimulationTypes.Harmonics3phase_run, 60.0)
    _, results = gui.session.get_driver_results(SimulationTypes.Harmonics3phase_run)
    assert results is not None
    np.testing.assert_array_equal(results.orders, [5.0, 7.0])
    gui.circuit = MultiCircuit()
    gui.close()


def test_harmonics_action_runs_and_exposes_results(qt_app: QtWidgets.QApplication) -> None:
    """Run the actual GUI action and check that the result tree exposes the study.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    source: Bus = grid.add_bus(Bus(name='source', Vnom=20.0, is_slack=True))
    target: Bus = grid.add_bus(Bus(name='target', Vnom=20.0))
    grid.add_line(Line(bus_from=source, bus_to=target, r=0.01, x=0.05))
    slack_generator: Generator = grid.add_generator(bus=source, api_obj=Generator(vset=1.0))
    spectrum: HarmonicSpectrum = HarmonicSpectrum(entries='5,0.2,30')
    grid.add_element(spectrum)
    slack_generator.harmonic_spectrum = spectrum
    load: Load = Load(P=3.0, Q=0.3, P1=1.0, P2=1.0, P3=1.0, Q1=0.1, Q2=0.1, Q3=0.1)
    load.harmonic_spectrum = spectrum
    grid.add_load(bus=target, api_obj=load)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit = grid
    assert gui.harmonics_3ph_action in gui.pf_menu_button.menu().actions()
    assert not gui.harmonics_3ph_action.icon().isNull()
    assert not gui.harmonics_3ph_action.icon().pixmap(48, 48).isNull()
    assert gui.settings_window.harmonics_widget.isAncestorOf(gui.settings_window.harmonics_ui.harmonics_selection_widget)
    gui.settings_window.harmonics_ui.harmonics_use_spectra_checkBox.setChecked(False)
    assert gui.settings_window.harmonics_ui.harmonics_selection_widget.isEnabled()
    for index in range(gui.settings_window.harmonics_ui.harmonics_orders_listWidget.count()):
        item: QtWidgets.QListWidgetItem = gui.settings_window.harmonics_ui.harmonics_orders_listWidget.item(index)
        item.setCheckState(QtCore.Qt.CheckState.Checked if item.data(QtCore.Qt.ItemDataRole.UserRole) == 5.0
                           else QtCore.Qt.CheckState.Unchecked)
    gui.settings_window.harmonics_ui.harmonics_order_doubleSpinBox.setValue(7.5)
    gui.settings_window.harmonics_ui.harmonics_add_order_pushButton.click()
    count: int = gui.settings_window.harmonics_ui.harmonics_orders_listWidget.count()
    gui.settings_window.harmonics_ui.harmonics_add_order_pushButton.click()
    assert gui.settings_window.harmonics_ui.harmonics_orders_listWidget.count() == count
    gui.harmonics_3ph_action.trigger()
    wait_for_simulation(gui, qt_app, SimulationTypes.Harmonics3phase_run, 60.0)
    driver, results = gui.session.get_driver_results(SimulationTypes.Harmonics3phase_run)
    assert driver is not None and results is not None
    assert any('Harmonic spectrum on slack generator ignored' in entry.msg for entry in driver.logger.entries)
    np.testing.assert_array_equal(results.orders, [5.0, 7.5])
    np.testing.assert_allclose(results.voltage[1], 0.0, atol=1e-12)
    assert ResultTypes.HarmonicVoltageTHDA in gui.available_results_dict[SimulationTypes.Harmonics3phase_run]
    gui.circuit = MultiCircuit()
    gui.close()


def test_catalogue_and_spectrum_editor(qt_app: QtWidgets.QApplication) -> None:
    """Import a template, edit a copy, and retain its validated values.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    dialog: CatalogueElementsSelectionDialogue = CatalogueElementsSelectionDialogue(None, grid)
    root = dialog._model.invisibleRootItem()
    category = next(root.child(row) for row in range(root.rowCount()) if root.child(row).text() == 'Harmonic spectra')
    assert not category.icon().isNull()
    assert all('OpenDSS' not in category.child(row).text() for row in range(category.rowCount()))
    category.child(0).setCheckState(QtCore.Qt.CheckState.Checked)
    dialog.on_accept()
    assert len(grid.harmonic_spectra) == 1
    spectrum: HarmonicSpectrum = grid.harmonic_spectra[0]
    editor: HarmonicSpectrumEditor = HarmonicSpectrumEditor(spectrum)
    editor.table.item(0, 1).setText('0.125')
    editor.accept()
    assert spectrum.get_values()[1][0] == 0.125
    other: CatalogueElementsSelectionDialogue = CatalogueElementsSelectionDialogue(None, grid)
    assert f'Harmonic spectra|{spectrum.name}' in other.get_existing_keys()
    grid.add_element(HarmonicSpectrum(name='OpenDSS pwm6'))
    assert 'Harmonic spectra|pwm6' in other.get_existing_keys()
    editor.close()
    other.close()


def test_opendss_template_fundamental_angle_reference() -> None:
    """OpenDSS PWM angles are normalized using their fundamental phase.

    :return: None.
    """
    spectra: list[HarmonicSpectrum] = get_harmonic_spectrum_templates()
    pwm: HarmonicSpectrum = next(spectrum for spectrum in spectra if spectrum.name == 'pwm6')
    orders, values = pwm.get_values()
    assert orders[0] == 3.0
    np.testing.assert_allclose(values[0], 0.044 * np.exp(1j * np.deg2rad(-5 + 3 * 103)))
    load: HarmonicSpectrum = next(spectrum for spectrum in spectra if spectrum.name == 'defaultload')
    np.testing.assert_allclose(load.get_values()[1][0], -0.015, atol=1e-12)


def test_spectrum_editor_rejects_invalid_numeric_cells(qt_app: QtWidgets.QApplication) -> None:
    """Numeric cell edits and direct model writes cannot insert invalid values.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    editor: HarmonicSpectrumEditor = HarmonicSpectrumEditor(HarmonicSpectrum(entries='5,0.2,-30'))
    model = editor.table.model()
    for column, invalid in ((0, 'garbage'), (0, '1'), (1, '-0.1'), (1, 'nan'), (2, 'inf')):
        index: QtCore.QModelIndex = model.index(0, column)
        before: str = editor.table.item(0, column).text()
        model.setData(index, invalid, QtCore.Qt.ItemDataRole.EditRole)
        assert editor.table.item(0, column).text() == before
        assert isinstance(editor.table.itemDelegateForColumn(column).createEditor(
            editor.table, QtWidgets.QStyleOptionViewItem(), index), QtWidgets.QDoubleSpinBox)
    editor.add_row()
    assert editor.read_entries() == '5,0.2,-30;2,0,0'
    editor.close()
    assert editor.spectrum.entries == '5,0.2,-30'


def test_spectrum_editor_native_plot_updates(qt_app: QtWidgets.QApplication) -> None:
    """Render ordered spectrum stems and refresh them after numeric edits.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    editor: HarmonicSpectrumEditor = HarmonicSpectrumEditor(HarmonicSpectrum(entries='7,0.1,0;5,0.2,90'))
    chart = editor.ui.spectrumPlot
    assert chart.get_series_count() == 1
    np.testing.assert_array_equal(chart._series[0].get_x_data(), [5, 5, 5, 7, 7, 7])
    np.testing.assert_allclose(chart._series[0].get_y_data(), [0, .2, 0, 0, .1, 0])
    editor.table.item(0, 1).setText('0.4')
    np.testing.assert_allclose(chart._series[0].get_y_data(), [0, .2, 0, 0, .4, 0])
    editor.close()


def test_plot_zero_harmonic_voltage_without_cell_selection(qt_app: QtWidgets.QApplication) -> None:
    """Plot every bus, including zero-valued neutral voltages, without a selection.

    :param qt_app: Shared Qt application.
    :return: None.
    """
    results: Harmonics3phaseResults = Harmonics3phaseResults(np.array([3., 5.]), np.array(['B1', 'B2']), np.array([]))
    results.voltage[:] = 0.0
    gui: VeraGridMainGUI = VeraGridMainGUI()
    model: ResultsModel = ResultsModel(results.mdl(ResultTypes.HarmonicVoltageMagnitudeN))
    gui.results_tab.ui.resultsTableView.setModel(model)
    gui.results_tab.ui.resultsTableView.clearSelection()
    gui.results_tab.plot_results()
    assert len(gui._open_plot_dialogs) == 1
    chart = gui._open_plot_dialogs[0].get_current_chart()
    assert chart.get_series_count() == 2
    assert [chart.get_series_name(i) for i in range(2)] == ['B1', 'B2']
    gui._open_plot_dialogs[0].close()
    # Ordinary power-flow voltage tables use the same plotting path.
    table: ResultsTable = ResultsTable(data=np.zeros((2, 2)), columns=np.array(['B1', 'B2']),
                                       index=np.array([1., 2.]), title='Bus voltage',
                                       cols_device_type=DeviceType.BusDevice, idx_device_type=DeviceType.NoDevice)
    gui.results_tab.ui.resultsTableView.setModel(ResultsModel(table))
    gui.results_tab.ui.resultsTableView.clearSelection()
    gui.results_tab.plot_results()
    assert gui._open_plot_dialogs[-1].get_current_chart().get_series_count() == 2
    gui._open_plot_dialogs[-1].close()
    gui.close()
