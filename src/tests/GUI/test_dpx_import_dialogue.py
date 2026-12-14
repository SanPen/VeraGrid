# SPDX-License-Identifier: MPL-2.0
"""Check DPX import failure handling through the main window."""

from pathlib import Path

from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.import_shell import ImportShell
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from tests.GUI.test_veragrid_project_import import ProjectImportDriver


def test_invalid_dpx_shows_log_and_preserves_circuit(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Display an invalid DPX error without replacing the open circuit.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the invalid file.
    :return: None.
    """
    source: Path = tmp_path / 'invalid.dpx'
    source.write_text('', encoding='utf-8')
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit.add_bus(Bus(name='Existing'))
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.dpx_dialogue.ui.path_edit.setText(str(source))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.dpx_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    names: list[str] = [bus.name for bus in gui.circuit.buses]
    gui.circuit = MultiCircuit()
    assert driver.logs_seen
    assert names == ['Existing']
    assert gui.open_file_thread_object is not None
    assert 'schema' in str(gui.open_file_thread_object.logger).lower()
