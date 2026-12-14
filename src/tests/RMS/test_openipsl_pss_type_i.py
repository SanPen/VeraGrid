# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for the OpenIPSL PSAT PSS Type I template."""
from __future__ import annotations

import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.pss_type_i import build_pss_type_i_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_pss_type_i_equilibrium() -> None:
    """Default PSSTypeI template initializes at exact equilibrium with Vref == vref0.

    :return: None.
    """
    block: Block = build_pss_type_i_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 2
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 2.0))
@pytest.mark.parametrize('input_index,gain', ((0, 5.0), (1, -0.4), (2, 0.3)))
def test_pss_type_i_frequency_response(frequency: float, input_index: int, gain: float) -> None:
    """Linearized frequency response matches Kw/Kp/Kv * washout * output lag.

    :param frequency: Sinusoidal test frequency in hertz.
    :param input_index: Index of the perturbed input (0=w, 1=Pg, 2=Vg).
    :param gain: Expected gain for the selected input channel.
    :return: None.
    """
    tw: float = 4.0
    tc: float = 0.05
    block: Block = build_pss_type_i_template(
        VarFactory(),
        Kw=5.0,
        Kp=-0.4,
        Kv=0.3,
        vsmax=1.0,
        vsmin=-1.0,
        Tw=tw,
        Tc=tc,
    ).block
    values: dict[int, float] = initialized_values(block)
    eq_input: float = values[block.in_vars[input_index].uid]
    # Rotate selected input to index 0 for linearized_response.
    selected = block.in_vars[input_index]
    block.in_vars[input_index] = block.in_vars[0]
    block.in_vars[0] = selected
    s: complex = 2j * np.pi * frequency
    expected: complex = gain * (tw * s / (1.0 + tw * s)) / (1.0 + tc * s)
    assert linearized_response(block, values, eq_input, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_pss_type_i_limits_and_windup_guard() -> None:
    """Output clips at vsmin/vsmax and windup guard blocks outward derivative at the limit.

    :return: None.
    """
    block_zero_tc: Block = build_pss_type_i_template(
        VarFactory(), Kw=10.0, Tw=5.0, Tc=0.0, vsmax=0.05, vsmin=-0.03
    ).block
    values_zero: dict[int, float] = initialized_values(block_zero_tc)
    states_zero: np.ndarray = np.asarray([values_zero[v.uid] for v in block_zero_tc.state_vars])
    assert evaluate_controller(block_zero_tc, values_zero, states_zero, 2.0)[1] == pytest.approx(1.05)
    assert evaluate_controller(block_zero_tc, values_zero, states_zero, 0.0)[1] == pytest.approx(0.97)

    block_guard: Block = build_pss_type_i_template(
        VarFactory(), Kw=5.0, Tw=5.0, Tc=0.1, vsmax=0.05, vsmin=-0.05, use_windup_guard=True
    ).block
    values_guard: dict[int, float] = initialized_values(block_guard)
    # State 0 is washout memory at equilibrium, state 1 is limiter lag at upper limit.
    states_guard: np.ndarray = np.asarray([values_guard[v.uid] for v in block_guard.state_vars])
    states_guard[1] = 0.05
    deriv_outward, out_upper = evaluate_controller(block_guard, values_guard, states_guard, 1.2)
    assert deriv_outward[1] == pytest.approx(0.0)
    assert out_upper == pytest.approx(1.05)

    deriv_inward, _ = evaluate_controller(block_guard, values_guard, states_guard, 0.9)
    assert deriv_inward[1] < 0.0
