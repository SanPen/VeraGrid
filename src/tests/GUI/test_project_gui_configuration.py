# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check that project archives deliver saved preferences to GUI controls."""

from pathlib import Path

import pytest
from PySide6 import QtTest, QtWidgets

from VeraGrid.Gui.Settings.configuration import config_data_to_struct
from VeraGrid.Session.file_handler import FileOpenOptions, FileOpenThread
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.multiverse import MultiVerse
from VeraGridEngine.IO.file_save import (
    FileSavingOptions, save_veragrid_circuit, save_veragrid_multiverse,
)


@pytest.mark.parametrize("multiverse_archive", (False, True))
def test_project_preferences_reach_gui_controls(
        qt_app: QtWidgets.QApplication,
        tmp_path: Path,
        multiverse_archive: bool,
) -> None:
    """Restore preferences through the same file worker used by the GUI.

    :param qt_app: Shared Qt application.
    :param tmp_path: Temporary project directory.
    :param multiverse_archive: Whether to save the GUI's multiverse layout.
    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit(name="GUI preferences")
    file_name: str = str(tmp_path / "preferences.veragrid")
    options: FileSavingOptions = FileSavingOptions(
        dictionary_of_json_files=dict(gui_config=dict(power_flow=dict(max_iterations=37))),
        scn_idx=0,
    )
    # Both legacy single-circuit and current GUI archives must keep root JSON.
    if multiverse_archive:
        save_veragrid_multiverse(file_name=file_name, multiverse=MultiVerse(circuit), options=options)
    else:
        save_veragrid_circuit(circuit=circuit, file_name=file_name, options=options)

    worker: FileOpenThread = FileOpenThread(file_name=file_name)
    worker.run()
    assert worker.valid
    assert worker.circuit is not None
    assert worker.circuit.name == circuit.name
    assert (worker.multiverse is not None) == multiverse_archive

    # post_open_file passes this exact payload to the configuration mapper.
    iterations: QtWidgets.QSpinBox = QtWidgets.QSpinBox()
    iterations.setValue(5)
    config_data_to_struct(worker.json_files["gui_config"],
                          dict(power_flow=dict(max_iterations=iterations)))
    assert iterations.value() == 37
    iterations.close()


@pytest.mark.parametrize('crash_on_errors', (False, True))
def test_file_open_reports_setup_failure(qt_app: QtWidgets.QApplication, crash_on_errors: bool) -> None:
    """A malformed file request reports failure and completes in both parser modes.

    :param qt_app: Shared Qt application.
    :param crash_on_errors: Parser exception policy.
    :return: None.
    """
    options: FileOpenOptions = FileOpenOptions()
    options.crash_on_errors = crash_on_errors
    worker: FileOpenThread = FileOpenThread(file_name=[], options=options)
    completed: QtTest.QSignalSpy = QtTest.QSignalSpy(worker.done_signal)
    worker.run()
    assert not worker.valid
    assert len(worker.logger) > 0
    assert completed.count() == 1
