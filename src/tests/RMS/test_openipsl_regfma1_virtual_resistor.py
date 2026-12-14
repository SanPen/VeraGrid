# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 VirtualResistor template."""
from __future__ import annotations

import cmath
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_virtual_resistor import (
    build_regfma1_virtual_resistor_template,
)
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
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            result[equation.left.uid] = float(equation.right.eval_uid(result))
    return result


def test_virtual_resistor_equilibrium() -> None:
    """Default template builds and satisfies algebraic equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_virtual_resistor_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_virtual_resistor_below_and_above_imax() -> None:
    """VirtualResistor passes through below Imax and limits current to Imax via R_e above.

    :return: None.
    """
    r_a: float = 0.01
    x_d: float = 0.2
    i_max: float = 1.5
    block: Block = build_regfma1_virtual_resistor_template(
        VarFactory(),
        R_a=r_a,
        X_d=x_d,
        Imax=i_max,
    ).block
    base: dict[int, float] = initialized_values(block)

    # Below limit: |Edroop - V| ~ 0.104 < 1.5 * |0.01 + j*0.2| ~ 0.3004.
    below: dict[int, float] = dict(base)
    below[block.in_vars[0].uid] = 1.1
    below[block.in_vars[1].uid] = 0.05
    below[block.in_vars[2].uid] = 1.0
    below[block.in_vars[3].uid] = 0.02
    res_below: dict[int, float] = _eval_algebraic(block, below)
    assert res_below[block.out_vars[0].uid] == pytest.approx(1.1, abs=1e-12)
    assert res_below[block.out_vars[1].uid] == pytest.approx(0.05, abs=1e-12)

    # Above limit: |Edroop - V| > 0.3004, so virtual resistance R_e activates.
    e_mag: float = 1.4
    e_ang: float = 0.3
    v_mag: float = 0.9
    v_ang: float = 0.05
    above: dict[int, float] = dict(base)
    above[block.in_vars[0].uid] = e_mag
    above[block.in_vars[1].uid] = e_ang
    above[block.in_vars[2].uid] = v_mag
    above[block.in_vars[3].uid] = v_ang
    res_above: dict[int, float] = _eval_algebraic(block, above)

    e_unlim: complex = cmath.rect(e_mag, e_ang)
    v_term: complex = cmath.rect(v_mag, v_ang)
    r_e_expected: float = math.sqrt((abs(e_unlim - v_term) / i_max) ** 2 - x_d ** 2) - r_a
    z_a: complex = complex(r_a, x_d)
    z_tot: complex = complex(r_a + r_e_expected, x_d)
    e_expected: complex = v_term + (z_a / z_tot) * (e_unlim - v_term)

    e_got: complex = cmath.rect(res_above[block.out_vars[0].uid], res_above[block.out_vars[1].uid])
    assert abs(e_got - e_expected) == pytest.approx(0.0, abs=1e-12)
    assert abs((e_got - v_term) / z_a) == pytest.approx(i_max, rel=1e-12, abs=1e-12)
