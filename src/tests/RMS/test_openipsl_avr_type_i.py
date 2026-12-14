# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL AVRTypeI."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.avr_type_i import build_avr_type_i_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_avr_type_i_equilibrium_and_vref0() -> None:
    """Default AVRTypeI initializes at exact equilibrium and computes vref0."""
    block: Block = build_avr_type_i_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    vf0_val: float = 1.0
    vr0_val: float = vf0_val + 0.0006 * math.exp(0.9 * abs(vf0_val)) * vf0_val
    expected_vref0: float = 1.0 + vr0_val / 7.04
    assert values[block.out_vars[0].uid] == pytest.approx(vf0_val)
    assert values[block.out_vars[1].uid] == pytest.approx(expected_vref0)


@pytest.mark.parametrize('frequency', (0.05, 0.4, 2.5))
def test_avr_type_i_linearized_response(frequency: float) -> None:
    """Small-signal vf/v response matches the analytical transfer function."""
    k0: float = 10.0
    t1: float = 2.0
    t2: float = 0.5
    t3: float = 1.5
    t4: float = 0.3
    te: float = 0.4
    tr: float = 0.05
    ae: float = 0.0006
    be: float = 0.9
    block: Block = build_avr_type_i_template(
        VarFactory(),
        K0=k0,
        T1=t1,
        T2=t2,
        T3=t3,
        T4=t4,
        Te=te,
        Tr=tr,
        Ae=ae,
        Be=be,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    # Linearized ceiling feedback gain at vf0 = 1.0: d/dvf (Ae * vf * exp(Be * vf)) = Ae * (1 + Be * vf0) * exp(Be * vf0).
    k_sat: float = ae * (1.0 + be * 1.0) * math.exp(be * 1.0)
    g_meas: complex = 1.0 / (1.0 + tr * s)
    g_reg: complex = k0 * ((1.0 + t2 * s) / (1.0 + t1 * s)) * ((1.0 + t4 * s) / (1.0 + t3 * s))
    g_exc: complex = 1.0 / (1.0 + k_sat + te * s)
    expected: complex = -g_meas * g_reg * g_exc
    assert linearized_response(block, values, 1.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_avr_type_i_regulator_limiter() -> None:
    """Large voltage errors clip the regulator output to [vrmin, vrmax]."""
    block: Block = build_avr_type_i_template(
        VarFactory(),
        vrmax=3.0,
        vrmin=0.0,
        T1=0.0,
        T2=0.0,
        T3=0.0,
        T4=0.0,
        Tr=0.0,
        Te=0.5,
        Ae=0.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    # Huge voltage drop drives vr to vrmax=3.0 -> der(vf) = (3.0 - 1.0) / 0.5 = 4.0.
    deriv_high, _ = evaluate_controller(block, values, states, 0.0)
    assert deriv_high[0] == pytest.approx(4.0)
    # Huge voltage rise drives vr to vrmin=0.0 -> der(vf) = (0.0 - 1.0) / 0.5 = -2.0.
    deriv_low, _ = evaluate_controller(block, values, states, 2.0)
    assert deriv_low[0] == pytest.approx(-2.0)
