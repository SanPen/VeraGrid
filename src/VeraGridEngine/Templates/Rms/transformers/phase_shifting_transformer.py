# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PhaseShiftingTransformer, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT PhaseShiftingTransformer RMS template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, cos, sin
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_phase_shifting_transformer_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    V_b: float = 40e3,
    Sn: float = 100e6,
    Vn: float = 40e3,
    rT: float = 0.01,
    xT: float = 0.1,
    m: float = 1.0,
    pref: float = 0.01,
    Kp: float = 0.5,
    Ki: float = 0.1,
    Tm: float = 0.001,
    alpha_max: float = math.pi / 2.0,
    alpha_min: float = -math.pi / 2.0,
    pmes0: float = 0.01,
    alpha0: float = 0.0,
) -> RmsModelTemplate:
    """Build the PSAT phase shifting transformer (PST) RMS template.

    Combines a two-winding transformer with a PI-controlled phase shifter on the
    secondary side that regulates active power flow ``pk`` to ``pref``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param S_b: System base apparent power in VA.
    :param V_b: Sending-end bus base voltage in V.
    :param Sn: Transformer rated apparent power in VA.
    :param Vn: Transformer rated voltage in V.
    :param rT: Transformer resistance in p.u. on transformer base.
    :param xT: Transformer reactance in p.u. on transformer base.
    :param m: Fixed off-nominal tap ratio.
    :param pref: Desired active power flow in p.u.
    :param Kp: Proportional gain of the phase controller.
    :param Ki: Integral gain of the phase controller.
    :param Tm: Active power measurement time constant in seconds.
    :param alpha_max: Maximum phase shifting angle in rad.
    :param alpha_min: Minimum phase shifting angle in rad.
    :param pmes0: Initial measured active power flow in p.u.
    :param alpha0: Initial phase shifting angle in rad.
    :return: RMS template for a phase shifting transformer.
    :raises ValueError: If parameters are non-finite, bases/ratings are non-positive, tap/impedance is zero, Tm < 0, or alpha_min > alpha_max.
    """
    values: tuple[float, ...] = (
        S_b, V_b, Sn, Vn, rT, xT, m, pref, Kp, Ki, Tm, alpha_max, alpha_min, pmes0, alpha0
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError("PhaseShiftingTransformer parameters must be finite")
    elif S_b <= 0.0 or V_b <= 0.0 or Sn <= 0.0 or Vn <= 0.0:
        raise ValueError("PhaseShiftingTransformer base and rated power/voltage must be positive")
    elif m == 0.0:
        raise ValueError("PhaseShiftingTransformer tap ratio m must be non-zero")
    elif rT * rT + xT * xT == 0.0:
        raise ValueError("PhaseShiftingTransformer impedance must be non-zero")
    elif Tm < 0.0:
        raise ValueError("PhaseShiftingTransformer measurement time constant Tm must be non-negative")
    elif alpha_min > alpha_max:
        raise ValueError("PhaseShiftingTransformer alpha_min must not exceed alpha_max")
    else:
        pass

    templ_name: str = "PhaseShiftingTransformer" if name is None else name
    templ: RmsModelTemplate = RmsModelTemplate(name=templ_name)
    templ.tpe = DeviceType.Transformer2WDevice

    # Terminal bus voltage inputs in polar form (VeraGrid RMS branch convention).
    vmf: Var = vf.add_var("Vmf", reference=VarPowerFlowReferenceType.Vmf)
    vaf: Var = vf.add_var("Vaf", reference=VarPowerFlowReferenceType.Vaf)
    vmt: Var = vf.add_var("Vmt", reference=VarPowerFlowReferenceType.Vmt)
    vat: Var = vf.add_var("Vat", reference=VarPowerFlowReferenceType.Vat)

    # Terminal power outputs into the branch (VeraGrid RMS branch convention).
    pf: Var = vf.add_var("Pf", reference=VarPowerFlowReferenceType.Pf)
    qf: Var = vf.add_var("Qf", reference=VarPowerFlowReferenceType.Qf)
    pt: Var = vf.add_var("Pt", reference=VarPowerFlowReferenceType.Pt)
    qt: Var = vf.add_var("Qt", reference=VarPowerFlowReferenceType.Qt)

    # Rectangular terminal currents (into pin p and pin n, matching ).
    p_ir: Var = vf.add_var("p_ir")
    p_ii: Var = vf.add_var("p_ii")
    n_ir: Var = vf.add_var("n_ir")
    n_ii: Var = vf.add_var("n_ii")

    # Controller states.
    pmes: Var = vf.add_var("pmes")
    alpha: Var = vf.add_var("alpha")

    # Symbolic parameters.
    s_b_var: Var = vf.add_var("S_b")
    v_b_var: Var = vf.add_var("V_b")
    sn_var: Var = vf.add_var("Sn")
    vn_var: Var = vf.add_var("Vn")
    rt_var: Var = vf.add_var("rT")
    xt_var: Var = vf.add_var("xT")
    m_var: Var = vf.add_var("m")
    pref_var: Var = vf.add_var("pref")
    kp_var: Var = vf.add_var("Kp")
    ki_var: Var = vf.add_var("Ki")
    tm_var: Var = vf.add_var("Tm")
    alpha_max_var: Var = vf.add_var("alpha_max")
    alpha_min_var: Var = vf.add_var("alpha_min")
    pmes0_var: Var = vf.add_var("pmes0")
    alpha0_var: Var = vf.add_var("alpha0")

    # Convert transformer-base impedance to system-base per-unit impedance.
    zn_expr: Expr = (vn_var * vn_var) / sn_var
    zb_expr: Expr = (v_b_var * v_b_var) / s_b_var
    r_expr: Expr = rt_var * zn_expr / zb_expr
    x_expr: Expr = xt_var * zn_expr / zb_expr

    # Polar to rectangular terminal voltages.
    p_vr: Expr = vmf * cos(vaf)
    p_vi: Expr = vmf * sin(vaf)
    n_vr: Expr = vmt * cos(vat)
    n_vi: Expr = vmt * sin(vat)

    # Active power measurement derivative and conditional clamping per PhaseShifter.
    # When Tm == 0, pmes tracks pf algebraically and its derivative contribution vanishes.
    if Tm > 0.0:
        dpmes_expr: Expr = (pf - pmes) / tm_var
    else:
        dpmes_expr = Const(0.0)

    upper_clamp: Expr = sym.heaviside(alpha - alpha_max_var) * sym.heaviside(dpmes_expr)
    lower_clamp: Expr = sym.heaviside(alpha_min_var - alpha) * sym.heaviside(-dpmes_expr)
    clamped: Expr = sym.min(Const(1.0), upper_clamp + lower_clamp)
    dalpha_expr: Expr = (Const(1.0) - clamped) * (kp_var * dpmes_expr + ki_var * (pmes - pref_var))
    alpha_eff: Expr = (
        upper_clamp * alpha_max_var
        + lower_clamp * alpha_min_var
        + (Const(1.0) - clamped) * alpha
    )

    # Shifted secondary voltage seen by the two-winding transformer's n-terminal.
    # Because phaseShifter has p.ir + n.ir = 0 and twoWindingTransformer.n connects
    # to phaseShifter.p, twoWindingTransformer.n current equals PST n-terminal current.
    mid_vr: Expr = n_vr * cos(alpha_eff) - n_vi * sin(alpha_eff)
    mid_vi: Expr = n_vr * sin(alpha_eff) + n_vi * cos(alpha_eff)

    # Initialization expressions at alpha = alpha0.
    mid_vr_init: Expr = n_vr * cos(alpha0_var) - n_vi * sin(alpha0_var)
    mid_vi_init: Expr = n_vr * sin(alpha0_var) + n_vi * cos(alpha0_var)
    z2_expr: Expr = r_expr * r_expr + x_expr * x_expr
    g_expr: Expr = r_expr / z2_expr
    b_expr: Expr = -x_expr / z2_expr

    dv_p_r_init: Expr = p_vr / (m_var * m_var) - mid_vr_init / m_var
    dv_p_i_init: Expr = p_vi / (m_var * m_var) - mid_vi_init / m_var
    dv_n_r_init: Expr = mid_vr_init - p_vr / m_var
    dv_n_i_init: Expr = mid_vi_init - p_vi / m_var

    p_ir_init: Expr = g_expr * dv_p_r_init - b_expr * dv_p_i_init
    p_ii_init: Expr = b_expr * dv_p_r_init + g_expr * dv_p_i_init
    n_ir_init: Expr = g_expr * dv_n_r_init - b_expr * dv_n_i_init
    n_ii_init: Expr = b_expr * dv_n_r_init + g_expr * dv_n_i_init

    algebraic_vars: list[Var] = list((p_ir, p_ii, n_ir, n_ii, pf, qf, pt, qt))
    algebraic_eqs: list[Expr] = list((
        r_expr * p_ir - x_expr * p_ii - (p_vr / (m_var * m_var) - mid_vr / m_var),
        r_expr * p_ii + x_expr * p_ir - (p_vi / (m_var * m_var) - mid_vi / m_var),
        r_expr * n_ir - x_expr * n_ii - (mid_vr - p_vr / m_var),
        x_expr * n_ir + r_expr * n_ii - (mid_vi - p_vi / m_var),
        pf - (p_vr * p_ir + p_vi * p_ii),
        qf - (p_vi * p_ir - p_vr * p_ii),
        pt - (n_vr * n_ir + n_vi * n_ii),
        qt - (n_vi * n_ir - n_vr * n_ii),
    ))
    state_vars: list[Var] = list((alpha,))
    state_eqs: list[Expr] = list((dalpha_expr,))
    init_eqs: dict[Var, Expr] = {
        alpha: alpha0_var,
        p_ir: p_ir_init,
        p_ii: p_ii_init,
        n_ir: n_ir_init,
        n_ii: n_ii_init,
        pf: p_vr * p_ir_init + p_vi * p_ii_init,
        qf: p_vi * p_ir_init - p_vr * p_ii_init,
        pt: n_vr * n_ir_init + n_vi * n_ii_init,
        qt: n_vi * n_ir_init - n_vr * n_ii_init,
    }

    if Tm > 0.0:
        state_vars.append(pmes)
        state_eqs.append(dpmes_expr)
        init_eqs[pmes] = pmes0_var
    else:
        algebraic_vars.append(pmes)
        algebraic_eqs.append(pmes - pf)
        init_eqs[pmes] = pmes0_var

    block: Block = Block(
        state_vars=state_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=[vmf, vaf, vmt, vat],
        out_vars=[pf, qf, pt, qt],
        init_eqs=init_eqs,
    )

    block.parameters = {
        s_b_var: vf.add_const(S_b),
        v_b_var: vf.add_const(V_b),
        sn_var: vf.add_const(Sn),
        vn_var: vf.add_const(Vn),
        rt_var: vf.add_const(rT),
        xt_var: vf.add_const(xT),
        m_var: vf.add_const(m),
        pref_var: vf.add_const(pref),
        kp_var: vf.add_const(Kp),
        ki_var: vf.add_const(Ki),
        tm_var: vf.add_const(Tm),
        alpha_max_var: vf.add_const(alpha_max),
        alpha_min_var: vf.add_const(alpha_min),
        pmes0_var: vf.add_const(pmes0),
        alpha0_var: vf.add_const(alpha0),
    }

    block.external_mapping = {
        VarPowerFlowReferenceType.Vmf: vmf,
        VarPowerFlowReferenceType.Vaf: vaf,
        VarPowerFlowReferenceType.Vmt: vmt,
        VarPowerFlowReferenceType.Vat: vat,
        VarPowerFlowReferenceType.Pf: pf,
        VarPowerFlowReferenceType.Qf: qf,
        VarPowerFlowReferenceType.Pt: pt,
        VarPowerFlowReferenceType.Qt: qt,
    }

    block.name = templ_name
    templ.block = block
    return templ
