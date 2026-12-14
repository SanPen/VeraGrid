# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import time
from pathlib import Path

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.enumerations import DynamicSimulationMode, FileType

DGS_FOLDER: Path = Path(__file__).parents[2] / "data" / "grids" / "DGS"


def test_large_dgs_opens_with_dynamics_in_minutes() -> None:
    """Open the CEN export with EMT dynamics within a few minutes.

    Every device builds its model shell in the same circuit factory, so any
    per-device cost that grows with the factory makes the import quadratic:
    this file took hours that way, and takes about three minutes without it.

    :return: None.
    """
    path: Path = DGS_FOLDER / "CEN_dgs_v2.dgs"
    start: float = time.perf_counter()
    grid: MultiCircuit = FileOpen(
        file_name=str(path),
        options=FileOpenOptions(
            file_type=FileType.DGS,
            dgs_use_dynamic_information=True,
            dgs_dynamic_simulation_mode=DynamicSimulationMode.EMT,
        ),
    ).open()
    elapsed: float = time.perf_counter() - start
    assert grid.get_bus_number() > 0
    assert elapsed < 900.0, elapsed
