# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 VRe template."""
from __future__ import annotations

import cmath
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_v_re import build_regfma1_v_re_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_algebraic(block: Block, bindings: dict[int, float]) -> dict[int, float]:
    """Evaluate all algebraic equations in topological order.

    :param block: Symbolic block under test.
    :param bindings: Input and parameter UID bindings.
    :return: Updated UID bindings including algebraic outputs.
    """
    result: dict[int, float] = dict(bindings)
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            result[equation.left.uid] = float(equation.right.eval_uid(result))
    return result


def test_v_re_equilibrium() -> None:
    """Default template builds and satisfies algebraic equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_v_re_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_v_re_below_and_above_limit() -> None:
    """Virtual resistance is zero below Imax and enforces |E - V| = Imax * |R_a + R_e + j*X_d| above.

    :return: None.
    """
    r_a: float = 1e-3
    x_d: float = 0.2
    i_max: float = 2.0
    block: Block = build_regfma1_v_re_template(VarFactory(), R_a=r_a, X_d=x_d, Imax=i_max).block
    base: dict[int, float] = initialized_values(block)

    # Below limit: |E - V| = 0.2 < 2.0 * sqrt(1e-6 + 0.04) ~ 0.4000025.
    bindings_below: dict[int, float] = dict(base)
    bindings_below[block.in_vars[0].uid] = 1.2
    bindings_below[block.in_vars[1].uid] = 0.0
    bindings_below[block.in_vars[2].uid] = 1.0
    bindings_below[block.in_vars[3].uid] = 0.0
    res_below: dict[int, float] = _eval_algebraic(block, bindings_below)
    assert res_below[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)

    # Above limit: E = 1.2/_0.4, V = 0.5/_0.0 -> |E - V| > Imax * |Z_a|.
    e_mag: float = 1.2
    e_ang: float = 0.4
    v_mag: float = 0.5
    v_ang: float = 0.0
    bindings_above: dict[int, float] = dict(base)
    bindings_above[block.in_vars[0].uid] = e_mag
    bindings_above[block.in_vars[1].uid] = e_ang
    bindings_above[block.in_vars[2].uid] = v_mag
    bindings_above[block.in_vars[3].uid] = v_ang
    res_above: dict[int, float] = _eval_algebraic(block, bindings_above)

    r_e: float = res_above[block.out_vars[0].uid]
    assert r_e > 0.0
    dv_mag: float = abs(cmath.rect(e_mag, e_ang) - cmath.rect(v_mag, v_ang))
    current_mag: float = dv_mag / math.hypot(r_a + r_e, x_d)
    assert current_mag == pytest.approx(i_max, rel=1e-12, abs=1e-12)
