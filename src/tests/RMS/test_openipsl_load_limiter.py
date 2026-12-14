# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL LoadLimiter."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.load_limiter import build_load_limiter_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_load_limiter_equilibrium() -> None:
    """Default LoadLimiter initializes at equilibrium with one integrator state."""
    block: Block = build_load_limiter_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    expected_fsr0: float = (0.5 + 0.0) / 1.5 + 0.2
    assert values[block.out_vars[0].uid] == pytest.approx(expected_fsr0)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.0))
def test_load_limiter_pi_frequency_response(frequency: float) -> None:
    """Linearized FSRT/LDREF response matches (1 / Kturb) * (Kpload + Kiload / s)."""
    kturb: float = 1.5
    kpload: float = 2.0
    kiload: float = 0.67
    block: Block = build_load_limiter_template(
        VarFactory(), Kturb=kturb, Kpload=kpload, Kiload=kiload
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (1.0 / kturb) * (kpload + kiload / s)
    assert linearized_response(block, values, 0.5, frequency) == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_load_limiter_upper_clamp() -> None:
    """Output FSRT is clamped at 1.0 when PI demand exceeds unity."""
    block: Block = build_load_limiter_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    derivative: np.ndarray
    fsrt: float
    derivative, fsrt = evaluate_controller(block, values, states, 2.0)
    assert derivative[0] > 0.0
    assert fsrt == pytest.approx(1.0)
