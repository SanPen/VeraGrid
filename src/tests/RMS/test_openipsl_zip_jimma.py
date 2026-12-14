# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL ZIP_Jimma load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.zip_jimma import (
    build_zip_jimma_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_zip_jimma_equilibrium_and_ports() -> None:
    """Default ZIP_Jimma load initializes at equilibrium with LoadDevice ports."""
    template = build_zip_jimma_template(VarFactory(), P_0=50e6, Q_0=20e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.50)
    assert values[block.out_vars[1].uid] == pytest.approx(0.20)


def test_zip_jimma_step_and_zero_tf_fallback() -> None:
    """Voltage step drives high-pass filter state and Tf=0 falls back to 0.001 s."""
    tf: float = 0.02
    kv: float = 80.0
    v0: float = 1.0
    q0: float = 20e6
    s_b: float = 100e6
    qz: float = 0.3
    qi: float = 0.4
    block: Block = build_zip_jimma_template(
        VarFactory(),
        Tf=tf,
        Qz=qz,
        Qi=qi,
        Kv=kv,
        Q_0=q0,
        v_0=v0,
        S_b=s_b,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])

    # Evaluate Q at t=0+ after voltage step to 0.95 pu.
    block.out_vars.reverse()
    vm_step: float = 0.95
    deriv, q_out = evaluate_controller(block, values, states, vm_step)
    expected_b: float = (vm_step - v0) / tf
    expected_q_zip: float = (q0 / s_b) * (qz * (vm_step ** 2) + qi * vm_step + (1.0 - qz - qi))
    assert deriv[0] == pytest.approx(-(vm_step - v0) / (tf ** 2))
    assert q_out == pytest.approx(expected_q_zip + kv * expected_b)

    # Tf == 0.0 emits RuntimeWarning and uses T = 0.001 s.
    with pytest.warns(RuntimeWarning, match='0.001'):
        fallback_block: Block = build_zip_jimma_template(VarFactory(), Tf=0.0, Kv=10.0).block
    fb_values: dict[int, float] = initialized_values(fallback_block)
    fb_states: np.ndarray = np.asarray([fb_values[v.uid] for v in fallback_block.state_vars])
    fallback_block.out_vars.reverse()
    _, q_fb = evaluate_controller(fallback_block, fb_values, fb_states, 1.01)
    assert q_fb == pytest.approx(10.0 * (1.01 - 1.0) / 0.001)


@pytest.mark.parametrize('frequency', (0.1, 1.0, 10.0))
def test_zip_jimma_linearized_q_response(frequency: float) -> None:
    """Small-signal dQ/dVm matches static ZIP slope plus Kv * s / (1 + Tf * s)."""
    tf: float = 0.05
    kv: float = 50.0
    qz: float = 0.4
    qi: float = 0.3
    q0: float = 30e6
    s_b: float = 100e6
    v0: float = 1.02

    block: Block = build_zip_jimma_template(
        VarFactory(),
        Tf=tf,
        Qz=qz,
        Qi=qi,
        Kv=kv,
        Q_0=q0,
        v_0=v0,
        S_b=s_b,
    ).block
    values: dict[int, float] = initialized_values(block)
    block.out_vars.reverse()

    s: complex = 2j * np.pi * frequency
    static_slope: float = (q0 / (s_b * v0)) * (2.0 * qz + qi)
    expected: complex = static_slope + kv * s / (1.0 + tf * s)
    assert linearized_response(block, values, v0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)
