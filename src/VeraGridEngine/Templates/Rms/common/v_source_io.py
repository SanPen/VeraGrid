# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VSourceIO, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controlled internal voltage source behind an impedance (VSourceIO)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_v_source_io_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    M_b: float = 100e6,
    R_a: float = 1e-3,
    X_d: float = 0.2,
    useEphasorInternalAsInput: bool = True,
) -> RmsModelTemplate:
    """Build an RMS voltage source behind an impedance with magnitude/angle inputs.

    Models ``VSourceIO`` (extending ``baseVoltageSource``): internal
    voltage phasor ``Er + j * Ei`` is driven either as an increment
    ``(Er0 + uDEmag*cos(uDEang), Ei0 + uDEmag*sin(uDEang))`` when
    ``useEphasorInternalAsInput`` is ``True``, or as the total polar phasor
    ``(uDEmag*cos(uDEang), uDEmag*sin(uDEang))`` when ``False``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param S_b: System base power in VA.
    :param M_b: Voltage source base power rating in VA.
    :param R_a: Internal source resistance in per-unit on machine base ``M_b``.
    :param X_d: Internal source reactance in per-unit on machine base ``M_b``.
    :param useEphasorInternalAsInput: Interpret inputs as deviations from equilibrium if True.
    :return: Configured ``RmsModelTemplate`` for a generator device.
    :raises ValueError: If parameters are nonfinite or base powers are nonpositive.
    """
    # Validate numeric parameters before constructing the symbolic DAE block.
    values: tuple[float, float, float, float] = (S_b, M_b, R_a, X_d)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("VSourceIO parameters must be finite")
    elif S_b <= 0.0 or M_b <= 0.0:
        raise ValueError("VSourceIO base powers S_b and M_b must be positive")
    else:
        pass

    label: str = "VSourceIO" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Bus terminal interface variables (voltage in, power and current injections out).
    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    p_inj: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    q_inj: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)
    ir_inj: Var = vf.add_var("Ir", reference=VarPowerFlowReferenceType.Ir)
    ii_inj: Var = vf.add_var("Ii", reference=VarPowerFlowReferenceType.Ii)

    # External control inputs for internal voltage magnitude and angle.
    u_de_mag: Var = vf.add_var("uDEmag")
    u_de_ang: Var = vf.add_var("uDEang")

    # internal voltage magnitude/angle outputs and initial hold outputs.
    e_mag: Var = vf.add_var("Emag")
    e_delta: Var = vf.add_var("Edelta")
    e_mag0: Var = vf.add_var("Emag0")
    e_ang0: Var = vf.add_var("Eang0")

    # Physical parameters on system and machine bases.
    s_b_var: Var = vf.add_var("S_b")
    m_b_var: Var = vf.add_var("M_b")
    r_a_var: Var = vf.add_var("R_a")
    x_d_var: Var = vf.add_var("X_d")

    # Initialized internal voltage quantities held constant from power flow.
    e0_var: Var = vf.add_var("E0")
    delta0_var: Var = vf.add_var("delta0")
    er0_var: Var = vf.add_var("Er0")
    ei0_var: Var = vf.add_var("Ei0")

    # Convert machine-base impedance to system base: Z_sys = (R_a + j*X_d) / (M_b / S_b).
    cob: Expr = m_b_var / s_b_var
    r_sys: Expr = r_a_var / cob
    x_sys: Expr = x_d_var / cob

    # Terminal voltage phasor and internal voltage phasor E = V + Z_sys * I_inj.
    vr: Expr = vm * sym.cos(va)
    vi: Expr = vm * sym.sin(va)
    er_expr: Expr = vr + r_sys * ir_inj - x_sys * ii_inj
    ei_expr: Expr = vi + r_sys * ii_inj + x_sys * ir_inj

    # PolarToRectangular conversion of the input pair (uDEmag, uDEang).
    p2r_re: Expr = u_de_mag * sym.cos(u_de_ang)
    p2r_im: Expr = u_de_mag * sym.sin(u_de_ang)

    er_target: Expr
    ei_target: Expr
    u_mag_init: Expr
    u_ang_init: Expr
    if useEphasorInternalAsInput:
        # Deviation mode: add PolarToRectangular(uDEmag, uDEang) to (Er0, Ei0).
        er_target = er0_var + p2r_re
        ei_target = ei0_var + p2r_im
        u_mag_init = Const(0.0)
        u_ang_init = Const(0.0)
    else:
        # Direct phasor mode: PolarToRectangular(uDEmag, uDEang) defines (Er, Ei).
        er_target = p2r_re
        ei_target = p2r_im
        u_mag_init = e0_var
        u_ang_init = delta0_var

    algebraic_vars: list[Var] = list((p_inj, q_inj, ir_inj, ii_inj, e_mag, e_delta, e_mag0, e_ang0))
    algebraic_eqs: list[Expr] = list((
        p_inj - vm * (sym.cos(va) * ir_inj + sym.sin(va) * ii_inj),
        q_inj - vm * (sym.sin(va) * ir_inj - sym.cos(va) * ii_inj),
        er_target - er_expr,
        ei_target - ei_expr,
        e_mag - sym.sqrt(er_expr * er_expr + ei_expr * ei_expr),
        e_delta - sym.atan2(ei_expr, er_expr),
        e_mag0 - e0_var,
        e_ang0 - delta0_var,
    ))

    parameters: dict[Var, Const] = dict((
        (s_b_var, vf.add_const(float(S_b))),
        (m_b_var, vf.add_const(float(M_b))),
        (r_a_var, vf.add_const(float(R_a))),
        (x_d_var, vf.add_const(float(X_d))),
    ))
    event_dict: dict[Var, Expr] = dict((
        (e0_var, Const(None)),
        (delta0_var, Const(None)),
        (er0_var, Const(None)),
        (ei0_var, Const(None)),
    ))
    init_eqs: dict[Var, Expr] = dict((
        (er0_var, er_expr),
        (ei0_var, ei_expr),
        (e0_var, sym.sqrt(er_expr * er_expr + ei_expr * ei_expr)),
        (delta0_var, sym.atan2(ei_expr, er_expr)),
        (u_de_mag, u_mag_init),
        (u_de_ang, u_ang_init),
        (e_mag, e0_var),
        (e_delta, delta0_var),
        (e_mag0, e0_var),
        (e_ang0, delta0_var),
    ))

    in_vars: list[Var] = list((vm, va, u_de_mag, u_de_ang))
    out_vars: list[Var] = list((p_inj, q_inj, ir_inj, ii_inj, e_mag, e_delta, e_mag0, e_ang0))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.P, p_inj),
        (VarPowerFlowReferenceType.Q, q_inj),
        (VarPowerFlowReferenceType.Ir, ir_inj),
        (VarPowerFlowReferenceType.Ii, ii_inj),
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
    ))

    block: Block = Block(
        name=label,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        parameters=parameters,
        event_dict=event_dict,
        init_eqs=init_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        external_mapping=external_mapping,
    )
    template.block = block
    return template
