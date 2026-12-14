# SPDX-License-Identifier: MPL-2.0
"""Check selection across folders for CIM and CGMES import pages."""

from pathlib import Path
from zipfile import ZipFile
import json

import pytest
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.CGMESDialogue.cgmes_import import CgmesImportDialogue
from VeraGrid.Gui.FileDialogues.CimDialogue.cim_import import CimImportDialogue
from VeraGrid.Gui.FileDialogues.PsseDialogue.psse_import import PsseImportDialogue
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions


class ImportController(QtWidgets.QWidget):
    """Provide the project directory used by file pickers."""

    def __init__(self) -> None:
        """Initialize the controller.

        :return: None.
        """
        QtWidgets.QWidget.__init__(self)
        self.project_directory: str = ""
        self.warning: str = ""
        self.circuit: MultiCircuit | None = None

    def show_warning_toast(self, message: str) -> None:
        """Record an import warning.

        :param message: Warning shown to the user.
        :return: None.
        """
        self.warning = message

    def open_file_now(self, filenames: str, options: FileOpenOptions) -> bool:
        """Import the selected network using the real file reader.

        :param filenames: Network file.
        :param options: Import options from the dialog.
        :return: Whether a circuit was loaded.
        """
        self.circuit = FileOpen(file_name=filenames, options=options).open()
        return self.circuit is not None


@pytest.mark.parametrize('extension', ('raw', 'rawx'))
def test_psse_import_with_contingency_and_dynamics(
        qt_app: QtWidgets.QApplication, tmp_path: Path, extension: str) -> None:
    """Apply both optional files to the network selected in the import dialog.

    :param qt_app: Qt application.
    :param tmp_path: Auxiliary file directory.
    :param extension: Network file format.
    :return: None.
    """
    controller: ImportController = ImportController()
    options: FileOpenOptions = FileOpenOptions()
    dialogue: PsseImportDialogue = PsseImportDialogue(app=controller, options=options, select_files=True)
    network: Path = Path(__file__).resolve().parents[1] / 'data' / 'grids' / 'RAW' / f'IEEE 14 bus.{extension}'
    if extension == 'rawx':
        # This fixture has zero machine reactance, which cannot support GENCLS.
        rawx: dict = json.loads(network.read_text(encoding='utf-8'))
        rawx['network']['generator']['data'][0][rawx['network']['generator']['fields'].index('zx')] = 1.0
        network = tmp_path / 'case.rawx'
        network.write_text(json.dumps(rawx), encoding='utf-8')
    else:
        pass
    con: Path = tmp_path / 'case.con'
    dyr: Path = tmp_path / 'case.dyr'
    con.write_text('CONTINGENCY outage\nOPEN BRANCH FROM BUS 1 TO BUS 2 CIRCUIT 1\nEND\n', encoding='utf-8')
    dyr.write_text("1 'GENCLS' '1' 3.5 0 /\n", encoding='utf-8')
    dialogue.ui.fileLineEdit.setText(str(network))
    dialogue.ui.conFileLineEdit.setText(str(con))
    dialogue.ui.dyrFileLineEdit.setText(str(dyr))
    dialogue.ui.importButton.click()
    assert dialogue.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert controller.circuit is not None
    assert len(controller.circuit.contingencies) == 1
    assert controller.circuit.generators[0].rms_template is not None
    assert options.psse_con_file == str(con)
    assert options.psse_dyr_file == str(dyr)


