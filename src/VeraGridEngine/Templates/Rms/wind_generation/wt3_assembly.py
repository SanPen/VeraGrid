# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Experimental connection of the four Type-3 wind model components."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def connect_wt3_components(generator: RmsModelTemplate, electrical: RmsModelTemplate,
                           turbine: RmsModelTemplate, pitch: RmsModelTemplate,
                           remote_voltage: Var | None = None,
                           use_power_flow_operating_point: bool = False) -> RmsModelTemplate:
    """Connect component templates, each built with one shared variable factory.

    The turbine and pitch components must be constructed with the same explicit
    initial blade pitch. The caller supplies and validates the operating point.
    The component blocks are modified in place.

    :param generator: Network-connected WT3G1 component.
    :param electrical: WT3E1 electrical controller.
    :param turbine: WT3T1 turbine with an explicit initial pitch.
    :param pitch: WT3P1 pitch controller with the same initial pitch.
    :param remote_voltage: Optional external regulated-bus voltage input.
    :param use_power_flow_operating_point: Seed terminal voltage and power from the solved network.
    :return: Generator template with the controller and turbine attached.
    """
    host: Block = generator.block
    ec: Block = electrical.block
    mech: Block = turbine.block
    blade: Block = pitch.block
    host_inputs: list[Var] = [variable for variable in host.in_vars]
    if use_power_flow_operating_point:
        host.init_eqs.pop(host_inputs[0], None)
        host.init_eqs.pop(host_inputs[1], None)
        host.init_eqs.pop(host.external_mapping[VarPowerFlowReferenceType.P], None)
        host.init_eqs.pop(host.external_mapping[VarPowerFlowReferenceType.Q], None)
    else:
        pass
    ec_inputs: list[Var] = [variable for variable in ec.in_vars]
    mech_inputs: list[Var] = [variable for variable in mech.in_vars]
    blade_inputs: list[Var] = [variable for variable in blade.in_vars]
    ec_params: dict[str, Var] = {variable.name: variable for variable in ec.event_dict}
    mech_params: dict[str, Var] = {variable.name: variable for variable in mech.event_dict}
    blade_params: dict[str, Var] = {variable.name: variable for variable in blade.event_dict}
    turbine_pitch: Expr = mech.event_dict[mech_params['InitialPitchDeg_' + turbine.name]]
    blade_pitch: Expr = blade.event_dict[blade_params['InitialPitchDeg_' + pitch.name]]
    if turbine_pitch.get_vars() or blade_pitch.get_vars() or turbine_pitch.eval_uid({}) != blade_pitch.eval_uid({}):
        raise ValueError('WT3 components require matching explicit initial pitch')
    else:
        pass
    machine_base: Var = host.api_obj_mapping[ParamPowerFlowReferenceType.generator_snom_mva]
    system_base: Var = host.api_obj_mapping[ParamPowerFlowReferenceType.Sbase]
    base_ratio: Expr = system_base / machine_base
    p0: Expr = host.external_mapping[VarPowerFlowReferenceType.P] * base_ratio
    q0: Expr = host.external_mapping[VarPowerFlowReferenceType.Q] * base_ratio
    voltage: Var = host.external_mapping[VarPowerFlowReferenceType.Vm]
    ec.event_dict[ec_params['p0_' + electrical.name]] = p0
    ec.event_dict[ec_params['q0_' + electrical.name]] = q0
    ec.event_dict[ec_params['v0_' + electrical.name]] = voltage
    kpv: Var = ec_params['Kpv_' + electrical.name]
    kiv: Var = ec_params['KIV_' + electrical.name]
    kpv_default: Expr = ec.event_dict[kpv]
    kiv_default: Expr = ec.event_dict[kiv]
    xc: Var = ec_params['Xc_' + electrical.name]
    fn: Var = ec_params['Fn_' + electrical.name]
    initial_current: Expr = sym.sqrt(p0 * p0 + q0 * q0) / voltage
    if remote_voltage is not None:
        if len(ec_inputs) != 8:
            raise ValueError('WT3 remote regulation requires a distinct controller input')
        else:
            host.in_vars.append(remote_voltage)
            substitute_component_input(ec, ec_inputs[7], remote_voltage)
        voltage_reference: Expr = remote_voltage - xc * initial_current
    else:
        if len(ec_inputs) != 7:
            raise ValueError('WT3 controller requires a regulated-voltage input')
        else:
            pass
        voltage_reference = voltage - xc * initial_current
    integral_mode: Expr = ec.event_dict[ec_params['IntegralVoltageControl_' + electrical.name]]
    if integral_mode.eval_uid({}) == 1.:
        ec.event_dict[ec_params['Vref_' + electrical.name]] = voltage_reference
    elif kpv_default.get_vars() or kiv_default.get_vars() or kpv_default.eval_uid({}) + kiv_default.eval_uid({}) == 0.:
        raise ValueError('WT3 assembly requires nonzero electrical voltage-control gain')
    else:
        ec.event_dict[ec_params['Vref_' + electrical.name]] = voltage_reference + fn * q0 / (kpv + kiv)
    speed_reference: Var = next(variable for variable in ec.algebraic_vars
                                if variable.name == 'WNDSP_1_' + electrical.name)
    initial_speed: Expr = ec.init_eqs[speed_reference].subs({ec_inputs[0]: p0})
    mech.event_dict[mech_params['InitialSpeedDeviationPu_' + turbine.name]] = initial_speed
    mech.event_dict[mech_params['InitialElectricalPowerPu_' + turbine.name]] = p0
    blade.event_dict[blade_params['InitialPowerPu_' + pitch.name]] = p0
    substitute_component_input(host, host_inputs[2], ec.out_vars[1])
    substitute_component_input(host, host_inputs[3], ec.out_vars[0])
    substitute_component_input(ec, ec_inputs[0], host.out_vars[2])
    substitute_component_input(ec, ec_inputs[1], host.out_vars[4])
    substitute_component_input(ec, ec_inputs[2], host.out_vars[3])
    substitute_component_input(ec, ec_inputs[3], host.out_vars[5] * base_ratio)
    substitute_component_input(ec, ec_inputs[4], host.out_vars[10])
    substitute_component_input(ec, ec_inputs[5], host.out_vars[9])
    substitute_component_input(ec, ec_inputs[6], mech.out_vars[0])
    substitute_component_input(mech, mech_inputs[0], host.out_vars[2])
    substitute_component_input(mech, mech_inputs[1], blade.out_vars[0])
    substitute_component_input(blade, blade_inputs[0], Const(1.) + mech.out_vars[0])
    substitute_component_input(blade, blade_inputs[1], Const(1.) + speed_reference)
    substitute_component_input(blade, blade_inputs[2], ec.out_vars[2])
    for component in (ec, mech, blade):
        host.state_vars.extend(component.state_vars)
        host.diff_vars.extend(component.diff_vars)
        host.state_eqs.extend(component.state_eqs)
        host.algebraic_vars.extend(component.algebraic_vars)
        host.algebraic_eqs.extend(component.algebraic_eqs)
        host.init_eqs.update(component.init_eqs)
        host.diff_init_eqs.update(component.diff_init_eqs)
        host.post_init_seed_eqs.update(component.post_init_seed_eqs)
        host.event_dict.update(component.event_dict)
        host.parameters.update(component.parameters)
        host.mode_dict.update(component.mode_dict)
        host.state_limits.update(component.state_limits)
    return generator
