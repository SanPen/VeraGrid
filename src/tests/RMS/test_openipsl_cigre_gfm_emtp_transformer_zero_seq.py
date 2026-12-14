# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the CIGRE GFM EMTPTransformerZeroSeq model."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.cigre_gfm_emtp_transformer_zero_seq import (
    build_cigre_gfm_emtp_transformer_zero_seq_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_emtp_transformer_zero_seq_equilibrium() -> None:
    """The transformer builds with 3-phase ports, sensors, and equilibrium.

    :return: None.
    """
    template: RmsModelTemplate = build_cigre_gfm_emtp_transformer_zero_seq_template(VarFactory())
    assert template.tpe == DeviceType.Transformer2WDevice
    block: Block = template.block
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 8
    assert len(block.state_vars) == 3
    assert len(block.algebraic_vars) == 8
    assert VarPowerFlowReferenceType.vf_A in block.external_mapping
    assert VarPowerFlowReferenceType.vt_C in block.external_mapping

    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.state_eqs], 0.0, atol=1e-7)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-9)


def test_emtp_transformer_zero_seq_delta_current_sum() -> None:
    """Ungrounded delta terminal currents sum to zero and Bcurrent tracks -i1_B/Ratio.

    :return: None.
    """
    v1_nom: float = 230e3
    v2_nom: float = 6.5e3
    block: Block = build_cigre_gfm_emtp_transformer_zero_seq_template(
        VarFactory(), Winding1Voltage=v1_nom, Winding2Voltage=v2_nom
    ).block
    values: dict[int, float] = initialized_values(block)

    # Set non-zero winding-1 phase-B current and solve algebraic outputs.
    i1_b_val: float = 100.0
    values[block.state_vars[1].uid] = i1_b_val
    for eq in block.algebraic_eqs:
        values[eq.left.uid] = float(eq.right.eval_uid(values))

    ratio: float = math.sqrt(3.0) * v2_nom / v1_nom
    it_a: float = values[block.out_vars[3].uid]
    it_b: float = values[block.out_vars[4].uid]
    it_c: float = values[block.out_vars[5].uid]
    b_current: float = values[block.out_vars[7].uid]

    assert (it_a + it_b + it_c) == pytest.approx(0.0, abs=1e-12)
    assert b_current == pytest.approx(-i1_b_val / ratio, rel=1e-9)
