# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL WyeLoad_2Ph two-phase grounded-wye load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.wye_load_1ph import WyeLoadModelType
from VeraGridEngine.Templates.Rms.three_phase.wye_load_2ph import build_wye_load_2ph_template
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
def test_wye_load_2ph_equilibrium(model_type: WyeLoadModelType) -> None:
    """Both constant-power and ZIP modes initialize at exact algebraic equilibrium."""
    template: RmsModelTemplate = build_wye_load_2ph_template(
        VarFactory(),
        ModelType=model_type,
        P_a=1.2e6, Q_a=0.3e6,
        P_b=1.8e6, Q_b=-0.2e6,
        VA=1.01, AngA=0.05,
        VB=0.97, AngB=-2.1,
        A_pa=50.0, B_pa=50.0, B_pb=40.0, C_pb=60.0,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 4
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_wye_load_2ph_unbalanced_zip_characteristic() -> None:
    """Verify independent per-phase ZIP scaling at asymmetric voltages."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    p_a, q_a = 1.4e6, 0.3e6
    p_b, q_b = 2.1e6, -0.5e6
    va_mag: float = 0.94
    vb_mag: float = 1.05
    v_a: complex = va_mag * complex(math.cos(0.1), math.sin(0.1))
    v_b: complex = vb_mag * complex(math.cos(-2.0), math.sin(-2.0))

    block: Block = build_wye_load_2ph_template(
        VarFactory(),
        ModelType=WyeLoadModelType.ZIP,
        P_a=p_a, Q_a=q_a, P_b=p_b, Q_b=q_b,
        A_pa=20.0, B_pa=30.0, C_pa=50.0,
        A_pb=10.0, B_pb=40.0, C_pb=50.0,
        S_b=s_b,
    ).block
    bindings: dict[int, float] = initialized_values(block)
    for var, val in zip(block.in_vars, (v_a.real, v_a.imag, v_b.real, v_b.imag)):
        bindings[var.uid] = val

    solved: dict[int, float] = _solve_algebraic(block, bindings)
    ir_a, ii_a, ir_b, ii_b = (solved[v.uid] for v in block.out_vars)
    s_a: complex = v_a * complex(ir_a, -ii_a) * s_p
    s_b_calc: complex = v_b * complex(ir_b, -ii_b) * s_p

    coef_a: float = 0.20 + 0.30 * va_mag + 0.50 * (va_mag ** 2)
    coef_b: float = 0.10 + 0.40 * vb_mag + 0.50 * (vb_mag ** 2)
    assert s_a.real == pytest.approx(p_a * coef_a, rel=1e-12)
    assert s_a.imag == pytest.approx(q_a * coef_a, rel=1e-12)
    assert s_b_calc.real == pytest.approx(p_b * coef_b, rel=1e-12)
    assert s_b_calc.imag == pytest.approx(q_b * coef_b, rel=1e-12)
