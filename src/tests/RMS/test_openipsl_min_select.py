# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL Min_select."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.min_select import build_min_select_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_min_select_default_equilibrium() -> None:
    """Default Min_select (nu=0) builds and initializes cleanly."""
    block: Block = build_min_select_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize('inputs,expected', (
    ((0.8, 0.3, 0.6), 0.3),
    ((0.2, 0.9, 0.4), 0.2),
    ((0.7, 0.7, 0.1), 0.1),
    ((0.5, 0.5, 0.5), 0.5),
))
def test_min_select_three_inputs(inputs: tuple[float, float, float], expected: float) -> None:
    """Outputs the minimum element across nu=3 inputs including ties."""
    block: Block = build_min_select_template(VarFactory(), nu=3, frs0=0.5).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    values[block.in_vars[1].uid] = inputs[1]
    values[block.in_vars[2].uid] = inputs[2]
    states: np.ndarray = np.zeros(0)
    derivative: np.ndarray
    y_min: float
    derivative, y_min = evaluate_controller(block, values, states, inputs[0])
    assert derivative.size == 0
    assert y_min == pytest.approx(expected)
