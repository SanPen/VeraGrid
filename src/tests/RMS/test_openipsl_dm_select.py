# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL Dm_select."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.dm_select import build_dm_select_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_dm_select_equilibrium() -> None:
    """Default Dm_select initializes cleanly at y = 1.0."""
    block: Block = build_dm_select_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('dm,speed,expected', (
    (0.0, 0.15, 1.15),
    (2.5, -0.1, 0.9),
    (-2.0, 0.25, 1.25 ** (-2.0)),
    (-0.5, -0.19, 0.81 ** (-0.5)),
))
def test_dm_select_characteristic(dm: float, speed: float, expected: float) -> None:
    """Selects speed + 1 for Dm >= 0 and (speed + 1)^Dm for Dm < 0."""
    block: Block = build_dm_select_template(VarFactory(), Dm=dm).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.zeros(0)
    derivative: np.ndarray
    y: float
    derivative, y = evaluate_controller(block, values, states, speed)
    assert derivative.size == 0
    assert y == pytest.approx(expected)
