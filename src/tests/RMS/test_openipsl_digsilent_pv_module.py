# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the DIgSILENT PVModule template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_module import (
    build_pv_module_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Expr, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_module(block: Block, values: dict[int, float], u_val: float) -> tuple[float, float]:
    """Evaluate (I, Umpp) at terminal voltage u_val."""
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = u_val
    for _ in range(len(block.algebraic_eqs) + 1):
        eq: Expr
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = float(eq.right.eval_uid(bindings))
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_pv_module_stc_operating_point() -> None:
    """At P_init = Umpp_stc * Impp_stc, module initializes at STC MPP (I=4.58 A, Umpp=35 V)."""
    block: Block = build_pv_module_template(VarFactory(), p_init=35.0 * 4.58).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(4.58)
    assert values[block.out_vars[1].uid] == pytest.approx(35.0)


def test_pv_module_iv_curve_and_p_init_solver() -> None:
    """Verify I-V curve endpoints (Isc at U=0, 0 at U>=U0) and P_init irradiance solver."""
    block: Block = build_pv_module_template(VarFactory(), p_init=80.15).block
    values: dict[int, float] = initialized_values(block)
    i_mpp, u_mpp = _eval_module(block, values, values[block.out_vars[1].uid])
    # Solved irradiance reproduces P_init = I_mpp * U_mpp.
    assert i_mpp * u_mpp == pytest.approx(80.15, rel=1e-9)

    # At U = 0, current equals Isc; at U = 50 (> U0_stc), blocking diode clamps current to 0.
    isc_var: Var = next(v for v in block.algebraic_vars if v.name.startswith("Isc_"))
    i_sc, _ = _eval_module(block, values, 0.0)
    i_oc, _ = _eval_module(block, values, 50.0)
    isc: float = values[isc_var.uid]
    u0: float = values[next(v for v in block.algebraic_vars if v.name.startswith('U0_')).uid]
    umpp: float = values[block.out_vars[1].uid]
    impp: float = values[next(v for v in block.algebraic_vars if v.name.startswith('Impp_')).uid]
    c2: float = np.log(1.0 - impp / isc) / (umpp - u0)
    assert i_sc == pytest.approx(isc * (1.0 - np.exp(-c2 * u0)), rel=1e-9)
    assert i_oc == pytest.approx(0.0)
