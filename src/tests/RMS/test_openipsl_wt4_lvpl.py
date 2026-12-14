# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Wind.PSSE.Submodels.LVPL template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt4_lvpl import build_wt4_lvpl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_lvpl(block: Block, values: dict[int, float], vt: float) -> float:
    """Evaluate LVPL output for a given terminal voltage.

    :param block: Compiled LVPL block.
    :param values: Parameter and initialization bindings.
    :param vt: Terminal voltage magnitude in per unit.
    :return: Active power logic ceiling ``LVPL``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vt
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_wt4_lvpl_equilibrium() -> None:
    """Initialized operating point satisfies all algebraic and state residuals.

    :return: None.
    """
    block: Block = build_wt4_lvpl_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('vt,expected', [
    (0.2, 0.0),
    (0.4, 0.0),
    (0.65, 0.61),
    (0.9, 1.22),
    (0.9001, 1.0e6),
    (1.1, 1.0e6),
])
def test_wt4_lvpl_piecewise_characteristic(vt: float, expected: float) -> None:
    """Output follows the 0 / linear-ramp / 1e6 piecewise-linear LVPL curve.

    :param vt: Terminal voltage test point.
    :param expected: Expected ``LVPL`` output.
    :return: None.
    """
    block: Block = build_wt4_lvpl_template(VarFactory(), VLVPL1=0.4, VLVPL2=0.9, GLVPL=1.22).block
    values: dict[int, float] = initialized_values(block)
    assert _evaluate_lvpl(block, values, vt=vt) == pytest.approx(expected)
