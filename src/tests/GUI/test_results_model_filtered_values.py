# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

import numpy as np
from PySide6 import QtCore

from VeraGrid.Gui.results_model import ResultsModel
from VeraGridEngine.Simulations.results_table import ResultsTable
from VeraGridEngine.enumerations import DeviceType


def test_results_model_displays_filtered_nan_as_an_empty_cell() -> None:
    """
    Verify filtered-out results do not display the literal text ``nan``.

    :return: None.
    """
    table: ResultsTable = ResultsTable(
        data=np.array(((np.nan,),), dtype=float),
        columns=np.array(("Mode 0",), dtype=str),
        index=np.array(("delta1",), dtype=str),
        title="Missing value display test",
        cols_device_type=DeviceType.NoDevice,
        idx_device_type=DeviceType.NoDevice,
    )
    model: ResultsModel = ResultsModel(table=table)
    index: QtCore.QModelIndex = model.index(0, 0)

    assert model.data(index=index, role=QtCore.Qt.ItemDataRole.DisplayRole) == ""


def test_results_model_colouring_and_disable() -> None:
    """Colour finite table values and leave missing values uncoloured.

    :return: None.
    """
    table: ResultsTable = ResultsTable(
        data=np.array(((0.0, 1.0, np.nan),), dtype=float),
        columns=np.array(("low", "high", "missing"), dtype=str),
        index=np.array(("row",), dtype=str),
        title="Colouring test",
        cols_device_type=DeviceType.NoDevice,
        idx_device_type=DeviceType.NoDevice,
    )
    model: ResultsModel = ResultsModel(table=table)
    role: QtCore.Qt.ItemDataRole = QtCore.Qt.ItemDataRole.BackgroundRole
    model.set_colouring("viridis")
    assert model.data(model.index(0, 0), role).name() == "#440154"
    assert model.data(model.index(0, 1), role).name() == "#fde725"
    assert model.data(model.index(0, 2), role) is None
    model.set_colouring(None)
    assert model.data(model.index(0, 0), role) is None
