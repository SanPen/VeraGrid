# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL PSAT Type 3 PitchControl model."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_pitch_control import (
    build_psat_type3_pitch_control_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_pitch_control_equilibrium_and_quantization() -> None:
    """PitchControl initializes at equilibrium and quantizes omega_m - 1 via floor/ceil."""
    block: Block = build_psat_type3_pitch_control_template(
        VarFactory(), Kp=10.0, Tp=3.0, theta_p_min=0.0, theta_p_max=0.5,
    ).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == 1
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)

    # At omega_m = 1.02: 1000 * 0.02 * 2 = 40 -> floor=40 -> 0.5*40=20 -> ceil=20 -> phi=0.02.
    # Derivative at theta_p=0: (10 * 0.02 - 0) / 3 = 0.2 / 3.
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    deriv, theta_out = evaluate_controller(block, values, states, 1.02)
    assert theta_out == pytest.approx(0.0, abs=1e-12)
    assert deriv[0] == pytest.approx(0.2 / 3.0, rel=1e-12)


def test_pitch_control_non_windup_limits() -> None:
    """PitchControl blocks outward derivatives at theta_p_max and recovers immediately inward."""
    block: Block = build_psat_type3_pitch_control_template(
        VarFactory(), Kp=10.0, Tp=2.0, theta_p_min=0.0, theta_p_max=0.5,
    ).block
    values: dict[int, float] = initialized_values(block)

    # At upper bound theta_p = 0.5 with high speed (demand = 1.0 > 0.5), derivative is blocked to 0.
    deriv_high, _ = evaluate_controller(block, values, np.array([0.5]), 1.1)
    assert deriv_high[0] == pytest.approx(0.0, abs=1e-12)

    # At upper bound theta_p = 0.5 with nominal speed (demand = 0.0 < 0.5), derivative recovers at -0.25.
    deriv_recover, _ = evaluate_controller(block, values, np.array([0.5]), 1.0)
    assert deriv_recover[0] == pytest.approx(-0.25, rel=1e-12)
