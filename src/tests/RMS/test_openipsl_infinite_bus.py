# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL InfiniteBus RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.infinite_bus import build_infinite_bus_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_infinite_bus_defaults_and_equilibrium() -> None:
    """InfiniteBus builds with defaults and initializes at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_infinite_bus_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    assert template.tpe == DeviceType.GeneratorDevice
    assert len(block.state_eqs) == 0
    assert len(block.algebraic_eqs) == len(block.algebraic_vars)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_infinite_bus_setpoint_and_power_scaling() -> None:
    """InfiniteBus enforces Vm = v_0, Va = angle_0 and scales P, Q by S_b.

    :return: None.
    """
    v0: float = 1.05
    angle0: float = 0.25
    sb: float = 100e6
    block: Block = build_infinite_bus_template(VarFactory(), v_0=v0, angle_0=angle0, S_b=sb).block
    values: dict[int, float] = initialized_values(block)

    assert values[block.external_mapping[VarPowerFlowReferenceType.Vm].uid] == pytest.approx(v0, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Va].uid] == pytest.approx(angle0, abs=1e-12)

    # Evaluate at non-zero network power injection: P_pu = 0.5, Q_pu = -0.2.
    p_uid: int = block.external_mapping[VarPowerFlowReferenceType.P].uid
    q_uid: int = block.external_mapping[VarPowerFlowReferenceType.Q].uid
    pw_uid: int = block.out_vars[2].uid
    qvar_uid: int = block.out_vars[3].uid
    values[p_uid] = 0.5
    values[q_uid] = -0.2
    values[pw_uid] = 0.5 * sb
    values[qvar_uid] = -0.2 * sb
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
