# SPDX-License-Identifier: MPL-2.0
"""Check PLEXOS project import without result files."""

from pathlib import Path

import pandas as pd
import pytest
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.import_shell import ImportShell
from VeraGrid.Gui.FileDialogues.PlexosDialogue.plexos_import import PlexosImportDialogue
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from tests.GUI.test_veragrid_project_import import ProjectImportDriver
from tests.GUI.test_multifile_import_selection import ImportController, PickerSelection


class DirectorySelection(QtCore.QObject):
    """Select an existing folder in the real Qt directory picker."""

    def __init__(self, app: QtWidgets.QApplication, directory: Path) -> None:
        """Store the directory to select.

        :param app: Qt application.
        :param directory: Directory to select.
        :return: None.
        """
        QtCore.QObject.__init__(self)
        self.app: QtWidgets.QApplication = app
        self.directory: Path = directory

    @QtCore.Slot()
    def select(self) -> None:
        """Accept the folder in the active picker.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = self.app.activeModalWidget()
        if isinstance(dialog, QtWidgets.QFileDialog):
            dialog.setDirectory(str(self.directory))
            dialog.accept()
        else:
            pass


def write_project(source: Path) -> None:
    """Create a small PLEXOS project workbook.

    :param source: Workbook destination.
    :return: None.
    """
    objects: pd.DataFrame = pd.DataFrame(
        [['Node', 'N1', ''], ['Node', 'N2', ''], ['Line', 'L1', ''],
         ['Transformer', 'T1', ''], ['Generator', 'G1', '']],
        columns=['class', 'name', 'category'])
    memberships: pd.DataFrame = pd.DataFrame(
        [['Line', 'L1', 'Node From', 'N1'], ['Line', 'L1', 'Node To', 'N2'],
         ['Transformer', 'T1', 'Node From', 'N1'], ['Transformer', 'T1', 'Node To', 'N2'],
         ['Generator', 'G1', 'Schema', 'N1']],
        columns=['parent_class', 'parent_object', 'collection', 'child_object'])
    properties: pd.DataFrame = pd.DataFrame(
        [['Node', 'N1', 'Voltage', 110, None], ['Node', 'N1', 'Fixed Load', 25, None],
         ['Node', 'N2', 'Voltage', 110, None], ['Line', 'L1', 'Max Flow', 100, None],
         ['Transformer', 'T1', 'Max Flow', 75, None],
         ['Generator', 'G1', 'Max Capacity', 80, None]],
        columns=['child_class', 'child_object', 'property', 'value', 'filename'])
    with pd.ExcelWriter(source) as writer:
        objects.to_excel(writer, sheet_name='Objects', index=False)
        memberships.to_excel(writer, sheet_name='Memberships', index=False)
        properties.to_excel(writer, sheet_name='Properties', index=False)


def test_plexos_project_import_without_results(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Import static topology and equipment without creating result profiles.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the project.
    :return: None.
    """
    source: Path = tmp_path / 'project.xlsx'
    write_project(source)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.plexos_dialogue.ui.ech_edit.setText(str(source))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.plexos_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert shell.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert driver.logs_seen
    assert len(gui.circuit.buses) == 2
    assert len(gui.circuit.lines) == 1
    assert gui.circuit.lines[0].rate == 100
    assert len(gui.circuit.transformers2w) == 1 and gui.circuit.transformers2w[0].rate == 75
    assert len(gui.circuit.loads) == 1 and gui.circuit.loads[0].P == 25
    assert len(gui.circuit.generators) == 1 and gui.circuit.generators[0].Pmax == 80
    assert gui.circuit.time_profile is None
    gui.circuit = MultiCircuit()


