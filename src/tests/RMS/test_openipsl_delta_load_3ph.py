# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL DeltaLoad_3Ph three-phase delta load template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.delta_load_2ph import DeltaLoadModelType
from VeraGridEngine.Templates.Rms.three_phase.delta_load_3ph import build_delta_load_3ph_template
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
def test_delta_load_3ph_equilibrium(model_type: DeltaLoadModelType) -> None:
    """Both constant-power and ZIP modes initialize at exact algebraic equilibrium."""
    template: RmsModelTemplate = build_delta_load_3ph_template(
        VarFactory(),
        ModelType=model_type,
        P_ab=1.0e6, Q_ab=0.2e6,
        P_bc=1.5e6, Q_bc=0.3e6,
        P_ca=2.0e6, Q_ca=-0.1e6,
        A_ab=100.0, A_bc=50.0, B_bc=50.0, C_ca=100.0,
    )
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs) == 6
    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [float(eq.eval_uid(values)) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_delta_load_3ph_kcl_and_zip_scaling() -> None:
    """Verify delta KCL (sum of pin currents = 0), unbalanced power sum, and ZIP scaling."""
    s_b: float = 100e6
    s_p: float = s_b / 3.0
    p_ab, q_ab = 1.0e6, 0.2e6
    p_bc, q_bc = 1.5e6, 0.3e6
    p_ca, q_ca = 2.0e6, -0.1e6

    # Unbalanced constant-power load at asymmetric terminal voltages.
    block_pq: Block = build_delta_load_3ph_template(
        VarFactory(), ModelType=DeltaLoadModelType.CONSTANT_POWER,
        P_ab=p_ab, Q_ab=q_ab, P_bc=p_bc, Q_bc=q_bc, P_ca=p_ca, Q_ca=q_ca, S_b=s_b,
    ).block
    bindings_pq: dict[int, float] = initialized_values(block_pq)
    v_a: complex = 1.03 * complex(math.cos(0.05), math.sin(0.05))
    v_b: complex = 0.97 * complex(math.cos(-2.12), math.sin(-2.12))
    v_c: complex = 0.99 * complex(math.cos(2.05), math.sin(2.05))
    for var, val in zip(block_pq.in_vars, (v_a.real, v_a.imag, v_b.real, v_b.imag, v_c.real, v_c.imag)):
        bindings_pq[var.uid] = val

    solved_pq: dict[int, float] = _solve_algebraic(block_pq, bindings_pq)
    ir_a, ii_a, ir_b, ii_b, ir_c, ii_c = (solved_pq[v.uid] for v in block_pq.out_vars)
    i_a: complex = complex(ir_a, ii_a)
    i_b: complex = complex(ir_b, ii_b)
    i_c: complex = complex(ir_c, ii_c)
    assert abs(i_a + i_b + i_c) < 1e-12
    s_total: complex = (v_a * i_a.conjugate() + v_b * i_b.conjugate() + v_c * i_c.conjugate()) * s_p
    assert s_total.real == pytest.approx(p_ab + p_bc + p_ca, rel=1e-12)
    assert s_total.imag == pytest.approx(q_ab + q_bc + q_ca, rel=1e-12)

    # Pure constant-impedance ZIP load (C=100%) at 0.9 pu balanced voltage scales power by 0.81.
    block_z: Block = build_delta_load_3ph_template(
        VarFactory(), ModelType=DeltaLoadModelType.ZIP,
        P_ab=p_ab, Q_ab=q_ab, P_bc=p_bc, Q_bc=q_bc, P_ca=p_ca, Q_ca=q_ca,
        C_ab=100.0, C_bc=100.0, C_ca=100.0, S_b=s_b,
    ).block
    bindings_z: dict[int, float] = initialized_values(block_z)
    scale: float = 0.9
    for var in block_z.in_vars:
        bindings_z[var.uid] *= scale
    solved_z: dict[int, float] = _solve_algebraic(block_z, bindings_z)
    ir_az, ii_az, ir_bz, ii_bz, ir_cz, ii_cz = (solved_z[v.uid] for v in block_z.out_vars)
    v_az: complex = complex(bindings_z[block_z.in_vars[0].uid], bindings_z[block_z.in_vars[1].uid])
    v_bz: complex = complex(bindings_z[block_z.in_vars[2].uid], bindings_z[block_z.in_vars[3].uid])
    v_cz: complex = complex(bindings_z[block_z.in_vars[4].uid], bindings_z[block_z.in_vars[5].uid])
    s_total_z: complex = (
        v_az * complex(ir_az, -ii_az)
        + v_bz * complex(ir_bz, -ii_bz)
        + v_cz * complex(ir_cz, -ii_cz)
    ) * s_p
    assert s_total_z.real == pytest.approx((p_ab + p_bc + p_ca) * (scale ** 2), rel=1e-12)
    assert s_total_z.imag == pytest.approx((q_ab + q_bc + q_ca) * (scale ** 2), rel=1e-12)
