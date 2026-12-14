# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the Simulink-style excitation system with OEL and PSS."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.simulink_excitation_system import (
    build_simulink_excitation_system_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_simulink_excitation_system_equilibrium() -> None:
    """The default excitation system initializes at exact equilibrium."""
    block: Block = build_simulink_excitation_system_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == len(block.state_eqs)
    assert len(block.diff_vars) == len(block.state_vars)
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('frequency', (0.02, 0.2, 1.5))
@pytest.mark.parametrize('channel', ('V', 'omega'))
def test_simulink_excitation_system_frequency_response(frequency: float, channel: str) -> None:
    """Small-signal responses from V and omega match the analytical transfer functions."""
    g: float = 50.0
    ta: float = 4.0
    tb: float = 10.0
    kp: float = 2.0
    tw: float = 5.0
    t1: float = 0.2
    t2: float = 0.05
    block: Block = build_simulink_excitation_system_template(
        VarFactory(), G=g, Ta=ta, Tb=tb, Kp=kp, Tw=tw, T1=t1, T2=t2, C=1.0
    ).block
    values: dict[int, float] = initialized_values(block)

    s: complex = 2j * np.pi * frequency
    avr: complex = g * (1.0 + ta * s) / ((1.0 + tb * s) * (1.0 + 0.1 * s))

    if channel == 'V':
        # Move V (index 1) to index 0 so linearized_response perturbs V.
        v_var = block.in_vars[1]
        block.in_vars[1] = block.in_vars[0]
        block.in_vars[0] = v_var
        eq_in: float = values[v_var.uid]
        expected: complex = -avr
    else:
        # Move omega (index 2) to index 0 so linearized_response perturbs omega.
        omega_var = block.in_vars[2]
        block.in_vars[2] = block.in_vars[0]
        block.in_vars[0] = omega_var
        eq_in = values[omega_var.uid]
        pss: complex = (kp * s / (1.0 + tw * s)) * ((1.0 + t1 * s) / (1.0 + t2 * s)) ** 2
        expected = pss * avr

    assert linearized_response(block, values, eq_in, frequency) == pytest.approx(expected, rel=1e-5, abs=1e-7)


def test_simulink_excitation_system_oel_and_limits() -> None:
    """OEL saturation-tan timer, relay takeover, and vfd non-windup limits behave as specified."""
    r_val: float = 0.8
    f_val: float = 0.2
    ifd_lim: float = 2.0
    l2: float = 4.0
    block: Block = build_simulink_excitation_system_template(
        VarFactory(), r=r_val, f=f_val, ifd_lim=ifd_lim, L2=l2, vfd0=1.0
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    # State index 3 is OELTimer (after PssWashoutMemory, PssLeadLag1State, PssLeadLag2State, and before TgrState, vfd? Let's look up by name).
    state_names: list[str] = [v.name for v in block.state_vars]
    timer_idx: int = next(i for i, n in enumerate(state_names) if n.startswith('OELTimer_'))
    vfd_idx: int = next(i for i, n in enumerate(state_names) if n.startswith('vfd_'))

    # Deadband region: -0.1 < ifd - ifd_lim < 0 -> timer derivative is 0.
    deriv_db, _ = evaluate_controller(block, values, states, ifd_lim - 0.05)
    assert deriv_db[timer_idx] == pytest.approx(0.0)

    # Above limit: ifd = ifd_lim + 0.5 -> timer derivative is tan(r)*0.5 + f.
    deriv_high, _ = evaluate_controller(block, values, states, ifd_lim + 0.5)
    assert deriv_high[timer_idx] == pytest.approx(math.tan(r_val) * 0.5 + f_val)

    # Non-windup at upper vfd limit L2: outward derivative blocked, inward allowed.
    states_at_max: np.ndarray = states.copy()
    states_at_max[vfd_idx] = l2
    # Lower V to push Tgr above vfd -> positive raw derivative should be clamped to 0.
    values_low_v: dict[int, float] = dict(values)
    values_low_v[block.in_vars[1].uid] = 0.5
    deriv_clamped, out_max = evaluate_controller(block, values_low_v, states_at_max, ifd_lim - 1.0)
    assert out_max == pytest.approx(l2)
    assert deriv_clamped[vfd_idx] == pytest.approx(0.0)
