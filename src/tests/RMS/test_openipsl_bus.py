# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Bus RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.bus import build_bus_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_bus_defaults_and_equilibrium() -> None:
    """The Bus template builds with defaults and initializes at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_bus_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    assert template.tpe == DeviceType.BusDevice
    assert len(block.state_eqs) == 0
    assert len(block.algebraic_eqs) == 2
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_bus_polar_rectangular_consistency() -> None:
    """Polar magnitude and angle match rectangular Vr and Vi coordinates.

    :return: None.
    """
    v0: float = 1.05
    angle0: float = 0.3
    block: Block = build_bus_template(VarFactory(), v_0=v0, angle_0=angle0).block
    values: dict[int, float] = initialized_values(block)
    vr_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vr].uid
    vi_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vi].uid
    vm_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vm].uid
    va_uid: int = block.external_mapping[VarPowerFlowReferenceType.Va].uid

    assert values[vr_uid] == pytest.approx(v0 * np.cos(angle0), abs=1e-12)
    assert values[vi_uid] == pytest.approx(v0 * np.sin(angle0), abs=1e-12)
    assert values[vm_uid] == pytest.approx(v0, abs=1e-12)
    assert values[va_uid] == pytest.approx(angle0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Check off-nominal rectangular point (-0.6, 0.8) -> Vm = 1.0, Va = atan2(0.8, -0.6).
    values[vr_uid] = -0.6
    values[vi_uid] = 0.8
    values[vm_uid] = 1.0
    values[va_uid] = float(np.arctan2(0.8, -0.6))
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
