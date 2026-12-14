# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL PSAT OEL (Over-Excitation Limiter) template."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_limiters.psat_oel import build_psat_oel_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_oel(
    block: Block,
    values: dict[int, float],
    state_val: float,
    v_val: float,
    p_val: float,
    q_val: float,
    v_ref0_val: float,
) -> tuple[float, float]:
    """Evaluate the OEL state derivative and output v_ref for a given state and inputs.

    :param block: Compiled OEL symbolic block.
    :param values: Initial parameter bindings.
    :param state_val: Current limited integrator state value.
    :param v_val: Terminal voltage magnitude in per unit.
    :param p_val: Active power in per unit.
    :param q_val: Reactive power in per unit.
    :param v_ref0_val: AVR voltage reference input in per unit.
    :return: Tuple of (state derivative, v_ref output).
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = v_val
    bindings[block.in_vars[1].uid] = p_val
    bindings[block.in_vars[2].uid] = q_val
    bindings[block.in_vars[3].uid] = v_ref0_val
    bindings[block.state_vars[0].uid] = state_val

    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivative: float = block.state_eqs[0].eval_uid(bindings)
    return derivative, bindings[block.out_vars[0].uid]


def test_psat_oel_default_equilibrium() -> None:
    """Default build starts at equilibrium with zero derivatives and v_ref == v_ref0."""
    block: Block = build_psat_oel_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.state_vars[0].uid] == pytest.approx(0.0)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


def test_psat_oel_non_windup_integrator_and_base_conversion() -> None:
    """OEL converts machine-base reactances to system base and enforces non-windup bounds."""
    t0: float = 5.0
    xd: float = 1.8
    xq: float = 1.2
    if_lim: float = 1.5
    v_oel_max: float = 0.4
    sn: float = 200e6
    vn: float = 20e3
    v_b: float = 22e3
    s_b: float = 100e6

    block: Block = build_psat_oel_template(
        VarFactory(),
        T0=t0,
        xd=xd,
        xq=xq,
        if_lim=if_lim,
        vOEL_max=v_oel_max,
        Sn=sn,
        Vn=vn,
        V_b=v_b,
        S_b=s_b,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Hand-compute field current with base conversion Z_MBtoSB.
    z_mb_to_sb: float = (s_b * (vn ** 2)) / (sn * (v_b ** 2))
    xd_sb: float = z_mb_to_sb * xd
    xq_sb: float = z_mb_to_sb * xq

    v_val: float = 1.0
    p_val: float = 1.2
    q_val: float = 0.8
    v_ref0_val: float = 1.05
    gamma_p: float = xq_sb * p_val / v_val
    gamma_q: float = xq_sb * q_val / v_val
    denom: float = math.sqrt((v_val + gamma_q) ** 2 + p_val ** 2)
    expected_ifield: float = denom + ((xd_sb / xq_sb - 1.0) * (gamma_q * (v_val + gamma_q) + gamma_p ** 2) / denom)
    assert expected_ifield > if_lim

    # At lower stop with excess current, integrator moves upward.
    deriv_up, v_ref_low = _evaluate_oel(block, values, 0.0, v_val, p_val, q_val, v_ref0_val)
    assert deriv_up == pytest.approx((expected_ifield - if_lim) / t0, rel=1e-12)
    assert v_ref_low == pytest.approx(v_ref0_val)

    # At upper stop with excess current, integrator freezes at vOEL_max.
    deriv_freeze_high, v_ref_high = _evaluate_oel(block, values, v_oel_max, v_val, p_val, q_val, v_ref0_val)
    assert deriv_freeze_high == pytest.approx(0.0, abs=1e-12)
    assert v_ref_high == pytest.approx(v_ref0_val - v_oel_max)

    # At upper stop with under-limit current, integrator recovers immediately.
    deriv_recover, _ = _evaluate_oel(block, values, v_oel_max, 1.0, 0.0, 0.0, v_ref0_val)
    assert deriv_recover == pytest.approx((1.0 - if_lim) / t0, rel=1e-12)

    # At lower stop with under-limit current, integrator freezes at 0.
    deriv_freeze_low, _ = _evaluate_oel(block, values, 0.0, 1.0, 0.0, 0.0, v_ref0_val)
    assert deriv_freeze_low == pytest.approx(0.0, abs=1e-12)


def test_psat_oel_invalid_parameters() -> None:
    """Invalid time constant, limits, or base quantities raise ValueError."""
    with pytest.raises(ValueError):
        build_psat_oel_template(VarFactory(), T0=0.0)
    with pytest.raises(ValueError):
        build_psat_oel_template(VarFactory(), vOEL_max=-0.1)
    with pytest.raises(ValueError):
        build_psat_oel_template(VarFactory(), Sn=0.0)
