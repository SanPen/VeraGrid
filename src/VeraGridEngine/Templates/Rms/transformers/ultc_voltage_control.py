# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ULTC_VoltageControl, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT ULTC_VoltageControl RMS template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, cos, sin
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_ultc_voltage_control_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    Vbus1: float = 400e3,
    Vbus2: float = 100e3,
    Sn: float = 100e6,
    Vn: float = 400e3,
    rT: float = 0.01,
    xT: float = 0.2,
    v_ref: float = 1.0,
    v_0: float = 1.008959700699460,
    kT: float = 4.0,
    m0: float = 0.98,
    m_max: float = 0.98,
    m_min: float = 0.9785,
    H: float = 0.001,
    K: float = 0.10,
) -> RmsModelTemplate:
    """Build the PSAT continuous ULTC voltage control transformer RMS template.

    Models an under-load tap changer (ULTC) with continuous secondary voltage
    control and anti-windup limits on the tap ratio ``m``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param S_b: System base apparent power in VA.
    :param Vbus1: Sending-end bus nominal voltage in V.
    :param Vbus2: Receiving-end bus nominal voltage in V.
    :param Sn: Transformer rated apparent power in VA.
    :param Vn: Transformer rated primary voltage in V.
    :param rT: Transformer resistance in p.u. on transformer base.
    :param xT: Transformer reactance in p.u. on transformer base.
    :param v_ref: Reference voltage in p.u.
    :param v_0: Initial voltage magnitude of the controlled secondary bus in p.u.
    :param kT: Nominal tap ratio (V1 / V2).
    :param m0: Initial tap ratio in p.u./p.u.
    :param m_max: Maximum tap ratio in p.u./p.u.
    :param m_min: Minimum tap ratio in p.u./p.u.
    :param H: Integral deviation coefficient.
    :param K: Inverse time constant gain.
    :return: RMS template for a continuous ULTC transformer.
    :raises ValueError: If parameters are non-finite, bases/ratings/kT are non-positive, tap limits are invalid, or impedance is zero.
    """
    values: tuple[float, ...] = (
        S_b, Vbus1, Vbus2, Sn, Vn, rT, xT, v_ref, v_0, kT, m0, m_max, m_min, H, K
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError("ULTC_VoltageControl parameters must be finite")
    elif S_b <= 0.0 or Vbus1 <= 0.0 or Vbus2 <= 0.0 or Sn <= 0.0 or Vn <= 0.0 or kT <= 0.0:
        raise ValueError("ULTC_VoltageControl base, rated power/voltage, and kT must be positive")
    elif m_min <= 0.0 or m_min > m_max or m0 == 0.0:
        raise ValueError("ULTC_VoltageControl tap ratio limits must satisfy 0 < m_min <= m_max and m0 != 0")
    elif rT * rT + xT * xT == 0.0:
        raise ValueError("ULTC_VoltageControl impedance must be non-zero")
    else:
        pass

    templ_name: str = "ULTC_VoltageControl" if name is None else name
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

    # Continuous tap ratio state.
    m: Var = vf.add_var("m")

    # Symbolic parameters matching ULTC_VoltageControl.
    s_b_var: Var = vf.add_var("S_b")
    vbus1_var: Var = vf.add_var("Vbus1")
    vbus2_var: Var = vf.add_var("Vbus2")
    sn_var: Var = vf.add_var("Sn")
    vn_var: Var = vf.add_var("Vn")
    rt_var: Var = vf.add_var("rT")
    xt_var: Var = vf.add_var("xT")
    v_ref_var: Var = vf.add_var("v_ref")
    v_0_var: Var = vf.add_var("v_0")
    kt_var: Var = vf.add_var("kT")
    m0_var: Var = vf.add_var("m0")
    m_max_var: Var = vf.add_var("m_max")
    m_min_var: Var = vf.add_var("m_min")
    h_var: Var = vf.add_var("H")
    k_var: Var = vf.add_var("K")

    # Derived base conversions and scaled voltage reference per the source model
    v2_expr: Expr = vn_var / kt_var
    zn_expr: Expr = (vn_var * vn_var) / sn_var
    zb_expr: Expr = (vbus1_var * vbus1_var) / s_b_var
    r_expr: Expr = rt_var * zn_expr / zb_expr
    x_expr: Expr = xt_var * zn_expr / zb_expr
    vref_scaled: Expr = v_ref_var * (v2_expr / vbus2_var)

    # Polar to rectangular terminal voltages.
    p_vr: Expr = vmf * cos(vaf)
    p_vi: Expr = vmf * sin(vaf)
    n_vr: Expr = vmt * cos(vat)
    n_vi: Expr = vmt * sin(vat)

    # Tap-changer differential equation with conditional clamping at m_max / m_min.
    dm_unlim: Expr = -h_var * m + k_var * (vmt - vref_scaled)
    upper_clamp: Expr = sym.heaviside(m - m_max_var) * sym.heaviside(dm_unlim)
    lower_clamp: Expr = sym.heaviside(m_min_var - m) * sym.heaviside(-dm_unlim)
    clamped: Expr = sym.min(Const(1.0), upper_clamp + lower_clamp)
    dm_expr: Expr = (Const(1.0) - clamped) * dm_unlim
    m_eff: Expr = (
        upper_clamp * m_max_var
        + lower_clamp * m_min_var
        + (Const(1.0) - clamped) * m
    )

    # Explicit initialization of terminal currents at m = m0.
    z2_expr: Expr = r_expr * r_expr + x_expr * x_expr
    g_expr: Expr = r_expr / z2_expr
    b_expr: Expr = -x_expr / z2_expr

    dv_p_r_init: Expr = p_vr / (m0_var * m0_var) - n_vr / m0_var
    dv_p_i_init: Expr = p_vi / (m0_var * m0_var) - n_vi / m0_var
    dv_n_r_init: Expr = n_vr - p_vr / m0_var
    dv_n_i_init: Expr = n_vi - p_vi / m0_var

    p_ir_init: Expr = g_expr * dv_p_r_init - b_expr * dv_p_i_init
    p_ii_init: Expr = b_expr * dv_p_r_init + g_expr * dv_p_i_init
    n_ir_init: Expr = g_expr * dv_n_r_init - b_expr * dv_n_i_init
    n_ii_init: Expr = b_expr * dv_n_r_init + g_expr * dv_n_i_init

    block: Block = Block(
        state_vars=[m],
        state_eqs=[dm_expr],
        algebraic_vars=[p_ir, p_ii, n_ir, n_ii, pf, qf, pt, qt],
        algebraic_eqs=[
            r_expr * p_ir - x_expr * p_ii - (p_vr / (m_eff * m_eff) - n_vr / m_eff),
            r_expr * p_ii + x_expr * p_ir - (p_vi / (m_eff * m_eff) - n_vi / m_eff),
            r_expr * n_ir - x_expr * n_ii - (n_vr - p_vr / m_eff),
            x_expr * n_ir + r_expr * n_ii - (n_vi - p_vi / m_eff),
            pf - (p_vr * p_ir + p_vi * p_ii),
            qf - (p_vi * p_ir - p_vr * p_ii),
            pt - (n_vr * n_ir + n_vi * n_ii),
            qt - (n_vi * n_ir - n_vr * n_ii),
        ],
        in_vars=[vmf, vaf, vmt, vat],
        out_vars=[pf, qf, pt, qt],
        init_eqs={
            m: m0_var,
            p_ir: p_ir_init,
            p_ii: p_ii_init,
            n_ir: n_ir_init,
            n_ii: n_ii_init,
            pf: p_vr * p_ir_init + p_vi * p_ii_init,
            qf: p_vi * p_ir_init - p_vr * p_ii_init,
            pt: n_vr * n_ir_init + n_vi * n_ii_init,
            qt: n_vi * n_ir_init - n_vr * n_ii_init,
        },
    )

    block.parameters = {
        s_b_var: vf.add_const(S_b),
        vbus1_var: vf.add_const(Vbus1),
        vbus2_var: vf.add_const(Vbus2),
        sn_var: vf.add_const(Sn),
        vn_var: vf.add_const(Vn),
        rt_var: vf.add_const(rT),
        xt_var: vf.add_const(xT),
        v_ref_var: vf.add_const(v_ref),
        v_0_var: vf.add_const(v_0),
        kt_var: vf.add_const(kT),
        m0_var: vf.add_const(m0),
        m_max_var: vf.add_const(m_max),
        m_min_var: vf.add_const(m_min),
        h_var: vf.add_const(H),
        k_var: vf.add_const(K),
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
