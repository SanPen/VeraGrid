# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL PSAT Type 3 MechaBlk shaft inertia model."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_mecha_blk import build_psat_type3_mecha_blk_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


@pytest.mark.parametrize(
    'pc,expected_omega',
    (
        (-0.01, 0.5),
        (0.016, 0.58),
        (0.20, 1.0),
    ),
)
def test_mecha_blk_initialization_and_acceleration(pc: float, expected_omega: float) -> None:
    """MechaBlk initializes omega_m on the PSAT speed curve and integrates (Tm - Tel)/(2*Hm)."""
    block: Block = build_psat_type3_mecha_blk_template(VarFactory(), Pc=pc, Hm=0.5).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(expected_omega, rel=1e-12)

    # Apply a torque imbalance Tm - Tel = 0.25 with Hm = 0.5 -> d(omega_m)/dt = 0.25 / (2 * 0.5) = 0.25.
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = pc + 0.25
    bindings[block.in_vars[1].uid] = pc
    assert block.state_eqs[0].eval_uid(bindings) == pytest.approx(0.25, rel=1e-12)
