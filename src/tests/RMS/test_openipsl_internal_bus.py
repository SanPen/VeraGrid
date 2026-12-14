# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL InternalBus RMS template."""
from __future__ import annotations

import numpy as np

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.internal_bus import build_internal_bus_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_internal_bus_defaults_and_equilibrium() -> None:
    """InternalBus builds with defaults and initializes at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_internal_bus_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)
    assert template.tpe == DeviceType.LineDevice
    assert len(block.state_eqs) == 0
    assert len(block.algebraic_eqs) == len(block.algebraic_vars)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_internal_bus_base_conversion() -> None:
    """InternalBus preserves terminal voltage and scales power by CoB = M_b / S_b.

    :return: None.
    """
    mb: float = 120e6
    sb: float = 100e6
    cob: float = mb / sb
    block: Block = build_internal_bus_template(VarFactory(), M_b=mb, S_b=sb).block
    values: dict[int, float] = initialized_values(block)

    values[block.external_mapping[VarPowerFlowReferenceType.Vmf].uid] = 1.03
    values[block.external_mapping[VarPowerFlowReferenceType.Vaf].uid] = 0.1
    values[block.external_mapping[VarPowerFlowReferenceType.Vmt].uid] = 1.03
    values[block.external_mapping[VarPowerFlowReferenceType.Vat].uid] = 0.1
    values[block.external_mapping[VarPowerFlowReferenceType.Pf].uid] = 0.5
    values[block.external_mapping[VarPowerFlowReferenceType.Qf].uid] = 0.25
    values[block.external_mapping[VarPowerFlowReferenceType.Pt].uid] = -0.5 * cob
    values[block.external_mapping[VarPowerFlowReferenceType.Qt].uid] = -0.25 * cob

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
