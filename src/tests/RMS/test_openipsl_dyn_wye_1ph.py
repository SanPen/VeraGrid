# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL Dyn_wye_1Ph three-phase load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.dyn_wye_1ph import build_dyn_wye_1ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _solve_algebraic(block: Block, bindings: dict[int, float]) -> dict[int, float]:
    """Evaluate explicit ``var - expr`` algebraic equations into ``bindings``.

    :param block: Algebraic block to evaluate.
    :param bindings: Initialized parameter and input bindings.
    :return: Updated variable bindings indexed by UID.
    """
    solved: dict[int, float] = dict(bindings)
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            solved[eq.left.uid] = float(eq.right.eval_uid(solved))
    return solved


def test_dyn_wye_1ph_equilibrium() -> None:
    """Default template builds cleanly and satisfies algebraic equilibrium."""
    template: RmsModelTemplate = build_dyn_wye_1ph_template(VarFactory(), P0=2.5e6, Q0=0.8e6)
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 4
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_dyn_wye_1ph_power_conservation() -> None:
    """Phase-A current yields exact P_in * S_p and Q_in * S_p at off-nominal voltage."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    block: Block = build_dyn_wye_1ph_template(VarFactory(), P0=1.5e6, Q0=0.5e6, S_b=s_b).block
    bindings: dict[int, float] = initialized_values(block)

    # Set non-nominal inputs: P_in = 0.12 pu, Q_in = -0.03 pu, V_A = 0.95 * exp(j*0.2).
    p_in_pu: float = 0.12
    q_in_pu: float = -0.03
    vr_a: float = 0.95 * math.cos(0.2)
    vi_a: float = 0.95 * math.sin(0.2)
    bindings[block.in_vars[0].uid] = p_in_pu
    bindings[block.in_vars[1].uid] = q_in_pu
    bindings[block.in_vars[2].uid] = vr_a
    bindings[block.in_vars[3].uid] = vi_a

    solved: dict[int, float] = _solve_algebraic(block, bindings)
    ir_a: float = solved[block.out_vars[0].uid]
    ii_a: float = solved[block.out_vars[1].uid]

    p_calc: float = (vr_a * ir_a + vi_a * ii_a) * s_p
    q_calc: float = (vi_a * ir_a - vr_a * ii_a) * s_p
    assert p_calc == pytest.approx(p_in_pu * s_p, rel=1e-12)
    assert q_calc == pytest.approx(q_in_pu * s_p, rel=1e-12)
