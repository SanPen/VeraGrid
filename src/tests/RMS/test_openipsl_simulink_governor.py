# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Simulink TG Governor template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.simulink_governor import build_simulink_governor_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_simulink_governor_equilibrium() -> None:
    """The governor builds with defaults and starts at exact equilibrium."""
    block: Block = build_simulink_governor_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 3
    assert len(block.diff_vars) == 3
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize('frequency', (0.05, 0.3, 2.0))
def test_simulink_governor_speed_transfer(frequency: float) -> None:
    """Small-signal speed-to-gate response matches PI plus servomotor lag."""
    block: Block = build_simulink_governor_template(VarFactory(), D=0.04, p0=0.5).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = -(5.0 / (s + 5.0)) * (2.0 + 0.4 / s)
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-5, abs=1e-8)


def test_simulink_governor_rate_and_position_limits() -> None:
    """Servomotor rate clips at +-0.1 and gate position enforces non-windup [0, 1]."""
    block: Block = build_simulink_governor_template(VarFactory(), D=0.04, p0=0.5).block
    values: dict[int, float] = initialized_values(block)

    # Interior gate z=0.5: large speed drop hits +0.1 rate limit, large overspeed hits -0.1.
    deriv_up: np.ndarray
    z_out: float
    deriv_up, z_out = evaluate_controller(block, values, np.array([0.5, 0.5, 0.5]), 0.5)
    assert deriv_up[2] == pytest.approx(0.1)
    assert z_out == pytest.approx(0.5)

    deriv_down: np.ndarray
    deriv_down, _ = evaluate_controller(block, values, np.array([0.5, 0.5, 0.5]), 1.5)
    assert deriv_down[2] == pytest.approx(-0.1)

    # Upper gate stop z=1.0: outward motion blocked, inward motion allowed.
    deriv_upper_blocked, _ = evaluate_controller(block, values, np.array([0.5, 0.5, 1.0]), 0.5)
    assert deriv_upper_blocked[2] == pytest.approx(0.0)
    deriv_upper_recover, _ = evaluate_controller(block, values, np.array([0.5, 0.5, 1.0]), 1.5)
    assert deriv_upper_recover[2] == pytest.approx(-0.1)

    # Lower gate stop z=0.0: outward motion blocked, inward motion allowed.
    deriv_lower_blocked, _ = evaluate_controller(block, values, np.array([0.5, 0.5, 0.0]), 1.5)
    assert deriv_lower_blocked[2] == pytest.approx(0.0)
    deriv_lower_recover, _ = evaluate_controller(block, values, np.array([0.5, 0.5, 0.0]), 0.5)
    assert deriv_lower_recover[2] == pytest.approx(0.1)