def test_plexos_project_import_with_results(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Import the supplied generation and load profiles when results are selected.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for project and results.
    :return: None.
    """
    source: Path = tmp_path / 'project.xlsx'
    write_project(source)
    interval: Path = tmp_path / 'Interval'
    interval.mkdir()
    (interval / 'ST Generator.Generation Sent Out.csv').write_text(
        'DATETIME,G1\n2025-01-01,40\n', encoding='utf-8')
    (interval / 'ST Node.Load.csv').write_text(
        'DATETIME,N1\n2025-01-01,20\n', encoding='utf-8')
    gui: VeraGridMainGUI = VeraGridMainGUI()
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.plexos_dialogue.ui.ech_edit.setText(str(source))
    shell.plexos_dialogue.ui.dta_edit.setText(str(tmp_path))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.plexos_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert shell.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert len(gui.circuit.buses) == 2
    assert len(gui.circuit.transformers2w) == 1 and gui.circuit.transformers2w[0].rate == 75
    assert gui.circuit.generators[0].P_prof.toarray().tolist() == [40]
    assert gui.circuit.loads[0].P_prof.toarray().tolist() == [20]
    gui.circuit = MultiCircuit()


def test_plexos_rejects_an_incomplete_selected_results_folder(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Require both interval CSV files only when a results folder is selected.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the selected paths.
    :return: None.
    """
    source: Path = tmp_path / 'project.xml'
    source.touch()
    controller: ImportController = ImportController()
    dialogue: PlexosImportDialogue = PlexosImportDialogue(app=controller)
    dialogue.ui.ech_edit.setText(str(source))
    dialogue.ui.dta_edit.setText(str(tmp_path))
    dialogue.ui.import_button.click()
    assert 'results folder' in controller.warning
    assert dialogue.result() != QtWidgets.QDialog.DialogCode.Accepted


def test_plexos_file_and_results_pickers(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Select the project and optional results with their respective pickers.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the selections.
    :return: None.
    """
    source: Path = tmp_path / 'project.xml'
    source.touch()
    results: Path = tmp_path / 'results'
    results.mkdir()
    controller: ImportController = ImportController()
    controller.project_directory = str(tmp_path)
    dialogue: PlexosImportDialogue = PlexosImportDialogue(app=controller)
    dialogue.show()
    project_selection: PickerSelection = PickerSelection(qt_app, source.name)
    QtCore.QTimer.singleShot(100, project_selection.select)
    dialogue.ui.ech_browse_button.click()
    assert dialogue.ui.ech_edit.text() == str(source)
    results_selection: DirectorySelection = DirectorySelection(qt_app, results)
    QtCore.QTimer.singleShot(100, results_selection.select)
    dialogue.ui.dta_browse_button.click()
    assert dialogue.ui.dta_edit.text() == str(results)
    assert not dialogue.ui.dta_clear_button.icon().isNull()
    dialogue.ui.dta_clear_button.click()
    assert dialogue.ui.dta_edit.text() == ''
    assert dialogue.ui.ech_edit.text() == str(source)


def test_invalid_plexos_model_shows_log_and_preserves_circuit(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Display model import failure without replacing the open circuit.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the invalid file.
    :return: None.
    """
    source: Path = tmp_path / 'broken.xml'
    source.write_text('not a PLEXOS model', encoding='utf-8')
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit.add_bus(Bus(name='Existing'))
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.plexos_dialogue.ui.ech_edit.setText(str(source))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.plexos_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert driver.logs_seen
    assert [bus.name for bus in gui.circuit.buses] == ['Existing']
    gui.circuit = MultiCircuit()


@pytest.mark.parametrize('with_results', [False, True])
def test_plexos_project_without_nodes_preserves_circuit(
        qt_app: QtWidgets.QApplication, tmp_path: Path, with_results: bool) -> None:
    """Reject a valid project that contains no network nodes.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the project.
    :param with_results: Include an interval results folder.
    :return: None.
    """
    source: Path = tmp_path / 'empty.xlsx'
    with pd.ExcelWriter(source) as writer:
        pd.DataFrame(columns=['class', 'name', 'category']).to_excel(writer, sheet_name='Objects', index=False)
        pd.DataFrame(columns=['parent_class', 'parent_object', 'collection', 'child_object']).to_excel(
            writer, sheet_name='Memberships', index=False)
        pd.DataFrame(columns=['child_class', 'child_object', 'property', 'value', 'filename']).to_excel(
            writer, sheet_name='Properties', index=False)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit.add_bus(Bus(name='Existing'))
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.plexos_dialogue.ui.ech_edit.setText(str(source))
    if with_results:
        interval: Path = tmp_path / 'Interval'
        interval.mkdir()
        (interval / 'ST Generator.Generation Sent Out.csv').write_text('DATETIME\n2025-01-01\n', encoding='utf-8')
        (interval / 'ST Node.Load.csv').write_text('DATETIME\n2025-01-01\n', encoding='utf-8')
        shell.plexos_dialogue.ui.dta_edit.setText(str(tmp_path))
    else:
        pass
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.plexos_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    names: list[str] = [bus.name for bus in gui.circuit.buses]
    gui.circuit = MultiCircuit()
    assert driver.logs_seen
    assert names == ['Existing']
    assert gui.open_file_thread_object is not None
    assert 'no network nodes' in str(gui.open_file_thread_object.logger).lower()
