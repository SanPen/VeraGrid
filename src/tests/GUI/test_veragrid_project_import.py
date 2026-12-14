# SPDX-License-Identifier: MPL-2.0
"""Check the native project import page through the main window."""

from pathlib import Path

from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.import_shell import ImportShell
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Gui.general_dialogues import LogsDialogue
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.api import save_file
from VeraGridEngine.enumerations import SimulationTypes
from tests.GUI.test_multifile_import_selection import PickerSelection


class ProjectImportDriver(QtCore.QObject):
    """Dismiss import logs and wait for the real worker to finish."""

    def __init__(self, app: QtWidgets.QApplication, gui: VeraGridMainGUI, loop: QtCore.QEventLoop) -> None:
        """Store the owner and start observing the worker.

        :param app: Qt application.
        :param gui: Main window running the import.
        :param loop: Loop waiting for completion.
        :return: None.
        """
        QtCore.QObject.__init__(self)
        self.app: QtWidgets.QApplication = app
        self.gui: VeraGridMainGUI = gui
        self.loop: QtCore.QEventLoop = loop
        self.logs_seen: bool = False
        self.timer: QtCore.QTimer = QtCore.QTimer(self)
        self.timer.timeout.connect(self.advance)
        self.timer.start(20)

    @QtCore.Slot()
    def advance(self) -> None:
        """Dismiss logs and stop after the main window completes import.

        :return: None.
        """
        modal: QtWidgets.QWidget | None = self.app.activeModalWidget()
        if isinstance(modal, LogsDialogue):
            self.logs_seen = True
            modal.accept()
        else:
            pass
        if self.gui.open_file_thread_object is not None and SimulationTypes.FileOpen not in self.gui.stuff_running_now:
            self.loop.quit()
        else:
            pass


def test_native_project_import_through_shell(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Select a native project and load its buses through the main window.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the project.
    :return: None.
    """
    source_grid: MultiCircuit = MultiCircuit()
    source_grid.add_bus(Bus(name="Imported"))
    source: Path = tmp_path / "project.veragrid"
    save_file(grid=source_grid, filename=str(source))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.project_directory = str(tmp_path)
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.ui.importStackedWidget.setCurrentWidget(shell.veragrid_dialogue)
    assert not shell.veragrid_dialogue.windowIcon().isNull()
    assert not shell.veragrid_dialogue.ui.import_button.icon().isNull()
    selection: PickerSelection = PickerSelection(qt_app, source.name)
    QtCore.QTimer.singleShot(100, selection.select)
    shell.veragrid_dialogue.ui.browse_button.click()
    assert shell.veragrid_dialogue.ui.path_edit.text() == str(source)
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.veragrid_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert shell.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert [bus.name for bus in gui.circuit.buses] == ["Imported"]
    gui.circuit = MultiCircuit()


def test_invalid_native_project_shows_log_and_preserves_circuit(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Display import failure details and keep the current circuit.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the invalid archive.
    :return: None.
    """
    source: Path = tmp_path / "broken.veragrid"
    source.write_bytes(b"not a project archive")
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit.add_bus(Bus(name="Existing"))
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.veragrid_dialogue.ui.path_edit.setText(str(source))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.veragrid_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert driver.logs_seen
    assert [bus.name for bus in gui.circuit.buses] == ["Existing"]
    gui.circuit = MultiCircuit()
