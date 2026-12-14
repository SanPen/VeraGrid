# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL PSAT Type 3 ElecBlk electrical circuit model."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_elec_blk import (
    build_psat_type3_elec_blk_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_elec_blk_equilibrium_and_stator_equations() -> None:
    """ElecBlk initializes cleanly, satisfies stator dq equations, and maps network ports."""
    template: RmsModelTemplate = build_psat_type3_elec_blk_template(VarFactory())
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.GeneratorDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Verify stator voltage equations vds = -Rs*ids + x1*iqs + Xm*iqr and vqs = -Rs*iqs - x1*ids - Xm*idr.
    by_name: dict[str, float] = dict(
        (var.name.split('_')[0], values[var.uid]) for var in block.algebraic_vars + block.in_vars
    )
    rs: float = 0.1
    x1: float = 31.0
    xm: float = 30.0
    idr: float = values[block.in_vars[1].uid]
    iqr: float = values[block.in_vars[2].uid]
    assert -rs * by_name['ids'] + x1 * by_name['iqs'] + xm * iqr == pytest.approx(by_name['vds'], abs=1e-12)
    assert -rs * by_name['iqs'] - x1 * by_name['ids'] - xm * idr == pytest.approx(by_name['vqs'], abs=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(1.0, abs=1e-12)
