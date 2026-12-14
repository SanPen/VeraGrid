# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL BusExt RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.bus_ext import build_bus_ext_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_bus_ext_defaults_and_equilibrium() -> None:
    """With zero pins (defaults), BusExt fixes v and angle to zero at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_bus_ext_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    assert template.tpe == DeviceType.BusDevice
    assert len(block.state_eqs) == 0
    assert len(block.algebraic_eqs) == 2
    assert values[block.external_mapping[VarPowerFlowReferenceType.Vm].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Va].uid] == pytest.approx(0.0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_bus_ext_connected_pins() -> None:
    """With connected pins, BusExt tracks the nodal voltage phasor.

    :return: None.
    """
    v0: float = 1.02
    angle0: float = -0.4
    block: Block = build_bus_ext_template(VarFactory(), np=2, nn=1, v_0=v0, angle_0=angle0).block
    values: dict[int, float] = initialized_values(block)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Vm].uid] == pytest.approx(v0, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Va].uid] == pytest.approx(angle0, abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Vr].uid] == pytest.approx(v0 * np.cos(angle0), abs=1e-12)
    assert values[block.external_mapping[VarPowerFlowReferenceType.Vi].uid] == pytest.approx(v0 * np.sin(angle0), abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
