# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TwoWindingTransformer, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT TwoWindingTransformer RMS template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var, cos, sin
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_two_winding_transformer_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    V_b: float = 40e3,
    Sn: float = 100e6,
    Vn: float = 40e3,
    rT: float = 0.01,
    xT: float = 0.1,
    m: float = 1.0,
) -> RmsModelTemplate:
    """Build the PSAT two-winding transformer RMS template.

    Models a two-winding transformer with series impedance (without iron losses)
    and a fixed off-nominal tap ratio on the primary side.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param S_b: System base apparent power in VA.
    :param V_b: Sending-end bus base voltage in V.
    :param Sn: Transformer rated apparent power in VA.
    :param Vn: Transformer rated voltage in V.
    :param rT: Transformer resistance in p.u. on transformer base.
    :param xT: Transformer reactance in p.u. on transformer base.
    :param m: Fixed off-nominal tap ratio.
    :return: RMS template for a two-winding transformer.
    :raises ValueError: If parameters are non-finite, bases/ratings are non-positive, tap is zero, or impedance is zero.
    """
    values: tuple[float, ...] = (S_b, V_b, Sn, Vn, rT, xT, m)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("TwoWindingTransformer parameters must be finite")
    elif S_b <= 0.0 or V_b <= 0.0 or Sn <= 0.0 or Vn <= 0.0:
        raise ValueError("TwoWindingTransformer base and rated power/voltage must be positive")
    elif m == 0.0:
        raise ValueError("TwoWindingTransformer tap ratio m must be non-zero")
    elif rT * rT + xT * xT == 0.0:
        raise ValueError("TwoWindingTransformer impedance must be non-zero")
    else:
        pass

    templ_name: str = "TwoWindingTransformer" if name is None else name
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

    # Symbolic parameters matching TwoWindingTransformer.
    s_b_var: Var = vf.add_var("S_b")
    v_b_var: Var = vf.add_var("V_b")
    sn_var: Var = vf.add_var("Sn")
    vn_var: Var = vf.add_var("Vn")
    rt_var: Var = vf.add_var("rT")
    xt_var: Var = vf.add_var("xT")
    m_var: Var = vf.add_var("m")

    # Convert transformer-base impedance to system-base per-unit impedance.
    zn_expr: Expr = (vn_var * vn_var) / sn_var
    zb_expr: Expr = (v_b_var * v_b_var) / s_b_var
    r_expr: Expr = rt_var * zn_expr / zb_expr
    x_expr: Expr = xt_var * zn_expr / zb_expr

    # Convert polar bus voltages to rectangular coordinates for current equations.
    p_vr: Expr = vmf * cos(vaf)
    p_vi: Expr = vmf * sin(vaf)
    n_vr: Expr = vmt * cos(vat)
    n_vi: Expr = vmt * sin(vat)

    # Equivalent admittance for explicit initialization of terminal currents.
    z2_expr: Expr = r_expr * r_expr + x_expr * x_expr
    g_expr: Expr = r_expr / z2_expr
    b_expr: Expr = -x_expr / z2_expr

    dv_p_r: Expr = p_vr / (m_var * m_var) - n_vr / m_var
    dv_p_i: Expr = p_vi / (m_var * m_var) - n_vi / m_var
    dv_n_r: Expr = n_vr - p_vr / m_var
    dv_n_i: Expr = n_vi - p_vi / m_var

    p_ir_init: Expr = g_expr * dv_p_r - b_expr * dv_p_i
    p_ii_init: Expr = b_expr * dv_p_r + g_expr * dv_p_i
    n_ir_init: Expr = g_expr * dv_n_r - b_expr * dv_n_i
    n_ii_init: Expr = b_expr * dv_n_r + g_expr * dv_n_i

    block: Block = Block(
        algebraic_vars=[p_ir, p_ii, n_ir, n_ii, pf, qf, pt, qt],
        algebraic_eqs=[
            r_expr * p_ir - x_expr * p_ii - dv_p_r,
            r_expr * p_ii + x_expr * p_ir - dv_p_i,
            r_expr * n_ir - x_expr * n_ii - dv_n_r,
            x_expr * n_ir + r_expr * n_ii - dv_n_i,
            pf - (p_vr * p_ir + p_vi * p_ii),
            qf - (p_vi * p_ir - p_vr * p_ii),
            pt - (n_vr * n_ir + n_vi * n_ii),
            qt - (n_vi * n_ir - n_vr * n_ii),
        ],
        in_vars=[vmf, vaf, vmt, vat],
        out_vars=[pf, qf, pt, qt],
        init_eqs={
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
        v_b_var: vf.add_const(V_b),
        sn_var: vf.add_const(Sn),
        vn_var: vf.add_const(Vn),
        rt_var: vf.add_const(rT),
        xt_var: vf.add_const(xT),
        m_var: vf.add_const(m),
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
