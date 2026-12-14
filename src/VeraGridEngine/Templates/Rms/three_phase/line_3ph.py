# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Line_3Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Three-phase PI-equivalent power line RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_line_3ph_template(
        vf: VarFactory,
        name: str | None = None,
        g_ser_aa: float = 0.0,
        b_ser_aa: float = -10.0,
        g_ser_ab: float = 0.0,
        b_ser_ab: float = 0.0,
        g_ser_ac: float = 0.0,
        b_ser_ac: float = 0.0,
        g_ser_bb: float = 0.0,
        b_ser_bb: float = -10.0,
        g_ser_bc: float = 0.0,
        b_ser_bc: float = 0.0,
        g_ser_cc: float = 0.0,
        b_ser_cc: float = -10.0,
        b_sht_aa: float = 0.0,
        b_sht_ab: float = 0.0,
        b_sht_ac: float = 0.0,
        b_sht_bb: float = 0.0,
        b_sht_bc: float = 0.0,
        b_sht_cc: float = 0.0,
) -> RmsModelTemplate:
    """Build a three-phase PI-equivalent line using per-phase rectangular phasors.

    Reproduces ``ThreePhase.Branches.Lines.Line_3Ph`` (extending
    ``baseLine``). Series and half-shunt matrices are symmetric 3x3 complex
    admittances. Base-class parameters ``S`` and ``f`` are unused in the
    per-unit equations, and Modelica ``zero`` in ``Y_sht`` is exact zero.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param g_ser_aa: Element (1,1) of series conductance matrix in p.u.
    :param b_ser_aa: Element (1,1) of series susceptance matrix in p.u.
    :param g_ser_ab: Element (1,2) of series conductance matrix in p.u.
    :param b_ser_ab: Element (1,2) of series susceptance matrix in p.u.
    :param g_ser_ac: Element (1,3) of series conductance matrix in p.u.
    :param b_ser_ac: Element (1,3) of series susceptance matrix in p.u.
    :param g_ser_bb: Element (2,2) of series conductance matrix in p.u.
    :param b_ser_bb: Element (2,2) of series susceptance matrix in p.u.
    :param g_ser_bc: Element (2,3) of series conductance matrix in p.u.
    :param b_ser_bc: Element (2,3) of series susceptance matrix in p.u.
    :param g_ser_cc: Element (3,3) of series conductance matrix in p.u.
    :param b_ser_cc: Element (3,3) of series susceptance matrix in p.u.
    :param b_sht_aa: Element (1,1) of shunt half susceptance matrix in p.u.
    :param b_sht_ab: Element (1,2) of shunt half susceptance matrix in p.u.
    :param b_sht_ac: Element (1,3) of shunt half susceptance matrix in p.u.
    :param b_sht_bb: Element (2,2) of shunt half susceptance matrix in p.u.
    :param b_sht_bc: Element (2,3) of shunt half susceptance matrix in p.u.
    :param b_sht_cc: Element (3,3) of shunt half susceptance matrix in p.u.
    :return: Three-phase PI-equivalent line RMS template.
    :raises ValueError: Nonfinite admittance parameter.
    """
    values: tuple[float, ...] = (
        g_ser_aa, b_ser_aa, g_ser_ab, b_ser_ab, g_ser_ac, b_ser_ac,
        g_ser_bb, b_ser_bb, g_ser_bc, b_ser_bc, g_ser_cc, b_ser_cc,
        b_sht_aa, b_sht_ab, b_sht_ac, b_sht_bb, b_sht_bc, b_sht_cc,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError("Line_3Ph admittance parameters must be finite")
    else:
        pass

    inst_name: str = "Line_3Ph" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=inst_name)
    template.tpe = DeviceType.LineDevice

    # Per-phase terminal rectangular voltages (Ain, Bin, Cin, Aout, Bout, Cout).
    vr_in_a: Var = vf.add_var(f"URf_A_{inst_name}", reference=VarPowerFlowReferenceType.URf_A)
    vi_in_a: Var = vf.add_var(f"UIf_A_{inst_name}", reference=VarPowerFlowReferenceType.UIf_A)
    vr_in_b: Var = vf.add_var(f"URf_B_{inst_name}", reference=VarPowerFlowReferenceType.URf_B)
    vi_in_b: Var = vf.add_var(f"UIf_B_{inst_name}", reference=VarPowerFlowReferenceType.UIf_B)
    vr_in_c: Var = vf.add_var(f"URf_C_{inst_name}", reference=VarPowerFlowReferenceType.URf_C)
    vi_in_c: Var = vf.add_var(f"UIf_C_{inst_name}", reference=VarPowerFlowReferenceType.UIf_C)
    vr_out_a: Var = vf.add_var(f"URt_A_{inst_name}", reference=VarPowerFlowReferenceType.URt_A)
    vi_out_a: Var = vf.add_var(f"UIt_A_{inst_name}", reference=VarPowerFlowReferenceType.UIt_A)
    vr_out_b: Var = vf.add_var(f"URt_B_{inst_name}", reference=VarPowerFlowReferenceType.URt_B)
    vi_out_b: Var = vf.add_var(f"UIt_B_{inst_name}", reference=VarPowerFlowReferenceType.UIt_B)
    vr_out_c: Var = vf.add_var(f"URt_C_{inst_name}", reference=VarPowerFlowReferenceType.URt_C)
    vi_out_c: Var = vf.add_var(f"UIt_C_{inst_name}", reference=VarPowerFlowReferenceType.UIt_C)

    # Per-phase terminal rectangular currents flowing into the line.
    ir_in_a: Var = vf.add_var(f"Irf_A_{inst_name}")
    ii_in_a: Var = vf.add_var(f"Iif_A_{inst_name}")
    ir_in_b: Var = vf.add_var(f"Irf_B_{inst_name}")
    ii_in_b: Var = vf.add_var(f"Iif_B_{inst_name}")
    ir_in_c: Var = vf.add_var(f"Irf_C_{inst_name}")
    ii_in_c: Var = vf.add_var(f"Iif_C_{inst_name}")
    ir_out_a: Var = vf.add_var(f"Irt_A_{inst_name}")
    ii_out_a: Var = vf.add_var(f"Iit_A_{inst_name}")
    ir_out_b: Var = vf.add_var(f"Irt_B_{inst_name}")
    ii_out_b: Var = vf.add_var(f"Iit_B_{inst_name}")
    ir_out_c: Var = vf.add_var(f"Irt_C_{inst_name}")
    ii_out_c: Var = vf.add_var(f"Iit_C_{inst_name}")

    # Declare symbolic 3x3 admittance matrix parameters.
    p_g_aa: Var = vf.add_var(f"Gseraa_{inst_name}")
    p_b_aa: Var = vf.add_var(f"Bseraa_{inst_name}")
    p_g_ab: Var = vf.add_var(f"Gserab_{inst_name}")
    p_b_ab: Var = vf.add_var(f"Bserab_{inst_name}")
    p_g_ac: Var = vf.add_var(f"Gserac_{inst_name}")
    p_b_ac: Var = vf.add_var(f"Bserac_{inst_name}")
    p_g_bb: Var = vf.add_var(f"Gserbb_{inst_name}")
    p_b_bb: Var = vf.add_var(f"Bserbb_{inst_name}")
    p_g_bc: Var = vf.add_var(f"Gserbc_{inst_name}")
    p_b_bc: Var = vf.add_var(f"Bserbc_{inst_name}")
    p_g_cc: Var = vf.add_var(f"Gsercc_{inst_name}")
    p_b_cc: Var = vf.add_var(f"Bsercc_{inst_name}")
    p_bs_aa: Var = vf.add_var(f"Bshtaa_{inst_name}")
    p_bs_ab: Var = vf.add_var(f"Bshtab_{inst_name}")
    p_bs_ac: Var = vf.add_var(f"Bshtac_{inst_name}")
    p_bs_bb: Var = vf.add_var(f"Bshtbb_{inst_name}")
    p_bs_bc: Var = vf.add_var(f"Bshtbc_{inst_name}")
    p_bs_cc: Var = vf.add_var(f"Bshtcc_{inst_name}")

    parameters: dict[Var, Const] = dict()
    parameters[p_g_aa] = vf.add_const(g_ser_aa)
    parameters[p_b_aa] = vf.add_const(b_ser_aa)
    parameters[p_g_ab] = vf.add_const(g_ser_ab)
    parameters[p_b_ab] = vf.add_const(b_ser_ab)
    parameters[p_g_ac] = vf.add_const(g_ser_ac)
    parameters[p_b_ac] = vf.add_const(b_ser_ac)
    parameters[p_g_bb] = vf.add_const(g_ser_bb)
    parameters[p_b_bb] = vf.add_const(b_ser_bb)
    parameters[p_g_bc] = vf.add_const(g_ser_bc)
    parameters[p_b_bc] = vf.add_const(b_ser_bc)
    parameters[p_g_cc] = vf.add_const(g_ser_cc)
    parameters[p_b_cc] = vf.add_const(b_ser_cc)
    parameters[p_bs_aa] = vf.add_const(b_sht_aa)
    parameters[p_bs_ab] = vf.add_const(b_sht_ab)
    parameters[p_bs_ac] = vf.add_const(b_sht_ac)
    parameters[p_bs_bb] = vf.add_const(b_sht_bb)
    parameters[p_bs_bc] = vf.add_const(b_sht_bc)
    parameters[p_bs_cc] = vf.add_const(b_sht_cc)

    # Assemble 3x3 symmetric admittance blocks for the PI equations:
    # Iin = (Y_ser + Y_sht)*Vin - Y_ser*Vout, Iout = -Y_ser*Vin + (Y_ser + Y_sht)*Vout.
    g_mat: list[list[Var]] = list((
        list((p_g_aa, p_g_ab, p_g_ac)),
        list((p_g_ab, p_g_bb, p_g_bc)),
        list((p_g_ac, p_g_bc, p_g_cc)),
    ))
    b_mat: list[list[Var]] = list((
        list((p_b_aa, p_b_ab, p_b_ac)),
        list((p_b_ab, p_b_bb, p_b_bc)),
        list((p_b_ac, p_b_bc, p_b_cc)),
    ))
    bs_mat: list[list[Var]] = list((
        list((p_bs_aa, p_bs_ab, p_bs_ac)),
        list((p_bs_ab, p_bs_bb, p_bs_bc)),
        list((p_bs_ac, p_bs_bc, p_bs_cc)),
    ))
    v_in: list[tuple[Var, Var]] = list((
        (vr_in_a, vi_in_a),
        (vr_in_b, vi_in_b),
        (vr_in_c, vi_in_c),
    ))
    v_out: list[tuple[Var, Var]] = list((
        (vr_out_a, vi_out_a),
        (vr_out_b, vi_out_b),
        (vr_out_c, vi_out_c),
    ))
    i_in: list[tuple[Var, Var]] = list((
        (ir_in_a, ii_in_a),
        (ir_in_b, ii_in_b),
        (ir_in_c, ii_in_c),
    ))
    i_out: list[tuple[Var, Var]] = list((
        (ir_out_a, ii_out_a),
        (ir_out_b, ii_out_b),
        (ir_out_c, ii_out_c),
    ))

    alg_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()

    # Seed balanced three-phase terminal voltages (0, -120, +120 deg).
    sin_120: float = math.sqrt(3.0) * 0.5
    init_eqs[vr_in_a] = Const(1.0)
    init_eqs[vi_in_a] = Const(0.0)
    init_eqs[vr_in_b] = Const(-0.5)
    init_eqs[vi_in_b] = Const(-sin_120)
    init_eqs[vr_in_c] = Const(-0.5)
    init_eqs[vi_in_c] = Const(sin_120)
    init_eqs[vr_out_a] = Const(1.0)
    init_eqs[vi_out_a] = Const(0.0)
    init_eqs[vr_out_b] = Const(-0.5)
    init_eqs[vi_out_b] = Const(-sin_120)
    init_eqs[vr_out_c] = Const(-0.5)
    init_eqs[vi_out_c] = Const(sin_120)

    for p_idx in range(3):
        in_re: Expr = Const(0.0)
        in_im: Expr = Const(0.0)
        out_re: Expr = Const(0.0)
        out_im: Expr = Const(0.0)
        for q_idx in range(3):
            g_pq: Var = g_mat[p_idx][q_idx]
            b_pq: Var = b_mat[p_idx][q_idx]
            b_self_pq: Expr = b_pq + bs_mat[p_idx][q_idx]
            vr_in_q: Var = v_in[q_idx][0]
            vi_in_q: Var = v_in[q_idx][1]
            vr_out_q: Var = v_out[q_idx][0]
            vi_out_q: Var = v_out[q_idx][1]

            in_re = in_re + g_pq * vr_in_q - b_self_pq * vi_in_q - g_pq * vr_out_q + b_pq * vi_out_q
            in_im = in_im + b_self_pq * vr_in_q + g_pq * vi_in_q - b_pq * vr_out_q - g_pq * vi_out_q
            out_re = out_re - g_pq * vr_in_q + b_pq * vi_in_q + g_pq * vr_out_q - b_self_pq * vi_out_q
            out_im = out_im - b_pq * vr_in_q - g_pq * vi_in_q + b_self_pq * vr_out_q + g_pq * vi_out_q

        alg_eqs.append(i_in[p_idx][0] - in_re)
        alg_eqs.append(i_in[p_idx][1] - in_im)
        alg_eqs.append(i_out[p_idx][0] - out_re)
        alg_eqs.append(i_out[p_idx][1] - out_im)
        init_eqs[i_in[p_idx][0]] = in_re
        init_eqs[i_in[p_idx][1]] = in_im
        init_eqs[i_out[p_idx][0]] = out_re
        init_eqs[i_out[p_idx][1]] = out_im

    in_vars: list[Var] = list((
        vr_in_a, vi_in_a, vr_in_b, vi_in_b, vr_in_c, vi_in_c,
        vr_out_a, vi_out_a, vr_out_b, vi_out_b, vr_out_c, vi_out_c,
    ))
    out_vars: list[Var] = list((
        ir_in_a, ii_in_a, ir_in_b, ii_in_b, ir_in_c, ii_in_c,
        ir_out_a, ii_out_a, ir_out_b, ii_out_b, ir_out_c, ii_out_c,
    ))

    ext_map: dict[VarPowerFlowReferenceType, Var] = dict()
    ext_map[VarPowerFlowReferenceType.URf_A] = vr_in_a
    ext_map[VarPowerFlowReferenceType.UIf_A] = vi_in_a
    ext_map[VarPowerFlowReferenceType.URf_B] = vr_in_b
    ext_map[VarPowerFlowReferenceType.UIf_B] = vi_in_b
    ext_map[VarPowerFlowReferenceType.URf_C] = vr_in_c
    ext_map[VarPowerFlowReferenceType.UIf_C] = vi_in_c
    ext_map[VarPowerFlowReferenceType.URt_A] = vr_out_a
    ext_map[VarPowerFlowReferenceType.UIt_A] = vi_out_a
    ext_map[VarPowerFlowReferenceType.URt_B] = vr_out_b
    ext_map[VarPowerFlowReferenceType.UIt_B] = vi_out_b
    ext_map[VarPowerFlowReferenceType.URt_C] = vr_out_c
    ext_map[VarPowerFlowReferenceType.UIt_C] = vi_out_c

    block: Block = Block(
        name=inst_name,
        in_vars=in_vars,
        out_vars=out_vars,
        algebraic_vars=list(out_vars),
        algebraic_eqs=alg_eqs,
        parameters=parameters,
        init_eqs=init_eqs,
        external_mapping=ext_map,
    )
    template.block = block
    template.comment = "OpenIPSL Line_3Ph three-phase PI-equivalent RMS model"
    return template
