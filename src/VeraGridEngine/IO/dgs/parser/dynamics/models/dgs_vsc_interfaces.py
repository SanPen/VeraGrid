# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Explicit reference-frame interfaces for native converter equipment."""

from VeraGridEngine.IO.dgs.devices.base.powerfactoryvsctype import PowerFactoryVscType
from VeraGridEngine.IO.dgs.devices.injections.elmvsc import ElmVsc
from VeraGridEngine.IO.dgs.devices.injections.elmvscmono import ElmVscmono
import math

from VeraGridEngine.enumerations import VarPowerFlowReferenceType


from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def get_native_vsc_modulation_factor(source: ElmVsc | ElmVscmono) -> float | None:
    """Resolve the fundamental voltage factor from the native topology and mode.

    PF2024 PWM sections 1.3.5 and 5: sinusoidal K0=sqrt(3/8), rectangular
    K0=sqrt(6)/pi. The i_mod field applies only to two-level converters.
    No-modulation operation is not implemented by the controllable bridge.
    """
    if source.i_mod in (None, 0):
        return math.sqrt(3.0/8.0)
    if source.vsctype in (int(PowerFactoryVscType.HalfBridgeMmc), int(PowerFactoryVscType.FullBridgeMmc)):
        return math.sqrt(3.0/8.0) if source.i_mod in (1, 2) else None
    if source.vsctype == int(PowerFactoryVscType.TwoLevel) and source.i_mod == 1:
        return math.sqrt(6.0)/math.pi
    return None


def add_native_vsc_dq_interface(equipment: Block, system_base_mva: float,
                                equipment_base_mva: float) -> Block:
    """Expose PF Pmd/Pmq and generator-oriented equipment-base id/iq.

    PF2024 PWM section 5.1 defines the rotation through cosref/sinref.
    The physical bridge uses stationary modulation and load-oriented terminal
    powers; its current probes therefore change sign and power base here.
    """
    inputs = {variable.name: variable for variable in equipment.in_vars}
    outputs = {variable.name: variable for variable in equipment.out_vars}
    pmr, pmi = inputs['Pmr'], inputs['Pmi']
    vm, va = inputs['Vm'], inputs['Va']
    pac, qac = outputs['Pac'], outputs['Qac']
    pmd, pmq = Var('Pmd'), Var('Pmq')
    cosine, sine = Var('cosref'), Var('sinref')
    current_d, current_q = Var('id'), Var('iq')
    vr, vi = vm * sym.cos(va), vm * sym.sin(va)
    base = system_base_mva / equipment_base_mva
    ir = -base * (pac * vr + qac * vi) / (vm * vm + 1e-9)
    ii = -base * (pac * vi - qac * vr) / (vm * vm + 1e-9)
    id_expr = ir * cosine + ii * sine
    iq_expr = -ir * sine + ii * cosine
    equipment.in_vars = [variable for variable in equipment.in_vars
                         if variable.uid not in (pmr.uid, pmi.uid)] + [pmd, pmq, cosine, sine]
    equipment.algebraic_vars.extend([pmr, pmi, current_d, current_q])
    equipment.algebraic_eqs.extend([
        pmr - (pmd * cosine - pmq * sine),
        pmi - (pmd * sine + pmq * cosine),
        current_d - id_expr, current_q - iq_expr,
    ])
    equipment.out_vars.extend([current_d, current_q])
    initial = {pmd: pmr * cosine + pmi * sine,
               pmq: -pmr * sine + pmi * cosine,
               current_d: id_expr, current_q: iq_expr}
    equipment.init_eqs.update(initial)
    equipment.post_init_seed_eqs.update(initial)
    return equipment


def add_native_vsc_polar_interface(equipment: Block, system_base_mva: float,
                                   equipment_base_mva: float, nominal_frequency_hz: float,
                                   frequency_in_hz: bool = False) -> Block:
    """Expose PF magnitude/frequency commands in the fixed nominal RMS frame.

    PF2024 PWM section 5.1: f0 is per unit, F0Hz is in Hz. The phase
    integrates their deviation from the reference frequency. VeraGrid's
    present RMS network frame has fixed nominal frequency (fref=1).
    Preserve the operating internal-voltage angle, including reactor drop,
    rather than starting the modulation angle at the terminal-voltage angle.
    Reference sine/cosine remain explicit current-probe inputs resolved by
    exact native wires; they do not rotate the frequency-driven voltage twice.
    """
    if not math.isfinite(nominal_frequency_hz) or nominal_frequency_hz <= 0.0:
        raise ValueError('Native VSC polar interface requires positive nominal frequency')
    equipment = add_native_vsc_dq_interface(equipment, system_base_mva, equipment_base_mva)
    inputs = {variable.name: variable for variable in equipment.in_vars}
    pmd, pmq = inputs['Pmd'], inputs['Pmq']
    modulation = {variable.name: variable for variable in equipment.algebraic_vars}
    pmr, pmi = modulation['Pmr'], modulation['Pmi']
    magnitude = Var('Pm_in')
    frequency = Var('F0Hz' if frequency_in_hz else 'f0')
    angle = Var('modulation_angle')
    equipment.in_vars = [variable for variable in equipment.in_vars
                         if variable.uid not in (pmd.uid, pmq.uid)] + [magnitude, frequency]
    equipment.algebraic_vars.extend([pmd, pmq])
    equipment.algebraic_eqs.extend([
        pmr - magnitude * sym.cos(angle),
        pmi - magnitude * sym.sin(angle),
    ])
    equipment.state_vars.append(angle)
    equipment.diff_vars.append(Var('dmodulation_angle_dt', base_var=angle))
    frequency_deviation = (frequency - nominal_frequency_hz if frequency_in_hz
                           else nominal_frequency_hz * (frequency - 1.0))
    equipment.state_eqs.append(2.0 * math.pi * frequency_deviation)
    initial = {magnitude: sym.sqrt(pmr * pmr + pmi * pmi),
               angle: sym.atan2(pmi, pmr),
               frequency: sym.Const(nominal_frequency_hz if frequency_in_hz else 1.0)}
    equipment.init_eqs.update(initial)
    equipment.post_init_seed_eqs.update(initial)
    return equipment


def add_native_vsc_dc_pole_powers(equipment: Block, negative_to_positive_base: float) -> Block:
    """Expose both DC terminal powers on the converter's positive-pole current base."""
    if not math.isfinite(negative_to_positive_base) or negative_to_positive_base <= 0.0:
        raise ValueError('Native VSC DC pole voltage bases must be positive')
    positive = equipment.external_mapping[VarPowerFlowReferenceType.Vf_dc]
    negative = equipment.external_mapping[VarPowerFlowReferenceType.Vt_dc]
    current = equipment.external_mapping[VarPowerFlowReferenceType.Idc]
    power_positive = Var('Pdc_positive',reference=VarPowerFlowReferenceType.Pfp_vsc)
    power_negative = Var('Pdc_negative',reference=VarPowerFlowReferenceType.Pfn_vsc)
    expressions = {power_positive:positive*current,
                   power_negative:-negative*negative_to_positive_base*current}
    equipment.out_vars.extend(expressions)
    equipment.algebraic_vars.extend(expressions)
    equipment.algebraic_eqs.extend(variable-expression for variable,expression in expressions.items())
    equipment.init_eqs.update(expressions)
    equipment.post_init_seed_eqs.update(expressions)
    equipment.external_mapping.update({VarPowerFlowReferenceType.Pfp_vsc:power_positive,
                                        VarPowerFlowReferenceType.Pfn_vsc:power_negative})
    return equipment
