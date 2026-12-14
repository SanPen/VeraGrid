# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL PIDGovernorDU."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.pid_governor_du import build_pid_governor_du_template
from VeraGridEngine.Templates.Rms.governors.r_select import RSelectMode
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_pid_governor_du_equilibrium() -> None:
    """Default PIDGovernorDU initializes cleanly with zero residuals and derivatives."""
    block: Block = build_pid_governor_du_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == len(block.diff_vars)
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    expected_fsr0: float = 0.5 / 1.5 + 0.2
    assert values[block.out_vars[0].uid] == pytest.approx(expected_fsr0)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.0))
def test_pid_governor_du_speed_transfer_function(frequency: float) -> None:
    """Linearized SPEED-to-FSRN response matches -(Kpgov + Kdgov*s/(1+Tdgov*s))."""
    kpgov: float = 10.0
    kdgov: float = 1.5
    tdgov: float = 0.5
    block: Block = build_pid_governor_du_template(
        VarFactory(),
        Rselect=RSelectMode.ISOCHRONOUS,
        Kpgov=kpgov,
        Kigov=2.0,
        Kdgov=kdgov,
        Tdgov=tdgov,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = -(kpgov + kdgov * s / (1.0 + tdgov * s))
    response: complex = linearized_response(block, values, 0.0, frequency)
    assert response == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_pid_governor_du_integrator_tracks_govout1() -> None:
    """State s2 tracks GOVOUT1 with rate (Kigov / Kpgov) * (GOVOUT1 - s2)."""
    block: Block = build_pid_governor_du_template(
        VarFactory(),
        Rselect=RSelectMode.ISOCHRONOUS,
        Kpgov=10.0,
        Kigov=2.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    # Perturb GOVOUT1 (in_vars[4]) by +0.25 above fsr0.
    govout1_var = block.in_vars[4]
    values[govout1_var.uid] += 0.25
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    derivative, _ = evaluate_controller(block, values, states, 0.0)
    # s2 is the last state variable in the block.
    assert derivative[-1] == pytest.approx((2.0 / 10.0) * 0.25)
