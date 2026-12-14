# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for the OpenIPSL PSAT PSS Type III template."""
from __future__ import annotations

import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_iii import build_pss_type_iii_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_pss_type_iii_equilibrium() -> None:
    """Default PSSTypeIII template initializes at exact equilibrium with zero output.

    :return: None.
    """
    block: Block = build_pss_type_iii_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 4
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 3.0))
@pytest.mark.parametrize('t1,t2', ((0.03, 0.005), (0.0, 0.0)))
def test_pss_type_iii_frequency_response(frequency: float, t1: float, t2: float) -> None:
    """Linearized frequency response matches washout * (T1*s^2 + T3*s + 1)/(T2*s^2 + T4*s + 1) * lag.

    :param frequency: Sinusoidal test frequency in hertz.
    :param t1: Second-order numerator coefficient.
    :param t2: Second-order denominator coefficient.
    :return: None.
    """
    kw: float = 9.5
    tw: float = 1.41
    t3: float = 0.35
    t4: float = 0.08
    tc: float = 0.01
    block: Block = build_pss_type_iii_template(
        VarFactory(),
        Kw=kw,
        Tw=tw,
        T1=t1,
        T2=t2,
        T3=t3,
        T4=t4,
        Tc=tc,
        vsmax=2.0,
        vsmin=-2.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (
        kw
        * (tw * s / (1.0 + tw * s))
        * ((t1 * s**2 + t3 * s + 1.0) / (t2 * s**2 + t4 * s + 1.0))
        / (1.0 + tc * s)
    )
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_pss_type_iii_limits_and_windup_guard() -> None:
    """Output clips at vsmin/vsmax and windup guard blocks outward derivative at the limit.

    :return: None.
    """
    block_zero_tc: Block = build_pss_type_iii_template(
        VarFactory(), Kw=9.5, Tw=1.41, T1=0.0, T2=0.0, T3=0.0, T4=0.0, Tc=0.0, vsmax=0.02, vsmin=-0.03
    ).block
    values_zero: dict[int, float] = initialized_values(block_zero_tc)
    states_zero: np.ndarray = np.asarray([values_zero[v.uid] for v in block_zero_tc.state_vars])
    assert evaluate_controller(block_zero_tc, values_zero, states_zero, 2.0)[1] == pytest.approx(0.02)
    assert evaluate_controller(block_zero_tc, values_zero, states_zero, 0.0)[1] == pytest.approx(-0.03)

    block_guard: Block = build_pss_type_iii_template(
        VarFactory(), Kw=5.0, Tw=2.0, T1=0.0, T2=0.0, T3=0.0, T4=0.0, Tc=0.1, vsmax=0.04, vsmin=-0.04, use_windup_guard=True
    ).block
    values_guard: dict[int, float] = initialized_values(block_guard)
    # State 0 is washout memory (= 1.0 at equilibrium), state 1 is limiter lag (= 0.04 at upper limit).
    deriv_outward, out_upper = evaluate_controller(block_guard, values_guard, np.array([1.0, 0.04]), 1.2)
    assert deriv_outward[1] == pytest.approx(0.0)
    assert out_upper == pytest.approx(0.04)

    deriv_inward, _ = evaluate_controller(block_guard, values_guard, np.array([1.0, 0.04]), 0.9)
    assert deriv_inward[1] < 0.0
