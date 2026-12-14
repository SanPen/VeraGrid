# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM EMTPTransformer model."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_emtp_transformer import (
    build_cigre_gfm_emtp_transformer_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_emtp_transformer_equilibrium() -> None:
    """The transformer builds with 3-phase ports and starts at equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_emtp_transformer_template(VarFactory())
    assert template.tpe == DeviceType.Transformer2WDevice
    block: Block = template.block
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 6
    assert len(block.state_vars) == 3
    assert len(block.algebraic_vars) == 6
    assert VarPowerFlowReferenceType.vf_A in block.external_mapping
    assert VarPowerFlowReferenceType.vt_C in block.external_mapping

    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.state_eqs], 0.0, atol=1e-7)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-9)


def test_emtp_transformer_ratio_and_inductance() -> None:
    """Perturbing winding-1 voltage produces the expected di/dt across Lp.

    :return: None.
    """
    s_base: float = 1e8
    freq: float = 60.0
    v1_nom: float = 230e3
    v2_nom: float = 6.5e3
    x_pu: float = 0.15
    d_share: float = 0.9
    block: Block = build_cigre_gfm_emtp_transformer_template(
        VarFactory(),
        Sbase=s_base,
        f=freq,
        Winding1Voltage=v1_nom,
        Winding2Voltage=v2_nom,
        WindingX_pu=x_pu,
        D=d_share,
    ).block
    values: dict[int, float] = initialized_values(block)
    delta_v: float = 1000.0
    values[block.in_vars[0].uid] += delta_v

    z_base1: float = (v1_nom * v1_nom) / s_base
    lp: float = (d_share * x_pu * z_base1) / (2.0 * math.pi * freq)
    assert float(block.state_eqs[0].eval_uid(values)) == pytest.approx(delta_v / lp, rel=1e-9)
