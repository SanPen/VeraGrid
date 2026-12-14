# SPDX-License-Identifier: MPL-2.0
"""Check VeraGrid HDF5 selection and import."""

from pathlib import Path

import pytest
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.import_shell import ImportShell
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.veragrid.h5_interface import save_h5
from tests.GUI.test_multifile_import_selection import PickerSelection
from tests.GUI.test_veragrid_project_import import ProjectImportDriver


def test_uppercase_veragrid_hdf5_import(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Select and import a native HDF5 file with an uppercase extension.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the file.
    :return: None.
    """
    pytest.importorskip('tables')
    source: Path = tmp_path / 'project.GCH5'
    grid: MultiCircuit = MultiCircuit()
    grid.add_bus(Bus(name='Imported'))
    save_h5(circuit=grid, file_path=str(source))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.project_directory = str(tmp_path)
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.ui.importStackedWidget.setCurrentWidget(shell.h5_dialogue)
    selection: PickerSelection = PickerSelection(qt_app, source.name)
    QtCore.QTimer.singleShot(100, selection.select)
    shell.h5_dialogue.ui.browse_button.click()
    assert shell.h5_dialogue.ui.path_edit.text() == str(source)
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.h5_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    names: list[str] = [bus.name for bus in gui.circuit.buses]
    gui.circuit = MultiCircuit()
    assert shell.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert names == ['Imported']
