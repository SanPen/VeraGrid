# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 ClampOrVirtualResistor template."""
from __future__ import annotations

import cmath
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp_or_virtual_resistor import (
    build_regfma1_clamp_or_virtual_resistor_template,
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


@pytest.mark.parametrize('use_vr', (False, True))
def test_clamp_or_virtual_resistor_equilibrium(use_vr: bool) -> None:
    """Both modes build and satisfy algebraic equilibrium at initialization.

    :param use_vr: Selects virtual resistor (True) or clamp (False).
    :return: None.
    """
    block: Block = build_regfma1_clamp_or_virtual_resistor_template(
        VarFactory(),
        useVirtualResistor=use_vr,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('use_vr', (False, True))
def test_clamp_or_virtual_resistor_limiting_behavior(use_vr: bool) -> None:
    """Both modes pass through below Imax and limit current to Imax above Imax.

    :param use_vr: Selects virtual resistor (True) or clamp (False).
    :return: None.
    """
    r_a: float = 0.01
    x_d: float = 0.2
    i_max: float = 1.5
    block: Block = build_regfma1_clamp_or_virtual_resistor_template(
        VarFactory(),
        R_a=r_a,
        X_d=x_d,
        Imax=i_max,
        useVirtualResistor=use_vr,
    ).block
    base: dict[int, float] = initialized_values(block)

    # Below limit: pass-through.
    below: dict[int, float] = dict(base)
    below[block.in_vars[0].uid] = 1.05
    below[block.in_vars[1].uid] = 0.04
    below[block.in_vars[2].uid] = 1.0
    below[block.in_vars[3].uid] = 0.0
    res_below: dict[int, float] = _eval_algebraic(block, below)
    assert res_below[block.out_vars[0].uid] == pytest.approx(1.05, abs=1e-12)
    assert res_below[block.out_vars[1].uid] == pytest.approx(0.04, abs=1e-12)

    # Above limit: current magnitude is limited to Imax.
    e_mag: float = 1.4
    e_ang: float = 0.25
    v_mag: float = 0.85
    v_ang: float = 0.0
    above: dict[int, float] = dict(base)
    above[block.in_vars[0].uid] = e_mag
    above[block.in_vars[1].uid] = e_ang
    above[block.in_vars[2].uid] = v_mag
    above[block.in_vars[3].uid] = v_ang
    res_above: dict[int, float] = _eval_algebraic(block, above)

    z_a: complex = complex(r_a, x_d)
    e_unlim: complex = cmath.rect(e_mag, e_ang)
    v_term: complex = cmath.rect(v_mag, v_ang)
    e_got: complex = cmath.rect(res_above[block.out_vars[0].uid], res_above[block.out_vars[1].uid])
    assert abs((e_got - v_term) / z_a) == pytest.approx(i_max, rel=1e-12, abs=1e-12)

    if use_vr:
        r_e_expected: float = math.sqrt((abs(e_unlim - v_term) ** 2) / (i_max ** 2) - x_d ** 2) - r_a
        e_vr_expected: complex = v_term + (z_a / complex(r_a + r_e_expected, x_d)) * (e_unlim - v_term)
        assert abs(e_got - e_vr_expected) == pytest.approx(0.0, abs=1e-12)
    else:
        i_unlim: complex = (e_unlim - v_term) / z_a
        e_clamp_expected: complex = v_term + z_a * (i_max * i_unlim / abs(i_unlim))
        assert abs(e_got - e_clamp_expected) == pytest.approx(0.0, abs=1e-12)
