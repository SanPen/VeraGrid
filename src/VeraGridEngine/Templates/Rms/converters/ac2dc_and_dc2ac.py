# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL AC2DCandDC2AC, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""AC2DCandDC2AC phasor-based variable speed drive converter model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_ac2dc_and_dc2ac_template(
    vf: VarFactory,
    name: str | None = None,
    Rdc: float = 0.1,
    Ldc: float = 0.001,
    Cdc: float = 0.02,
    m0: float = 0.1,
    S_b: float = 100e6,
    V_b: float = 400e3,
    Ron: float = 1e-5,
    Goff: float = 1e-5,
) -> RmsModelTemplate:
    """Build the AC2DCandDC2AC phasor-based VSD converter RMS template.

    Models a three-phase diode rectifier feeding an RLC DC link with an ideal
    opening switch that blocks reverse DC-link current, followed by a PWM
    inverter imposing the motor-side terminal voltage magnitude at zero angle.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Rdc: DC-link resistance in ohms.
    :param Ldc: DC-link inductance in henries; zero yields an algebraic branch.
    :param Cdc: DC-link capacitance in farads; zero yields an algebraic node.
    :param m0: Initial PWM modulation index.
    :param S_b: System base power in volt-amperes.
    :param V_b: Base line-to-line RMS voltage in volts.
    :param Ron: Ideal opening switch on-state resistance in ohms.
    :param Goff: Ideal opening switch off-state conductance in siemens.
    :return: Two-terminal VSC RMS model template.
    :raises ValueError: Invalid, nonfinite, or out-of-range parameters.
    """
    # Validate all numeric parameters before constructing any symbolic objects
    # so invalid configurations fail fast without polluting the VarFactory.
    values: tuple[float, ...] = (Rdc, Ldc, Cdc, m0, S_b, V_b, Ron, Goff)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("AC2DCandDC2AC parameters must be finite")
    elif min(Rdc, Ldc, Cdc, m0, Ron) < 0.0 or S_b <= 0.0 or V_b <= 0.0 or Goff <= 0.0:
        raise ValueError("AC2DCandDC2AC resistances/times/m0 must be nonnegative and bases/Goff positive")
    else:
        pass

    instance_name: str = "AC2DCandDC2AC" if name is None else name
    suffix: str = f"_{instance_name}"

    # Terminal bus voltage inputs: from-side is grid pin p, to-side is motor pin n.
    vm_grid: Var = vf.add_var("Vmf" + suffix, reference=VarPowerFlowReferenceType.Vmf)
    va_grid: Var = vf.add_var("Vaf" + suffix, reference=VarPowerFlowReferenceType.Vaf)
    vm_motor: Var = vf.add_var("Vmt" + suffix, reference=VarPowerFlowReferenceType.Vmt)
    va_motor: Var = vf.add_var("Vat" + suffix, reference=VarPowerFlowReferenceType.Vat)
    m_input: Var = vf.add_var("m_input" + suffix)

    # Terminal power algebraic variables using branch convention (positive into device).
    p_grid: Var = vf.add_var("Pf" + suffix, reference=VarPowerFlowReferenceType.Pf)
    q_grid: Var = vf.add_var("Qf" + suffix, reference=VarPowerFlowReferenceType.Qf)
    p_motor: Var = vf.add_var("Pt" + suffix, reference=VarPowerFlowReferenceType.Pt)
    q_motor: Var = vf.add_var("Qt" + suffix, reference=VarPowerFlowReferenceType.Qt)

    # DC-link inductor current (A) and capacitor voltage (V).
    i_dc: Var = vf.add_var("i_dc" + suffix)
    vc: Var = vf.add_var("Vc" + suffix)

    # Runtime parameters stored in event_dict so they can be modified during simulation.
    rdc_var: Var = vf.add_var("Rdc" + suffix)
    ldc_var: Var = vf.add_var("Ldc" + suffix)
    cdc_var: Var = vf.add_var("Cdc" + suffix)
    m0_var: Var = vf.add_var("m0" + suffix)
    sb_var: Var = vf.add_var("S_b" + suffix)
    vb_var: Var = vf.add_var("V_b" + suffix)
    ron_var: Var = vf.add_var("Ron" + suffix)
    goff_var: Var = vf.add_var("Goff" + suffix)

    event_dict: dict[Var, Expr] = dict()
    event_dict[rdc_var] = vf.add_const(Rdc)
    event_dict[ldc_var] = vf.add_const(Ldc)
    event_dict[cdc_var] = vf.add_const(Cdc)
    event_dict[m0_var] = vf.add_const(m0)
    event_dict[sb_var] = vf.add_const(S_b)
    event_dict[vb_var] = vf.add_const(V_b)
    event_dict[ron_var] = vf.add_const(Ron)
    event_dict[goff_var] = vf.add_const(Goff)

    # Uncontrolled 6-pulse diode rectifier DC voltage: Vd0 = 3 * sqrt(6) * Vs * V_b / pi.
    rectifier_coeff: float = 3.0 * math.sqrt(6.0) / math.pi
    vd0_expr: Expr = Const(rectifier_coeff) * vm_grid * vb_var

    # Ideal opening switch blocks reverse DC-link current (open when i_dc < 0).
    is_open: Expr = sym.heaviside(-i_dc)
    v_sw: Expr = i_dc * (ron_var * (Const(1.0) - is_open) + (Const(1.0) / goff_var) * is_open)

    # Inverter DC current drawn by motor active power: Pmotor = -Pt -> Ii = -Pt * S_b / Vc.
    i_inv: Expr = -p_motor * sb_var / vc

    # Motor-side PWM terminal voltage magnitude: Vmotor = Vc * m_input / (2 * sqrt(2) * V_b).
    inv_sqrt2_2: float = 1.0 / (2.0 * math.sqrt(2.0))
    v_motor_expr: Expr = vc * m_input * Const(inv_sqrt2_2) / vb_var

    state_vars: list[Var] = list()
    state_eqs: list[Expr] = list()
    algebraic_vars: list[Var] = list((p_grid, q_grid, p_motor, q_motor))
    algebraic_eqs: list[Expr] = list((
        # Grid side draws DC-link power at unity power factor (P = Vd0 * i_dc / S_b, Q = 0).
        p_grid - (vd0_expr * i_dc / sb_var),
        q_grid,
        # Motor side acts as a controlled voltage source at zero phase angle.
        vm_motor - v_motor_expr,
        va_motor,
    ))

    # DC-link inductor KVL: dynamic state when Ldc > 0, algebraic when Ldc == 0.
    inductor_v_drop: Expr = vd0_expr - rdc_var * i_dc - v_sw - vc
    if Ldc > 0.0:
        state_vars.append(i_dc)
        state_eqs.append(inductor_v_drop / ldc_var)
    else:
        algebraic_vars.append(i_dc)
        algebraic_eqs.append(inductor_v_drop)

    # DC-link capacitor KCL: dynamic state when Cdc > 0, algebraic when Cdc == 0.
    capacitor_i_net: Expr = i_dc - i_inv
    if Cdc > 0.0:
        state_vars.append(vc)
        state_eqs.append(capacitor_i_net / cdc_var)
    else:
        algebraic_vars.append(vc)
        algebraic_eqs.append(capacitor_i_net)

    # Equilibrium initialization: solve Vc^2 - Vd0 * Vc + (Rdc + Ron) * (-Pt * S_b) = 0
    # so both d(i_dc)/dt = 0 and d(Vc)/dt = 0 at t = 0 (reduces to Vc = Vd0, i_dc = 0 when Pt = 0).
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vm_grid] = Const(1.0)
    init_eqs[va_grid] = Const(0.0)
    init_eqs[va_motor] = Const(0.0)
    init_eqs[m_input] = m0_var
    init_eqs[p_motor] = Const(0.0)
    init_eqs[q_motor] = Const(0.0)
    init_eqs[vc] = Const(0.5) * (
        vd0_expr + sym.sqrt(vd0_expr ** 2 - Const(4.0) * (rdc_var + ron_var) * (-p_motor * sb_var))
    )
    init_eqs[i_dc] = -p_motor * sb_var / vc
    init_eqs[vm_motor] = vc * m_input * Const(inv_sqrt2_2) / vb_var
    init_eqs[p_grid] = vd0_expr * i_dc / sb_var
    init_eqs[q_grid] = Const(0.0)

    in_vars: list[Var] = list((vm_grid, va_grid, vm_motor, va_motor, m_input))
    out_vars: list[Var] = list((p_grid, q_grid, p_motor, q_motor, vc))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vmf] = vm_grid
    external_mapping[VarPowerFlowReferenceType.Vaf] = va_grid
    external_mapping[VarPowerFlowReferenceType.Vmt] = vm_motor
    external_mapping[VarPowerFlowReferenceType.Vat] = va_motor
    external_mapping[VarPowerFlowReferenceType.Pf] = p_grid
    external_mapping[VarPowerFlowReferenceType.Qf] = q_grid
    external_mapping[VarPowerFlowReferenceType.Pt] = p_motor
    external_mapping[VarPowerFlowReferenceType.Qt] = q_motor

    block: Block = Block(
        name=instance_name,
        state_vars=state_vars,
        state_eqs=state_eqs,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        event_dict=event_dict,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )

    template: RmsModelTemplate = RmsModelTemplate(name=instance_name)
    template.tpe = DeviceType.VscDevice
    template.block = block
    template.comment = "OpenIPSL AC2DCandDC2AC phasor-based VSD converter"
    return template
