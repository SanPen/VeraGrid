# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL PSAT Type 3 ElecDynBlk rotor-current controller."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_elec_dyn_blk import (
    build_psat_type3_elec_dyn_blk_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_elec_dyn_blk_equilibrium_and_linear_response() -> None:
    """ElecDynBlk initializes at equilibrium and matches first-order transfer on Vbus -> idr."""
    block: Block = build_psat_type3_elec_dyn_blk_template(
        VarFactory(), Kv=10.0, Te=0.01, Tdmy=1.0,
    ).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == 2
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Perturb Vbus (in_vars[1]) -> idr (out_vars[0]) transfer is (Kv - 1/Xm) / (1 + s*Tdmy).
    block_vbus: Block = build_psat_type3_elec_dyn_blk_template(
        VarFactory(), Kv=10.0, Te=0.01, Tdmy=1.0, Xm=30.0,
    ).block
    values_vbus: dict[int, float] = initialized_values(block_vbus)
    block_vbus.in_vars.reverse()
    freq: float = 0.5
    s: complex = 2j * np.pi * freq
    expected: complex = (10.0 - 1.0 / 30.0) / (1.0 + 1.0 * s)
    assert linearized_response(block_vbus, values_vbus, 1.0, freq) == pytest.approx(expected, rel=1e-5)
