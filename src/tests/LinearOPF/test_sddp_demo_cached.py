# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Regression coverage for the client-facing cached SDDP demonstration."""
from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.enumerations import MIPFramework
from VeraGridEngine.Simulations.Sddp import SddpDriver
from VeraGridEngine.Simulations.Sddp.sddp_driver import SddpDriver as DirectSddpDriver


def get_sddp_demo_path() -> Path:
    """Return the checked-in client-facing SDDP demonstration fixture.

    :return: Absolute path to the immutable SDDP demonstration file.
    """
    path: Path = Path(__file__).resolve().parents[1] / "data" / "grids" / "SDDP_demo.veragrid"
    return path


def test_sddp_demo_uses_cached_default_driver() -> None:
    """Solve the client demo through the public cached SDDP driver.

    :return: None.
    """
    # The fixture exercises the production data path rather than a synthetic LP.
    grid: gce.MultiCircuit = gce.open_file(str(get_sddp_demo_path()))
    options: gce.SddpOptions = gce.SddpOptions(
        max_iterations=2,
        n_forward_samples=1,
        random_seed=42,
    )

    # The public export must select the persistent HiGHS implementation.
    assert SddpDriver is DirectSddpDriver
    driver: SddpDriver = SddpDriver(grid=grid, options=options)
    assert type(driver) is SddpDriver
    driver.run()

    # Bounds and cuts prove that the cached stages completed the SDDP cycle.
    assert driver.results.lower_bounds.size == 2
    assert driver.results.upper_bounds.size == 2
    assert np.isfinite(driver.results.lower_bounds[-1])
    assert np.isfinite(driver.results.upper_bounds[-1])
    assert sum(len(stage_cuts) for stage_cuts in driver.results.stage_cuts) > 0


def test_sddp_driver_rejects_non_highs_solver_configuration() -> None:
    """Reject SDDP solver configurations without persistent native HiGHS support.

    :return: None.
    """
    # SDDP cannot maintain persistent native models through another framework.
    grid: gce.MultiCircuit = gce.open_file(str(get_sddp_demo_path()))
    options: gce.SddpOptions = gce.SddpOptions(mip_framework=MIPFramework.OrTools)

    # Unsupported solver configurations must be rejected before any stage is compiled.
    with pytest.raises(ValueError, match="PuLP/HiGHS"):
        SddpDriver(grid=grid, options=options)
