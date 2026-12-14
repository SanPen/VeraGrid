# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PVBus RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.pv_bus import build_pv_bus_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_pv_bus_defaults_and_equilibrium() -> None:
    """PVBus builds with defaults and initializes at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_pv_bus_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    assert template.tpe == DeviceType.GeneratorDevice
    assert len(block.state_eqs) == 0
    assert len(block.algebraic_eqs) == len(block.algebraic_vars)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_pv_bus_holds_p_and_vm_with_free_q_and_va() -> None:
    """PVBus holds P = P_0 / S_b and Vm = v_0 while leaving Q and Va free.

    :return: None.
    """
    v0: float = 1.04
    p0: float = 80e6
    q0: float = 20e6
    sb: float = 100e6
    block: Block = build_pv_bus_template(VarFactory(), v_0=v0, angle_0=0.15, P_0=p0, Q_0=q0, S_b=sb).block
    values: dict[int, float] = initialized_values(block)

    assert values[block.external_mapping[VarPowerFlowReferenceType.P].uid] == pytest.approx(p0 / sb, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] == pytest.approx(q0 / sb, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Vm].uid] == pytest.approx(v0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Reactive power Q and bus angle Va are free (determined by network equations).
    values[block.external_mapping[VarPowerFlowReferenceType.Q].uid] = -0.35
    values[block.external_mapping[VarPowerFlowReferenceType.Va].uid] = -0.22
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
