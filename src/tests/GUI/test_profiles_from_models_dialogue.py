# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from datetime import datetime

import pandas as pd
import shiboken6
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.ProfilesInput.models_dialogue import GridsModel, GridsModelTimeDelegate, ModelsInputGUI
from VeraGridEngine.basic_structures import Logger


def test_model_import_failure_and_cancellation_reject_dialog(qt_app: object) -> None:
    """Report failed or cancelled worker completion as rejected.

    :param qt_app: Shared Qt application fixture.
    :return: None.
    """
    del qt_app
    cancelled: ModelsInputGUI = ModelsInputGUI()
    cancelled.close_after_processing = True
    cancelled.on_process_done()
    assert cancelled.result() == QtWidgets.QDialog.DialogCode.Rejected
    failed: ModelsInputGUI = ModelsInputGUI()
    failed.process_logger.add_error("Import failed")
    failed.on_process_done()
    assert failed.result() == QtWidgets.QDialog.DialogCode.Rejected


def test_reindex_owner_destruction_closes_nested_dialog(qt_app: object) -> None:
    """Avoid touching deleted table widgets when the owner is destroyed.

    :param qt_app: Shared Qt application fixture.
    :return: None.
    """
    del qt_app
    dialogue: ModelsInputGUI = ModelsInputGUI()
    QtCore.QTimer.singleShot(0, dialogue.deleteLater)
    dialogue.re_index_time()
    assert not shiboken6.isValid(dialogue)


def test_grids_model_manual_time_edit_and_re_index(qt_app: object) -> None:
    """
    Check that manual time edits and automatic time re-indexing update the model values.

    :param qt_app: Shared Qt application fixture.
    :return: Nothing.
    """
    del qt_app

    model: GridsModel = GridsModel(logger=Logger())
    model.add_path(path="/tmp/model_a.raw")
    model.add_path(path="/tmp/model_b.raw")

    edited: bool = model.setData(index=model.index(0, 0), value="2026-02-03 04:05:00")
    assert edited
    assert model.items()[0].time == pd.Timestamp("2026-02-03 04:05:00")

    path_edited: bool = model.setData(index=model.index(0, 2), value="/tmp/renamed_model.raw")
    assert path_edited
    assert model.items()[0].path == "/tmp/renamed_model.raw"
    assert model.items()[0].name == "renamed_model.raw"
    assert not model.flags(model.index(0, 2)) & QtCore.Qt.ItemFlag.ItemIsEditable

    model.re_index_time(t0=datetime(2026, 1, 1, 0, 0, 45), step_size=30.0, step_unit="m")
    assert model.items()[0].time == pd.Timestamp("2026-01-01 00:00:00")
    assert model.items()[1].time == pd.Timestamp("2026-01-01 00:30:00")


def test_grids_model_time_delegate_loads_existing_timestamp(qt_app: object) -> None:
    """
    Check that the time-column delegate opens with the already stored row timestamp.

    :param qt_app: Shared Qt application fixture.
    :return: Nothing.
    """
    del qt_app

    model: GridsModel = GridsModel(logger=Logger())
    model.add_path(path="/tmp/model_a.raw")
    model.setData(index=model.index(0, 0), value="2026-02-03 04:05:06")

    table: QtWidgets.QTableView = QtWidgets.QTableView()
    delegate: GridsModelTimeDelegate = GridsModelTimeDelegate(table)
    editor: QtWidgets.QDateTimeEdit = delegate.createEditor(parent=table,
                                                            option=QtWidgets.QStyleOptionViewItem(),
                                                            index=model.index(0, 0))
    delegate.setEditorData(editor=editor, index=model.index(0, 0))

    assert editor.dateTime().toPython() == datetime(2026, 2, 3, 4, 5, 6)

    table.close()
    table.deleteLater()
