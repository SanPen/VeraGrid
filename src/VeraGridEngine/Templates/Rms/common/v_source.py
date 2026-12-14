# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VSource, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Constant internal voltage source behind an impedance (VSource)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_v_source_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
    M_b: float = 100e6,
    R_a: float = 1e-3,
    X_d: float = 0.2,
) -> RmsModelTemplate:
    """Build an RMS constant voltage source behind an internal impedance.

    Models ``VSource`` (extending ``baseVoltageSource``): an ideal
    internal voltage phasor ``E0 * exp(j * delta0)`` behind machine-base
    impedance ``R_a + j * X_d`` converted to system base via ``CoB = M_b / S_b``.
    Power and current follow VeraGrid's generator injection convention.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param S_b: System base power in VA.
    :param M_b: Voltage source base power rating in VA.
    :param R_a: Internal source resistance in per-unit on machine base ``M_b``.
    :param X_d: Internal source reactance in per-unit on machine base ``M_b``.
    :return: Configured ``RmsModelTemplate`` for a generator device.
    :raises ValueError: If parameters are nonfinite or base powers are nonpositive.
    """
    # Validate numeric parameters before constructing the symbolic DAE block.
    values: tuple[float, float, float, float] = (S_b, M_b, R_a, X_d)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("VSource parameters must be finite")
    elif S_b <= 0.0 or M_b <= 0.0:
        raise ValueError("VSource base powers S_b and M_b must be positive")
    else:
        pass

    label: str = "VSource" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Bus terminal interface variables (voltage in, power and current injections out).
    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    p_inj: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    q_inj: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)
    ir_inj: Var = vf.add_var("Ir", reference=VarPowerFlowReferenceType.Ir)
    ii_inj: Var = vf.add_var("Ii", reference=VarPowerFlowReferenceType.Ii)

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

    # Initialized internal voltage magnitude and angle held constant during simulation.
    e0_var: Var = vf.add_var("E0")
    delta0_var: Var = vf.add_var("delta0")

    # Convert machine-base impedance to system base: Z_sys = (R_a + j*X_d) / (M_b / S_b).
    cob: Expr = m_b_var / s_b_var
    r_sys: Expr = r_a_var / cob
    x_sys: Expr = x_d_var / cob

    # Terminal voltage phasor and internal voltage phasor E = V + Z_sys * I_inj.
    vr: Expr = vm * sym.cos(va)
    vi: Expr = vm * sym.sin(va)
    er_expr: Expr = vr + r_sys * ir_inj - x_sys * ii_inj
    ei_expr: Expr = vi + r_sys * ii_inj + x_sys * ir_inj

    # Assemble the algebraic equations for power, current, and internal voltage outputs.
    algebraic_vars: list[Var] = list((p_inj, q_inj, ir_inj, ii_inj, e_mag, e_delta, e_mag0, e_ang0))
    algebraic_eqs: list[Expr] = list((
        p_inj - vm * (sym.cos(va) * ir_inj + sym.sin(va) * ii_inj),
        q_inj - vm * (sym.sin(va) * ir_inj - sym.cos(va) * ii_inj),
        e0_var * sym.cos(delta0_var) - er_expr,
        e0_var * sym.sin(delta0_var) - ei_expr,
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
    ))
    init_eqs: dict[Var, Expr] = dict((
        (e0_var, sym.sqrt(er_expr * er_expr + ei_expr * ei_expr)),
        (delta0_var, sym.atan2(ei_expr, er_expr)),
        (e_mag, e0_var),
        (e_delta, delta0_var),
        (e_mag0, e0_var),
        (e_ang0, delta0_var),
    ))

    in_vars: list[Var] = list((vm, va))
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
