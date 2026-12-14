# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for PIwithVariableLimiter."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.p_iwith_variable_limiter import (
    build_p_iwith_variable_limiter_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def _evaluate_pi_var(
    block: Block,
    values: dict[int, float],
    state_val: float,
    u_val: float,
    limit1_val: float,
    limit2_val: float,
    voltage_dip_val: float,
) -> tuple[float, float]:
    """Evaluate derivative and output for PIwithVariableLimiter.

    :param block: PIwithVariableLimiter block.
    :param values: Parameter bindings.
    :param state_val: Integrator state value.
    :param u_val: Input error u.
    :param limit1_val: Upper dynamic limit.
    :param limit2_val: Lower dynamic limit.
    :param voltage_dip_val: Voltage dip freeze flag (0.0 or 1.0).
    :return: Tuple (dx/dt, y).
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = u_val
    bindings[block.in_vars[1].uid] = limit1_val
    bindings[block.in_vars[2].uid] = limit2_val
    bindings[block.in_vars[3].uid] = voltage_dip_val
    bindings[block.state_vars[0].uid] = state_val
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return block.state_eqs[0].eval_uid(bindings), bindings[block.out_vars[0].uid]


def test_pi_variable_limiter_equilibrium() -> None:
    """Default template initializes at equilibrium with zero state derivative and residuals."""
    block: Block = build_p_iwith_variable_limiter_template(VarFactory(), y_start=0.4).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 2.0))
def test_pi_variable_limiter_frequency_response(frequency: float) -> None:
    """Small-signal response matches K_P + K_I / s within the variable limits."""
    block: Block = build_p_iwith_variable_limiter_template(
        VarFactory(), K_P=1.5, K_I=3.0, y_start=0.0
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = 1.5 + 3.0 / s
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_pi_variable_limiter_limits_and_freeze() -> None:
    """Verify dynamic limit clipping, anti-windup, and voltage-dip freeze."""
    block: Block = build_p_iwith_variable_limiter_template(
        VarFactory(), K_P=1.0, K_I=2.0, y_start=0.0, T_aw=0.1
    ).block
    values: dict[int, float] = initialized_values(block)

    # Dynamic upper limit clipping and anti-windup freeze when outward.
    dx_high, y_high = _evaluate_pi_var(
        block, values, state_val=0.8, u_val=1.0, limit1_val=0.6, limit2_val=-0.4, voltage_dip_val=0.0
    )
    assert y_high == pytest.approx(0.6)
    assert dx_high == pytest.approx(0.0)

    # Dynamic lower limit clipping and inward recovery when u > 0.
    dx_low, y_low = _evaluate_pi_var(
        block, values, state_val=-0.8, u_val=0.1, limit1_val=0.6, limit2_val=-0.4, voltage_dip_val=0.0
    )
    assert y_low == pytest.approx(-0.4)
    assert dx_low == pytest.approx(0.2)

    # Voltage dip freezes state derivative.
    dx_dip, _ = _evaluate_pi_var(
        block, values, state_val=0.0, u_val=0.5, limit1_val=0.6, limit2_val=-0.4, voltage_dip_val=1.0
    )
    assert dx_dip == pytest.approx(0.0)
