# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the DIgSILENT ReactivePowerSupport template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_reactive_power_support import (
    build_reactive_power_support_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Expr, Var


def _collect_all_initialized_values(root: Block) -> dict[int, float]:
    """Resolve initialization expressions across a block and its children."""
    values: dict[int, float] = dict()
    expressions: dict[Var, Expr] = dict()
    blk: Block
    for blk in root.get_all_blocks():
        expressions.update(blk.parameters)
        expressions.update(blk.event_dict)
        expressions.update(blk.mode_dict)
        expressions.update(blk.init_eqs)
    for _ in range(len(expressions) + 1):
        for var, expr in expressions.items():
            if var.uid not in values and all(item.uid in values for item in expr.get_vars()):
                values[var.uid] = expr.eval_uid(values)
            else:
                pass
    assert all(var.uid in values for var in expressions)
    return values


def _evaluate_composite(root: Block, values: dict[int, float], duac: float) -> float:
    """Evaluate all algebraic equations across the block hierarchy for a given duac."""
    bindings: dict[int, float] = dict(values)
    bindings[root.in_vars[0].uid] = duac
    all_eqs: list[Expr] = list()
    blk: Block
    for blk in root.get_all_blocks():
        all_eqs.extend(blk.algebraic_eqs)
    for _ in range(len(all_eqs) + 1):
        for eq in all_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    return bindings[root.out_vars[0].uid]


def test_reactive_power_support_equilibrium() -> None:
    """At duac=0, output equals i0 and all algebraic residuals are zero."""
    block: Block = build_reactive_power_support_template(VarFactory(), i0=-0.2).block
    values: dict[int, float] = _collect_all_initialized_values(block)
    all_eqs: list[Expr] = list()
    blk: Block
    for blk in block.get_all_blocks():
        all_eqs.extend(blk.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in all_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(-0.2)
    assert len(block.procedural_logic) == 2


@pytest.mark.parametrize("i_eeg", (False, True))
def test_reactive_power_support_characteristics_and_limits(i_eeg: bool) -> None:
    """Both TC2007 and SDLWindV paths produce i0 + K_FRT*(|duac|-Deadband)*sign(duac) when tripped."""
    block: Block = build_reactive_power_support_template(
        VarFactory(), iq_max=0.5, iq_min=-0.5, i_eeg=i_eeg, deadband=0.1, k_frt=2.0, i0=0.0
    ).block
    values: dict[int, float] = _collect_all_initialized_values(block)
    # Simulate Picdro tripped (state = 1.0).
    trip_var: Var = next(iter(v for v in block.mode_dict if "picdro_trip" in v.name))
    values[trip_var.uid] = 1.0

    # Outside deadband: duac = 0.25 -> 2.0 * (0.25 - 0.1) = 0.3.
    assert _evaluate_composite(block, values, 0.25) == pytest.approx(0.3)
    # Clipped at iq_max = 0.5 for large duac = 0.8.
    assert _evaluate_composite(block, values, 0.8) == pytest.approx(0.5)
    # Clipped at iq_min = -0.5 for large negative duac = -0.8.
    assert _evaluate_composite(block, values, -0.8) == pytest.approx(-0.5)
