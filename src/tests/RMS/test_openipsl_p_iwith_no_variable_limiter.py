# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for PIwithNoVariableLimiter."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.p_iwith_no_variable_limiter import (
    build_p_iwith_no_variable_limiter_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def _evaluate_pi(
    block: Block,
    values: dict[int, float],
    state_val: float,
    u_val: float,
    voltage_dip_val: float,
) -> tuple[float, float]:
    """Evaluate derivative and output for PIwithNoVariableLimiter.

    :param block: PIwithNoVariableLimiter block.
    :param values: Parameter bindings.
    :param state_val: Integrator state value.
    :param u_val: Input error u.
    :param voltage_dip_val: Voltage dip freeze flag (0.0 or 1.0).
    :return: Tuple (dx/dt, y).
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = u_val
    bindings[block.in_vars[1].uid] = voltage_dip_val
    bindings[block.state_vars[0].uid] = state_val
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return block.state_eqs[0].eval_uid(bindings), bindings[block.out_vars[0].uid]


def test_pi_no_variable_limiter_equilibrium() -> None:
    """Default template initializes at equilibrium with zero state derivative and residuals."""
    block: Block = build_p_iwith_no_variable_limiter_template(VarFactory(), y_start=0.25).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 2.0))
def test_pi_no_variable_limiter_frequency_response(frequency: float) -> None:
    """Small-signal response matches K_P + K_I / s within the linear region."""
    block: Block = build_p_iwith_no_variable_limiter_template(
        VarFactory(), K_P=2.5, K_I=4.0, V_RMAX=2.0, V_RMIN=-2.0, y_start=0.0
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = 2.5 + 4.0 / s
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_pi_no_variable_limiter_anti_windup_and_freeze() -> None:
    """Verify output saturation, anti-windup tapering, inward recovery, and voltage-dip freeze."""
    block: Block = build_p_iwith_no_variable_limiter_template(
        VarFactory(), K_P=1.0, K_I=2.0, V_RMAX=1.0, V_RMIN=-1.0, y_start=0.0, T_aw=0.1
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    # Large positive input clips output at V_RMAX.
    _, y_high = evaluate_controller(block, values, states, 5.0)
    assert y_high == pytest.approx(1.0)
    # Large negative input clips output at V_RMIN.
    _, y_low = evaluate_controller(block, values, states, -5.0)
    assert y_low == pytest.approx(-1.0)

    # Beyond V_RMAX with outward input (u > 0): rate tapers to 0.
    dx_out, y_out = _evaluate_pi(block, values, state_val=1.5, u_val=1.0, voltage_dip_val=0.0)
    assert y_out == pytest.approx(1.0)
    assert dx_out == pytest.approx(0.0)

    # Beyond V_RMAX with inward input (u < 0): full rate K_I * u applies immediately.
    dx_in, _ = _evaluate_pi(block, values, state_val=1.5, u_val=-0.2, voltage_dip_val=0.0)
    assert dx_in == pytest.approx(-0.4)

    # During voltage dip, integrator derivative is held at zero.
    dx_dip, _ = _evaluate_pi(block, values, state_val=0.0, u_val=1.0, voltage_dip_val=1.0)
    assert dx_dip == pytest.approx(0.0)
