# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the WECC PVD1 Controller template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_controller import (
    build_pvd1_controller_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Expr, Var


def _collect_all_initialized_values(root: Block) -> dict[int, float]:
    """Resolve initialization expressions across the composite block tree."""
    values: dict[int, float] = dict()
    expressions: dict[Var, Expr] = dict()
    blk: Block
    for blk in root.get_all_blocks():
        expressions.update(blk.parameters)
        expressions.update(blk.event_dict)
        expressions.update(blk.init_eqs)
    for _ in range(len(expressions) + 1):
        for var, expr in expressions.items():
            if var.uid not in values and all(item.uid in values for item in expr.get_vars()):
                values[var.uid] = expr.eval_uid(values)
            else:
                pass
    assert all(var.uid in values for var in expressions)
    return values


def _evaluate_composite(
    root: Block,
    values: dict[int, float],
    states: np.ndarray,
    vt: float,
    it: float,
    freq: float,
) -> tuple[np.ndarray, float, float]:
    """Evaluate all state derivatives and (Ip, Iq) outputs across the block hierarchy."""
    bindings: dict[int, float] = dict(values)
    bindings[root.in_vars[0].uid] = vt
    bindings[root.in_vars[1].uid] = it
    bindings[root.in_vars[2].uid] = freq

    all_blocks: list[Block] = root.get_all_blocks()
    state_vars: list[Var] = list()
    state_eqs: list[Expr] = list()
    alg_eqs: list[Expr] = list()
    blk: Block
    for blk in all_blocks:
        state_vars.extend(blk.state_vars)
        state_eqs.extend(blk.state_eqs)
        alg_eqs.extend(blk.algebraic_eqs)

    for var, val in zip(state_vars, states):
        bindings[var.uid] = float(val)

    for _ in range(len(alg_eqs) + 1):
        for eq in alg_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)

    derivs: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in state_eqs])
    return derivs, bindings[root.out_vars[0].uid], bindings[root.out_vars[1].uid]


def test_pvd1_controller_equilibrium() -> None:
    """Controller initializes at exact equilibrium across all child blocks."""
    block: Block = build_pvd1_controller_template(VarFactory(), pref=0.8, qref=0.1, u_0=1.0).block
    values: dict[int, float] = _collect_all_initialized_values(block)
    all_state_eqs: list[Expr] = list()
    all_alg_eqs: list[Expr] = list()
    blk: Block
    for blk in block.get_all_blocks():
        all_state_eqs.extend(blk.state_eqs)
        all_alg_eqs.extend(blk.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in all_state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in all_alg_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.8)
    assert values[block.out_vars[1].uid] == pytest.approx(-0.1)


def test_pvd1_controller_droop_and_trip_response() -> None:
    """Verify Volt/Var droop, frequency droop, current lag derivatives, and V/f trip."""
    block: Block = build_pvd1_controller_template(
        VarFactory(),
        tg=0.05,
        dqdv=2.0,
        v0=0.95,
        v1=1.05,
        fdbd=-0.001,
        ddn=10.0,
        pref=0.6,
        qref=0.0,
        u_0=1.0,
    ).block
    values: dict[int, float] = _collect_all_initialized_values(block)
    state_vars: list[Var] = list()
    blk: Block
    for blk in block.get_all_blocks():
        state_vars.extend(blk.state_vars)
    states: np.ndarray = np.asarray([values[v.uid] for v in state_vars])

    # Overvoltage Vt=1.08 (> v1=1.05) and overfrequency freq=1.005 (df=-0.005 < fdbd=-0.001):
    # q_lim = -2.0 * (1.08 - 1.05) = -0.06 -> iq_cmd = -0.06 / 1.08
    # p_dem = 0.6 + 10.0 * (-0.005 - (-0.001)) = 0.56 -> ip_cmd = 0.56 / 1.08
    derivs, ip_out, iq_out = _evaluate_composite(block, values, states, vt=1.08, it=0.0, freq=1.005)
    assert ip_out == pytest.approx(0.6)
    assert iq_out == pytest.approx(0.0)
    expected_d_ip: float = (0.56 / 1.08 - 0.6) / 0.05
    expected_d_iq: float = (-(-0.06 / 1.08) - 0.0) / 0.05
    assert derivs[0] == pytest.approx(expected_d_ip)
    assert derivs[1] == pytest.approx(expected_d_iq)

    # Severe undervoltage Vt=0.80 (< vt0=0.88) trips both current commands to 0.
    derivs_trip, _, _ = _evaluate_composite(block, values, states, vt=0.80, it=0.0, freq=1.0)
    assert derivs_trip[0] == pytest.approx(-0.6 / 0.05)
    assert derivs_trip[1] == pytest.approx(0.0)
