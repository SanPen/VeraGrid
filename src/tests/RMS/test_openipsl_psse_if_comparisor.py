# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PSS/E IF_comparisor template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_limiters.psse_if_comparisor import build_if_comparisor_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_comparisor(block: Block, values: dict[int, float], p_val: float) -> tuple[float, float, float, float]:
    """Evaluate all four outputs of IF_comparisor for a given input ``p``.

    :param block: Built IF_comparisor symbolic block.
    :param values: Initialized parameter bindings.
    :param p_val: Scalar input value for ``p``.
    :return: Tuple ``(n1, n2, n3, n4)``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = p_val
    for iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return (
        bindings[block.out_vars[0].uid],
        bindings[block.out_vars[1].uid],
        bindings[block.out_vars[2].uid],
        bindings[block.out_vars[3].uid],
    )


def test_psse_if_comparisor_equilibrium() -> None:
    """The comparator builds cleanly with zero equilibrium residuals."""
    block: Block = build_if_comparisor_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(100.0)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0)
    assert values[block.out_vars[2].uid] == pytest.approx(0.0)
    assert values[block.out_vars[3].uid] == pytest.approx(0.0)


@pytest.mark.parametrize(
    'p_val,expected',
    (
        (0.5, (100.0, 0.0, 0.0, 0.0)),
        (1.0 - 1.1, (100.0, 0.0, 0.0, 0.0)),
        (-0.15, (0.0, -0.1, 0.0, 0.0)),
        (1.0 - 1.2, (0.0, -0.1, 0.0, 0.0)),
        (-0.35, (0.0, 0.0, -0.2, 0.0)),
        (1.0 - 1.5, (0.0, 0.0, -0.2, 0.0)),
        (-0.6, (0.0, 0.0, 0.0, -0.5)),
    ),
)
def test_psse_if_comparisor_branches(p_val: float, expected: tuple[float, float, float, float]) -> None:
    """All four comparison branches and exact boundary inequalities match Modelica."""
    block: Block = build_if_comparisor_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    result: tuple[float, float, float, float] = _eval_comparisor(block, values, p_val)
    np.testing.assert_allclose(result, expected, atol=1e-12)


def test_psse_if_comparisor_custom_limits() -> None:
    """Custom current thresholds shift HL, ML, and LL accordingly."""
    block: Block = build_if_comparisor_template(
        VarFactory(),
        high_current_limit=2.0,
        medium_current_limit=1.5,
        low_current_limit=1.2,
    ).block
    values: dict[int, float] = initialized_values(block)
    # HL = -0.2, ML = -0.5, LL = -1.0
    np.testing.assert_allclose(_eval_comparisor(block, values, 1.0 - 1.2), (100.0, 0.0, 0.0, 0.0), atol=1e-12)
    np.testing.assert_allclose(_eval_comparisor(block, values, -0.3), (0.0, -0.1, 0.0, 0.0), atol=1e-12)
    np.testing.assert_allclose(_eval_comparisor(block, values, -0.8), (0.0, 0.0, -0.2, 0.0), atol=1e-12)
    np.testing.assert_allclose(_eval_comparisor(block, values, -1.1), (0.0, 0.0, 0.0, -0.5), atol=1e-12)
