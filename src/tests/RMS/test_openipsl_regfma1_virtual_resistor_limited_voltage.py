# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 VirtualResistorLimitedVoltage template."""
from __future__ import annotations

import cmath
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_v_re import build_regfma1_v_re_template
from VeraGridEngine.Templates.Rms.converters.regfma1_virtual_resistor_limited_voltage import (
    build_regfma1_virtual_resistor_limited_voltage_template,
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
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            result[equation.left.uid] = float(equation.right.eval_uid(result))
    return result


def test_virtual_resistor_limited_voltage_equilibrium() -> None:
    """Default template builds and satisfies algebraic equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_virtual_resistor_limited_voltage_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_virtual_resistor_limited_voltage_with_vre() -> None:
    """Combined with VRe, limited internal voltage drives exact Imax through R_a + j*X_d.

    :return: None.
    """
    r_a: float = 1e-3
    x_d: float = 0.2
    i_max: float = 2.0
    vf: VarFactory = VarFactory()
    vre_block: Block = build_regfma1_v_re_template(vf, R_a=r_a, X_d=x_d, Imax=i_max).block
    lim_block: Block = build_regfma1_virtual_resistor_limited_voltage_template(
        vf,
        R_a=r_a,
        X_d=x_d,
        Imax=i_max,
    ).block

    vre_base: dict[int, float] = initialized_values(vre_block)
    lim_base: dict[int, float] = initialized_values(lim_block)

    # Below limit: passes through droop command.
    lim_below: dict[int, float] = dict(lim_base)
    lim_below[lim_block.in_vars[0].uid] = 1.05
    lim_below[lim_block.in_vars[1].uid] = 0.1
    lim_below[lim_block.in_vars[2].uid] = 1.0
    lim_below[lim_block.in_vars[3].uid] = 0.05
    lim_below[lim_block.in_vars[4].uid] = 0.0
    res_below: dict[int, float] = _eval_algebraic(lim_block, lim_below)
    assert res_below[lim_block.out_vars[0].uid] == pytest.approx(1.05, abs=1e-12)
    assert res_below[lim_block.out_vars[1].uid] == pytest.approx(0.1, abs=1e-12)

    # Above limit: compute R_e from VRe, then feed to VirtualResistorLimitedVoltage.
    e_mag: float = 1.25
    e_ang: float = 0.35
    v_mag: float = 0.4
    v_ang: float = -0.1
    vre_in: dict[int, float] = dict(vre_base)
    vre_in[vre_block.in_vars[0].uid] = e_mag
    vre_in[vre_block.in_vars[1].uid] = e_ang
    vre_in[vre_block.in_vars[2].uid] = v_mag
    vre_in[vre_block.in_vars[3].uid] = v_ang
    r_e: float = _eval_algebraic(vre_block, vre_in)[vre_block.out_vars[0].uid]

    lim_above: dict[int, float] = dict(lim_base)
    lim_above[lim_block.in_vars[0].uid] = e_mag
    lim_above[lim_block.in_vars[1].uid] = e_ang
    lim_above[lim_block.in_vars[2].uid] = v_mag
    lim_above[lim_block.in_vars[3].uid] = v_ang
    lim_above[lim_block.in_vars[4].uid] = r_e
    res_above: dict[int, float] = _eval_algebraic(lim_block, lim_above)

    e_lim: complex = cmath.rect(res_above[lim_block.out_vars[0].uid], res_above[lim_block.out_vars[1].uid])
    v_phasor: complex = cmath.rect(v_mag, v_ang)
    current: complex = (e_lim - v_phasor) / complex(r_a, x_d)
    assert abs(current) == pytest.approx(i_max, rel=1e-12, abs=1e-12)
    assert math.isfinite(res_above[lim_block.out_vars[1].uid])
