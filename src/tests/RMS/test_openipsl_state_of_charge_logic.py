# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for StateOfChargeLogic."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.renewable_controls.state_of_charge_logic import (
    build_state_of_charge_logic_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _evaluate_soc(block: Block, values: dict[int, float], soc_val: float) -> tuple[float, float]:
    """Evaluate StateOfChargeLogic algebraic outputs for a given SOC.

    :param block: StateOfChargeLogic block.
    :param values: Parameter bindings.
    :param soc_val: Battery state of charge in per unit.
    :return: Tuple (ipmax_SOC, ipmin_SOC).
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = soc_val
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_state_of_charge_logic_equilibrium() -> None:
    """Default template builds cleanly and initializes with zero algebraic residuals."""
    block: Block = build_state_of_charge_logic_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)
    assert values[block.out_vars[1].uid] == pytest.approx(1.0)


@pytest.mark.parametrize(
    'soc,expected',
    (
        (0.1, (0.0, 1.0)),
        (0.2, (0.0, 1.0)),
        (0.5, (1.0, 1.0)),
        (0.8, (1.0, 0.0)),
        (0.95, (1.0, 0.0)),
    ),
)
def test_state_of_charge_logic_thresholds(soc: float, expected: tuple[float, float]) -> None:
    """Verify exact boundary and interior behavior at SOCmin and SOCmax."""
    block: Block = build_state_of_charge_logic_template(VarFactory(), SOCmin=0.2, SOCmax=0.8).block
    values: dict[int, float] = initialized_values(block)
    result: tuple[float, float] = _evaluate_soc(block, values, soc)
    assert result == pytest.approx(expected)
