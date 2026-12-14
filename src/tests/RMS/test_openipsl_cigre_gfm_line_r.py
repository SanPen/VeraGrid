# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM Line_R three-phase series resistance."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_line_r import (
    build_cigre_gfm_line_r_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_line_r_equilibrium() -> None:
    """The template builds with 3-phase branch ports and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_line_r_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 6
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == 6
    assert VarPowerFlowReferenceType.vf_A in block.external_mapping
    assert VarPowerFlowReferenceType.vt_C in block.external_mapping
    assert VarPowerFlowReferenceType.if_A in block.external_mapping
    assert VarPowerFlowReferenceType.it_C in block.external_mapping

    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_line_r_voltage_drop_and_current_conservation() -> None:
    """Series resistance enforces vf - vt = R * if and it = -if per phase.

    :return: None.
    """
    resistance: float = 2.5
    block: Block = build_cigre_gfm_line_r_template(VarFactory(), Resistance=resistance).block
    values: dict[int, float] = initialized_values(block)

    # Set vf_A - vt_A = 100 V -> if_A = 40 A, it_A = -40 A.
    values[block.in_vars[0].uid] = 150.0
    values[block.in_vars[1].uid] = 50.0
    values[block.out_vars[0].uid] = 100.0 / resistance
    values[block.out_vars[1].uid] = -100.0 / resistance

    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(40.0, rel=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(-40.0, rel=1e-12)
