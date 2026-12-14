# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL DeltaLoad_2Ph two-phase delta load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.delta_load_2ph import (
    DeltaLoadModelType,
    build_delta_load_2ph_template,
)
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


@pytest.mark.parametrize("model_type", (DeltaLoadModelType.CONSTANT_POWER, DeltaLoadModelType.ZIP))
def test_delta_load_2ph_equilibrium(model_type: DeltaLoadModelType) -> None:
    """Both constant-power and ZIP modes initialize at exact algebraic equilibrium."""
    template: RmsModelTemplate = build_delta_load_2ph_template(
        VarFactory(),
        ModelType=model_type,
        P_ab=2.0e6,
        Q_ab=0.5e6,
        A_ab=20.0,
        B_ab=30.0,
        C_ab=50.0,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 4
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_delta_load_2ph_constant_power_and_zip() -> None:
    """Verify line-to-line power conservation and ZIP voltage-dependency law."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    p_ab: float = 3.0e6
    q_ab: float = 1.2e6

    # 1. Constant-power mode at 0.9 pu voltage: power remains (P_ab, Q_ab).
    block_pq: Block = build_delta_load_2ph_template(
        VarFactory(), ModelType=0, P_ab=p_ab, Q_ab=q_ab, S_b=s_b,
    ).block
    bindings_pq: dict[int, float] = initialized_values(block_pq)
    scale: float = 0.9
    vr_a: float = scale * 1.0
    vi_a: float = 0.0
    vr_b: float = scale * math.cos(-2.0 * math.pi / 3.0)
    vi_b: float = scale * math.sin(-2.0 * math.pi / 3.0)
    bindings_pq[block_pq.in_vars[0].uid] = vr_a
    bindings_pq[block_pq.in_vars[1].uid] = vi_a
    bindings_pq[block_pq.in_vars[2].uid] = vr_b
    bindings_pq[block_pq.in_vars[3].uid] = vi_b

    solved_pq: dict[int, float] = _solve_algebraic(block_pq, bindings_pq)
    ir_a, ii_a, ir_b, ii_b = (solved_pq[v.uid] for v in block_pq.out_vars)
    assert ir_a == pytest.approx(-ir_b, abs=1e-12)
    assert ii_a == pytest.approx(-ii_b, abs=1e-12)
    s_calc_pq: complex = (complex(vr_a, vi_a) - complex(vr_b, vi_b)) * complex(ir_a, -ii_a) * s_p
    assert s_calc_pq.real == pytest.approx(p_ab, rel=1e-12)
    assert s_calc_pq.imag == pytest.approx(q_ab, rel=1e-12)

    # 2. ZIP mode (20% P, 30% I, 50% Z) at 0.9 pu balanced voltage.
    block_zip: Block = build_delta_load_2ph_template(
        VarFactory(), ModelType=1, P_ab=p_ab, Q_ab=q_ab, A_ab=20.0, B_ab=30.0, C_ab=50.0, S_b=s_b,
    ).block
    bindings_zip: dict[int, float] = initialized_values(block_zip)
    bindings_zip[block_zip.in_vars[0].uid] = vr_a
    bindings_zip[block_zip.in_vars[1].uid] = vi_a
    bindings_zip[block_zip.in_vars[2].uid] = vr_b
    bindings_zip[block_zip.in_vars[3].uid] = vi_b

    solved_zip: dict[int, float] = _solve_algebraic(block_zip, bindings_zip)
    ir_a_z, ii_a_z, _, _ = (solved_zip[v.uid] for v in block_zip.out_vars)
    expected_coef: float = 0.20 + 0.30 * scale + 0.50 * (scale ** 2)
    s_calc_zip: complex = (complex(vr_a, vi_a) - complex(vr_b, vi_b)) * complex(ir_a_z, -ii_a_z) * s_p
    assert s_calc_zip.real == pytest.approx(p_ab * expected_coef, rel=1e-12)
    assert s_calc_zip.imag == pytest.approx(q_ab * expected_coef, rel=1e-12)
