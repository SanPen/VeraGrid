# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL WyeLoad_1Ph single-phase grounded-wye load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.wye_load_1ph import (
    WyeLoadModelType,
    build_wye_load_1ph_template,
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


@pytest.mark.parametrize("model_type", (WyeLoadModelType.CONSTANT_POWER, WyeLoadModelType.ZIP))
def test_wye_load_1ph_equilibrium(model_type: WyeLoadModelType) -> None:
    """Both constant-power and ZIP modes initialize at exact algebraic equilibrium."""
    template: RmsModelTemplate = build_wye_load_1ph_template(
        VarFactory(),
        ModelType=model_type,
        VA=0.98,
        AngA=0.1,
        P_a=1.5e6,
        Q_a=0.4e6,
        A_pa=30.0,
        B_pa=40.0,
        C_pa=30.0,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 2
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_wye_load_1ph_pq_and_zip_characteristic() -> None:
    """Verify constant-power invariance and ZIP polynomial voltage scaling."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    p_a: float = 2.0e6
    q_a: float = 0.6e6
    v_mag: float = 0.90
    v_a: complex = v_mag * complex(math.cos(0.25), math.sin(0.25))

    # Constant-power mode keeps P and Q invariant to voltage magnitude.
    block_pq: Block = build_wye_load_1ph_template(
        VarFactory(), ModelType=WyeLoadModelType.CONSTANT_POWER, P_a=p_a, Q_a=q_a, S_b=s_b,
    ).block
    bindings_pq: dict[int, float] = initialized_values(block_pq)
    bindings_pq[block_pq.in_vars[0].uid] = v_a.real
    bindings_pq[block_pq.in_vars[1].uid] = v_a.imag
    solved_pq: dict[int, float] = _solve_algebraic(block_pq, bindings_pq)
    s_pq: complex = v_a * complex(solved_pq[block_pq.out_vars[0].uid], -solved_pq[block_pq.out_vars[1].uid]) * s_p
    assert s_pq.real == pytest.approx(p_a, rel=1e-12)
    assert s_pq.imag == pytest.approx(q_a, rel=1e-12)

    # ZIP mode scales P and Q by (A + B*V + C*V^2)/100.
    block_zip: Block = build_wye_load_1ph_template(
        VarFactory(), ModelType=WyeLoadModelType.ZIP,
        P_a=p_a, Q_a=q_a, A_pa=25.0, B_pa=35.0, C_pa=40.0, S_b=s_b,
    ).block
    bindings_zip: dict[int, float] = initialized_values(block_zip)
    bindings_zip[block_zip.in_vars[0].uid] = v_a.real
    bindings_zip[block_zip.in_vars[1].uid] = v_a.imag
    solved_zip: dict[int, float] = _solve_algebraic(block_zip, bindings_zip)
    s_zip: complex = v_a * complex(solved_zip[block_zip.out_vars[0].uid], -solved_zip[block_zip.out_vars[1].uid]) * s_p
    zip_coef: float = 0.25 + 0.35 * v_mag + 0.40 * (v_mag ** 2)
    assert s_zip.real == pytest.approx(p_a * zip_coef, rel=1e-12)
    assert s_zip.imag == pytest.approx(q_a * zip_coef, rel=1e-12)
