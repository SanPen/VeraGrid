# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL R_select."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.r_select import RSelectMode, build_r_select_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_r_select_equilibrium() -> None:
    """Default R_select template initializes cleanly with zero residuals."""
    block: Block = build_r_select_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize('mode,expected', (
    (RSelectMode.ELECTRICAL_POWER, 0.75),
    (RSelectMode.ISOCHRONOUS, 0.0),
    (RSelectMode.VALVE_STROKE, 0.45),
    (RSelectMode.GOVERNOR_OUTPUT, 0.62),
))
def test_r_select_modes(mode: RSelectMode, expected: float) -> None:
    """Each Rselect mode routes the matching input signal to output y."""
    block: Block = build_r_select_template(VarFactory(), Rselect=mode).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[1].uid] = 0.45
    values[block.in_vars[2].uid] = 0.62
    states: np.ndarray = np.zeros(0)
    derivative: np.ndarray
    y: float
    derivative, y = evaluate_controller(block, values, states, 0.75)
    assert derivative.size == 0
    assert y == pytest.approx(expected)


def test_r_select_invalid_mode_rejected() -> None:
    """Unsupported Rselect values raise ValueError."""
    with pytest.raises(ValueError):
        build_r_select_template(VarFactory(), Rselect=2)
