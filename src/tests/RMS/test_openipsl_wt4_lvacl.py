# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Wind.PSSE.Submodels.LVACL template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.wt4_lvacl import build_wt4_lvacl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_lvacl(block: Block, values: dict[int, float], vt: float, ip_lvpl: float) -> float:
    """Evaluate LVACL output for given terminal voltage and active current command.

    :param block: Compiled LVACL block.
    :param values: Parameter and initialization bindings.
    :param vt: Terminal voltage magnitude in per unit.
    :param ip_lvpl: Input active current command in per unit.
    :return: Limited active current ``Ip_LVACL``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vt
    bindings[block.in_vars[1].uid] = ip_lvpl
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_wt4_lvacl_equilibrium() -> None:
    """Initialized operating point satisfies all algebraic and state residuals.

    :return: None.
    """
    block: Block = build_wt4_lvacl_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('vt,expected_scale', [
    (0.2, 0.0),
    (0.3999, 0.0),
    (0.4, 0.5),
    (0.6, 0.75),
    (0.8, 1.0),
    (0.95, 1.0),
])
def test_wt4_lvacl_piecewise_characteristic(vt: float, expected_scale: float) -> None:
    """Output follows the 0 / 1.25*Vt / 1.0 piecewise-linear attenuation curve.

    :param vt: Terminal voltage test point.
    :param expected_scale: Expected scaling factor applied to ``Ip_LVPL``.
    :return: None.
    """
    block: Block = build_wt4_lvacl_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    ip_cmd: float = 0.8
    assert _evaluate_lvacl(block, values, vt=vt, ip_lvpl=ip_cmd) == pytest.approx(ip_cmd * expected_scale)
