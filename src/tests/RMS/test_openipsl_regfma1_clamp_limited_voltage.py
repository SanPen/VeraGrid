# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 ClampLimitedVoltage template."""
from __future__ import annotations

import cmath
import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp_limited_voltage import (
    build_regfma1_clamp_limited_voltage_template,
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


def test_clamp_limited_voltage_equilibrium() -> None:
    """Default template builds and satisfies algebraic equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_clamp_limited_voltage_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_clamp_limited_voltage_below_and_above_limit() -> None:
    """Outputs pass through below Imax and clamp to V + (R_a + j*X_d)*Imax above Imax.

    :return: None.
    """
    r_a: float = 0.01
    x_d: float = 0.2
    i_max: float = 1.5
    block: Block = build_regfma1_clamp_limited_voltage_template(
        VarFactory(),
        R_a=r_a,
        X_d=x_d,
        Imax=i_max,
    ).block
    base: dict[int, float] = initialized_values(block)

    # Below limit: |Edroop - V| = 0.1 < 1.5 * sqrt(0.01^2 + 0.2^2) ~ 0.3004.
    bindings_below: dict[int, float] = dict(base)
    bindings_below[block.in_vars[0].uid] = 1.1  # Emag
    bindings_below[block.in_vars[1].uid] = 0.05  # Eang
    bindings_below[block.in_vars[2].uid] = 1.0  # V
    bindings_below[block.in_vars[3].uid] = 0.02  # anglev
    bindings_below[block.in_vars[4].uid] = 0.8  # ImaxRe
    bindings_below[block.in_vars[5].uid] = 0.6  # ImaxIm
    res_below: dict[int, float] = _eval_algebraic(block, bindings_below)
    assert res_below[block.out_vars[0].uid] == pytest.approx(1.1, abs=1e-12)
    assert res_below[block.out_vars[1].uid] == pytest.approx(0.05, abs=1e-12)

    # Above limit: |Edroop - V| = 0.6 > 0.3004; also test Eang > pi continuity.
    e_mag: float = 1.5
    e_ang: float = 3.5
    v_mag: float = 0.9
    v_ang: float = 3.2
    i_re: float = -1.2
    i_im: float = 0.9
    bindings_above: dict[int, float] = dict(base)
    bindings_above[block.in_vars[0].uid] = e_mag
    bindings_above[block.in_vars[1].uid] = e_ang
    bindings_above[block.in_vars[2].uid] = v_mag
    bindings_above[block.in_vars[3].uid] = v_ang
    bindings_above[block.in_vars[4].uid] = i_re
    bindings_above[block.in_vars[5].uid] = i_im
    res_above: dict[int, float] = _eval_algebraic(block, bindings_above)

    v_phasor: complex = cmath.rect(v_mag, v_ang)
    i_phasor: complex = complex(i_re, i_im)
    e_expected: complex = v_phasor + complex(r_a, x_d) * i_phasor
    expected_mag: float = abs(e_expected)
    # Angle difference relative to e_ang.
    rel_ang: float = cmath.phase(e_expected * cmath.exp(-1j * e_ang))
    expected_ang: float = e_ang + rel_ang
    assert res_above[block.out_vars[0].uid] == pytest.approx(expected_mag, rel=1e-12, abs=1e-12)
    assert res_above[block.out_vars[1].uid] == pytest.approx(expected_ang, rel=1e-12, abs=1e-12)
    assert math.isfinite(res_above[block.out_vars[0].uid])
