# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL Mixed load."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.mixed import build_mixed_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    initialized_values,
    linearized_response,
)


def test_mixed_equilibrium_and_ports() -> None:
    """Default Mixed load initializes at equilibrium with LoadDevice ports."""
    template = build_mixed_template(VarFactory(), P_0=60e6, Q_0=15e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.6)
    assert values[block.out_vars[1].uid] == pytest.approx(0.15)


@pytest.mark.parametrize('frequency', (0.1, 1.0, 5.0))
def test_mixed_linearized_voltage_and_frequency_response(frequency: float) -> None:
    """Small-signal dP/dVm and dP/dVa match the Mixed load transfer functions."""
    kpf: float = 1.5
    alpha: float = 2.0
    tpv: float = 0.12
    tfv: float = 0.005
    tft: float = 0.007
    p0: float = 80e6
    s_b: float = 100e6
    v0: float = 1.0
    fn: float = 50.0

    block_v: Block = build_mixed_template(
        VarFactory(), Kpf=kpf, alpha=alpha, Tpv=tpv, Tfv=tfv, Tft=tft, P_0=p0, v_0=v0, S_b=s_b, fn=fn
    ).block
    values_v: dict[int, float] = initialized_values(block_v)
    s: complex = 2j * np.pi * frequency
    expected_v: complex = (p0 / s_b) * (alpha / v0 + tpv * s / (1.0 + tfv * s))
    assert linearized_response(block_v, values_v, v0, frequency) == pytest.approx(expected_v, rel=2e-6, abs=1e-8)

    block_a: Block = build_mixed_template(
        VarFactory(), Kpf=kpf, alpha=alpha, Tpv=tpv, Tfv=tfv, Tft=tft, P_0=p0, v_0=v0, S_b=s_b, fn=fn
    ).block
    values_a: dict[int, float] = initialized_values(block_a)
    block_a.in_vars.reverse()
    expected_a: complex = kpf * s / (2.0 * math.pi * fn * (1.0 + tft * s))
    assert linearized_response(block_a, values_a, 0.0, frequency) == pytest.approx(expected_a, rel=2e-6, abs=1e-8)