def test_psse_direct_open_preserves_auxiliary_options(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Select auxiliary files when the network was already chosen for direct opening.

    :param qt_app: Qt application delivering file-picker events.
    :param tmp_path: Directory containing the optional files.
    :return: None.
    """
    controller: ImportController = ImportController()
    controller.project_directory = str(tmp_path)
    options: FileOpenOptions = FileOpenOptions()
    dialogue: PsseImportDialogue = PsseImportDialogue(app=controller, options=options)
    dialogue.show()
    assert dialogue.ui.selectionFrame.isVisible()
    assert not dialogue.ui.fileLineEdit.isVisible()
    con: Path = tmp_path / 'case.con'
    dyr: Path = tmp_path / 'case.dyr'
    con.touch()
    dyr.touch()
    selection: PickerSelection = PickerSelection(qt_app, con.name)
    QtCore.QTimer.singleShot(100, selection.select)
    dialogue.ui.selectConButton.click()
    selection = PickerSelection(qt_app, dyr.name)
    QtCore.QTimer.singleShot(100, selection.select)
    dialogue.ui.selectDyrButton.click()
    dialogue.ui.importButton.click()
    assert dialogue.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert options.psse_con_file == str(con)
    assert options.psse_dyr_file == str(dyr)


class PickerSelection(QtCore.QObject):
    """Select one file in the real Qt picker."""

    def __init__(self, app: QtWidgets.QApplication, filename: str) -> None:
        """Store the picker and filename to select.

        :param app: Qt application.
        :param filename: Filename in the picker's current directory.
        :return: None.
        """
        QtCore.QObject.__init__(self)
        self.app: QtWidgets.QApplication = app
        self.filename: str = filename

    @QtCore.Slot()
    def select(self) -> None:
        """Complete the active file picker.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = self.app.activeModalWidget()
        if isinstance(dialog, QtWidgets.QFileDialog):
            field: QtWidgets.QLineEdit | None = dialog.findChild(QtWidgets.QLineEdit, "fileNameEdit")
            if field is not None:
                field.setText(self.filename)
                dialog.accept()
            else:
                dialog.reject()
        else:
            pass

    @QtCore.Slot()
    def confirm_clear(self) -> None:
        """Confirm removal of all selected CGMES files.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = self.app.activeModalWidget()
        if isinstance(dialog, QtWidgets.QMessageBox):
            dialog.button(QtWidgets.QMessageBox.StandardButton.Yes).click()
        else:
            pass


@pytest.mark.parametrize("is_cgmes", [True, False])
def test_select_files_from_multiple_folders(
        qt_app: QtWidgets.QApplication, tmp_path: Path, is_cgmes: bool) -> None:
    """Accumulate selections, avoid duplicates and clear the list.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for two selected files.
    :param is_cgmes: Select the CGMES page instead of CIM.
    :return: None.
    """
    controller: ImportController = ImportController()
    if is_cgmes:
        dialogue = CgmesImportDialogue(app=controller, options=FileOpenOptions(), select_files=True)
        browse: QtWidgets.QPushButton = dialogue.ui.selectFilesButton
        clear: QtWidgets.QPushButton = dialogue.ui.clearFilesButton
    else:
        dialogue = CimImportDialogue(app=controller)
        browse = dialogue.ui.browse_button
        clear = dialogue.ui.clear_button
    dialogue.show()
    first: Path = tmp_path / "first" / "one.xml"
    second: Path = tmp_path / "second" / "two.xml"
    for path in (first, second):
        path.parent.mkdir()
        path.touch()
    for path in (first, second, first):
        controller.project_directory = str(path.parent)
        selection: PickerSelection = PickerSelection(qt_app, path.name)
        QtCore.QTimer.singleShot(100, selection.select)
        browse.click()
    assert dialogue.selected_files == [str(first), str(second)]
    if is_cgmes:
        QtCore.QTimer.singleShot(0, selection.confirm_clear)
    else:
        pass
    clear.click()
    assert not dialogue.selected_files


def test_cim_rejects_duplicate_xml_names(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Prevent the CIM reader from silently overwriting one selected XML file.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory containing the selections.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue: CimImportDialogue = CimImportDialogue(app=controller)
    dialogue.selected_files = [str(tmp_path / "first" / "model.xml"), str(tmp_path / "second" / "model.xml")]
    dialogue.show()
    dialogue.ui.import_button.click()
    assert controller.warning == dialogue.tr("CIM XML files must have different names, even when selected from different folders.")
    assert dialogue.isVisible()


def test_cim_rejects_duplicate_xml_in_archives(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Prevent XML files in different ZIPs from replacing each other.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the ZIP archives.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue: CimImportDialogue = CimImportDialogue(app=controller)
    archives: list[Path] = [tmp_path / "first.zip", tmp_path / "second.zip"]
    for path in archives:
        with ZipFile(path, 'w') as archive:
            archive.writestr('folder/model.xml', '<model/>')
    dialogue.selected_files = [str(path) for path in archives]
    dialogue.show()
    dialogue.ui.import_button.click()
    assert controller.warning == dialogue.tr("Selected CIM files contain XML entries with the same path. Choose files with distinct XML paths.")
    assert dialogue.isVisible()


def test_cim_warns_about_uppercase_xml_in_archive(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Keep the dialog open when an archive contains XML the reader would ignore.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the ZIP archive.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue: CimImportDialogue = CimImportDialogue(app=controller)
    path: Path = tmp_path / 'model.zip'
    with ZipFile(path, 'w') as archive:
        archive.writestr('equipment.xml', '<model/>')
        archive.writestr('topology.XML', '<model/>')
    dialogue.selected_files = [str(path)]
    dialogue.show()
    dialogue.ui.import_button.click()
    assert controller.warning == dialogue.tr("CIM ZIP archives must use the lowercase .xml extension for every XML file.")
    assert dialogue.isVisible()


def test_cim_rejects_archive_without_xml(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Avoid replacing the circuit with an empty import from an unrelated ZIP.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the ZIP archive.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue: CimImportDialogue = CimImportDialogue(app=controller)
    path: Path = tmp_path / 'empty.zip'
    with ZipFile(path, 'w') as archive:
        archive.writestr('readme.txt', 'No model')
    dialogue.selected_files = [str(path)]
    dialogue.show()
    dialogue.ui.import_button.click()
    assert str(path) in controller.warning
    assert dialogue.isVisible()
