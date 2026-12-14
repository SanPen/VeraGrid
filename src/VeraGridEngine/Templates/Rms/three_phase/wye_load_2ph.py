# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WyeLoad_2Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase/Loads/WyeLoad_2Ph two-phase grounded-wye PQ/ZIP load."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.wye_load_1ph import (
    WyeLoadModelType,
    compute_wye_phase_current,
    resolve_wye_load_model_type,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_wye_load_2ph_template(
    vf: VarFactory,
    name: str | None = None,
    ModelType: WyeLoadModelType | int = WyeLoadModelType.CONSTANT_POWER,
    P_a: float = 1e6,
    Q_a: float = 0.0,
    P_b: float = 1e6,
    Q_b: float = 0.0,
    VA: float = 1.0,
    AngA: float = 0.0,
    VB: float = 1.0,
    AngB: float = -2.0 * math.pi / 3.0,
    A_pa: float = 0.0,
    B_pa: float = 0.0,
    C_pa: float = 0.0,
    A_pb: float = 0.0,
    B_pb: float = 0.0,
    C_pb: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build a two-phase grounded-wye constant-power or ZIP load template.

    Follows ``PwPin`` sign convention: positive phase powers represent
    load consumption, and ``Ir_A + j*Ii_A``, ``Ir_B + j*Ii_B`` flow into pins A and B.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param ModelType: 0 / ``CONSTANT_POWER`` or 1 / ``ZIP``.
    :param P_a: Nominal active power for phase A in W.
    :param Q_a: Nominal reactive power for phase A in var.
    :param P_b: Nominal active power for phase B in W.
    :param Q_b: Nominal reactive power for phase B in var.
    :param VA: Initial voltage magnitude for phase A in pu.
    :param AngA: Initial voltage angle for phase A in rad.
    :param VB: Initial voltage magnitude for phase B in pu.
    :param AngB: Initial voltage angle for phase B in rad.
    :param A_pa: Constant-power share for phase A (%).
    :param B_pa: Constant-current share for phase A (%).
    :param C_pa: Constant-impedance share for phase A (%).
    :param A_pb: Constant-power share for phase B (%).
    :param B_pb: Constant-current share for phase B (%).
    :param C_pb: Constant-impedance share for phase B (%).
    :param S_b: Three-phase system base apparent power in VA (phase base ``S_p = S_b / 3``).
    :return: Configured RMS model template for ``WyeLoad_2Ph``.
    :raises ValueError: If any parameter is nonfinite, ``S_b <= 0``, or ``ModelType`` is invalid.
    """
    resolved_type: WyeLoadModelType = resolve_wye_load_model_type(ModelType)
    scalar_values: tuple[float, ...] = (
        P_a, Q_a, P_b, Q_b, VA, AngA, VB, AngB,
        A_pa, B_pa, C_pa, A_pb, B_pb, C_pb, S_b,
    )
    if not all(math.isfinite(val) for val in scalar_values):
        raise ValueError("WyeLoad_2Ph parameters must be finite.")
    elif S_b <= 0.0:
        raise ValueError("WyeLoad_2Ph system base S_b must be positive.")
    else:
        pass

    instance_name: str = "WyeLoad_2Ph" if name is None else name

    # Phase A and B terminal voltage phasors.
    vr_a: Var = vf.add_var(f"Vr_A_{instance_name}", reference=VarPowerFlowReferenceType.Vr)
    vi_a: Var = vf.add_var(f"Vi_A_{instance_name}", reference=VarPowerFlowReferenceType.Vi)
    vr_b: Var = vf.add_var(f"Vr_B_{instance_name}")
    vi_b: Var = vf.add_var(f"Vi_B_{instance_name}")

    # Parameters for phases A and B and three-phase system base.
    p_a_var: Var = vf.add_var(f"P_a_{instance_name}")
    q_a_var: Var = vf.add_var(f"Q_a_{instance_name}")
    p_b_var: Var = vf.add_var(f"P_b_{instance_name}")
    q_b_var: Var = vf.add_var(f"Q_b_{instance_name}")
    a_pa_var: Var = vf.add_var(f"A_pa_{instance_name}")
    b_pa_var: Var = vf.add_var(f"B_pa_{instance_name}")
    c_pa_var: Var = vf.add_var(f"C_pa_{instance_name}")
    a_pb_var: Var = vf.add_var(f"A_pb_{instance_name}")
    b_pb_var: Var = vf.add_var(f"B_pb_{instance_name}")
    c_pb_var: Var = vf.add_var(f"C_pb_{instance_name}")
    s_b_var: Var = vf.add_var(f"S_b_{instance_name}")
    s_p: Expr = s_b_var / Const(3.0)

    # Algebraic output currents into pins A and B in pu.
    ir_a: Var = vf.add_var(f"Ir_A_{instance_name}", reference=VarPowerFlowReferenceType.Ir)
    ii_a: Var = vf.add_var(f"Ii_A_{instance_name}", reference=VarPowerFlowReferenceType.Ii)
    ir_b: Var = vf.add_var(f"Ir_B_{instance_name}")
    ii_b: Var = vf.add_var(f"Ii_B_{instance_name}")

    ir_a_expr, ii_a_expr = compute_wye_phase_current(
        vr_a, vi_a, p_a_var, q_a_var, a_pa_var, b_pa_var, c_pa_var,
        s_p, Const(1.0), resolved_type,
    )
    ir_b_expr, ii_b_expr = compute_wye_phase_current(
        vr_b, vi_b, p_b_var, q_b_var, a_pb_var, b_pb_var, c_pb_var,
        s_p, Const(1.0), resolved_type,
    )

    in_vars: list[Var] = list((vr_a, vi_a, vr_b, vi_b))
    out_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b))
    algebraic_vars: list[Var] = list((ir_a, ii_a, ir_b, ii_b))
    algebraic_eqs: list[Expr] = list((
        ir_a - ir_a_expr,
        ii_a - ii_a_expr,
        ir_b - ir_b_expr,
        ii_b - ii_b_expr,
    ))

    init_eqs: dict[Var, Expr] = dict((
        (vr_a, Const(VA * math.cos(AngA))),
        (vi_a, Const(VA * math.sin(AngA))),
        (vr_b, Const(VB * math.cos(AngB))),
        (vi_b, Const(VB * math.sin(AngB))),
        (ir_a, ir_a_expr),
        (ii_a, ii_a_expr),
        (ir_b, ir_b_expr),
        (ii_b, ii_b_expr),
    ))

    event_dict: dict[Var, Expr] = dict((
        (p_a_var, vf.add_const(P_a)),
        (q_a_var, vf.add_const(Q_a)),
        (p_b_var, vf.add_const(P_b)),
        (q_b_var, vf.add_const(Q_b)),
        (a_pa_var, vf.add_const(A_pa)),
        (b_pa_var, vf.add_const(B_pa)),
        (c_pa_var, vf.add_const(C_pa)),
        (a_pb_var, vf.add_const(A_pb)),
        (b_pb_var, vf.add_const(B_pb)),
        (c_pb_var, vf.add_const(C_pb)),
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
    template.comment = "Two-phase grounded-wye constant-power or ZIP load"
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
