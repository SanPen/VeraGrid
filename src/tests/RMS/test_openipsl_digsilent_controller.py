# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the DIgSILENT Controller template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_controller import (
    build_controller_template,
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
        expressions.update(blk.mode_dict)
        expressions.update(blk.init_eqs)
    for _ in range(len(expressions) + 2):
        var: Var
        expr: Expr
        for var, expr in expressions.items():
            if var.uid not in values and all(item.uid in values for item in expr.get_vars()):
                values[var.uid] = float(expr.eval_uid(values))
            else:
                pass
    assert all(var.uid in values for var in expressions)
    return values


def test_digsilent_controller_equilibrium() -> None:
    """Controller initializes at exact equilibrium across all child blocks."""
    block: Block = build_controller_template(VarFactory()).block
    values: dict[int, float] = _collect_all_initialized_values(block)

    all_state_eqs: list[Expr] = list()
    all_alg_eqs: list[Expr] = list()
    blk: Block
    for blk in block.get_all_blocks():
        all_state_eqs.extend(blk.state_eqs)
        all_alg_eqs.extend(blk.algebraic_eqs)

    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in all_state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in all_alg_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.6)
    assert values[block.out_vars[1].uid] == pytest.approx(-0.2)


def test_digsilent_controller_dc_error_and_u_min_clamp() -> None:
    """DC voltage reference below U_min is clamped and drives the DC error filter derivative."""
    block: Block = build_controller_template(
        VarFactory(), tr=0.01, tmpp=0.0, u_min=200.0, id0=0.6
    ).block
    values: dict[int, float] = _collect_all_initialized_values(block)

    bindings: dict[int, float] = dict(values)
    # Set vdcref=150 (< U_min=200) and vdcin=210 -> mpp_lim=200, error=10 -> d(DCErrorFilter)/dt = 10/0.01 = 1000.
    bindings[block.in_vars[0].uid] = 150.0
    bindings[block.in_vars[3].uid] = 210.0

    all_alg_eqs: list[Expr] = list()
    all_state_eqs: list[Expr] = list()
    blk: Block
    for blk in block.get_all_blocks():
        all_alg_eqs.extend(blk.algebraic_eqs)
        all_state_eqs.extend(blk.state_eqs)

    for _ in range(len(all_alg_eqs) + 2):
        eq: Expr
        for eq in all_alg_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = float(eq.right.eval_uid(bindings))

    dc_filter_idx: int = next(
        idx for idx, eq in enumerate(all_state_eqs) if "DCErrorFilter" in block.state_vars[idx].name
    )
    assert float(all_state_eqs[dc_filter_idx].eval_uid(bindings)) == pytest.approx(1000.0)
