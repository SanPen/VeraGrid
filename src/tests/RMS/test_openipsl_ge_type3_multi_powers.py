# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 Multi_Powers multiplexer block."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_multi_powers import (
    build_ge_type3_multi_powers_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_multi_powers_default_equilibrium() -> None:
    """Default template builds and satisfies equilibrium residuals."""
    block: Block = build_ge_type3_multi_powers_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.out_vars) == 5
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('u1', (-2.5, 0.0, 1.0, 3.0))
def test_multi_powers_values(u1: float) -> None:
    """Outputs equal [1, u1, u1^2, u1^3, u1^4]."""
    block: Block = build_ge_type3_multi_powers_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = u1
    for equation in block.algebraic_eqs:
        assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
        bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    actual: list[float] = [bindings[out_var.uid] for out_var in block.out_vars]
    expected: list[float] = [1.0, u1, u1 ** 2, u1 ** 3, u1 ** 4]
    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)
