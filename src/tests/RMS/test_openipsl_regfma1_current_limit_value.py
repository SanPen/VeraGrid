# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 CurrentLimitValue template."""
from __future__ import annotations

import cmath
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_current_limit_value import (
    build_regfma1_current_limit_value_template,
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


def test_current_limit_value_equilibrium() -> None:
    """Default template builds and satisfies algebraic equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_current_limit_value_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('r_e_val', (0.0, 0.25))
def test_current_limit_value_phasor(r_e_val: float) -> None:
    """Output phasor has magnitude Imax and angle of (E - V)/(R_a + R_e + j*X_d).

    :param r_e_val: Virtual resistance input value.
    :return: None.
    """
    r_a: float = 0.01
    x_d: float = 0.2
    i_max: float = 2.0
    block: Block = build_regfma1_current_limit_value_template(
        VarFactory(),
        R_a=r_a,
        X_d=x_d,
        Imax=i_max,
    ).block
    bindings: dict[int, float] = initialized_values(block)

    v_mag: float = 0.95
    v_ang: float = -0.1
    e_mag: float = 1.15
    e_ang: float = 0.25
    bindings[block.in_vars[0].uid] = v_mag
    bindings[block.in_vars[1].uid] = v_ang
    bindings[block.in_vars[2].uid] = e_mag
    bindings[block.in_vars[3].uid] = e_ang
    bindings[block.in_vars[4].uid] = r_e_val

    res: dict[int, float] = _eval_algebraic(block, bindings)
    i_unlim: complex = (cmath.rect(e_mag, e_ang) - cmath.rect(v_mag, v_ang)) / complex(r_a + r_e_val, x_d)
    expected_ang: float = cmath.phase(i_unlim)
    expected_phasor: complex = cmath.rect(i_max, expected_ang)

    assert res[block.out_vars[0].uid] == pytest.approx(expected_phasor.real, rel=1e-12, abs=1e-12)
    assert res[block.out_vars[1].uid] == pytest.approx(expected_phasor.imag, rel=1e-12, abs=1e-12)
    assert res[block.out_vars[2].uid] == pytest.approx(expected_ang, rel=1e-12, abs=1e-12)
    assert res[block.out_vars[3].uid] == pytest.approx(i_max, rel=1e-12, abs=1e-12)
