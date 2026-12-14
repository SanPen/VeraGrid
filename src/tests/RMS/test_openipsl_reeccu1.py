# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL REECCU1 template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.reeccu1 import build_reeccu1_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Expr, Var


def _collect_initialized_values(root: Block) -> dict[int, float]:
    """Resolve parameter and equilibrium values across a composite block hierarchy.

    :param root: Root controller block.
    :return: Variable bindings indexed by symbolic UID.
    """
    blocks: list[Block] = root.get_all_blocks()
    expressions: dict[Var, Expr] = dict()
    for blk in blocks:
        expressions.update(blk.parameters)
        expressions.update(blk.event_dict)
        expressions.update(blk.init_eqs)
    values: dict[int, float] = dict()
    for _ in range(len(expressions) + 1):
        for variable, expression in expressions.items():
            if variable.uid not in values and all(item.uid in values for item in expression.get_vars()):
                values[variable.uid] = expression.eval_uid(values)
            else:
                pass
    assert all(variable.uid in values for variable in expressions)
    return values


def _evaluate_composite(
    root: Block,
    values: dict[int, float],
    overrides: dict[int, float],
) -> tuple[np.ndarray, float, float]:
    """Evaluate all algebraic and state equations across a composite block.

    :param root: Root controller block.
    :param values: Equilibrium bindings.
    :param overrides: Input or state value overrides by UID.
    :return: Tuple of state derivatives array, ``Iqcmd``, and ``Ipcmd``.
    """
    blocks: list[Block] = root.get_all_blocks()
    bindings: dict[int, float] = dict(values)
    bindings.update(overrides)
    alg_eqs: list[Expr] = list()
    state_eqs: list[Expr] = list()
    for blk in blocks:
        alg_eqs.extend(blk.algebraic_eqs)
        state_eqs.extend(blk.state_eqs)
    for _ in range(len(alg_eqs) + 1):
        for eq in alg_eqs:
            assert isinstance(eq, BinOp) and eq.op == '-' and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    derivs: np.ndarray = np.asarray([eq.eval_uid(bindings) for eq in state_eqs], dtype=float)
    return derivs, bindings[root.out_vars[0].uid], bindings[root.out_vars[1].uid]


def test_reeccu1_equilibrium() -> None:
    """Default REECCU1 template builds cleanly and initializes at zero-residual equilibrium."""
    block: Block = build_reeccu1_template(VarFactory()).block
    values: dict[int, float] = _collect_initialized_values(block)
    blocks: list[Block] = block.get_all_blocks()
    for blk in blocks:
        np.testing.assert_allclose([eq.eval_uid(values) for eq in blk.state_eqs], 0.0, atol=1e-12)
        np.testing.assert_allclose([eq.eval_uid(values) for eq in blk.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0)


def test_reeccu1_paux_and_vdl2_limit() -> None:
    """Paux adds to active current command and clips at VDL2 / Imax limit."""
    block: Block = build_reeccu1_template(
        VarFactory(),
        Imax=1.1,
        Vp1=0.2,
        Ip1=0.4,
        Vp2=0.5,
        Ip2=0.6,
        Vp3=0.75,
        Ip3=0.8,
        Vp4=1.0,
        Ip4=0.9,
        SOCini=0.5,
        SOCmin=0.2,
        SOCmax=0.8,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    paux_var: Var = block.in_vars[10]

    # Within VDL2 ceiling (0.9 at Vt=1.0): Paux passes directly to Ipcmd.
    _, _, ip_mid = _evaluate_composite(block, values, {paux_var.uid: 0.5})
    assert ip_mid == pytest.approx(0.5)

    # Above VDL2 ceiling (0.9 < Imax=1.1): Ipcmd clamps at VDL2(1.0) = 0.9.
    _, _, ip_high = _evaluate_composite(block, values, {paux_var.uid: 1.5})
    assert ip_high == pytest.approx(0.9)


def test_reeccu1_soc_depletion_blocks_discharge() -> None:
    """Depleted battery state of charge (SOC <= SOCmin) blocks positive Ipcmd."""
    block: Block = build_reeccu1_template(
        VarFactory(),
        SOCini=0.2,
        SOCmin=0.2,
        SOCmax=0.8,
    ).block
    values: dict[int, float] = _collect_initialized_values(block)
    paux_var: Var = block.in_vars[10]

    # At SOC = SOCmin = 0.2: ipmax_SOC = 0, so positive Paux is blocked (Ipcmd = 0).
    _, _, ip_depleted = _evaluate_composite(block, values, {paux_var.uid: 0.5})
    assert ip_depleted == pytest.approx(0.0)
    # Charging (negative Paux) remains allowed (ipmin_SOC = 1).
    _, _, ip_charge = _evaluate_composite(block, values, {paux_var.uid: -0.5})
    assert ip_charge == pytest.approx(-0.5)
