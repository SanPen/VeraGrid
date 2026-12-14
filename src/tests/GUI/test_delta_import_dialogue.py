# SPDX-License-Identifier: MPL-2.0
"""Check the VeraGrid differential import and merge workflow."""

from pathlib import Path
from typing import Callable

from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.DeltaDialogue.delta_import import DeltaImportDialogue
from VeraGrid.Gui.GridMerge.grid_merge import GridMergeDialogue
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
from VeraGrid.Gui.FileDialogues.import_shell import ImportShell
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Gui.general_dialogues import CustomQuestionDialogue, LogsDialogue
from VeraGrid.Session.file_handler import FileOpenThread
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpenOptions
from VeraGridEngine.api import save_file
from VeraGridEngine.enumerations import FileType
from tests.GUI.test_multifile_import_selection import PickerSelection


class DeltaController(QtWidgets.QWidget):
    """Run the selected differential through the real worker and merge dialog."""

    def __init__(self, base: MultiCircuit) -> None:
        """Store the base circuit.

        :param base: Circuit receiving the differential.
        :return: None.
        """
        QtWidgets.QWidget.__init__(self)
        self.circuit: MultiCircuit = base
        self.project_directory: str = ""
        self.warning: str = ""
        self.merged: bool = False

    def show_warning_toast(self, message: str) -> None:
        """Record an input warning.

        :param message: Warning text.
        :return: None.
        """
        self.warning = message

    def post_import_circuit(self) -> None:
        """Provide the merge callback identity required by the page.

        :return: None.
        """
        pass

    def open_file_now(self, filenames: str, post_function: Callable[[], None], options: FileOpenOptions) -> bool:
        """Load and merge the selected differential.

        :param filenames: Differential file.
        :param post_function: Merge callback selected by the page.
        :param options: File type and import options.
        :return: Whether the worker loaded the file.
        """
        assert post_function == self.post_import_circuit
        assert options.file_type == FileType.VeraGrid_delta
        worker: FileOpenThread = FileOpenThread(filenames, previous_circuit=self.circuit, options=options)
        worker.run()
        assert worker.valid
        assert worker.circuit is not None
        merge: GridMergeDialogue = GridMergeDialogue(grid=self.circuit, diff=worker.circuit)
        merge.merge_grid()
        self.merged = merge.merged_grid
        return True


class DeltaWorkflowDriver(QtCore.QObject):
    """Operate the real merge and log dialogs while the import worker runs."""

    def __init__(self, app: QtWidgets.QApplication, loop: QtCore.QEventLoop) -> None:
        """Store the application and completion loop.

        :param app: Qt application.
        :param loop: Loop waiting for the import.
        :return: None.
        """
        QtCore.QObject.__init__(self)
        self.app: QtWidgets.QApplication = app
        self.loop: QtCore.QEventLoop = loop
        self.merge_seen: bool = False
        self.add_hidden: bool = False
        self.logs_seen: bool = False
        self.timer: QtCore.QTimer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.timer.start(20)

    @QtCore.Slot()
    def advance(self) -> None:
        """Accept merge review and dismiss the diagram question or error log.

        :return: None.
        """
        modal: QtWidgets.QWidget | None = self.app.activeModalWidget()
        if isinstance(modal, GridMergeDialogue):
            self.merge_seen = True
            self.add_hidden = modal.ui.addButton.isHidden()
            modal.ui.acceptButton.click()
            self.loop.quit()
        elif isinstance(modal, LogsDialogue):
            self.logs_seen = True
            modal.accept()
            self.loop.quit()
        elif isinstance(modal, CustomQuestionDialogue):
            modal.reject()
            self.loop.quit()
        else:
            pass


def test_differential_import_merges_changes(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Merge a saved differential without replacing its base circuit.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the differential.
    :return: None.
    """
    base: MultiCircuit = MultiCircuit()
    base.add_bus(Bus(name="Original"))
    target: MultiCircuit = base.copy()
    target.buses[0].name = "Changed"
    target.add_bus(Bus(name="Added"))
    valid, logger, differential = target.differentiate_circuits(base_grid=base)
    assert valid, logger
    source: Path = tmp_path / "changes.dveragrid"
    save_file(grid=differential, filename=str(source))
    controller: DeltaController = DeltaController(base)
    controller.project_directory = str(tmp_path)
    dialogue: DeltaImportDialogue = DeltaImportDialogue(app=controller)
    dialogue.show()
    selection: PickerSelection = PickerSelection(qt_app, source.name)
    QtCore.QTimer.singleShot(100, selection.select)
    dialogue.ui.browse_button.click()
    assert dialogue.ui.path_edit.text() == str(source)
    dialogue.ui.import_button.click()
    assert controller.merged
    assert {bus.name for bus in base.buses} == {"Changed", "Added"}
    assert dialogue.result() == QtWidgets.QDialog.DialogCode.Accepted


def test_differential_import_through_main_window(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Start the real worker, merge dialog and completion through the shell.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the differential.
    :return: None.
    """
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit.add_bus(Bus(name="Original"))
    removed: Bus = Bus(name="Removed")
    gui.circuit.add_bus(removed)
    schematic: SchematicWidget = gui.diagrams_tab.create_blank_schematic_diagram(name="Existing")
    schematic.add_api_bus(removed, injections_by_tpe=dict())
    target: MultiCircuit = gui.circuit.copy()
    target.buses[0].name = "Changed"
    target.delete_bus(target.buses[1])
    target.add_bus(Bus(name="Added"))
    valid, logger, differential = target.differentiate_circuits(base_grid=gui.circuit)
    assert valid, logger
    source: Path = tmp_path / "changes.dveragrid"
    save_file(grid=differential, filename=str(source))
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.ui.importStackedWidget.setCurrentWidget(shell.delta_dialogue)
    assert shell.delta_dialogue.ui.title_label.text() == "VeraGrid Differential Import"
    assert not shell.delta_dialogue.windowIcon().isNull()
    assert not shell.delta_dialogue.ui.import_button.icon().isNull()
    shell.delta_dialogue.ui.path_edit.setText(str(source))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: DeltaWorkflowDriver = DeltaWorkflowDriver(qt_app, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.delta_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert driver.merge_seen
    assert driver.add_hidden
    assert shell.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert {bus.name for bus in gui.circuit.buses} == {"Changed", "Added"}
    assert schematic.graphics_manager.query(removed) is None
    gui.circuit = MultiCircuit()


def test_invalid_differential_shows_log_and_preserves_circuit(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Show a failed import log without opening the merge review.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the invalid file.
    :return: None.
    """
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit.add_bus(Bus(name="Original"))
    source: Path = tmp_path / "broken.dveragrid"
    source.write_bytes(b"not a differential archive")
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.delta_dialogue.ui.path_edit.setText(str(source))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: DeltaWorkflowDriver = DeltaWorkflowDriver(qt_app, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.delta_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert driver.logs_seen
    assert not driver.merge_seen
    assert [bus.name for bus in gui.circuit.buses] == ["Original"]
    gui.circuit = MultiCircuit()
