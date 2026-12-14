# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.WT4G.WT4G1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Wind.PSSE.WT4G.WT4G1 Type 4 wind generator/converter model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.wind_generation.wt4_hvrcl import build_wt4_hvrcl_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4_lvacl import build_wt4_lvacl_template
from VeraGridEngine.Templates.Rms.wind_generation.wt4_lvpl import build_wt4_lvpl_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def _merge_subblock(target: Block, sub: Block) -> None:
    """Merge a flattened sub-block's equations, variables, and init rules into target.

    :param target: Parent block receiving the sub-block equations.
    :param sub: Sub-block whose inputs have already been substituted.
    :return: None.
    """
    target.state_vars.extend(sub.state_vars)
    target.diff_vars.extend(sub.diff_vars)
    target.state_eqs.extend(sub.state_eqs)
    target.algebraic_vars.extend(sub.algebraic_vars)
    target.algebraic_eqs.extend(sub.algebraic_eqs)
    target.event_dict.update(sub.event_dict)
    target.parameters.update(sub.parameters)
    target.init_eqs.update(sub.init_eqs)


def build_wt4g1_template(
        vf: VarFactory,
        name: str | None = None,
        M_b: float = 100.0,
        T_IQCmd: float = 0.02,
        T_IPCmd: float = 0.02,
        V_LVPL1: float = 0.4,
        V_LVPL2: float = 0.9,
        G_LVPL: float = 1.11,
        V_HVRCR: float = 1.2,
        CUR_HVRCR: float = 2.0,
        RIp_LVPL: float = 2.0,
        T_LVPL: float = 0.02,
        S_b: float = 100.0,
        P_0: float = 50.0,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
) -> RmsModelTemplate:
    """Build the ``Wind.PSSE.WT4G.WT4G1`` Type 4 wind generator template.

    Models the full-converter Type 4 wind generator as an equivalent current
    source aligned with the terminal voltage angle, including converter lags on
    ``I_qcmd`` and ``I_pcmd``, active current rate limiting, low-voltage power
    logic (LVPL), low-voltage active current limiting (LVACL), and high-voltage
    reactive current limiting (HVRCL).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param M_b: Machine base apparent power in MVA.
    :param T_IQCmd: Converter lag time constant for reactive current command in s.
    :param T_IPCmd: Converter integrator time constant for active current command in s.
    :param V_LVPL1: Lower LVPL voltage breakpoint in p.u.
    :param V_LVPL2: Upper LVPL voltage breakpoint in p.u.
    :param G_LVPL: LVPL ceiling gain.
    :param V_HVRCR: High-voltage reactive current limiter threshold in p.u.
    :param CUR_HVRCR: Reactive current limit applied above ``V_HVRCR`` in p.u.
    :param RIp_LVPL: Maximum upward rate of active current change in p.u./s.
    :param T_LVPL: Voltage sensor lag time constant for LVPL in s.
    :param S_b: System base apparent power in MVA.
    :param P_0: Default initial active power in MW.
    :param Q_0: Default initial reactive power in MVAr.
    :param v_0: Default initial terminal voltage magnitude in p.u.
    :param angle_0: Default initial terminal voltage angle in rad.
    :return: Network-connected WT4G1 generator template.
    :raises ValueError: Nonfinite parameters or invalid nonpositive/unordered bounds.
    """
    scalar_values: tuple[float, ...] = (
        M_b, T_IQCmd, T_IPCmd, V_LVPL1, V_LVPL2, G_LVPL,
        V_HVRCR, CUR_HVRCR, RIp_LVPL, T_LVPL, S_b, P_0, Q_0, v_0, angle_0,
    )
    if not all(math.isfinite(value) for value in scalar_values):
        raise ValueError("WT4G1 parameters must be finite")
    elif M_b <= 0.0 or S_b <= 0.0 or v_0 <= 0.0 or V_HVRCR <= 0.0:
        raise ValueError("WT4G1 requires positive M_b, S_b, v_0, and V_HVRCR")
    elif min(T_IQCmd, T_IPCmd, T_LVPL) < 0.0:
        raise ValueError("WT4G1 time constants must be nonnegative")
    elif V_LVPL2 <= V_LVPL1:
        raise ValueError("WT4G1 requires V_LVPL2 > V_LVPL1")
    else:
        pass

    label: str = "WT4G1" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Terminal interface variables mapped to the RMS network solver.
    vm: Var = vf.add_var("Vm_" + label, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va_" + label, reference=VarPowerFlowReferenceType.Va)
    p_sys: Var = vf.add_var("P_sys_" + label, reference=VarPowerFlowReferenceType.P)
    q_sys: Var = vf.add_var("Q_sys_" + label, reference=VarPowerFlowReferenceType.Q)

    # Open control command inputs from the electrical controller (e.g. WT4E1).
    i_qcmd_in: Var = vf.add_var("I_qcmd_" + label)
    i_pcmd_in: Var = vf.add_var("I_pcmd_" + label)

    # Runtime parameters and power-flow base quantities.
    m_b_var: Var = vf.add_var("M_b_" + label)
    t_iqcmd_var: Var = vf.add_var("T_IQCmd_" + label)
    t_ipcmd_var: Var = vf.add_var("T_IPCmd_" + label)
    rip_lvpl_var: Var = vf.add_var("RIp_LVPL_" + label)
    t_lvpl_var: Var = vf.add_var("T_LVPL_" + label)
    s_b_var: Var = vf.add_var("S_b_" + label)
    p0_param: Var = vf.add_var("P_0_" + label)
    q0_param: Var = vf.add_var("Q_0_" + label)
    v0_param: Var = vf.add_var("v_0_" + label)
    ang0_param: Var = vf.add_var("angle_0_" + label)

    event_dict: dict[Var, Expr] = dict((
        (t_iqcmd_var, vf.add_const(T_IQCmd)),
        (t_ipcmd_var, vf.add_const(T_IPCmd)),
        (rip_lvpl_var, vf.add_const(RIp_LVPL)),
        (t_lvpl_var, vf.add_const(T_LVPL)),
        (p0_param, vf.add_const(P_0)),
        (q0_param, vf.add_const(Q_0)),
        (v0_param, vf.add_const(v_0)),
        (ang0_param, vf.add_const(angle_0)),
    ))
    parameters: dict[Var, Expr] = dict((
        (m_b_var, vf.add_const(M_b)),
        (s_b_var, vf.add_const(S_b)),
    ))

    # Algebraic terminal and network interface variables.
    vr_var: Var = vf.add_var("vr_" + label)
    vi_var: Var = vf.add_var("vi_" + label)
    vt_var: Var = vf.add_var("VT_" + label)
    anglev_var: Var = vf.add_var("anglev_" + label)
    delta_var: Var = vf.add_var("delta_" + label)
    ip_lvpl_var: Var = vf.add_var("Ip_LVPL_" + label)
    is_re_var: Var = vf.add_var("Is_re_" + label)
    is_im_var: Var = vf.add_var("Is_im_" + label)
    p_ir_var: Var = vf.add_var("p_ir_" + label)
    p_ii_var: Var = vf.add_var("p_ii_" + label)
    p_mach_var: Var = vf.add_var("P_" + label)
    q_mach_var: Var = vf.add_var("Q_" + label)
    i_pcmd0_var: Var = vf.add_var("I_pcmd0_" + label)
    i_qcmd0_var: Var = vf.add_var("I_qcmd0_" + label)

    cob_expr: Expr = m_b_var / s_b_var

    # Terminal voltage components and angle (delta = anglev).
    vr_expr: Expr = vm * sym.cos(va)
    vi_expr: Expr = vm * sym.sin(va)
    vt_expr: Expr = sym.sqrt(vr_var * vr_var + vi_var * vi_var)
    anglev_expr: Expr = sym.atan2(vi_var, vr_var)

    # Initial command outputs computed from initial power flow P_sys, Q_sys, Vm, Va.
    p0_pu_expr: Expr = p_sys / cob_expr
    q0_pu_expr: Expr = q_sys / cob_expr
    v_sq_expr: Expr = vr_var * vr_var + vi_var * vi_var
    ir0_init: Expr = (p0_pu_expr * vr_var + q0_pu_expr * vi_var) / v_sq_expr
    ii0_init: Expr = (p0_pu_expr * vi_var - q0_pu_expr * vr_var) / v_sq_expr
    ix0_init: Expr = ir0_init * sym.cos(-va) - ii0_init * sym.sin(-va)
    iy0_init: Expr = -(ir0_init * sym.sin(-va) + ii0_init * sym.cos(-va))

    # Dynamic states (reduced to algebraic paths when time constants are zero).
    state_vars: list[Var] = list()
    diff_vars: list[Var] = list()
    state_eqs: list[Expr] = list()
    algebraic_vars: list[Var] = list((
        vr_var, vi_var, vt_var, anglev_var, delta_var,
        ip_lvpl_var, is_re_var, is_im_var, p_ir_var, p_ii_var,
        p_mach_var, q_mach_var, p_sys, q_sys,
    ))
    algebraic_eqs: list[Expr] = list((
        vr_var - vr_expr,
        vi_var - vi_expr,
        vt_var - vt_expr,
        anglev_var - anglev_expr,
        delta_var - anglev_var,
    ))
    init_eqs: dict[Var, Expr] = dict((
        (vm, v0_param),
        (va, ang0_param),
        (p_sys, p0_param / s_b_var),
        (q_sys, q0_param / s_b_var),
        (vr_var, vr_expr),
        (vi_var, vi_expr),
        (vt_var, vt_expr),
        (anglev_var, anglev_expr),
        (delta_var, anglev_expr),
        (i_pcmd0_var, ix0_init),
        (i_qcmd0_var, iy0_init),
        (i_pcmd_in, ix0_init),
        (i_qcmd_in, iy0_init),
    ))
    # Initial command outputs are retained constants, rather than unmatched
    # algebraic unknowns, after the power-flow operating point is known.
    event_dict[i_pcmd0_var] = vf.add_const(value=None)
    event_dict[i_qcmd0_var] = vf.add_const(value=None)

    # 1. Reactive current command lag K1.
    iy_var: Var = vf.add_var("Iy_" + label)
    if T_IQCmd == 0.0:
        algebraic_vars.append(iy_var)
        algebraic_eqs.append(iy_var - i_qcmd_in)
    else:
        state_vars.append(iy_var)
        diff_vars.append(vf.add_diff_var("d_" + iy_var.name, base_var=iy_var))
        state_eqs.append((i_qcmd_in - iy_var) / t_iqcmd_var)
    init_eqs[iy_var] = iy0_init

    # 2. High-voltage reactive current limiter (HVRCL).
    hvrcl_block: Block = build_wt4_hvrcl_template(
        vf, name=label + "_HVRCL", VHVRCR=V_HVRCR, CurHVRCR=CUR_HVRCR,
    ).block
    hvrcl_inputs: list[Var] = list(hvrcl_block.in_vars)
    substitute_component_input(hvrcl_block, hvrcl_inputs[0], vt_var)
    substitute_component_input(hvrcl_block, hvrcl_inputs[1], iy_var)
    iy_l_var: Var = hvrcl_block.out_vars[0]

    # 3. Voltage sensor lag K2 and low-voltage power logic (LVPL).
    vt_lvpl_var: Var = vf.add_var("Vt_LVPL_" + label)
    if T_LVPL == 0.0:
        algebraic_vars.append(vt_lvpl_var)
        algebraic_eqs.append(vt_lvpl_var - vt_var)
    else:
        state_vars.append(vt_lvpl_var)
        diff_vars.append(vf.add_diff_var("d_" + vt_lvpl_var.name, base_var=vt_lvpl_var))
        state_eqs.append((vt_var - vt_lvpl_var) / t_lvpl_var)
    init_eqs[vt_lvpl_var] = vt_expr

    lvpl_block: Block = build_wt4_lvpl_template(
        vf, name=label + "_LVPL", VLVPL1=V_LVPL1, VLVPL2=V_LVPL2, GLVPL=G_LVPL,
    ).block
    substitute_component_input(lvpl_block, lvpl_block.in_vars[0], vt_lvpl_var)
    lvpl_out_var: Var = lvpl_block.out_vars[0]

    # 4. Active current rate limiter and integrator K, clamped above by LVPL.
    if T_IPCmd == 0.0:
        ip_lvpl_expr: Expr = sym.min(i_pcmd_in, lvpl_out_var)
    else:
        ip_int_var: Var = vf.add_var("Ip_int_" + label)
        rate_limited_err: Expr = sym.min(i_pcmd_in - ip_lvpl_var, rip_lvpl_var)
        state_vars.append(ip_int_var)
        diff_vars.append(vf.add_diff_var("d_" + ip_int_var.name, base_var=ip_int_var))
        state_eqs.append(rate_limited_err / t_ipcmd_var)
        init_eqs[ip_int_var] = ix0_init
        ip_lvpl_expr = sym.min(ip_int_var, lvpl_out_var)
    algebraic_eqs.append(ip_lvpl_var - ip_lvpl_expr)
    init_eqs[ip_lvpl_var] = ip_lvpl_expr

    # 5. Low-voltage active current limiter (LVACL).
    lvacl_block: Block = build_wt4_lvacl_template(vf, name=label + "_LVACL").block
    lvacl_inputs: list[Var] = list(lvacl_block.in_vars)
    substitute_component_input(lvacl_block, lvacl_inputs[0], vt_var)
    substitute_component_input(lvacl_block, lvacl_inputs[1], ip_lvpl_var)
    ix_l_var: Var = lvacl_block.out_vars[0]

    # Inverse Park transform from (IxL, IyL) to equivalent current source Is and pin current.
    is_re_expr: Expr = -(sym.cos(delta_var) * ix_l_var + sym.sin(delta_var) * iy_l_var)
    is_im_expr: Expr = -sym.sin(delta_var) * ix_l_var + sym.cos(delta_var) * iy_l_var
    p_ir_expr: Expr = cob_expr * is_re_var
    p_ii_expr: Expr = cob_expr * is_im_var
    p_mach_expr: Expr = -(vr_var * p_ir_var + vi_var * p_ii_var) / cob_expr
    q_mach_expr: Expr = -(vi_var * p_ir_var - vr_var * p_ii_var) / cob_expr

    algebraic_eqs.extend((
        is_re_var - is_re_expr,
        is_im_var - is_im_expr,
        p_ir_var - p_ir_expr,
        p_ii_var - p_ii_expr,
        p_mach_var - p_mach_expr,
        q_mach_var - q_mach_expr,
        p_sys - cob_expr * p_mach_var,
        q_sys - cob_expr * q_mach_var,
    ))
    init_eqs[is_re_var] = is_re_expr
    init_eqs[is_im_var] = is_im_expr
    init_eqs[p_ir_var] = p_ir_expr
    init_eqs[p_ii_var] = p_ii_expr
    init_eqs[p_mach_var] = p_mach_expr
    init_eqs[q_mach_var] = q_mach_expr

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_sys),
        (VarPowerFlowReferenceType.Q, q_sys),
    ))
    api_obj_mapping: dict[ParamPowerFlowReferenceType, Var] = dict((
        (ParamPowerFlowReferenceType.generator_snom_mva, m_b_var),
        (ParamPowerFlowReferenceType.Sbase, s_b_var),
    ))

    root: Block = Block(
        state_vars=state_vars,
        diff_vars=diff_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vm, va, i_qcmd_in, i_pcmd_in)),
        out_vars=list((
            p_sys, q_sys, p_mach_var, q_mach_var, vt_var,
            ix_l_var, iy_l_var, iy_var, i_pcmd0_var, i_qcmd0_var,
        )),
        init_eqs=init_eqs,
        parameters=parameters,
        event_dict=event_dict,
        external_mapping=external_mapping,
        api_obj_mapping=api_obj_mapping,
        name=label,
    )
    _merge_subblock(root, hvrcl_block)
    _merge_subblock(root, lvpl_block)
    _merge_subblock(root, lvacl_block)

    template.block = root
    template.comment = "OpenIPSL Wind.PSSE.WT4G.WT4G1 Type 4 wind generator/converter model"
    return template
