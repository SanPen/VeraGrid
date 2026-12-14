# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL Dyn_wye_2Ph_balanced three-phase load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.dyn_wye_2ph_balanced import build_dyn_wye_2ph_balanced_template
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


def test_dyn_wye_2ph_balanced_equilibrium() -> None:
    """Default template builds cleanly and satisfies algebraic equilibrium."""
    template: RmsModelTemplate = build_dyn_wye_2ph_balanced_template(VarFactory(), P0=3.0e6, Q0=1.0e6)
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 8
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_dyn_wye_2ph_balanced_equal_split() -> None:
    """Each phase consumes half of P_in * S_p and Q_in * S_p regardless of voltage asymmetry."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    block: Block = build_dyn_wye_2ph_balanced_template(VarFactory(), S_b=s_b).block
    bindings: dict[int, float] = initialized_values(block)

    p_in_pu: float = 0.18
    q_in_pu: float = 0.06
    vr_a: float = 1.02 * math.cos(0.1)
    vi_a: float = 1.02 * math.sin(0.1)
    vr_b: float = 0.94 * math.cos(-2.1)
    vi_b: float = 0.94 * math.sin(-2.1)
    bindings[block.in_vars[0].uid] = p_in_pu
    bindings[block.in_vars[1].uid] = q_in_pu
    bindings[block.in_vars[2].uid] = vr_a
    bindings[block.in_vars[3].uid] = vi_a
    bindings[block.in_vars[4].uid] = vr_b
    bindings[block.in_vars[5].uid] = vi_b

    solved: dict[int, float] = _solve_algebraic(block, bindings)
    ir_a, ii_a, ir_b, ii_b = (solved[v.uid] for v in block.out_vars)

    p_a: float = (vr_a * ir_a + vi_a * ii_a) * s_p
    q_a: float = (vi_a * ir_a - vr_a * ii_a) * s_p
    p_b: float = (vr_b * ir_b + vi_b * ii_b) * s_p
    q_b: float = (vi_b * ir_b - vr_b * ii_b) * s_p
    assert p_a == pytest.approx(0.5 * p_in_pu * s_p, rel=1e-12)
    assert q_a == pytest.approx(0.5 * q_in_pu * s_p, rel=1e-12)
    assert p_b == pytest.approx(0.5 * p_in_pu * s_p, rel=1e-12)
    assert q_b == pytest.approx(0.5 * q_in_pu * s_p, rel=1e-12)
