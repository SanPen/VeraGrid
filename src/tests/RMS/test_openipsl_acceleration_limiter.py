# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL AccelerationLimiter."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.acceleration_limiter import build_acceleration_limiter_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_acceleration_limiter_equilibrium() -> None:
    """Default AccelerationLimiter initializes at equilibrium with one state."""
    block: Block = build_acceleration_limiter_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 2.0))
def test_acceleration_limiter_frequency_response(frequency: float) -> None:
    """Linearized FSRA/SPEED response matches -Ka * DELT * s / (1 + s * Ta)."""
    ka: float = 12.0
    ta: float = 0.2
    delt: float = 0.01
    block: Block = build_acceleration_limiter_template(VarFactory(), Ka=ka, Ta=ta, DELT=delt).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = -ka * delt * s / (1.0 + s * ta)
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_acceleration_limiter_setpoint_and_fsr_offset() -> None:
    """Steady output equals FSR + Ka * DELT * ASET when speed derivative is zero."""
    ka: float = 10.0
    delt: float = 0.005
    block: Block = build_acceleration_limiter_template(VarFactory(), Ka=ka, Ta=0.1, DELT=delt).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[1].uid] = 0.4
    values[block.in_vars[2].uid] = 0.7
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    derivative: np.ndarray
    fsra: float
    derivative, fsra = evaluate_controller(block, values, states, 0.0)
    np.testing.assert_allclose(derivative, 0.0, atol=1e-12)
    assert fsra == pytest.approx(0.7 + ka * delt * 0.4)
