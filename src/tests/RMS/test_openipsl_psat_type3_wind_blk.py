# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL PSAT Type 3 WindBlk aerodynamic torque model."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.psat_type3_wind_blk import build_psat_type3_wind_blk_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def test_wind_blk_equilibrium_and_aerodynamic_torque() -> None:
    """WindBlk initializes cleanly and matches hand-computed Cp, Pw, and Tm."""
    block: Block = build_psat_type3_wind_blk_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)

    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    # Hand-compute expected aerodynamic torque at vw=1.0, theta_p=0.1 rad, omega_m=0.8.
    vw_val: float = 1.0
    theta_val: float = 0.1
    omega_val: float = 0.8
    vw_base: float = 15.0
    rho: float = 1.225
    sbase: float = 1e8
    l: float = 75.0
    ngb: float = 0.01123596
    wbase: float = 2.0 * math.pi * 50.0

    lam_exp: float = omega_val * wbase * (ngb * l) / (vw_val * vw_base)
    lami_exp: float = 1.0 / (1.0 / (lam_exp + 0.08 * theta_val) - 0.035 / (theta_val ** 3 + 1.0))
    cp_exp: float = 0.22 * (116.0 / lami_exp - 0.4 * theta_val - 5.0) * math.exp(-12.5 / lami_exp)
    pw_exp: float = 0.5 * rho * cp_exp * (math.pi * l ** 2) * (vw_val * vw_base) ** 3 / sbase
    tm_exp: float = pw_exp / omega_val

    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vw_val
    bindings[block.in_vars[1].uid] = theta_val
    bindings[block.in_vars[2].uid] = omega_val
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == '-' and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)

    assert bindings[block.out_vars[0].uid] == pytest.approx(tm_exp, rel=1e-12)
