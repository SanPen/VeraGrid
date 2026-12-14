# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL PIDGovernor."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.pid_governor import build_pid_governor_template
from VeraGridEngine.Templates.Rms.governors.r_select import RSelectMode
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_pid_governor_equilibrium() -> None:
    """Default PIDGovernor initializes cleanly with zero residuals and derivatives."""
    block: Block = build_pid_governor_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == len(block.diff_vars)
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    expected_fsr0: float = 0.5 / 1.5 + 0.2
    assert values[block.out_vars[0].uid] == pytest.approx(expected_fsr0)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.0))
def test_pid_governor_speed_transfer_function(frequency: float) -> None:
    """Linearized SPEED-to-FSRN response matches -(Kpgov + Kigov/s + Kdgov*s/(1+Tdgov*s))."""
    kpgov: float = 10.0
    kigov: float = 2.0
    kdgov: float = 1.5
    tdgov: float = 0.5
    block: Block = build_pid_governor_template(
        VarFactory(),
        Rselect=RSelectMode.ISOCHRONOUS,
        Kpgov=kpgov,
        Kigov=kigov,
        Kdgov=kdgov,
        Tdgov=tdgov,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = -(kpgov + kigov / s + kdgov * s / (1.0 + tdgov * s))
    response: complex = linearized_response(block, values, 0.0, frequency)
    assert response == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_pid_governor_deadband_and_error_limits() -> None:
    """Deadband suppresses small speed deviations and limiter clamps large errors."""
    block: Block = build_pid_governor_template(
        VarFactory(),
        Rselect=RSelectMode.ISOCHRONOUS,
        Kpgov=10.0,
        Kigov=0.0,
        Kdgov=0.0,
        db=0.01,
        minerr=-0.05,
        maxerr=0.05,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    fsr0: float = 0.5 / 1.5 + 0.2

    # Inside deadband: output stays at fsr0.
    _, y_inside = evaluate_controller(block, values, states, 0.005)
    assert y_inside == pytest.approx(fsr0)

    # Large negative speed deviation: raw_error > maxerr, clamped to +maxerr = 0.05.
    _, y_clamped = evaluate_controller(block, values, states, -0.5)
    assert y_clamped == pytest.approx(fsr0 + 10.0 * 0.05)
