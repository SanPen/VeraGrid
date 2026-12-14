# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""WEHGOV governor and hydraulic turbine assembly."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.governors.governor import build_governor_template
from VeraGridEngine.Templates.Rms.governors.wehgov_turbine import build_wehgov_turbine_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wehgov_template(
        vf: VarFactory, name: str | None = None, S_b: float = 100e6, M_b: float = 100e6,
        R_PERM_GATE: float = 1., R_PERM_PE: float = 1., T_PE: float = .5, M: int = 1,
        SP_Band: float = 0., KP: float = 3., KI: float = .36, KD: float = 1.5,
        TD: float = .1, TP: float = .2, GMAX: float = 1., GMIN: float = 0.,
        DICN: float = .05, DPV: float = 0., TDV: float = .2, GTMXOP: float = .1,
        GTMXCL: float = -.2, Tg: float = .2, G1: float = 0., G2: float = .25,
        FLWG1: float = 0., FLWG2: float = .25, TW: float = .2,
        FLWP1: float = 0., FLWP2: float = .2, FLWP3: float = .23,
        FLWP4: float = .4, FLWP5: float = .6, FLWP6: float = .8,
        Pmech1: float = 0., Pmech2: float = 0., Pmech3: float = .05,
        Pmech4: float = .35, Pmech5: float = .66, Pmech6: float = .82,
        D_TURB: float = 0.,
) -> RmsModelTemplate:
    """Build the three-input WEHGOV assembly from its governor and turbine.

    The parent fixes its reference at initial electrical power times R_PERM_PE.
    Parameters follow the source names; both component lookup curves share the
    gate and power breakpoints exposed by the parent.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System base.
    :param M_b: Machine base.
    :param R_PERM_GATE: Gate feedback gain.
    :param R_PERM_PE: Electrical-power feedback gain.
    :param T_PE: Electrical-power transducer time.
    :param M: Feedback selector.
    :param SP_Band: Speed deadband.
    :param KP: Proportional governor gain.
    :param KI: Integral governor gain.
    :param KD: Derivative governor gain.
    :param TD: Derivative time constant.
    :param TP: Pilot valve time constant.
    :param GMAX: Maximum gate position.
    :param GMIN: Minimum gate position.
    :param DICN: Integral limit margin.
    :param DPV: Pilot valve limit margin.
    :param TDV: Distribution valve time constant.
    :param GTMXOP: Maximum opening rate.
    :param GTMXCL: Maximum closing rate.
    :param Tg: Gate servo coefficient.
    :param G1: First gate-curve position.
    :param G2: Second gate-curve position.
    :param FLWG1: First gate-curve flow.
    :param FLWG2: Second gate-curve flow.
    :param TW: Water time constant.
    :param FLWP1: Power-curve flow point one.
    :param FLWP2: Power-curve flow point two.
    :param FLWP3: Power-curve flow point three.
    :param FLWP4: Power-curve flow point four.
    :param FLWP5: Power-curve flow point five.
    :param FLWP6: Power-curve flow point six.
    :param Pmech1: Power-curve output point one.
    :param Pmech2: Power-curve output point two.
    :param Pmech3: Power-curve output point three.
    :param Pmech4: Power-curve output point four.
    :param Pmech5: Power-curve output point five.
    :param Pmech6: Power-curve output point six.
    :param D_TURB: Turbine damping.
    :return: Connected governor and turbine template.
    """
    if M >= 1 and 1. + R_PERM_GATE * KP <= 0.:
        raise ValueError('WEHGOV proportional feedback must have a positive initial loop gain')
    else:
        pass
    label: str = 'WEHGOV' if name is None else name
    assembly: ControlRealization = ControlRealization(vf, label)
    speed: Var = assembly.input('SPEED', Const(0.))
    power: Var = assembly.input('PELEC', Const(.5))
    initial_mechanical: Var = assembly.input('PMECH0', Const(.5))
    governor: Block = build_governor_template(
        vf, label + '_governor', S_b=S_b, M_b=M_b, R_PERM_PE=R_PERM_PE,
        R_PERM_GATE=R_PERM_GATE, T_PE=T_PE, M=M, SP_Band=SP_Band, KP=KP, KI=KI,
        KD=KD, TD=TD, TP=TP, GMAX=GMAX, GMIN=GMIN, DICN=DICN, DPV=DPV,
        TDV=TDV, GTMXOP=GTMXOP, GTMXCL=GTMXCL, Tg=Tg, G1=G1, G2=G2,
        FLWG1=FLWG1, FLWG2=FLWG2, FLWP1=FLWP1, FLWP2=FLWP2, FLWP3=FLWP3,
        FLWP4=FLWP4, FLWP5=FLWP5, FLWP6=FLWP6, Pmech1=Pmech1, Pmech2=Pmech2,
        Pmech3=Pmech3, Pmech4=Pmech4, Pmech5=Pmech5, Pmech6=Pmech6).block
    turbine: Block = build_wehgov_turbine_template(
        vf, label + '_turbine', S_b=S_b, M_b=M_b, G1=G1, G2=G2,
        FLWG1=FLWG1, FLWG2=FLWG2, TW=TW, FLWP1=FLWP1, FLWP2=FLWP2,
        FLWP3=FLWP3, FLWP4=FLWP4, FLWP5=FLWP5, FLWP6=FLWP6, Pmech1=Pmech1,
        Pmech2=Pmech2, Pmech3=Pmech3, Pmech4=Pmech4, Pmech5=Pmech5,
        Pmech6=Pmech6, D_TURB=D_TURB).block
    governor_inputs: list[Var] = list(governor.in_vars)
    turbine_inputs: list[Var] = list(turbine.in_vars)
    parameters: dict[str, Var] = dict((variable.name, variable) for variable in governor.event_dict)
    reference: Var = vf.add_var('InitialPowerReference_' + label)
    assembly.block.event_dict[reference] = parameters['R_PERM_PE_' + label + '_governor'] * power
    substitute_component_input(governor, governor_inputs[0], speed)
    substitute_component_input(governor, governor_inputs[1], power)
    substitute_component_input(governor, governor_inputs[2], initial_mechanical)
    substitute_component_input(governor, governor_inputs[3], reference)
    # Solve the initial proportional feedback loop with the source's fixed Pref.
    gate: Var = governor.out_vars[0]
    gate_start: Expr = governor.init_eqs[gate]
    r_gate: Var = parameters['R_PERM_GATE_' + label + '_governor']
    kp_var: Var = parameters['KP_' + label + '_governor']
    band: Var = parameters['SP_Band_' + label + '_governor']
    speed_error: Expr = reference - speed - r_gate * gate_start
    denominator: Expr = Const(1.)
    if M >= 1:
        denominator = denominator + r_gate * kp_var
    else:
        speed_error = speed_error - parameters['R_PERM_PE_' + label + '_governor'] * power
    deadband_start: Expr = (sym.max(speed_error - band, Const(0.))
                            + sym.min(speed_error + band, Const(0.))) / denominator
    sum_start: Expr = speed_error
    if M >= 1:
        sum_start = sum_start - r_gate * kp_var * deadband_start
    else:
        pass
    multi_sum: Var = next(variable for variable in governor.algebraic_vars
                          if variable.name == 'multiSum_' + label + '_governor')
    pid_output: Var = next(variable for variable in governor.algebraic_vars
                           if variable.name == 'add3_1_' + label + '_governor')
    derivative_memory: Var = next(variable for variable in governor.state_vars
                                  if variable.name == 'derivativeLagMemory_' + label + '_governor')
    governor.init_eqs[multi_sum] = sum_start
    governor.init_eqs[pid_output] = gate_start + kp_var * deadband_start
    governor.init_eqs[derivative_memory] = deadband_start
    substitute_component_input(turbine, turbine_inputs[0], initial_mechanical)
    substitute_component_input(turbine, turbine_inputs[1], speed)
    substitute_component_input(turbine, turbine_inputs[2], governor.out_vars[0])
    component: Block
    for component in (governor, turbine):
        assembly.block.state_vars.extend(component.state_vars)
        assembly.block.diff_vars.extend(component.diff_vars)
        assembly.block.state_eqs.extend(component.state_eqs)
        assembly.block.algebraic_vars.extend(component.algebraic_vars)
        assembly.block.algebraic_eqs.extend(component.algebraic_eqs)
        assembly.block.init_eqs.update(component.init_eqs)
        assembly.block.event_dict.update(component.event_dict)
        assembly.block.parameters.update(component.parameters)
    return assembly.finish((turbine.out_vars[0],), 'OpenIPSL WEHGOV hydraulic governor')
