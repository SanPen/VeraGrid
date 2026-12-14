# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL LoadLimiterDU."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.load_limiter_du import build_load_limiter_du_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_load_limiter_du_equilibrium() -> None:
    """Default LoadLimiterDU initializes at equilibrium with one integrator state."""
    block: Block = build_load_limiter_du_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    expected_fsr0: float = (0.5 + 0.0) / 1.5 + 0.2
    assert values[block.out_vars[0].uid] == pytest.approx(expected_fsr0)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.0))
def test_load_limiter_du_pi_frequency_response(frequency: float) -> None:
    """Inside [Vmin, Vmax], linearized FSRT/LDREF matches (1 / Kturb) * (Kpload + Kiload / s)."""
    kturb: float = 1.5
    kpload: float = 2.0
    kiload: float = 0.67
    block: Block = build_load_limiter_du_template(
        VarFactory(), Kturb=kturb, Kpload=kpload, Kiload=kiload
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (1.0 / kturb) * (kpload + kiload / s)
    assert linearized_response(block, values, 0.5, frequency) == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_load_limiter_du_integrator_valve_limits() -> None:
    """The integrator output is clamped to [Vmin, Vmax] before adding Kpload * diff."""
    vmin: float = 0.15
    vmax: float = 0.85
    block: Block = build_load_limiter_du_template(VarFactory(), Vmin=vmin, Vmax=vmax).block
    values: dict[int, float] = initialized_values(block)
    # At equilibrium LDREF=0.5 so diff=0; varying state s6 tests [Vmin, Vmax] clamping.
    derivative: np.ndarray
    fsrt: float
    derivative, fsrt = evaluate_controller(block, values, np.array([0.0]), 0.5)
    assert derivative[0] == pytest.approx(0.0)
    assert fsrt == pytest.approx(vmin)
    derivative, fsrt = evaluate_controller(block, values, np.array([0.95]), 0.5)
    assert derivative[0] == pytest.approx(0.0)
    assert fsrt == pytest.approx(vmax)
