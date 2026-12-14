# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 aerodynamic Cp_function block."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_cp_function import (
    build_ge_type3_cp_function_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_cp_function_default_equilibrium() -> None:
    """Default template builds and satisfies equilibrium residuals."""
    block: Block = build_ge_type3_cp_function_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize(
    'lam,theta',
    (
        (0.0, 0.0),
        (8.0, 0.0),
        (6.0, 5.0),
        (10.5, 2.5),
    ),
)
def test_cp_function_polynomial_evaluation(lam: float, theta: float) -> None:
    """Verify Cp(Lambda, Theta) matches the OpenIPSL 5x5 coefficient matrix."""
    block: Block = build_ge_type3_cp_function_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = lam
    bindings[block.in_vars[1].uid] = theta
    for equation in block.algebraic_eqs:
        assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
        bindings[equation.left.uid] = equation.right.eval_uid(bindings)

    k_mat: np.ndarray = np.array([
        [-0.41909, 0.21808, -0.012406, -0.00013365, 0.000011524],
        [-0.067606, 0.060405, -0.013934, 0.0010683, -0.000023895],
        [0.015727, -0.010996, 0.0021495, -0.00014855, 0.0000027937],
        [-0.00086018, 0.00057051, -0.00010479, 0.0000059924, -0.000000089194],
        [0.000014788, -0.0000094839, 0.0000016167, -0.000000071535, 0.00000000049686],
    ])
    lam_vec: np.ndarray = np.array([1.0, lam, lam ** 2, lam ** 3, lam ** 4])
    theta_vec: np.ndarray = np.array([1.0, theta, theta ** 2, theta ** 3, theta ** 4])
    expected: float = float(theta_vec @ k_mat @ lam_vec)
    assert bindings[block.out_vars[0].uid] == pytest.approx(expected, rel=1e-12, abs=1e-12)
