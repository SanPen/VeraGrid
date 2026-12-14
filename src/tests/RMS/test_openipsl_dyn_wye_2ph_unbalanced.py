# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL Dyn_wye_2Ph_unbalanced three-phase load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.dyn_wye_2ph_unbalanced import build_dyn_wye_2ph_unbalanced_template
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


def test_dyn_wye_2ph_unbalanced_equilibrium() -> None:
    """Default template builds cleanly and satisfies algebraic equilibrium."""
    template: RmsModelTemplate = build_dyn_wye_2ph_unbalanced_template(
        VarFactory(), P0_a=1.2e6, Q0_a=0.3e6, P0_b=2.4e6, Q0_b=-0.4e6,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 8
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_dyn_wye_2ph_unbalanced_independent_phases() -> None:
    """Phases A and B track independent P_in and Q_in inputs."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    block: Block = build_dyn_wye_2ph_unbalanced_template(VarFactory(), S_b=s_b).block
    bindings: dict[int, float] = initialized_values(block)

    p_in_a, p_in_b = 0.09, 0.21
    q_in_a, q_in_b = 0.02, -0.05
    vr_a, vi_a = 1.01 * math.cos(0.05), 1.01 * math.sin(0.05)
    vr_b, vi_b = 0.96 * math.cos(-2.05), 0.96 * math.sin(-2.05)

    bindings[block.in_vars[0].uid] = p_in_a
    bindings[block.in_vars[1].uid] = p_in_b
    bindings[block.in_vars[2].uid] = q_in_a
    bindings[block.in_vars[3].uid] = q_in_b
    bindings[block.in_vars[4].uid] = vr_a
    bindings[block.in_vars[5].uid] = vi_a
    bindings[block.in_vars[6].uid] = vr_b
    bindings[block.in_vars[7].uid] = vi_b

    solved: dict[int, float] = _solve_algebraic(block, bindings)
    ir_a, ii_a, ir_b, ii_b = (solved[v.uid] for v in block.out_vars)

    assert (vr_a * ir_a + vi_a * ii_a) * s_p == pytest.approx(p_in_a * s_p, rel=1e-12)
    assert (vi_a * ir_a - vr_a * ii_a) * s_p == pytest.approx(q_in_a * s_p, rel=1e-12)
    assert (vr_b * ir_b + vi_b * ii_b) * s_p == pytest.approx(p_in_b * s_p, rel=1e-12)
    assert (vi_b * ir_b - vr_b * ii_b) * s_p == pytest.approx(q_in_b * s_p, rel=1e-12)
