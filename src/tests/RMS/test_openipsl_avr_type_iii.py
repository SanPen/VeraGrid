# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL AVRtypeIII."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.avr_type_iii import build_avr_type_iii_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


@pytest.mark.parametrize('bus_fed', (False, True))
@pytest.mark.parametrize('use_windup_guard', (True, False))
def test_avr_type_iii_equilibrium(bus_fed: bool, use_windup_guard: bool) -> None:
    """AVRtypeIII initializes at exact equilibrium across busFed and limiter modes."""
    block: Block = build_avr_type_iii_template(
        VarFactory(),
        busFed=bus_fed,
        useWindupGuard=use_windup_guard,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 3.0))
@pytest.mark.parametrize('bus_fed', (False, True))
def test_avr_type_iii_linearized_response(frequency: float, bus_fed: bool) -> None:
    """Small-signal vf/v response matches the lead-lag + bus-fed analytical transfer."""
    k0: float = 20.0
    t1: float = 0.45
    t2: float = 0.1
    te: float = 0.1
    tr: float = 0.0015
    block: Block = build_avr_type_iii_template(
        VarFactory(),
        K0=k0,
        T1=t1,
        T2=t2,
        Te=te,
        Tr=tr,
        busFed=bus_fed,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    g_meas: complex = 1.0 / (1.0 + tr * s)
    g_reg: complex = k0 * (1.0 + t1 * s) / (1.0 + t2 * s)
    g_exc: complex = 1.0 / (1.0 + te * s)
    # At v0 = 1.0, vf0 = 1.0, busFed adds direct feedthrough vf0 / v0 = 1.0 to fieldCommand.
    direct_term: float = 1.0 if bus_fed else 0.0
    expected: complex = (-g_meas * g_reg + direct_term) * g_exc
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_avr_type_iii_non_windup_guard_holds_and_recovers() -> None:
    """With useWindupGuard=True, vf stops at vfmax and recovers immediately on reversal."""
    block: Block = build_avr_type_iii_template(
        VarFactory(),
        vfmax=3.0,
        vfmin=-3.0,
        useWindupGuard=True,
        T1=0.0,
        T2=0.0,
        Tr=0.0,
        Te=0.2,
    ).block
    values: dict[int, float] = initialized_values(block)
    vf_idx: int = [i for i, v in enumerate(block.state_vars) if v.name.startswith('vf_')][0]
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    states[vf_idx] = 3.0
    # Voltage drop drives field_cmd > 3.0 -> outward derivative blocked at 0.
    deriv_out, _ = evaluate_controller(block, values, states, 0.5)
    assert deriv_out[vf_idx] == pytest.approx(0.0)
    # Voltage rise drives field_cmd < 3.0 -> immediate negative derivative.
    deriv_in, _ = evaluate_controller(block, values, states, 1.5)
    assert deriv_in[vf_idx] < 0.0
