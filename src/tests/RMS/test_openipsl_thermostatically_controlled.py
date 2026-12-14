# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL ThermostaticallyControlled load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.thermostatically_controlled import (
    build_thermostatically_controlled_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
)


def test_thermostatically_controlled_equilibrium_and_ports() -> None:
    """Default ThermostaticallyControlled initializes at equilibrium with LoadDevice ports."""
    template = build_thermostatically_controlled_template(
        VarFactory(), P_0=50e6, Q_0=10e6, v_0=1.0, S_b=100e6
    )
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
    assert values[block.out_vars[1].uid] == pytest.approx(0.1)


def test_thermostatically_controlled_limits_and_anti_windup() -> None:
    """Conductance clips to [0, Kl*G0] and integrator anti-windup stops outward drift."""
    block: Block = build_thermostatically_controlled_template(
        VarFactory(), Kl=2.0, Kp=10.0, Ki=25.0, Ti=10.0, T1=100.0, P_0=50e6, v_0=1.0, S_b=100e6
    ).block
    values: dict[int, float] = initialized_values(block)
    # state_vars order: [x_int, temp]; G0 = 0.5, Gmax = 1.0, T_ref = 70.0.
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    # Instantaneous voltage drop to 0.9 pu: P = G0 * 0.81 = 0.405.
    deriv_drop, p_drop = evaluate_controller(block, values, states, 0.9)
    assert p_drop == pytest.approx(0.5 * 0.81)
    assert deriv_drop[0] == pytest.approx(0.0)
    assert deriv_drop[1] < 0.0

    # At upper stop x_int = Gmax = 1.0 with T < T_ref (error > 0): anti-windup clamps dx/dt = 0.
    upper_states: np.ndarray = np.asarray([1.0, 69.0])
    deriv_upper, p_upper = evaluate_controller(block, values, upper_states, 1.0)
    assert p_upper == pytest.approx(1.0)
    assert deriv_upper[0] == pytest.approx(0.0)

    # At lower stop x_int = 0.0 with T > T_ref (error < 0): anti-windup clamps dx/dt = 0.
    lower_states: np.ndarray = np.asarray([0.0, 71.0])
    deriv_lower, p_lower = evaluate_controller(block, values, lower_states, 1.0)
    assert p_lower == pytest.approx(0.0)
    assert deriv_lower[0] == pytest.approx(0.0)


def test_thermostatically_controlled_zero_t1_reduction() -> None:
    """Zero thermal time constant T1 reduces the thermal lag to an algebraic equation."""
    block: Block = build_thermostatically_controlled_template(VarFactory(), T1=0.0).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
