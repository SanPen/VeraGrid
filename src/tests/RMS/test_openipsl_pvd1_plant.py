# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL WECC PlantPVD1 template."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_plant import (
    build_pvd1_plant_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def _initialize_plant(
    root: Block,
    vm_val: float,
    va_val: float,
    p_val: float,
    q_val: float,
) -> dict[int, float]:
    """Resolve power-flow references, parameters, and initialization expressions across all blocks."""
    values: dict[int, float] = dict()
    values[root.external_mapping[VarPowerFlowReferenceType.Vm].uid] = vm_val
    values[root.external_mapping[VarPowerFlowReferenceType.Va].uid] = va_val
    values[root.external_mapping[VarPowerFlowReferenceType.P].uid] = p_val
    values[root.external_mapping[VarPowerFlowReferenceType.Q].uid] = q_val

    expressions: dict[Var, Expr] = dict()
    blk: Block
    for blk in root.get_all_blocks():
        expressions.update(blk.parameters)
        expressions.update(blk.event_dict)
        expressions.update(blk.init_eqs)

    for _ in range(len(expressions) + 2):
        var: Var
        expr: Expr
        for var, expr in expressions.items():
            if var.uid not in values:
                if isinstance(expr, Const):
                    values[var.uid] = float(expr.value)
                elif all(item.uid in values for item in expr.get_vars()):
                    values[var.uid] = float(expr.eval_uid(values))
                else:
                    pass
            else:
                pass
    assert all(var.uid in values for var in expressions)
    return values


def test_pvd1_plant_builds_and_initializes_at_equilibrium() -> None:
    """PlantPVD1 initializes at exact equilibrium with power-flow consistency."""
    template: RmsModelTemplate = build_pvd1_plant_template(
        VarFactory(), m_b=50.0, s_b=100.0, p_0=40.0, q_0=10.0, v_0=1.02, angle_0=0.15
    )
    assert template.tpe == DeviceType.GeneratorDevice
    root: Block = template.block
    values: dict[int, float] = _initialize_plant(root, vm_val=1.02, va_val=0.15, p_val=0.4, q_val=0.1)

    all_state_eqs: list[Expr] = list()
    all_alg_eqs: list[Expr] = list()
    blk: Block
    for blk in root.get_all_blocks():
        all_state_eqs.extend(blk.state_eqs)
        all_alg_eqs.extend(blk.algebraic_eqs)

    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in all_state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in all_alg_eqs], 0.0, atol=1e-12)
    assert values[root.out_vars[0].uid] == pytest.approx(0.4)
    assert values[root.out_vars[1].uid] == pytest.approx(0.1)


def test_pvd1_plant_voltage_step_and_frequency_measurement() -> None:
    """Verify StaVmea frequency response and ElmGenstat current injection under a voltage phase step."""
    template: RmsModelTemplate = build_pvd1_plant_template(
        VarFactory(), m_b=100.0, s_b=100.0, fn=50.0, tfe=0.06
    )
    root: Block = template.block
    values: dict[int, float] = _initialize_plant(root, vm_val=1.0, va_val=0.0, p_val=0.8, q_val=0.0)

    # Apply a small phase angle step va = 0.05 rad while holding states at equilibrium (cosphi=1, sinphi=0).
    bindings: dict[int, float] = dict(values)
    bindings[root.external_mapping[VarPowerFlowReferenceType.Vm].uid] = 1.0
    bindings[root.external_mapping[VarPowerFlowReferenceType.Va].uid] = 0.05

    all_alg_eqs: list[Expr] = list()
    blk: Block
    for blk in root.get_all_blocks():
        all_alg_eqs.extend(blk.algebraic_eqs)

    for _ in range(len(all_alg_eqs) + 2):
        eq: Expr
        for eq in all_alg_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = float(eq.right.eval_uid(bindings))

    # d_sinphi = sin(0.05) / 0.06, df = d_sinphi / (2 * pi * 50)
    expected_df: float = math.sin(0.05) / 0.06 / (2.0 * math.pi * 50.0)
    df_var: Var = next(v for v in root.algebraic_vars if v.name.startswith("df_"))
    assert bindings[df_var.uid] == pytest.approx(expected_df)
    # ElmGenstat tracks instantaneous voltage angle (pll_connected=false):
    # p_ir = -0.8 * cos(0.05), p_ii = -0.8 * sin(0.05), P = 0.8, Q = 0.0.
    p_ir_var: Var = next(v for v in root.algebraic_vars if v.name.startswith("p_ir_"))
    p_ii_var: Var = next(v for v in root.algebraic_vars if v.name.startswith("p_ii_"))
    assert bindings[p_ir_var.uid] == pytest.approx(-0.8 * math.cos(0.05))
    assert bindings[p_ii_var.uid] == pytest.approx(-0.8 * math.sin(0.05))
    assert bindings[root.out_vars[0].uid] == pytest.approx(0.8)
    assert bindings[root.out_vars[1].uid] == pytest.approx(0.0)
