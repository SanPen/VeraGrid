# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Wind.PSSE.Submodels.HVRCL template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt4_hvrcl import build_wt4_hvrcl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_hvrcl(block: Block, values: dict[int, float], vt: float, iq: float) -> float:
    """Evaluate HVRCL output for given terminal voltage and reactive current.

    :param block: Compiled HVRCL block.
    :param values: Parameter and initialization bindings.
    :param vt: Terminal voltage magnitude in per unit.
    :param iq: Input reactive current in per unit.
    :return: Limited reactive current ``Iq_HVRCL``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vt
    bindings[block.in_vars[1].uid] = iq
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_wt4_hvrcl_equilibrium() -> None:
    """Initialized operating point satisfies all algebraic and state residuals.

    :return: None.
    """
    block: Block = build_wt4_hvrcl_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('vt,expected', [
    (0.95, 0.42),
    (1.15, 0.42),
    (1.1501, -0.25),
    (1.30, -0.25),
])
def test_wt4_hvrcl_switching(vt: float, expected: float) -> None:
    """Output passes Iq when Vt <= VHVRCR and clamps to CurHVRCR when Vt > VHVRCR.

    :param vt: Terminal voltage test point.
    :param expected: Expected ``Iq_HVRCL`` output.
    :return: None.
    """
    block: Block = build_wt4_hvrcl_template(VarFactory(), VHVRCR=1.15, CurHVRCR=-0.25).block
    values: dict[int, float] = initialized_values(block)
    assert _evaluate_hvrcl(block, values, vt=vt, iq=0.42) == pytest.approx(expected)
