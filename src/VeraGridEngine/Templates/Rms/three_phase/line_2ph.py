# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Line_2Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Two-phase PI-equivalent power line RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_line_2ph_template(
        vf: VarFactory,
        name: str | None = None,
        g_ser_aa: float = 0.0,
        b_ser_aa: float = -10.0,
        g_ser_ab: float = 0.0,
        b_ser_ab: float = 0.0,
        g_ser_bb: float = 0.0,
        b_ser_bb: float = -10.0,
        b_sht_aa: float = 0.0,
        b_sht_ab: float = 0.0,
        b_sht_bb: float = 0.0,
) -> RmsModelTemplate:
    """Build a two-phase PI-equivalent line using per-phase rectangular phasors.

    Reproduces ``ThreePhase.Branches.Lines.Line_2Ph`` (extending
    ``baseLine``). Series and half-shunt matrices are symmetric 2x2 complex
    admittances. Base-class parameters ``S`` and ``f`` are unused in the
    per-unit equations, and Modelica ``zero`` in ``Y_sht`` is exact zero.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param g_ser_aa: Element (1,1) of series conductance matrix in p.u.
    :param b_ser_aa: Element (1,1) of series susceptance matrix in p.u.
    :param g_ser_ab: Element (1,2) of series conductance matrix in p.u.
    :param b_ser_ab: Element (1,2) of series susceptance matrix in p.u.
    :param g_ser_bb: Element (2,2) of series conductance matrix in p.u.
    :param b_ser_bb: Element (2,2) of series susceptance matrix in p.u.
    :param b_sht_aa: Element (1,1) of shunt half susceptance matrix in p.u.
    :param b_sht_ab: Element (1,2) of shunt half susceptance matrix in p.u.
    :param b_sht_bb: Element (2,2) of shunt half susceptance matrix in p.u.
    :return: Two-phase PI-equivalent line RMS template.
    :raises ValueError: Nonfinite admittance parameter.
    """
    values: tuple[float, ...] = (
        g_ser_aa, b_ser_aa, g_ser_ab, b_ser_ab, g_ser_bb, b_ser_bb,
        b_sht_aa, b_sht_ab, b_sht_bb,
    )
    if not all(math.isfinite(val) for val in values):
        raise ValueError("Line_2Ph admittance parameters must be finite")
    else:
        pass

    inst_name: str = "Line_2Ph" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=inst_name)
    template.tpe = DeviceType.LineDevice

    # Per-phase terminal rectangular voltages (Ain, Bin, Aout, Bout).
    vr_in_a: Var = vf.add_var(f"URf_A_{inst_name}", reference=VarPowerFlowReferenceType.URf_A)
    vi_in_a: Var = vf.add_var(f"UIf_A_{inst_name}", reference=VarPowerFlowReferenceType.UIf_A)
    vr_in_b: Var = vf.add_var(f"URf_B_{inst_name}", reference=VarPowerFlowReferenceType.URf_B)
    vi_in_b: Var = vf.add_var(f"UIf_B_{inst_name}", reference=VarPowerFlowReferenceType.UIf_B)
    vr_out_a: Var = vf.add_var(f"URt_A_{inst_name}", reference=VarPowerFlowReferenceType.URt_A)
    vi_out_a: Var = vf.add_var(f"UIt_A_{inst_name}", reference=VarPowerFlowReferenceType.UIt_A)
    vr_out_b: Var = vf.add_var(f"URt_B_{inst_name}", reference=VarPowerFlowReferenceType.URt_B)
    vi_out_b: Var = vf.add_var(f"UIt_B_{inst_name}", reference=VarPowerFlowReferenceType.UIt_B)

    # Per-phase terminal rectangular currents flowing into the line.
    ir_in_a: Var = vf.add_var(f"Irf_A_{inst_name}")
    ii_in_a: Var = vf.add_var(f"Iif_A_{inst_name}")
    ir_in_b: Var = vf.add_var(f"Irf_B_{inst_name}")
    ii_in_b: Var = vf.add_var(f"Iif_B_{inst_name}")
    ir_out_a: Var = vf.add_var(f"Irt_A_{inst_name}")
    ii_out_a: Var = vf.add_var(f"Iit_A_{inst_name}")
    ir_out_b: Var = vf.add_var(f"Irt_B_{inst_name}")
    ii_out_b: Var = vf.add_var(f"Iit_B_{inst_name}")

    # Declare symbolic admittance matrix parameters.
    p_g_aa: Var = vf.add_var(f"Gseraa_{inst_name}")
    p_b_aa: Var = vf.add_var(f"Bseraa_{inst_name}")
    p_g_ab: Var = vf.add_var(f"Gserab_{inst_name}")
    p_b_ab: Var = vf.add_var(f"Bserab_{inst_name}")
    p_g_bb: Var = vf.add_var(f"Gserbb_{inst_name}")
    p_b_bb: Var = vf.add_var(f"Bserbb_{inst_name}")
    p_bs_aa: Var = vf.add_var(f"Bshtaa_{inst_name}")
    p_bs_ab: Var = vf.add_var(f"Bshtab_{inst_name}")
    p_bs_bb: Var = vf.add_var(f"Bshtbb_{inst_name}")

    parameters: dict[Var, Const] = dict()
    parameters[p_g_aa] = vf.add_const(g_ser_aa)
    parameters[p_b_aa] = vf.add_const(b_ser_aa)
    parameters[p_g_ab] = vf.add_const(g_ser_ab)
    parameters[p_b_ab] = vf.add_const(b_ser_ab)
    parameters[p_g_bb] = vf.add_const(g_ser_bb)
    parameters[p_b_bb] = vf.add_const(b_ser_bb)
    parameters[p_bs_aa] = vf.add_const(b_sht_aa)
    parameters[p_bs_ab] = vf.add_const(b_sht_ab)
    parameters[p_bs_bb] = vf.add_const(b_sht_bb)

    # Assemble 2x2 symmetric admittance blocks for the PI equations:
    # Iin = (Y_ser + Y_sht)*Vin - Y_ser*Vout, Iout = -Y_ser*Vin + (Y_ser + Y_sht)*Vout.
    g_mat: list[list[Var]] = list((
        list((p_g_aa, p_g_ab)),
        list((p_g_ab, p_g_bb)),
    ))
    b_mat: list[list[Var]] = list((
        list((p_b_aa, p_b_ab)),
        list((p_b_ab, p_b_bb)),
    ))
    bs_mat: list[list[Var]] = list((
        list((p_bs_aa, p_bs_ab)),
        list((p_bs_ab, p_bs_bb)),
    ))
    v_in: list[tuple[Var, Var]] = list(((vr_in_a, vi_in_a), (vr_in_b, vi_in_b)))
    v_out: list[tuple[Var, Var]] = list(((vr_out_a, vi_out_a), (vr_out_b, vi_out_b)))
    i_in: list[tuple[Var, Var]] = list(((ir_in_a, ii_in_a), (ir_in_b, ii_in_b)))
    i_out: list[tuple[Var, Var]] = list(((ir_out_a, ii_out_a), (ir_out_b, ii_out_b)))

    alg_eqs: list[Expr] = list()
    init_eqs: dict[Var, Expr] = dict()

    # Seed balanced two-phase terminal voltages (0 deg and -120 deg).
    sin_120: float = math.sqrt(3.0) * 0.5
    init_eqs[vr_in_a] = Const(1.0)
    init_eqs[vi_in_a] = Const(0.0)
    init_eqs[vr_in_b] = Const(-0.5)
    init_eqs[vi_in_b] = Const(-sin_120)
    init_eqs[vr_out_a] = Const(1.0)
    init_eqs[vi_out_a] = Const(0.0)
    init_eqs[vr_out_b] = Const(-0.5)
    init_eqs[vi_out_b] = Const(-sin_120)

    for p_idx in range(2):
        in_re: Expr = Const(0.0)
        in_im: Expr = Const(0.0)
        out_re: Expr = Const(0.0)
        out_im: Expr = Const(0.0)
        for q_idx in range(2):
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
        vr_in_a, vi_in_a, vr_in_b, vi_in_b,
        vr_out_a, vi_out_a, vr_out_b, vi_out_b,
    ))
    out_vars: list[Var] = list((
        ir_in_a, ii_in_a, ir_in_b, ii_in_b,
        ir_out_a, ii_out_a, ir_out_b, ii_out_b,
    ))

    ext_map: dict[VarPowerFlowReferenceType, Var] = dict()
    ext_map[VarPowerFlowReferenceType.URf_A] = vr_in_a
    ext_map[VarPowerFlowReferenceType.UIf_A] = vi_in_a
    ext_map[VarPowerFlowReferenceType.URf_B] = vr_in_b
    ext_map[VarPowerFlowReferenceType.UIf_B] = vi_in_b
    ext_map[VarPowerFlowReferenceType.URt_A] = vr_out_a
    ext_map[VarPowerFlowReferenceType.UIt_A] = vi_out_a
    ext_map[VarPowerFlowReferenceType.URt_B] = vr_out_b
    ext_map[VarPowerFlowReferenceType.UIt_B] = vi_out_b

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
    template.comment = "OpenIPSL Line_2Ph two-phase PI-equivalent RMS model"
    return template
