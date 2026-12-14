# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL DeltaDynLoad_3Ph variable three-phase delta load template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.delta_dyn_load_3ph import build_delta_dyn_load_3ph_template
from VeraGridEngine.Templates.Rms.three_phase.delta_load_2ph import DeltaLoadModelType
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
def test_delta_dyn_load_3ph_equilibrium(model_type: DeltaLoadModelType) -> None:
    """Both constant-power and ZIP modes initialize at exact algebraic equilibrium."""
    template: RmsModelTemplate = build_delta_dyn_load_3ph_template(
        VarFactory(),
        ModelType=model_type,
        P_ab=1.0e6, Q_ab=0.2e6,
        P_bc=1.5e6, Q_bc=0.3e6,
        P_ca=2.0e6, Q_ca=-0.1e6,
        A_ab=50.0, B_ab=50.0, A_bc=100.0, C_ca=100.0,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 6
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_delta_dyn_load_3ph_dyn_fact_and_zip() -> None:
    """Verify DynFact scaling in both constant-power and ZIP modes."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    p_ab, q_ab = 1.0e6, 0.2e6
    p_bc, q_bc = 1.5e6, 0.3e6
    p_ca, q_ca = 2.0e6, -0.1e6
    dyn_fact: float = 1.35

    block: Block = build_delta_dyn_load_3ph_template(
        VarFactory(),
        ModelType=DeltaLoadModelType.ZIP,
        P_ab=p_ab, Q_ab=q_ab, P_bc=p_bc, Q_bc=q_bc, P_ca=p_ca, Q_ca=q_ca,
        A_ab=20.0, B_ab=30.0, C_ab=50.0,
        A_bc=20.0, B_bc=30.0, C_bc=50.0,
        A_ca=20.0, B_ca=30.0, C_ca=50.0,
        S_b=s_b,
    ).block
    bindings: dict[int, float] = initialized_values(block)
    v_scale: float = 0.92
    bindings[block.in_vars[0].uid] = dyn_fact
    for var in block.in_vars[1:]:
        bindings[var.uid] *= v_scale

    solved: dict[int, float] = _solve_algebraic(block, bindings)
    ir_a, ii_a, ir_b, ii_b, ir_c, ii_c = (solved[v.uid] for v in block.out_vars)
    i_a: complex = complex(ir_a, ii_a)
    i_b: complex = complex(ir_b, ii_b)
    i_c: complex = complex(ir_c, ii_c)
    assert abs(i_a + i_b + i_c) < 1e-12

    v_a: complex = complex(bindings[block.in_vars[1].uid], bindings[block.in_vars[2].uid])
    v_b: complex = complex(bindings[block.in_vars[3].uid], bindings[block.in_vars[4].uid])
    v_c: complex = complex(bindings[block.in_vars[5].uid], bindings[block.in_vars[6].uid])
    s_total: complex = (v_a * i_a.conjugate() + v_b * i_b.conjugate() + v_c * i_c.conjugate()) * s_p
    zip_factor: float = 0.20 + 0.30 * v_scale + 0.50 * (v_scale ** 2)
    assert s_total.real == pytest.approx((p_ab + p_bc + p_ca) * dyn_fact * zip_factor, rel=1e-12)
    assert s_total.imag == pytest.approx((q_ab + q_bc + q_ca) * dyn_fact * zip_factor, rel=1e-12)
