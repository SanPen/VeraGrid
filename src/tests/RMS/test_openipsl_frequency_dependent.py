# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL FrequencyDependent load."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.frequency_dependent import (
    build_frequency_dependent_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    initialized_values,
    linearized_response,
)


def test_frequency_dependent_equilibrium_and_ports() -> None:
    """Default FrequencyDependent initializes at equilibrium with LoadDevice ports."""
    template = build_frequency_dependent_template(VarFactory(), P_0=50e6, Q_0=10e6, S_b=100e6)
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


def test_frequency_dependent_angle_wrap_continuity() -> None:
    """Rotated phasor atan2 avoids 2*pi spikes when Va crosses +-pi."""
    tf: float = 0.1
    fn: float = 50.0
    block: Block = build_frequency_dependent_template(
        VarFactory(),
        alpha_p=1.0,
        alpha_q=2.0,
        beta_p=1.5,
        beta_q=2.0,
        Tf=tf,
        P_0=100e6,
        Q_0=50e6,
        v_0=1.0,
        angle_0=math.pi - 0.005,
        S_b=100e6,
        fn=fn,
    ).block
    values: dict[int, float] = initialized_values(block)
    # Step Va across +pi to -pi + 0.005 (actual angle advance is +0.01 rad).
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = 1.05
    bindings[block.in_vars[1].uid] = -math.pi + 0.005
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)

    expected_dw: float = 0.01 / (2.0 * math.pi * fn * tf)
    assert bindings[block.out_vars[0].uid] == pytest.approx(1.0 * 1.05 * ((1.0 + expected_dw) ** 1.5))
    assert bindings[block.out_vars[1].uid] == pytest.approx(0.5 * (1.05 ** 2) * ((1.0 + expected_dw) ** 2.0))


@pytest.mark.parametrize('frequency', (0.05, 0.5, 2.0))
def test_frequency_dependent_linearized_angle_response(frequency: float) -> None:
    """Small-signal dP/dVa matches P0 * beta_p * s / (2*pi*fn * (1 + s*Tf))."""
    tf: float = 0.1
    fn: float = 50.0
    beta_p: float = 1.3
    p0: float = 80e6
    s_b: float = 100e6
    block: Block = build_frequency_dependent_template(
        VarFactory(), beta_p=beta_p, Tf=tf, P_0=p0, S_b=s_b, fn=fn
    ).block
    values: dict[int, float] = initialized_values(block)
    # Swap in_vars so linearized_response perturbs Va (index 1 -> 0) around 0.0.
    block.in_vars.reverse()
    s: complex = 2j * np.pi * frequency
    expected: complex = (p0 / s_b) * beta_p * s / (2.0 * math.pi * fn * (1.0 + tf * s))
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)
