# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL GGOV1 Turbine."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.turbine import TurbineDelayType, build_turbine_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_turbine_equilibrium() -> None:
    """Default Turbine initializes cleanly with PMECH == PELEC and zero derivatives."""
    block: Block = build_turbine_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == len(block.diff_vars)
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.0))
def test_turbine_fsr_to_pmech_transfer(frequency: float) -> None:
    """Linearized FSR-to-PMECH response matches Kturb * (1 + Tc*s) / ((1 + Tact*s)*(1 + Tb*s))."""
    tact: float = 0.5
    kturb: float = 1.5
    tb: float = 0.2
    tc: float = 0.1
    block: Block = build_turbine_template(
        VarFactory(),
        Tact=tact,
        Kturb=kturb,
        Tb=tb,
        Tc=tc,
    ).block
    # Put FSR first so linearized_response perturbs FSR.
    block.in_vars = [block.in_vars[2], block.in_vars[0], block.in_vars[1]]
    values: dict[int, float] = initialized_values(block)
    fsr0: float = values[block.in_vars[0].uid]
    s: complex = 2j * np.pi * frequency
    expected: complex = kturb * (1.0 + tc * s) / ((1.0 + tact * s) * (1.0 + tb * s))
    response: complex = linearized_response(block, values, fsr0, frequency)
    assert response == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_turbine_rate_and_position_limits() -> None:
    """Actuator rate is clamped to [Rclose, Ropen] and VSTROKE is clamped to [Vmin, Vmax]."""
    block: Block = build_turbine_template(
        VarFactory(),
        Tact=0.1,
        Ropen=0.1,
        Rclose=-0.1,
        Vmin=0.15,
        Vmax=1.0,
    ).block
    # Put FSR first for evaluate_controller.
    block.in_vars = [block.in_vars[2], block.in_vars[0], block.in_vars[1]]
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    # Large positive FSR step saturates opening rate at Ropen = 0.1.
    deriv_open, _ = evaluate_controller(block, values, states, 5.0)
    assert deriv_open[0] == pytest.approx(0.1)

    # Large negative FSR step saturates closing rate at Rclose = -0.1.
    deriv_close, _ = evaluate_controller(block, values, states, -5.0)
    assert deriv_close[0] == pytest.approx(-0.1)

    # State s3 above Vmax clamps VSTROKE to Vmax = 1.0.
    high_states: np.ndarray = np.array(states)
    high_states[0] = 1.5
    values_high: dict[int, float] = dict(values)
    evaluate_controller(block, values_high, high_states, 1.5)
    # Re-evaluate to inspect VSTROKE directly via algebraic equations.
    bindings: dict[int, float] = dict(values)
    for var, val in zip(block.state_vars, high_states):
        bindings[var.uid] = float(val)
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    assert bindings[block.out_vars[2].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('frequency', (0.05, 0.3))
def test_turbine_pade_delay_frequency_response(frequency: float) -> None:
    """PadeDelay mode adds a unit-magnitude all-pass phase shift at low frequency."""
    teng: float = 0.25
    block: Block = build_turbine_template(
        VarFactory(),
        delay=TurbineDelayType.PADE_DELAY,
        Teng=teng,
        Tact=0.5,
        Kturb=1.5,
        Tb=0.1,
        Tc=0.0,
    ).block
    block.in_vars = [block.in_vars[2], block.in_vars[0], block.in_vars[1]]
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    fsr0: float = values[block.in_vars[0].uid]
    s: complex = 2j * np.pi * frequency
    pade: complex = (1.0 - 0.5 * teng * s + (teng * teng / 12.0) * s * s) / (
        1.0 + 0.5 * teng * s + (teng * teng / 12.0) * s * s
    )
    expected: complex = 1.5 / ((1.0 + 0.5 * s) * (1.0 + 0.1 * s)) * pade
    response: complex = linearized_response(block, values, fsr0, frequency)
    assert response == pytest.approx(expected, rel=1e-6, abs=1e-8)
