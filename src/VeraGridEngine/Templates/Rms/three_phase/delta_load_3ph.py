# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL DeltaLoad_3Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Loads/DeltaLoad_3Ph three-phase delta PQ/ZIP load."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.delta_load_2ph import (
    DeltaLoadModelType,
    compute_delta_branch_current,
    resolve_delta_load_model_type,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_delta_load_3ph_template(
    vf: VarFactory,
    name: str | None = None,
    ModelType: DeltaLoadModelType | int = DeltaLoadModelType.CONSTANT_POWER,
    VA: float = 1.0,
    AngA: float = 0.0,
    VB: float = 1.0,
    AngB: float = -2.0 * math.pi / 3.0,
    VC: float = 1.0,
    AngC: float = 2.0 * math.pi / 3.0,
    P_ab: float = 1e6,
    Q_ab: float = 0.0,
    P_bc: float = 1e6,
    Q_bc: float = 0.0,
    P_ca: float = 1e6,
    Q_ca: float = 0.0,
    A_ab: float = 0.0,
    B_ab: float = 0.0,
    C_ab: float = 0.0,
    A_bc: float = 0.0,
    B_bc: float = 0.0,
    C_bc: float = 0.0,
    A_ca: float = 0.0,
    B_ca: float = 0.0,
    C_ca: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build a three-phase delta-connected constant-power or ZIP load template.

    Follows ``PwPin`` sign convention: positive line powers represent
    load consumption, and ``Ir_A + j*Ii_A``, ``Ir_B + j*Ii_B``, ``Ir_C + j*Ii_C``
    flow into pins A, B, and C.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param ModelType: 0 / ``CONSTANT_POWER`` or 1 / ``ZIP``.
    :param VA: Initial voltage magnitude for phase A in pu.
    :param AngA: Initial voltage angle for phase A in rad.
    :param VB: Initial voltage magnitude for phase B in pu.
    :param AngB: Initial voltage angle for phase B in rad.
    :param VC: Initial voltage magnitude for phase C in pu.
    :param AngC: Initial voltage angle for phase C in rad.
    :param P_ab: Nominal active power for line AB in W.
    :param Q_ab: Nominal reactive power for line AB in var.
    :param P_bc: Nominal active power for line BC in W.
    :param Q_bc: Nominal reactive power for line BC in var.
    :param P_ca: Nominal active power for line CA in W.
    :param Q_ca: Nominal reactive power for line CA in var.
    :param A_ab: Constant-power share for line AB (%).
    :param B_ab: Constant-current share for line AB (%).
    :param C_ab: Constant-impedance share for line AB (%).
    :param A_bc: Constant-power share for line BC (%).
    :param B_bc: Constant-current share for line BC (%).
    :param C_bc: Constant-impedance share for line BC (%).
    :param A_ca: Constant-power share for line CA (%).
    :param B_ca: Constant-current share for line CA (%).
    :param C_ca: Constant-impedance share for line CA (%).
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :return: Configured RMS model template for ``DeltaLoad_3Ph``.
    :raises ValueError: If any parameter is nonfinite, ``S_b <= 0``, or ``ModelType`` is invalid.
    """
    resolved_type: DeltaLoadModelType = resolve_delta_load_model_type(ModelType)
    scalar_values: tuple[float, ...] = (
        VA, AngA, VB, AngB, VC, AngC,
        P_ab, Q_ab, P_bc, Q_bc, P_ca, Q_ca,
        A_ab, B_ab, C_ab, A_bc, B_bc, C_bc, A_ca, B_ca, C_ca, S_b,
    )
    if not all(math.isfinite(val) for val in scalar_values):
        raise ValueError("DeltaLoad_3Ph parameters must be finite.")
    elif S_b <= 0.0:
        raise ValueError("DeltaLoad_3Ph system base S_b must be positive.")
    else:
        pass

    instance_name: str = "DeltaLoad_3Ph" if name is None else name

    # Terminal voltage phasors for phases A, B, and C.
    vr_a: Var = vf.add_var(f"Vr_A_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_A_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    vr_b: Var = vf.add_var(f"Vr_B_{instance_name}")
    vi_b: Var = vf.add_var(f"Vi_B_{instance_name}")
    vr_c: Var = vf.add_var(f"Vr_C_{instance_name}")
    vi_c: Var = vf.add_var(f"Vi_C_{instance_name}")

    # Parameters for each delta branch and system base.
    p_ab_var: Var = vf.add_var(f"P_ab_{instance_name}")
    q_ab_var: Var = vf.add_var(f"Q_ab_{instance_name}")
    p_bc_var: Var = vf.add_var(f"P_bc_{instance_name}")
    q_bc_var: Var = vf.add_var(f"Q_bc_{instance_name}")
    p_ca_var: Var = vf.add_var(f"P_ca_{instance_name}")
    q_ca_var: Var = vf.add_var(f"Q_ca_{instance_name}")
    a_ab_var: Var = vf.add_var(f"A_ab_{instance_name}")
    b_ab_var: Var = vf.add_var(f"B_ab_{instance_name}")
    c_ab_var: Var = vf.add_var(f"C_ab_{instance_name}")
    a_bc_var: Var = vf.add_var(f"A_bc_{instance_name}")
    b_bc_var: Var = vf.add_var(f"B_bc_{instance_name}")
    c_bc_var: Var = vf.add_var(f"C_bc_{instance_name}")
    a_ca_var: Var = vf.add_var(f"A_ca_{instance_name}")
    b_ca_var: Var = vf.add_var(f"B_ca_{instance_name}")
    c_ca_var: Var = vf.add_var(f"C_ca_{instance_name}")
    s_b_var: Var = vf.add_var(f"S_b_{instance_name}")
    s_p: Expr = s_b_var / Const(3.0)

    # Algebraic output currents into pins A, B, and C in pu.
    ir_a: Var = vf.add_var(f"Ir_A_{instance_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_A_{instance_name}", reference=VarPowerFlowReferenceType.Ii)
    ir_b: Var = vf.add_var(f"Ir_B_{instance_name}")
    ii_b: Var = vf.add_var(f"Ii_B_{instance_name}")
    ir_c: Var = vf.add_var(f"Ir_C_{instance_name}")
    ii_c: Var = vf.add_var(f"Ii_C_{instance_name}")

    # Branch currents I_ab, I_bc, I_ca.
    i_ab_r, i_ab_i = compute_delta_branch_current(
        vr_a, vi_a, vr_b, vi_b,
        p_ab_var, q_ab_var, a_ab_var, b_ab_var, c_ab_var,
        s_p, Const(1.0), resolved_type,
    )
    i_bc_r, i_bc_i = compute_delta_branch_current(
        vr_b, vi_b, vr_c, vi_c,
        p_bc_var, q_bc_var, a_bc_var, b_bc_var, c_bc_var,
        s_p, Const(1.0), resolved_type,
    )
    i_ca_r, i_ca_i = compute_delta_branch_current(
        vr_c, vi_c, vr_a, vi_a,
        p_ca_var, q_ca_var, a_ca_var, b_ca_var, c_ca_var,
        s_p, Const(1.0), resolved_type,
    )

    # KCL at each delta vertex: I_A = I_ab - I_ca, I_B = I_bc - I_ab, I_C = I_ca - I_bc.
    ir_a_expr: Expr = i_ab_r - i_ca_r
    ii_a_expr: Expr = i_ab_i - i_ca_i
    ir_b_expr: Expr = i_bc_r - i_ab_r
    ii_b_expr: Expr = i_bc_i - i_ab_i
    ir_c_expr: Expr = i_ca_r - i_bc_r
    ii_c_expr: Expr = i_ca_i - i_bc_i

    in_vars: list[Var] = list((vr_a, vi_a, vr_b, vi_b, vr_c, vi_c))
    out_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b, ir_c, ii_c))
    algebraic_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b, ir_c, ii_c))
    algebraic_eqs: list[Expr] = list((
        ir_a - ir_a_expr,
        ii_a - ii_a_expr,
        ir_b - ir_b_expr,
        ii_b - ii_b_expr,
        ir_c - ir_c_expr,
        ii_c - ii_c_expr,
    ))

    init_eqs: dict[Var, Expr] = dict((
        (vr_a, Const(VA * math.cos(AngA))),
        (vi_a, Const(VA * math.sin(AngA))),
        (vr_b, Const(VB * math.cos(AngB))),
        (vi_b, Const(VB * math.sin(AngB))),
        (vr_c, Const(VC * math.cos(AngC))),
        (vi_c, Const(VC * math.sin(AngC))),
        (ir_a, ir_a_expr),
        (ii_a, ii_a_expr),
        (ir_b, ir_b_expr),
        (ii_b, ii_b_expr),
        (ir_c, ir_c_expr),
        (ii_c, ii_c_expr),
    ))

    event_dict: dict[Var, Expr] = dict((
        (p_ab_var, vf.add_const(P_ab)),
        (q_ab_var, vf.add_const(Q_ab)),
        (p_bc_var, vf.add_const(P_bc)),
        (q_bc_var, vf.add_const(Q_bc)),
        (p_ca_var, vf.add_const(P_ca)),
        (q_ca_var, vf.add_const(Q_ca)),
        (a_ab_var, vf.add_const(A_ab)),
        (b_ab_var, vf.add_const(B_ab)),
        (c_ab_var, vf.add_const(C_ab)),
        (a_bc_var, vf.add_const(A_bc)),
        (b_bc_var, vf.add_const(B_bc)),
        (c_bc_var, vf.add_const(C_bc)),
        (a_ca_var, vf.add_const(A_ca)),
        (b_ca_var, vf.add_const(B_ca)),
        (c_ca_var, vf.add_const(C_ca)),
        (s_b_var, vf.add_const(S_b)),
    ))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.Vr, vr_a),
        (VarPowerFlowReferenceType.Vi, vi_a),
        (VarPowerFlowReferenceType.Ir, ir_a),
        (VarPowerFlowReferenceType.Ii, ii_a),
    ))

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.LoadDevice
    template.comment = "Three-phase delta PQ/ZIP load"
    template.block = Block(
        name=instance_name,
        in_vars=in_vars,
        out_vars=out_vars,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=external_mapping,
    )
    return template
