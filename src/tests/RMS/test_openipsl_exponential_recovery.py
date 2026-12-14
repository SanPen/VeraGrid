# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL ExponentialRecovery load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.exponential_recovery import (
    build_exponential_recovery_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_exponential_recovery_equilibrium_and_ports() -> None:
    """Default ExponentialRecovery initializes at equilibrium with LoadDevice ports."""
    template = build_exponential_recovery_template(VarFactory(), P_0=50e6, Q_0=20e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)
    assert values[block.out_vars[1].uid] == pytest.approx(0.2)


def test_exponential_recovery_step_and_zero_time_reduction() -> None:
    """Voltage step triggers transient response and zero time constants reduce algebraically."""
    block: Block = build_exponential_recovery_template(
        VarFactory(),
        Tp=2.0,
        Tq=4.0,
        alpha_s=2.0,
        alpha_t=1.0,
        beta_s=2.0,
        beta_t=1.0,
        P_0=80e6,
        Q_0=40e6,
        S_b=100e6,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    deriv, p_out = evaluate_controller(block, values, states, 0.9)
    # At t=0+, xp=0 so P = pt = 0.8 * 0.9^1 = 0.72, der(xp) = ps - pt = 0.8 * 0.81 - 0.72 = -0.072.
    assert p_out == pytest.approx(0.72)
    assert deriv[0] == pytest.approx(0.8 * (0.9 ** 2) - 0.72)
    assert deriv[1] == pytest.approx(0.4 * (0.9 ** 2) - 0.4 * 0.9)

    # Zero time constants reduce both states to algebraic static power laws.
    static_block: Block = build_exponential_recovery_template(
        VarFactory(), Tp=0.0, Tq=0.0, alpha_s=2.0, beta_s=2.0, P_0=80e6, Q_0=40e6, S_b=100e6
    ).block
    assert len(static_block.state_vars) == 0
    static_values: dict[int, float] = initialized_values(static_block)
    _, p_static = evaluate_controller(static_block, static_values, np.zeros(0), 0.9)
    assert p_static == pytest.approx(0.8 * (0.9 ** 2))


@pytest.mark.parametrize('frequency', (0.05, 0.3, 2.0))
def test_exponential_recovery_linearized_response(frequency: float) -> None:
    """Small-signal dP/dVm matches (P0/v0) * (alpha_s + alpha_t*Tp*s) / (1 + Tp*s)."""
    tp: float = 1.5
    alpha_s: float = 2.0
    alpha_t: float = 1.2
    p0: float = 60e6
    s_b: float = 100e6
    v0: float = 1.02
    block: Block = build_exponential_recovery_template(
        VarFactory(),
        Tp=tp,
        Tq=1.0,
        alpha_s=alpha_s,
        alpha_t=alpha_t,
        P_0=p0,
        v_0=v0,
        S_b=s_b,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (p0 / (s_b * v0)) * (alpha_s + alpha_t * tp * s) / (1.0 + tp * s)
    assert linearized_response(block, values, v0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)
