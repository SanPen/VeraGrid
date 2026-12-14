# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL Flag."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.flag import build_flag_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_flag_equilibrium() -> None:
    """Default Flag template initializes cleanly at y = 1.0."""
    block: Block = build_flag_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('flag_val,speed,expected', (
    (1, 0.12, 1.12),
    (1, -0.05, 0.95),
    (0, 0.12, 1.0),
    (0, -0.05, 1.0),
))
def test_flag_characteristic(flag_val: int, speed: float, expected: float) -> None:
    """Outputs speed + 1 when Flag == 1 and 1.0 when Flag == 0."""
    block: Block = build_flag_template(VarFactory(), Flag=flag_val).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.zeros(0)
    derivative: np.ndarray
    y: float
    derivative, y = evaluate_controller(block, values, states, speed)
    assert derivative.size == 0
    assert y == pytest.approx(expected)
