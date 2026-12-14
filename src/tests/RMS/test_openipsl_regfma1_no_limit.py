# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 NoLimit template."""
from __future__ import annotations

import cmath
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_no_limit import build_regfma1_no_limit_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_no_limit_equilibrium() -> None:
    """Default template builds and satisfies algebraic equilibrium at initialization.

    :return: None.
    """
    block: Block = build_regfma1_no_limit_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_no_limit_passes_through_above_imax() -> None:
    """Outputs pass through unchanged even when unlimited current exceeds Imax.

    :return: None.
    """
    r_a: float = 0.01
    x_d: float = 0.2
    i_max: float = 1.5
    block: Block = build_regfma1_no_limit_template(
        VarFactory(),
        R_a=r_a,
        X_d=x_d,
        Imax=i_max,
    ).block
    bindings: dict[int, float] = initialized_values(block)
    bindings[block.in_vars[0].uid] = 1.5
    bindings[block.in_vars[1].uid] = 0.4
    bindings[block.in_vars[2].uid] = 0.8
    bindings[block.in_vars[3].uid] = 0.1

    for equation in block.algebraic_eqs:
        assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
        bindings[equation.left.uid] = float(equation.right.eval_uid(bindings))

    assert bindings[block.out_vars[0].uid] == pytest.approx(1.5, abs=1e-12)
    assert bindings[block.out_vars[1].uid] == pytest.approx(0.4, abs=1e-12)

    i_expected: float = abs((cmath.rect(1.5, 0.4) - cmath.rect(0.8, 0.1)) / complex(r_a, x_d))
    assert i_expected > i_max
    i_unlim_var: Var = next(v for v in block.algebraic_vars if v.name.startswith('I_unlim_'))
    assert bindings[i_unlim_var.uid] == pytest.approx(i_expected, rel=1e-12, abs=1e-12)
    limited: Var = next(v for v in block.algebraic_vars if v.name.startswith('limited_'))
    assert bindings[limited.uid] == pytest.approx(1.)


def test_no_limit_rejects_singular_impedance() -> None:
    """The current diagnostic cannot divide by a zero source impedance.

    :return: None.
    """
    with pytest.raises(ValueError, match='impedance'):
        build_regfma1_no_limit_template(VarFactory(), R_a=0., X_d=0.)
