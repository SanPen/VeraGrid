# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL LVACM template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.lvacm import build_lvacm_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_lvacm(block: Block, values: dict[int, float], vt: float) -> float:
    """Evaluate LVACM output for a supplied terminal voltage.

    :param block: Compiled LVACM block.
    :param values: Parameter and initialization bindings.
    :param vt: Terminal voltage magnitude in per unit.
    :return: Attenuation factor ``y``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vt
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_lvacm_equilibrium() -> None:
    """Default LVACM template builds cleanly and initializes with zero residuals."""
    block: Block = build_lvacm_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize(
    'vt,expected',
    (
        (0.2, 0.0),
        (0.4, 0.0),
        (0.6, 0.5),
        (0.8, 1.0),
        (1.05, 1.0),
    ),
)
def test_lvacm_piecewise_characteristic(vt: float, expected: float) -> None:
    """Output follows the 0 / linear-ramp / 1 piecewise-linear LVACM curve."""
    block: Block = build_lvacm_template(VarFactory(), lvpnt0=0.4, lvpnt1=0.8).block
    values: dict[int, float] = initialized_values(block)
    assert _evaluate_lvacm(block, values, vt) == pytest.approx(expected)
