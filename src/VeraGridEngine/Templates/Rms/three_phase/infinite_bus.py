# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL InfiniteBus, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase.Buses.InfiniteBus three-phase infinite bus RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_infinite_bus_template(
    vf: VarFactory,
    name: str | None = None,
    V_b: float = 400e3,
    V_A: float = 1.0,
    angle_A: float = 0.0,
    V_B: float = 1.0,
    angle_B: float = -2.0 * math.pi / 3.0,
    V_C: float = 1.0,
    angle_C: float = 2.0 * math.pi / 3.0,
    P_A: float = 1e6,
    Q_A: float = 0.0,
    P_B: float = 1e6,
    Q_B: float = 0.0,
    P_C: float = 1e6,
    Q_C: float = 0.0,
    fn: float = 50.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the three-phase infinite bus RMS template.

    Enforces constant per-phase voltage magnitude and angle at the three
    terminals and computes the active and reactive power supplied per phase and
    in total.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param V_b: Base voltage of the bus in V.
    :param V_A: Voltage magnitude for phase A in p.u.
    :param angle_A: Voltage angle for phase A in rad.
    :param V_B: Voltage magnitude for phase B in p.u.
    :param angle_B: Voltage angle for phase B in rad.
    :param V_C: Voltage magnitude for phase C in p.u.
    :param angle_C: Voltage angle for phase C in rad.
    :param P_A: Initial active power for phase A in W.
    :param Q_A: Initial reactive power for phase A in var.
    :param P_B: Initial active power for phase B in W.
    :param Q_B: Initial reactive power for phase B in var.
    :param P_C: Initial active power for phase C in W.
    :param Q_C: Initial reactive power for phase C in var.
    :param fn: System frequency in Hz.
    :param S_b: Three-phase system base apparent power in VA.
    :return: Configured three-phase infinite bus RMS model template.
    :raises ValueError: If any parameter is not finite or ``S_b <= 0`` or ``V_b <= 0`` or ``fn <= 0``.
    """
    values: tuple[float, ...] = (
        V_b, V_A, angle_A, V_B, angle_B, V_C, angle_C,
        P_A, Q_A, P_B, Q_B, P_C, Q_C, fn, S_b,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError("InfiniteBus parameters must be finite.")
    elif V_b <= 0.0 or fn <= 0.0 or S_b <= 0.0:
        raise ValueError("InfiniteBus V_b, fn and S_b must be positive.")
    else:
        pass

    model_name: str = "InfiniteBus" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.GeneratorDevice

    # System and bus base parameters inherited from ThreePhaseComponent and InfiniteBus.
    v_b_param: Var = vf.add_var("V_b")
    fn_param: Var = vf.add_var("fn")
    s_b_param: Var = vf.add_var("S_b")
    s_p_expr: Expr = s_b_param / Const(3.0)

    parameters: dict[Var, Const] = dict()
    parameters[v_b_param] = Const(float(V_b))
    parameters[fn_param] = Const(float(fn))
    parameters[s_b_param] = Const(float(S_b))

    in_vars: list[Var] = list()
    algebraic_eqs: list[Expr] = list()
    algebraic_vars: list[Var] = list()
    out_vars: list[Var] = list()
    init_eqs: dict[Var, Expr] = dict()
    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()

    phase_p_vars: list[Var] = list()
    phase_q_vars: list[Var] = list()

    phase_specs: tuple[
        tuple[str, str, str, float, float, float, float, VarPowerFlowReferenceType, VarPowerFlowReferenceType],
        ...,
    ] = (
        ("1", "A", "a", V_A, angle_A, P_A, Q_A, VarPowerFlowReferenceType.P_A, VarPowerFlowReferenceType.Q_A),
        ("2", "B", "b", V_B, angle_B, P_B, Q_B, VarPowerFlowReferenceType.P_B, VarPowerFlowReferenceType.Q_B),
        ("3", "C", "c", V_C, angle_C, P_C, Q_C, VarPowerFlowReferenceType.P_C, VarPowerFlowReferenceType.Q_C),
    )

    pin_idx: str
    upper_ph: str
    lower_ph: str
    v_init: float
    ang_init: float
    p_init: float
    q_init: float
    p_ref: VarPowerFlowReferenceType
    q_ref: VarPowerFlowReferenceType
    for pin_idx, upper_ph, lower_ph, v_init, ang_init, p_init, q_init, p_ref, q_ref in phase_specs:
        v_param: Var = vf.add_var("V_" + upper_ph)
        ang_param: Var = vf.add_var("angle_" + upper_ph)
        p_param: Var = vf.add_var("P_" + upper_ph)
        q_param: Var = vf.add_var("Q_" + upper_ph)
        parameters[v_param] = Const(float(v_init))
        parameters[ang_param] = Const(float(ang_init))
        parameters[p_param] = Const(float(p_init))
        parameters[q_param] = Const(float(q_init))

        # Pin currents flowing into the infinite bus are network inputs.
        ir: Var = vf.add_var("ir" + pin_idx)
        ii: Var = vf.add_var("ii" + pin_idx)
        in_vars.extend((ir, ii))
        init_eqs[ir] = Const(0.0)
        init_eqs[ii] = Const(0.0)

        # Fixed terminal voltages and supplied powers are algebraic outputs.
        vr: Var = vf.add_var("vr" + pin_idx)
        vi: Var = vf.add_var("vi" + pin_idx)
        p_ph: Var = vf.add_var("P" + lower_ph, reference=p_ref)
        q_ph: Var = vf.add_var("Q" + lower_ph, reference=q_ref)

        vr_expr: Expr = v_param * sym.cos(ang_param)
        vi_expr: Expr = v_param * sym.sin(ang_param)
        p_expr: Expr = -(vr * ir + vi * ii) * s_p_expr
        q_expr: Expr = -(vr * ii - vi * ir) * s_p_expr

        algebraic_eqs.append(vr - vr_expr)
        algebraic_eqs.append(vi - vi_expr)
        algebraic_eqs.append(p_ph - p_expr)
        algebraic_eqs.append(q_ph - q_expr)

        algebraic_vars.extend((vr, vi, p_ph, q_ph))
        out_vars.extend((vr, vi, p_ph, q_ph))

        init_eqs[vr] = vr_expr
        init_eqs[vi] = vi_expr
        init_eqs[p_ph] = p_expr
        init_eqs[q_ph] = q_expr

        phase_p_vars.append(p_ph)
        phase_q_vars.append(q_ph)
        external_mapping[p_ref] = p_ph
        external_mapping[q_ref] = q_ph

    # Total three-phase active and reactive power supplied by the infinite bus.
    p_total: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    q_total: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)
    p_sum_expr: Expr = phase_p_vars[0] + phase_p_vars[1] + phase_p_vars[2]
    q_sum_expr: Expr = phase_q_vars[0] + phase_q_vars[1] + phase_q_vars[2]

    algebraic_eqs.append(p_total - p_sum_expr)
    algebraic_eqs.append(q_total - q_sum_expr)
    algebraic_vars.extend((p_total, q_total))
    out_vars.extend((p_total, q_total))
    init_eqs[p_total] = p_sum_expr
    init_eqs[q_total] = q_sum_expr
    external_mapping[VarPowerFlowReferenceType.P] = p_total
    external_mapping[VarPowerFlowReferenceType.Q] = q_total

    block: Block = Block(
        algebraic_eqs=algebraic_eqs,
        algebraic_vars=algebraic_vars,
        in_vars=in_vars,
        out_vars=out_vars,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    block.name = model_name
    block.parameters = parameters
    template.block = block
    return template
