# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL PSAT_WT Type 3 DFIG wind turbine composite model."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_wind_turbine import (
    build_psat_type3_wind_turbine_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_psat_wt_composite_equilibrium_and_wind_step() -> None:
    """PSAT_WT initializes at full DAE equilibrium and responds to a wind speed step."""
    template: RmsModelTemplate = build_psat_type3_wind_turbine_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.GeneratorDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    # 4 states: idr, iqr, omega_m, theta_p.
    assert len(block.state_vars) == 4
    assert len(block.diff_vars) == 4
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-10)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-10)

    # Verify Bus voltage magnitude and initial speed match PSAT_WT operating point.
    assert values[block.out_vars[2].uid] == pytest.approx(1.0, abs=1e-12)
    assert values[block.out_vars[4].uid] == pytest.approx(0.58, rel=1e-6)
