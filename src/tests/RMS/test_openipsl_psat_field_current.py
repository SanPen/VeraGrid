# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL PSAT FieldCurrent algebraic estimator template."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_limiters.psat_field_current import build_psat_field_current_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_algebraic_block(
    block: Block,
    values: dict[int, float],
    v_val: float,
    p_val: float,
    q_val: float,
) -> float:
    """Evaluate the FieldCurrent algebraic block for given terminal inputs.

    :param block: Compiled FieldCurrent symbolic block.
    :param values: Initial parameter bindings.
    :param v_val: Terminal voltage magnitude in per unit.
    :param p_val: Active power in per unit.
    :param q_val: Reactive power in per unit.
    :return: Estimated field current in per unit.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = v_val
    bindings[block.in_vars[1].uid] = p_val
    bindings[block.in_vars[2].uid] = q_val

    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_psat_field_current_default_equilibrium() -> None:
    """Default build initializes cleanly with zero algebraic residuals."""
    block: Block = build_psat_field_current_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize(
    'v_val,p_val,q_val,xd,xq',
    (
        (1.0, 0.0, 0.0, 1.8, 1.7),
        (1.05, 0.8, 0.3, 1.8, 1.2),
        (0.95, 0.5, -0.2, 2.0, 1.5),
    ),
)
def test_psat_field_current_formula(
    v_val: float,
    p_val: float,
    q_val: float,
    xd: float,
    xq: float,
) -> None:
    """Estimated field current matches the hand-derived OpenIPSL formula."""
    block: Block = build_psat_field_current_template(VarFactory(), xd=xd, xq=xq).block
    values: dict[int, float] = initialized_values(block)
    ifield: float = _evaluate_algebraic_block(block, values, v_val, p_val, q_val)

    gamma_p: float = xq * p_val / v_val
    gamma_q: float = xq * q_val / v_val
    denom: float = math.sqrt((v_val + gamma_q) ** 2 + p_val ** 2)
    expected: float = denom + ((xd / xq - 1.0) * (gamma_q * (v_val + gamma_q) + gamma_p ** 2) / denom)
    assert ifield == pytest.approx(expected, rel=1e-12, abs=1e-12)


def test_psat_field_current_invalid_parameters() -> None:
    """Invalid reactances raise ValueError."""
    with pytest.raises(ValueError):
        build_psat_field_current_template(VarFactory(), xd=1.0, xq=0.0)
    with pytest.raises(ValueError):
        build_psat_field_current_template(VarFactory(), xd=-0.1, xq=1.0)
