# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL LVPL template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.lvpl import build_lvpl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_lvpl(block: Block, values: dict[int, float], v: float) -> float:
    """Evaluate LVPL output for a supplied terminal voltage.

    :param block: Compiled LVPL block.
    :param values: Parameter and initialization bindings.
    :param v: Terminal voltage magnitude in per unit.
    :return: Active power logic limit ``y``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = v
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_lvpl_equilibrium() -> None:
    """Default LVPL template builds cleanly and initializes with zero residuals."""
    block: Block = build_lvpl_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.22)


@pytest.mark.parametrize(
    'v,expected',
    (
        (0.3, 0.0),
        (0.5, 0.0),
        (0.7, 0.61),
        (0.9, 1.22),
        (1.1, 1.22),
    ),
)
def test_lvpl_piecewise_characteristic(v: float, expected: float) -> None:
    """Output follows the 0 / linear-ramp / Lvpl1 piecewise-linear LVPL curve."""
    block: Block = build_lvpl_template(VarFactory(), Zerox=0.5, Brkpt=0.9, Lvpl1=1.22).block
    values: dict[int, float] = initialized_values(block)
    assert _evaluate_lvpl(block, values, v) == pytest.approx(expected)
