# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL WyeLoad_3Ph three-phase grounded-wye load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.wye_load_1ph import WyeLoadModelType
from VeraGridEngine.Templates.Rms.three_phase.wye_load_3ph import build_wye_load_3ph_template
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
def test_wye_load_3ph_equilibrium(model_type: WyeLoadModelType) -> None:
    """Both constant-power and ZIP modes initialize at exact algebraic equilibrium."""
    template: RmsModelTemplate = build_wye_load_3ph_template(
        VarFactory(),
        ModelType=model_type,
        P_a=1.0e6, Q_a=0.2e6,
        P_b=1.5e6, Q_b=0.3e6,
        P_c=2.0e6, Q_c=-0.1e6,
        A_pa=100.0, A_pb=50.0, B_pb=50.0, C_pc=100.0,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 6
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_wye_load_3ph_unbalanced_pq_and_zip() -> None:
    """Verify unbalanced constant-power tracking and per-phase ZIP voltage scaling."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    p_a, q_a = 1.0e6, 0.2e6
    p_b, q_b = 1.5e6, 0.3e6
    p_c, q_c = 2.0e6, -0.1e6

    va_mag, vb_mag, vc_mag = 1.03, 0.97, 0.92
    v_a: complex = va_mag * complex(math.cos(0.05), math.sin(0.05))
    v_b: complex = vb_mag * complex(math.cos(-2.12), math.sin(-2.12))
    v_c: complex = vc_mag * complex(math.cos(2.05), math.sin(2.05))

    block_pq: Block = build_wye_load_3ph_template(
        VarFactory(), ModelType=WyeLoadModelType.CONSTANT_POWER,
        P_a=p_a, Q_a=q_a, P_b=p_b, Q_b=q_b, P_c=p_c, Q_c=q_c, S_b=s_b,
    ).block
    bindings_pq: dict[int, float] = initialized_values(block_pq)
    for var, val in zip(block_pq.in_vars, (v_a.real, v_a.imag, v_b.real, v_b.imag, v_c.real, v_c.imag)):
        bindings_pq[var.uid] = val
    solved_pq: dict[int, float] = _solve_algebraic(block_pq, bindings_pq)
    ir_a, ii_a, ir_b, ii_b, ir_c, ii_c = (solved_pq[v.uid] for v in block_pq.out_vars)
    s_total_pq: complex = (
        v_a * complex(ir_a, -ii_a)
        + v_b * complex(ir_b, -ii_b)
        + v_c * complex(ir_c, -ii_c)
    ) * s_p
    assert s_total_pq.real == pytest.approx(p_a + p_b + p_c, rel=1e-12)
    assert s_total_pq.imag == pytest.approx(q_a + q_b + q_c, rel=1e-12)

    # Pure constant-impedance ZIP load (C=100%) on all phases scales each phase by V^2.
    block_z: Block = build_wye_load_3ph_template(
        VarFactory(), ModelType=WyeLoadModelType.ZIP,
        P_a=p_a, Q_a=q_a, P_b=p_b, Q_b=q_b, P_c=p_c, Q_c=q_c,
        C_pa=100.0, C_pb=100.0, C_pc=100.0, S_b=s_b,
    ).block
    bindings_z: dict[int, float] = initialized_values(block_z)
    for var, val in zip(block_z.in_vars, (v_a.real, v_a.imag, v_b.real, v_b.imag, v_c.real, v_c.imag)):
        bindings_z[var.uid] = val
    solved_z: dict[int, float] = _solve_algebraic(block_z, bindings_z)
    ir_az, ii_az, ir_bz, ii_bz, ir_cz, ii_cz = (solved_z[v.uid] for v in block_z.out_vars)
    s_az: complex = v_a * complex(ir_az, -ii_az) * s_p
    s_bz: complex = v_b * complex(ir_bz, -ii_bz) * s_p
    s_cz: complex = v_c * complex(ir_cz, -ii_cz) * s_p
    assert s_az.real == pytest.approx(p_a * (va_mag ** 2), rel=1e-12)
    assert s_bz.real == pytest.approx(p_b * (vb_mag ** 2), rel=1e-12)
    assert s_cz.real == pytest.approx(p_c * (vc_mag ** 2), rel=1e-12)
