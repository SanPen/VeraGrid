# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PwCurrent series current sensor template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.pw_current import build_pw_current_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_pw_current_defaults_and_equilibrium() -> None:
    """The PwCurrent template builds with defaults and starts at zero-residual equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_pw_current_template(VarFactory())
    block: Block = template.block
    assert template.tpe is DeviceType.LineDevice
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    for ref in (
        VarPowerFlowReferenceType.Vrf,
        VarPowerFlowReferenceType.Vif,
        VarPowerFlowReferenceType.Vrt,
        VarPowerFlowReferenceType.Vit,
        VarPowerFlowReferenceType.Irf,
        VarPowerFlowReferenceType.Iif,
        VarPowerFlowReferenceType.Irt,
        VarPowerFlowReferenceType.Iit,
    ):
        assert ref in block.external_mapping

    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


@pytest.mark.parametrize('ir_val,ii_val', ((0.6, -0.8), (-0.3, 0.4), (0.0, 0.0)))
def test_pw_current_kcl_and_magnitude(ir_val: float, ii_val: float) -> None:
    """The PwCurrent equations enforce zero voltage drop, KCL, and current magnitude.

    :param ir_val: Real current entering terminal p in per unit.
    :param ii_val: Imaginary current entering terminal p in per unit.
    :return: None.
    """
    block: Block = build_pw_current_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)

    vrf_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vrf].uid
    vif_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vif].uid
    vrt_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vrt].uid
    vit_uid: int = block.external_mapping[VarPowerFlowReferenceType.Vit].uid
    irf_uid: int = block.external_mapping[VarPowerFlowReferenceType.Irf].uid
    iif_uid: int = block.external_mapping[VarPowerFlowReferenceType.Iif].uid
    irt_uid: int = block.external_mapping[VarPowerFlowReferenceType.Irt].uid
    iit_uid: int = block.external_mapping[VarPowerFlowReferenceType.Iit].uid

    values[vrf_uid] = 1.02
    values[vif_uid] = -0.15
    values[vrt_uid] = 1.02
    values[vit_uid] = -0.15
    values[irf_uid] = ir_val
    values[iif_uid] = ii_val
    values[irt_uid] = -ir_val
    values[iit_uid] = -ii_val
    values[block.out_vars[0].uid] = ir_val
    values[block.out_vars[1].uid] = ii_val
    values[block.out_vars[2].uid] = float(np.hypot(ir_val, ii_val))

    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)
