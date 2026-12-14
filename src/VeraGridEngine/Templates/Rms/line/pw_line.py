# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PwLine, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PwLine pi-equivalent transmission line with timed terminal opening."""
from __future__ import annotations

from enum import Enum
import math
from typing import Dict, List

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


class PwLineOpening(Enum):
    """Supported PwLine opening configurations during ``t1 <= t < t2``."""

    BOTH = 1
    SENDING = 2
    RECEIVING = 3


def _resolve_opening_mode(opening: PwLineOpening | int) -> PwLineOpening:
    """Validate and normalize the opening mode selection to ``PwLineOpening``.

    :param opening: Opening mode enum or integer choice (1, 2, or 3).
    :return: Validated ``PwLineOpening`` enum member.
    :raises ValueError: When ``opening`` is not a valid choice.
    """
    if isinstance(opening, PwLineOpening):
        return opening
    else:
        if opening == 1:
            return PwLineOpening.BOTH
        elif opening == 2:
            return PwLineOpening.SENDING
        elif opening == 3:
            return PwLineOpening.RECEIVING
        else:
            raise ValueError("PwLine opening must be 1 (both), 2 (sending), or 3 (receiving)")


def build_pw_line_template(
    vf: VarFactory,
    name: str | None = None,
    r: float = 0.01,
    x: float = 0.1,
    g: float = 0.0,
    b: float = 0.01,
    s_b: float = 100.0e6,
    t1: float = math.inf,
    t2: float = math.inf,
    opening: PwLineOpening | int = PwLineOpening.BOTH,
) -> RmsModelTemplate:
    """Build the PwLine pi-equivalent transmission line RMS template.

    Reproduces the complex pi-equivalent equations of ``Electrical.Branches.PwLine``
    with series impedance ``Z = R + j*X``, half-shunt admittance ``Y = G + j*B`` at each
    terminal, and timed opening on ``t1 <= time < t2``. Terminal interface uses VeraGrid's
    standard ``LineDevice`` polar voltages (``Vmf, Vaf, Vmt, Vat``) and per-unit terminal
    powers (``Pf, Qf, Pt, Qt``).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param r: Series resistance in per-unit.
    :param x: Series reactance in per-unit.
    :param g: Shunt half conductance in per-unit.
    :param b: Shunt half susceptance in per-unit.
    :param s_b: System base power in VA (retained for parity; terminal powers are pu).
    :param t1: Opening start time in seconds (``math.inf`` disables opening).
    :param t2: Opening end time in seconds (``math.inf`` keeps line open after ``t1``).
    :param opening: Opening mode (1/BOTH, 2/SENDING, or 3/RECEIVING).
    :return: Configured ``RmsModelTemplate`` for ``DeviceType.LineDevice``.
    :raises ValueError: When electrical parameters are invalid or series impedance is zero.
    """
    # Validate numeric parameters before constructing symbolic expressions.
    electrical_values: tuple[float, ...] = (r, x, g, b, s_b)
    if not all(math.isfinite(value) for value in electrical_values):
        raise ValueError("PwLine electrical parameters R, X, G, B, and S_b must be finite")
    elif r == 0.0 and x == 0.0:
        raise ValueError("PwLine series impedance R + j*X must be non-zero")
    elif s_b <= 0.0:
        raise ValueError("PwLine base power S_b must be positive")
    elif math.isnan(t1) or math.isnan(t2):
        raise ValueError("PwLine opening times t1 and t2 must not be NaN")
    else:
        pass

    opening_mode: PwLineOpening = _resolve_opening_mode(opening)
    instance_name: str = "PwLine" if name is None else name

    # Standard VeraGrid LineDevice terminal inputs: polar bus voltages.
    vm_f: Var = vf.add_var("Vmf", reference=VarPowerFlowReferenceType.Vmf)
    va_f: Var = vf.add_var("Vaf", reference=VarPowerFlowReferenceType.Vaf)
    vm_t: Var = vf.add_var("Vmt", reference=VarPowerFlowReferenceType.Vmt)
    va_t: Var = vf.add_var("Vat", reference=VarPowerFlowReferenceType.Vat)
    inputs: List[Var] = list((vm_f, va_f, vm_t, va_t))

    # Algebraic unknowns: complex terminal currents (entering line) and terminal powers (pu).
    is_re: Var = vf.add_var("is_re")
    is_im: Var = vf.add_var("is_im")
    ir_re: Var = vf.add_var("ir_re")
    ir_im: Var = vf.add_var("ir_im")
    p_f: Var = vf.add_var("Pf", reference=VarPowerFlowReferenceType.Pf)
    p_t: Var = vf.add_var("Pt", reference=VarPowerFlowReferenceType.Pt)
    q_f: Var = vf.add_var("Qf", reference=VarPowerFlowReferenceType.Qf)
    q_t: Var = vf.add_var("Qt", reference=VarPowerFlowReferenceType.Qt)

    # Model parameters matching PwLine declarations.
    r_var: Var = vf.add_var("R")
    x_var: Var = vf.add_var("X")
    g_var: Var = vf.add_var("G")
    b_var: Var = vf.add_var("B")
    s_b_var: Var = vf.add_var("S_b")
    t1_var: Var = vf.add_var("t1")
    t2_var: Var = vf.add_var("t2")

    # Global simulation time variable bound automatically by VeraGrid's RMS DAE solver.
    glob_time: Var = vf.add_var("glob_time")

    # Convert polar bus voltages to rectangular phasors vs (sending p) and vr (receiving n).
    vs_re: Expr = vm_f * sym.cos(va_f)
    vs_im: Expr = vm_f * sym.sin(va_f)
    vr_re: Expr = vm_t * sym.cos(va_t)
    vr_im: Expr = vm_t * sym.sin(va_t)

    # Shunt currents Y * vs and Y * vr where Y = G + j*B is the half-shunt admittance.
    is_shunt_re: Expr = g_var * vs_re - b_var * vs_im
    is_shunt_im: Expr = g_var * vs_im + b_var * vs_re
    ir_shunt_re: Expr = g_var * vr_re - b_var * vr_im
    ir_shunt_im: Expr = g_var * vr_im + b_var * vr_re

    # Normal (closed) pi-equivalent residuals: vs - vr = Z*(is - vs*Y) and vr - vs = Z*(ir - vr*Y).
    is_ser_re: Expr = is_re - is_shunt_re
    is_ser_im: Expr = is_im - is_shunt_im
    ir_ser_re: Expr = ir_re - ir_shunt_re
    ir_ser_im: Expr = ir_im - ir_shunt_im

    eq_closed_is_re: Expr = (vs_re - vr_re) - (r_var * is_ser_re - x_var * is_ser_im)
    eq_closed_is_im: Expr = (vs_im - vr_im) - (r_var * is_ser_im + x_var * is_ser_re)
    eq_closed_ir_re: Expr = (vr_re - vs_re) - (r_var * ir_ser_re - x_var * ir_ser_im)
    eq_closed_ir_im: Expr = (vr_im - vs_im) - (r_var * ir_ser_im + x_var * ir_ser_re)

    # Opening residuals for each opening mode during t1 <= time < t2.
    eq_open_is_re: Expr
    eq_open_is_im: Expr
    eq_open_ir_re: Expr
    eq_open_ir_im: Expr

    if opening_mode == PwLineOpening.BOTH:
        eq_open_is_re = is_re
        eq_open_is_im = is_im
        eq_open_ir_re = ir_re
        eq_open_ir_im = ir_im
    elif opening_mode == PwLineOpening.SENDING:
        vr_eff_re: Expr = vr_re - (r_var * ir_re - x_var * ir_im)
        vr_eff_im: Expr = vr_im - (r_var * ir_im + x_var * ir_re)
        eq_open_is_re = is_re
        eq_open_is_im = is_im
        eq_open_ir_re = ir_re - (g_var * vr_eff_re - b_var * vr_eff_im)
        eq_open_ir_im = ir_im - (g_var * vr_eff_im + b_var * vr_eff_re)
    else:
        vs_eff_re: Expr = vs_re - (r_var * is_re - x_var * is_im)
        vs_eff_im: Expr = vs_im - (r_var * is_im + x_var * is_re)
        eq_open_is_re = is_re - (g_var * vs_eff_re - b_var * vs_eff_im)
        eq_open_is_im = is_im - (g_var * vs_eff_im + b_var * vs_eff_re)
        eq_open_ir_re = ir_re
        eq_open_ir_im = ir_im

    # Timed window indicator: 1 when t1 <= glob_time < t2, else 0 (heaviside(0) == 0).
    open_active: Expr = (Const(1.0) - sym.heaviside(t1_var - glob_time)) * sym.heaviside(t2_var - glob_time)
    closed_active: Expr = Const(1.0) - open_active

    # Assemble block equations and terminal mappings.
    block: Block = Block()
    block.name = instance_name
    block.in_vars = inputs
    block.out_vars = list((p_f, q_f, p_t, q_t))

    block.parameters[r_var] = vf.add_const(float(r))
    block.parameters[x_var] = vf.add_const(float(x))
    block.parameters[g_var] = vf.add_const(float(g))
    block.parameters[b_var] = vf.add_const(float(b))
    block.parameters[s_b_var] = vf.add_const(float(s_b))
    block.parameters[t1_var] = vf.add_const(float(t1))
    block.parameters[t2_var] = vf.add_const(float(t2))

    block.algebraic_vars = list((is_re, is_im, ir_re, ir_im, p_f, p_t, q_f, q_t))
    block.algebraic_eqs = list((
        closed_active * eq_closed_is_re + open_active * eq_open_is_re,
        closed_active * eq_closed_is_im + open_active * eq_open_is_im,
        closed_active * eq_closed_ir_re + open_active * eq_open_ir_re,
        closed_active * eq_closed_ir_im + open_active * eq_open_ir_im,
        p_f - (vs_re * is_re + vs_im * is_im),
        p_t - (vr_re * ir_re + vr_im * ir_im),
        q_f - (vs_im * is_re - vs_re * is_im),
        q_t - (vr_im * ir_re - vr_re * ir_im),
    ))

    # Provide closed-form initialization consistent with the active mode at t = 0.
    init_eqs: Dict[Var, Expr] = dict()
    if t1 <= 0.0 and 0.0 < t2:
        # Line is open at t = 0: compute exact open-circuit terminal currents.
        zy_re: Expr = Const(1.0) + (r_var * g_var - x_var * b_var)
        zy_im: Expr = r_var * b_var + x_var * g_var
        zy_norm2: Expr = zy_re * zy_re + zy_im * zy_im
        if opening_mode == PwLineOpening.BOTH:
            init_eqs[is_re] = Const(0.0)
            init_eqs[is_im] = Const(0.0)
            init_eqs[ir_re] = Const(0.0)
            init_eqs[ir_im] = Const(0.0)
        elif opening_mode == PwLineOpening.SENDING:
            init_eqs[is_re] = Const(0.0)
            init_eqs[is_im] = Const(0.0)
            init_eqs[ir_re] = (ir_shunt_re * zy_re + ir_shunt_im * zy_im) / zy_norm2
            init_eqs[ir_im] = (ir_shunt_im * zy_re - ir_shunt_re * zy_im) / zy_norm2
        else:
            init_eqs[is_re] = (is_shunt_re * zy_re + is_shunt_im * zy_im) / zy_norm2
            init_eqs[is_im] = (is_shunt_im * zy_re - is_shunt_re * zy_im) / zy_norm2
            init_eqs[ir_re] = Const(0.0)
            init_eqs[ir_im] = Const(0.0)
    else:
        # Line is closed at t = 0: solve Z*(i - v*Y) = +/- (vs - vr).
        z_norm2: Expr = r_var * r_var + x_var * x_var
        g_ser: Expr = r_var / z_norm2
        b_ser: Expr = -x_var / z_norm2
        dv_re: Expr = vs_re - vr_re
        dv_im: Expr = vs_im - vr_im
        init_eqs[is_re] = g_ser * dv_re - b_ser * dv_im + is_shunt_re
        init_eqs[is_im] = g_ser * dv_im + b_ser * dv_re + is_shunt_im
        init_eqs[ir_re] = -g_ser * dv_re + b_ser * dv_im + ir_shunt_re
        init_eqs[ir_im] = -g_ser * dv_im - b_ser * dv_re + ir_shunt_im

    init_eqs[p_f] = vs_re * is_re + vs_im * is_im
    init_eqs[p_t] = vr_re * ir_re + vr_im * ir_im
    init_eqs[q_f] = vs_im * is_re - vs_re * is_im
    init_eqs[q_t] = vr_im * ir_re - vr_re * ir_im
    block.init_eqs = init_eqs

    template: RmsModelTemplate = RmsModelTemplate()
    template.tpe = DeviceType.LineDevice
    template.name = instance_name
    template.block = block
    template.block.external_mapping = dict((
        (VarPowerFlowReferenceType.Vmf, vm_f),
        (VarPowerFlowReferenceType.Vaf, va_f),
        (VarPowerFlowReferenceType.Vmt, vm_t),
        (VarPowerFlowReferenceType.Vat, va_t),
        (VarPowerFlowReferenceType.Pf, p_f),
        (VarPowerFlowReferenceType.Pt, p_t),
        (VarPowerFlowReferenceType.Qf, q_f),
        (VarPowerFlowReferenceType.Qt, q_t),
    ))
    template.comment = "OpenIPSL PwLine pi-equivalent transmission line with timed opening"
    return template
