# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 wind turbine electrical control."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_electrical_control import (
    build_ge_type3_electrical_control_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_electrical_control(
        block: Block,
        values: dict[int, float],
        states: np.ndarray,
        qgen: float,
        qord: float,
        pord: float,
        vterm: float,
) -> tuple[np.ndarray, float, float]:
    """Evaluate state derivatives and ``(Ipcmd, Efd)`` outputs.

    :param block: Electrical_Control symbolic block.
    :param values: Initialized parameter bindings.
    :param states: State vector ``[ex_x0, ex_x1]``.
    :param qgen: Reactive power input.
    :param qord: Reactive power command input.
    :param pord: Active power command input.
    :param vterm: Terminal voltage input.
    :return: Tuple of ``(derivatives, Ipcmd, Efd)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = qgen
    bindings[block.in_vars[1].uid] = qord
    bindings[block.in_vars[2].uid] = pord
    bindings[block.in_vars[3].uid] = vterm
    for var, val in zip(block.state_vars, states):
        bindings[var.uid] = float(val)
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    derivs: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in block.state_eqs])
    return derivs, bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_electrical_control_default_equilibrium() -> None:
    """Default template builds and has zero state/algebraic residuals at equilibrium."""
    block: Block = build_ge_type3_electrical_control_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 2
    assert len(block.diff_vars) == 2
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize(
    'pord,vterm,expected_ipcmd',
    (
        (0.5, 1.0, 0.5),
        (1.5, 1.0, 1.1),
        (0.8, 0.5, 1.1),
    ),
)
def test_electrical_control_ipcmd_limit(pord: float, vterm: float, expected_ipcmd: float) -> None:
    """Ipcmd equals min(Pord / Vterm, 1.1)."""
    block: Block = build_ge_type3_electrical_control_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    _, ipcmd, _ = _eval_electrical_control(block, values, states, 0.0, 0.0, pord, vterm)
    assert ipcmd == pytest.approx(expected_ipcmd)


def test_electrical_control_integrator_dynamics_and_anti_windup() -> None:
    """Verify Q/V integrator rates and anti-windup gating at Efd saturation."""
    block: Block = build_ge_type3_electrical_control_template(
        VarFactory(),
        qmax=0.5,
        qmin=-0.5,
        KQi=2.0,
        Qbase=10.0,
        ex_x0_0=1.0,
        ex_x1_0=1.2,
        KVi=3.0,
        xiqmin=-0.4,
        xiqmax=0.4,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Inside limits: Efd = ex_x1 = 1.2 in [0.6, 1.4].
    # Qord = 4.0 -> Qord/Qbase = 0.4, Qgen = 0.1 -> d(ex_x0)/dt = 2.0 * (0.4 - 0.1) = 0.6.
    # ex_x0 = 1.1, Vterm = 1.0 -> d(ex_x1)/dt = 3.0 * (1.1 - 1.0) = 0.3.
    derivs, _, efd = _eval_electrical_control(block, values, np.array([1.1, 1.2]), 0.1, 4.0, 0.5, 1.0)
    assert efd == pytest.approx(1.2)
    np.testing.assert_allclose(derivs, [0.6, 0.3], atol=1e-12)

    # At upper limit: ex_x1 = 1.5 -> Efd clamped to 1.4. Positive Vref is gated to 0.
    derivs_sat, _, efd_sat = _eval_electrical_control(block, values, np.array([1.1, 1.5]), 0.1, 4.0, 0.5, 1.0)
    assert efd_sat == pytest.approx(1.4)
    np.testing.assert_allclose(derivs_sat, [0.6, 0.0], atol=1e-12)

    # Recovery: ex_x0 = 0.9 < Vterm = 1.0 -> negative Vref passes through even when Efd is at upper limit.
    derivs_rec, _, _ = _eval_electrical_control(block, values, np.array([0.9, 1.5]), 0.1, 4.0, 0.5, 1.0)
    np.testing.assert_allclose(derivs_rec, [0.6, -0.3], atol=1e-12)
