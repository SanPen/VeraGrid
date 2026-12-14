# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for the OpenIPSL SCRX9 excitation template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.scrx9 import build_scrx9_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_scrx9_default_equilibrium() -> None:
    """Default SCRX9 template builds and initializes at exact equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_scrx9_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == 2
    assert len(block.diff_vars) == 2
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('t_b,t_e,expected_states', ((0.0, 0.0, 0), (0.0, 0.05, 1), (1.0, 0.0, 1)))
def test_scrx9_zero_time_constants_reduce_algebraically(
    t_b: float, t_e: float, expected_states: int
) -> None:
    """Zero lag time constants eliminate dynamic states while preserving equilibrium.

    :param t_b: Lead-lag denominator time constant.
    :param t_e: Regulator time constant.
    :param expected_states: Expected number of continuous state variables.
    :return: None.
    """
    block: Block = build_scrx9_template(VarFactory(), T_B=t_b, T_E=t_e).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == expected_states
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 3.0))
@pytest.mark.parametrize('c_switch', (False, True))
def test_scrx9_frequency_response(frequency: float, c_switch: bool) -> None:
    """Small-signal ECOMP-to-EFD transfer matches hand-derived lead-lag and regulator.

    :param frequency: Perturbation frequency in hertz.
    :param c_switch: False for bus-fed, True for solid-fed.
    :return: None.
    """
    t_at_b: float = 0.2
    t_b: float = 0.8
    k_gain: float = 50.0
    t_e: float = 0.04
    block: Block = build_scrx9_template(
        VarFactory(),
        T_AT_B=t_at_b,
        T_B=t_b,
        K=k_gain,
        T_E=t_e,
        C_SWITCH=c_switch,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    regulator_tf: complex = -k_gain * (1.0 + s * t_at_b * t_b) / ((1.0 + s * t_b) * (1.0 + s * t_e))
    # Bus-fed multiplies OControl by ECOMP, adding VR0 (= 1.0 at ECOMP0=1, EFD0=1).
    expected: complex
    if c_switch:
        expected = regulator_tf
    else:
        expected = regulator_tf + 1.0

    measured: complex = linearized_response(block, values, 1.0, frequency)
    assert measured == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_scrx9_additive_auxiliary_inputs_and_limits() -> None:
    """VOEL, VOTHSG, and VUEL act additively and regulator limits clip with non-windup.

    :return: None.
    """
    block: Block = build_scrx9_template(
        VarFactory(),
        T_AT_B=0.0,
        T_B=0.0,
        K=20.0,
        T_E=0.1,
        E_MIN=-2.0,
        E_MAX=3.0,
        C_SWITCH=True,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Set VOEL = 0.05 (in_vars[3]) to verify additive PSS/E sign convention.
    values_voel: dict[int, float] = dict(values)
    values_voel[block.in_vars[3].uid] = 0.05
    states_at_eq: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    deriv_voel: np.ndarray
    efd_voel: float
    deriv_voel, efd_voel = evaluate_controller(block, values_voel, states_at_eq, 1.0)
    # Demand is K * (V_err0 + 0.05) = 1.0 + 20 * 0.05 = 2.0, derivative = (2.0 - 1.0) / 0.1 = 10.0.
    assert deriv_voel[0] == pytest.approx(10.0, abs=1e-12)
    assert efd_voel == pytest.approx(1.0, abs=1e-12)

    # At upper stop (state = E_MAX = 3.0), positive demand is clamped (non-windup).
    states_upper: np.ndarray = np.array([3.0])
    deriv_sat: np.ndarray
    efd_sat: float
    deriv_sat, efd_sat = evaluate_controller(block, values_voel, states_upper, 0.5)
    assert deriv_sat[0] == pytest.approx(0.0, abs=1e-12)
    assert efd_sat == pytest.approx(3.0, abs=1e-12)

    # Reversing input below stop allows immediate downward recovery.
    deriv_rec: np.ndarray
    _, _ = evaluate_controller(block, values, states_upper, 1.2)
    deriv_rec, _ = evaluate_controller(block, values, states_upper, 1.2)
    assert deriv_rec[0] < 0.0


def test_scrx9_negative_field_current_crowbar() -> None:
    """Negative field current engages crowbar discharge when r_cr_fd > 1e-8.

    :return: None.
    """
    block_crowbar: Block = build_scrx9_template(
        VarFactory(), T_B=0.0, T_E=0.0, C_SWITCH=True, r_cr_fd=10.0
    ).block
    values_cb: dict[int, float] = initialized_values(block_crowbar)
    states_empty: np.ndarray = np.zeros(0)

    # XADIFD is in_vars[4]. Negative current activates -XADIFD * r_cr_fd.
    values_cb[block_crowbar.in_vars[4].uid] = -0.25
    _, efd_cb = evaluate_controller(block_crowbar, values_cb, states_empty, 1.0)
    assert efd_cb == pytest.approx(2.5, abs=1e-12)

    # With r_cr_fd == 0.0, negative field current keeps the regulator output.
    block_no_cb: Block = build_scrx9_template(
        VarFactory(), T_B=0.0, T_E=0.0, C_SWITCH=True, r_cr_fd=0.0
    ).block
    values_no_cb: dict[int, float] = initialized_values(block_no_cb)
    values_no_cb[block_no_cb.in_vars[4].uid] = -0.25
    _, efd_no_cb = evaluate_controller(block_no_cb, values_no_cb, states_empty, 1.0)
    assert efd_no_cb == pytest.approx(1.0, abs=1e-12)
