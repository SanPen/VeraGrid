# SPDX-License-Identifier: MPL-2.0
"""Check the unified PyPSA import page."""

from collections.abc import Callable
from importlib.util import find_spec
from pathlib import Path

import pytest
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.import_shell import ImportShell
from VeraGrid.Gui.FileDialogues.PypsaDialogue.pypsa_import import PypsaImportDialogue
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import FileType
from VeraGridEngine.IO.file_open import FileOpenOptions
from tests.GUI.test_veragrid_project_import import ProjectImportDriver
from tests.GUI.test_multifile_import_selection import PickerSelection


class PypsaController:
    """Record the reader selected by the page."""

    def __init__(self) -> None:
        """Initialize the captured options.

        :return: None.
        """
        self.project_directory: str = ""
        self.options: FileOpenOptions | None = None
        self.warning: str = ""

    def show_warning_toast(self, message: str) -> None:
        """Record an input warning.

        :param message: Warning text.
        :return: None.
        """
        self.warning = message

    def open_file_now(self, filenames: str, post_function: Callable[[], None] | None,
                      options: FileOpenOptions) -> bool:
        """Record the reader and report a started worker.

        :param filenames: Selected path.
        :param post_function: Optional merge callback.
        :param options: Reader options.
        :return: True.
        """
        self.options = options
        return True


@pytest.mark.parametrize(('filename', 'expected'), [
    ('model.nc', FileType.PyPsa), ('model.NC', FileType.PyPsa),
    ('model.hdf5', FileType.PyPsa_h5), ('model.h5', FileType.PyPsa_h5),
    ('model.hdf', FileType.PyPsa_h5), ('model.HDF5', FileType.PyPsa_h5),
])
def test_pypsa_selects_reader_by_extension(qt_app: QtWidgets.QApplication, filename: str,
                                           expected: FileType) -> None:
    """Dispatch each supported extension to its corresponding existing reader.

    :param qt_app: Qt application.
    :param filename: Selected path.
    :param expected: Expected reader.
    :return: None.
    """
    controller: PypsaController = PypsaController()
    dialogue: PypsaImportDialogue = PypsaImportDialogue(app=controller)
    dialogue.ui.path_edit.setText(filename)
    dialogue.ui.import_button.click()
    assert controller.options is not None
    assert controller.options.file_type == expected


def test_pypsa_netcdf_import_through_shell(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Import a PyPSA network through the single page and main-window worker.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the network.
    :return: None.
    """
    pypsa = pytest.importorskip('pypsa')
    network = pypsa.Network()
    network.add('Bus', 'Network bus', v_nom=110)
    source: Path = tmp_path / 'network.nc'
    network.export_to_netcdf(str(source))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.project_directory = str(tmp_path)
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.ui.importStackedWidget.setCurrentWidget(shell.pypsa_dialogue)
    assert not shell.pypsa_dialogue.windowIcon().isNull()
    selection: PickerSelection = PickerSelection(qt_app, source.name)
    QtCore.QTimer.singleShot(100, selection.select)
    shell.pypsa_dialogue.ui.browse_button.click()
    assert shell.pypsa_dialogue.ui.path_edit.text() == str(source)
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.pypsa_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert shell.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert [bus.name for bus in gui.circuit.buses] == ['Network bus']
    gui.circuit = MultiCircuit()


def test_pypsa_hdf5_import_through_shell(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Import an HDF5 network through the same page when PyTables is available.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the network.
    :return: None.
    """
    pytest.importorskip('tables')
    pypsa = pytest.importorskip('pypsa')
    network = pypsa.Network()
    network.add('Bus', 'HDF bus', v_nom=110)
    source: Path = tmp_path / 'network.h5'
    network.export_to_hdf5(str(source))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.project_directory = str(tmp_path)
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.ui.importStackedWidget.setCurrentWidget(shell.pypsa_dialogue)
    selection: PickerSelection = PickerSelection(qt_app, source.name)
    QtCore.QTimer.singleShot(100, selection.select)
    shell.pypsa_dialogue.ui.browse_button.click()
    assert shell.pypsa_dialogue.ui.path_edit.text() == str(source)
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.pypsa_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    assert shell.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert [bus.name for bus in gui.circuit.buses] == ['HDF bus']
    gui.circuit = MultiCircuit()


def test_missing_pytables_shows_log_and_preserves_circuit(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Keep the existing circuit if the HDF5 dependency is unavailable.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the selected file.
    :return: None.
    """
    if find_spec('tables') is not None:
        pytest.skip('PyTables is installed')
    else:
        pass
    source: Path = tmp_path / 'network.h5'
    source.touch()
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit.add_bus(Bus(name='Existing'))
    shell: ImportShell = ImportShell(app=gui)
    shell.show()
    shell.pypsa_dialogue.ui.path_edit.setText(str(source))
    loop: QtCore.QEventLoop = QtCore.QEventLoop()
    driver: ProjectImportDriver = ProjectImportDriver(qt_app, gui, loop)
    QtCore.QTimer.singleShot(15000, loop.quit)
    shell.pypsa_dialogue.ui.import_button.click()
    loop.exec()
    driver.timer.stop()
    bus_names: list[str] = [bus.name for bus in gui.circuit.buses]
    gui.circuit = MultiCircuit()
    assert driver.logs_seen
    assert gui.open_file_thread_object is not None
    assert 'optional dependencies' in str(gui.open_file_thread_object.logger).lower()
    assert bus_names == ['Existing']
