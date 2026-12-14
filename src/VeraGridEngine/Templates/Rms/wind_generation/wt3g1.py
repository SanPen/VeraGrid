# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.WT3G.WT3G1, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Wind.PSSE.WT3G.WT3G1 Type 3 wind generator/converter model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.synchronous_machines.genrou_exc_gov_rms_template import anti_windup_state_derivative
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def build_wt3g1_template(
        vf: VarFactory,
        name: str | None = None,
        X_eq: float = 0.8,
        K_pll: float = 30.0,
        K_ipll: float = 10.0,
        P_llmax: float = 0.1,
        P_rated: float = 100.0,
        M_b: float = 100.0,
        S_b: float = 100.0,
        fn: float = 60.0,
        P_0: float = 50.0,
        Q_0: float = 0.0,
        v_0: float = 1.0,
        angle_0: float = 0.0,
) -> RmsModelTemplate:
    """Build the ``Wind.PSSE.WT3G.WT3G1`` Type 3 wind generator template.

    Models the doubly-fed induction generator (DFIG) equivalent current-source
    converter interface with 0.02 s lags on active current command ``Ipcmd``
    and reactive voltage command ``Eqcmd``, plus a two-integrator phase-locked
    loop (PLL) tracking the terminal voltage angle.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param X_eq: Equivalent reactance for current injection in p.u.
    :param K_pll: PLL proportional/first integrator gain in p.u.
    :param K_ipll: PLL second integrator gain.
    :param P_llmax: PLL frequency-deviation limit in p.u.
    :param P_rated: Turbine rating in MW (retained for parameter parity).
    :param M_b: Machine base apparent power in MVA.
    :param S_b: System base apparent power in MVA.
    :param fn: Nominal system frequency in Hz.
    :param P_0: Default initial active power in MW.
    :param Q_0: Default initial reactive power in MVAr.
    :param v_0: Default initial terminal voltage magnitude in p.u.
    :param angle_0: Default initial terminal voltage angle in rad.
    :return: Network-connected WT3G1 generator template.
    :raises ValueError: Nonfinite parameters or invalid nonpositive/negative bounds.
    """
    scalar_values: tuple[float, ...] = (
        X_eq, K_pll, K_ipll, P_llmax, P_rated, M_b, S_b, fn, P_0, Q_0, v_0, angle_0,
    )
    if not all(math.isfinite(value) for value in scalar_values):
        raise ValueError("WT3G1 parameters must be finite")
    elif X_eq == 0.0 or M_b <= 0.0 or S_b <= 0.0 or fn <= 0.0 or v_0 <= 0.0:
        raise ValueError("WT3G1 requires nonzero X_eq and positive M_b, S_b, fn, v_0")
    elif P_llmax < 0.0:
        raise ValueError("WT3G1 requires nonnegative P_llmax")
    else:
        pass

    label: str = "WT3G1" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Terminal interface variables mapped to the RMS network solver.
    vm: Var = vf.add_var("Vm_" + label, reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va_" + label, reference=VarPowerFlowReferenceType.Va)
    p_sys: Var = vf.add_var("P_sys_" + label, reference=VarPowerFlowReferenceType.P)
    q_sys: Var = vf.add_var("Q_sys_" + label, reference=VarPowerFlowReferenceType.Q)

    # Open control command inputs from the electrical controller (e.g. WT3E1).
    eqcmd_in: Var = vf.add_var("Eqcmd_" + label)
    ipcmd_in: Var = vf.add_var("Ipcmd_" + label)

    # Runtime parameters and power-flow base quantities.
    x_eq_var: Var = vf.add_var("X_eq_" + label)
    k_pll_var: Var = vf.add_var("K_pll_" + label)
    k_ipll_var: Var = vf.add_var("K_ipll_" + label)
    p_llmax_var: Var = vf.add_var("P_llmax_" + label)
    p_rated_var: Var = vf.add_var("P_rated_" + label)
    m_b_var: Var = vf.add_var("M_b_" + label)
    s_b_var: Var = vf.add_var("S_b_" + label)
    fn_var: Var = vf.add_var("fn_" + label)
    p0_param: Var = vf.add_var("P_0_" + label)
    q0_param: Var = vf.add_var("Q_0_" + label)
    v0_param: Var = vf.add_var("v_0_" + label)
    ang0_param: Var = vf.add_var("angle_0_" + label)

    event_dict: dict[Var, Expr] = dict((
        (x_eq_var, vf.add_const(X_eq)),
        (k_pll_var, vf.add_const(K_pll)),
        (k_ipll_var, vf.add_const(K_ipll)),
        (p_llmax_var, vf.add_const(P_llmax)),
        (p_rated_var, vf.add_const(P_rated)),
        (p0_param, vf.add_const(P_0)),
        (q0_param, vf.add_const(Q_0)),
        (v0_param, vf.add_const(v_0)),
        (ang0_param, vf.add_const(angle_0)),
    ))
    parameters: dict[Var, Expr] = dict((
        (m_b_var, vf.add_const(M_b)),
        (s_b_var, vf.add_const(S_b)),
        (fn_var, vf.add_const(fn)),
    ))

    # Dynamic states: converter command lags (T=0.02 s) and two-state PLL.
    eq_filt: Var = vf.add_var("Eqfilt_" + label)
    ix_var: Var = vf.add_var("Ix_" + label)
    pll_int: Var = vf.add_var("PllInt_" + label)
    delta_var: Var = vf.add_var("delta_" + label)

    # Algebraic internal and output variables.
    vr_var: Var = vf.add_var("vr_" + label)
    vi_var: Var = vf.add_var("vi_" + label)
    vt_var: Var = vf.add_var("VT_" + label)
    anglev_var: Var = vf.add_var("anglev_" + label)
    vx_var: Var = vf.add_var("VX_" + label)
    vy_var: Var = vf.add_var("VY_" + label)
    iy_var: Var = vf.add_var("Iy_" + label)
    is_re_var: Var = vf.add_var("Is_re_" + label)
    is_im_var: Var = vf.add_var("Is_im_" + label)
    p_ir_var: Var = vf.add_var("p_ir_" + label)
    p_ii_var: Var = vf.add_var("p_ii_" + label)
    iterm_var: Var = vf.add_var("Iterm_" + label)
    p_mach_var: Var = vf.add_var("P_" + label)
    q_mach_var: Var = vf.add_var("Q_" + label)
    ipcmd0_var: Var = vf.add_var("ipcmd0_" + label)
    eqcmd0_var: Var = vf.add_var("eqcmd0_" + label)

    wbase_expr: Expr = Const(2.0 * math.pi) * fn_var
    cob_expr: Expr = m_b_var / s_b_var

    # Terminal voltage transformation and PLL d-q projection.
    vr_expr: Expr = vm * sym.cos(va)
    vi_expr: Expr = vm * sym.sin(va)
    vt_expr: Expr = sym.sqrt(vr_var * vr_var + vi_var * vi_var)
    anglev_expr: Expr = sym.atan2(vi_var, vr_var)
    vx_expr: Expr = sym.cos(delta_var) * vr_var + sym.sin(delta_var) * vi_var
    vy_expr: Expr = -sym.sin(delta_var) * vr_var + sym.cos(delta_var) * vi_var

    # Converter reactive current Iy from filtered Eqcmd and inverse Park transform to Is.
    iy_expr: Expr = -eq_filt / x_eq_var
    is_re_expr: Expr = -(sym.cos(delta_var) * ix_var - sym.sin(delta_var) * iy_var)
    is_im_expr: Expr = -(sym.sin(delta_var) * ix_var + sym.cos(delta_var) * iy_var)

    # Pin current (load convention in ) and machine/system powers (generation positive).
    p_ir_expr: Expr = cob_expr * (is_re_var + vi_var / x_eq_var)
    p_ii_expr: Expr = cob_expr * (is_im_var - vr_var / x_eq_var)
    iterm_expr: Expr = sym.sqrt(p_ir_var * p_ir_var + p_ii_var * p_ii_var)
    p_mach_expr: Expr = -(vr_var * p_ir_var + vi_var * p_ii_var) / cob_expr
    q_mach_expr: Expr = -(vi_var * p_ir_var - vr_var * p_ii_var) / cob_expr

    # PLL dynamics: proportional path plus anti-windup integral path, saturated to [-P_llmax, P_llmax].
    pll_prop: Expr = (k_pll_var / wbase_expr) * vy_var
    pll_int_deriv: Expr = anti_windup_state_derivative(
        pll_int, k_ipll_var * pll_prop, -p_llmax_var, p_llmax_var,
    )
    pll_omega_dev: Expr = sym.hard_sat(pll_int + pll_prop, -p_llmax_var, p_llmax_var)

    # Initial command outputs computed from initial power flow P_sys, Q_sys, Vm, Va.
    p0_pu_expr: Expr = p_sys / cob_expr
    q0_pu_expr: Expr = q_sys / cob_expr
    v_sq_expr: Expr = vr_var * vr_var + vi_var * vi_var
    ir0_init: Expr = (p0_pu_expr * vr_var + q0_pu_expr * vi_var) / v_sq_expr
    ii0_init: Expr = (p0_pu_expr * vi_var - q0_pu_expr * vr_var) / v_sq_expr
    isr0_init: Expr = ir0_init + vi_var / x_eq_var
    isi0_init: Expr = ii0_init - vr_var / x_eq_var
    ix0_init: Expr = isr0_init * sym.cos(-va) - isi0_init * sym.sin(-va)
    iy0_init: Expr = isr0_init * sym.sin(-va) + isi0_init * sym.cos(-va)
    eqcmd0_init: Expr = -iy0_init * x_eq_var
    ipcmd0_init: Expr = ix0_init

    state_vars: list[Var] = list((eq_filt, ix_var, pll_int, delta_var))
    diff_vars: list[Var] = list((
        vf.add_diff_var("d_" + eq_filt.name, base_var=eq_filt),
        vf.add_diff_var("d_" + ix_var.name, base_var=ix_var),
        vf.add_diff_var("d_" + pll_int.name, base_var=pll_int),
        vf.add_diff_var("d_" + delta_var.name, base_var=delta_var),
    ))
    state_eqs: list[Expr] = list((
        (eqcmd_in - eq_filt) / Const(0.02),
        (ipcmd_in - ix_var) / Const(0.02),
        pll_int_deriv,
        wbase_expr * pll_omega_dev,
    ))

    algebraic_vars: list[Var] = list((
        vr_var, vi_var, vt_var, anglev_var, vx_var, vy_var,
        iy_var, is_re_var, is_im_var, p_ir_var, p_ii_var,
        iterm_var, p_mach_var, q_mach_var, p_sys, q_sys,
        ipcmd0_var, eqcmd0_var,
    ))
    algebraic_eqs: list[Expr] = list((
        vr_var - vr_expr,
        vi_var - vi_expr,
        vt_var - vt_expr,
        anglev_var - anglev_expr,
        vx_var - vx_expr,
        vy_var - vy_expr,
        iy_var - iy_expr,
        is_re_var - is_re_expr,
        is_im_var - is_im_expr,
        p_ir_var - p_ir_expr,
        p_ii_var - p_ii_expr,
        iterm_var - iterm_expr,
        p_mach_var - p_mach_expr,
        q_mach_var - q_mach_expr,
        p_sys - cob_expr * p_mach_var,
        q_sys - cob_expr * q_mach_var,
        ipcmd0_var - ipcmd0_init,
        eqcmd0_var - eqcmd0_init,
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
        (delta_var, va),
        (pll_int, Const(0.0)),
        (vx_var, vx_expr),
        (vy_var, vy_expr),
        (ix_var, ix0_init),
        (iy_var, iy0_init),
        (eq_filt, eqcmd0_init),
        (eqcmd_in, eqcmd0_init),
        (ipcmd_in, ipcmd0_init),
        (ipcmd0_var, ipcmd0_init),
        (eqcmd0_var, eqcmd0_init),
        (is_re_var, is_re_expr),
        (is_im_var, is_im_expr),
        (p_ir_var, p_ir_expr),
        (p_ii_var, p_ii_expr),
        (iterm_var, iterm_expr),
        (p_mach_var, p_mach_expr),
        (q_mach_var, q_mach_expr),
    ))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
        (VarPowerFlowReferenceType.P, p_sys),
        (VarPowerFlowReferenceType.Q, q_sys),
    ))
    api_obj_mapping: dict[ParamPowerFlowReferenceType, Var] = dict((
        (ParamPowerFlowReferenceType.generator_snom_mva, m_b_var),
        (ParamPowerFlowReferenceType.Sbase, s_b_var),
        (ParamPowerFlowReferenceType.freq, fn_var),
    ))

    template.block = Block(
        state_vars=state_vars,
        diff_vars=diff_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vm, va, eqcmd_in, ipcmd_in)),
        out_vars=list((
            p_sys, q_sys, p_mach_var, q_mach_var, vt_var,
            iterm_var, ix_var, iy_var, delta_var, ipcmd0_var, eqcmd0_var,
        )),
        init_eqs=init_eqs,
        parameters=parameters,
        event_dict=event_dict,
        external_mapping=external_mapping,
        api_obj_mapping=api_obj_mapping,
        name=label,
    )
    template.comment = "OpenIPSL Wind.PSSE.WT3G.WT3G1 Type 3 wind generator/converter model"
    return template
