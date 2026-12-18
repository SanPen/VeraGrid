# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Local REGCA1 and REECB1 current-source assembly."""

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.renewable_controls.regca1_low_voltage import (
    Regca1LowVoltageSettings, build_regca1_low_voltage_template,
)
from VeraGridEngine.Templates.Rms.renewable_controls.repca1_reactive_plant import (
    Repca1ReactivePlantSettings, build_repca1_reactive_plant_template,
)
from VeraGridEngine.Templates.Rms.renewable_controls.repca1_active_plant import (
    Repca1ActivePlantSettings, build_repca1_active_plant_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, RmsProblemTypes, VarPowerFlowReferenceType


def build_reecb1_local_assembly(vf: VarFactory, electrical: RmsModelTemplate,
                                converter_settings: Regca1LowVoltageSettings,
                                name: str = 'REGCA1 REECB1',
                                plant_settings: Repca1ReactivePlantSettings | None = None,
                                plant_active_settings: Repca1ActivePlantSettings | None = None) -> RmsModelTemplate:
    """Connect a REECB1 controller to a local polar RMS current source.

    This structural helper does not establish source-parameter equivalence;
    callers must validate the supported controller modes before using it.

    :param vf: Shared variable factory.
    :param electrical: Fresh REECB1 template with its ten ordered inputs.
    :param converter_settings: REGCA1 converter settings.
    :param name: Assembly name.
    :param plant_settings: Optional local reactive plant controller.
    :param plant_active_settings: Optional plant active path; nonzero frequency droop is not connected.
    :return: Connected current-source template.
    :raises ValueError: Unexpected controller interface.
    """
    host_template: RmsModelTemplate = build_regca1_low_voltage_template(
        vf, name, converter_settings, RmsProblemTypes.PowerBalanceVectorized)
    host: Block = host_template.block
    controller: Block = electrical.block
    if len(controller.in_vars) != 10 or len(controller.out_vars) != 2:
        raise ValueError('REECB1 local assembly requires ten inputs and two current outputs')
    else:
        pass
    commands: list[Var] = list(host.event_dict)[:2]
    ip_initial_expr: Expr = host.event_dict[commands[0]]
    iq_initial_expr: Expr = host.event_dict[commands[1]]
    voltage: Var = host.external_mapping[VarPowerFlowReferenceType.Vm]
    power: Var = host.external_mapping[VarPowerFlowReferenceType.P]
    reactive: Var = host.external_mapping[VarPowerFlowReferenceType.Q]
    machine_mva: Var = host.api_obj_mapping[ParamPowerFlowReferenceType.generator_snom_mva]
    system_mva: Var = host.api_obj_mapping[ParamPowerFlowReferenceType.Sbase]
    ratio: Expr = system_mva / machine_mva
    p_initial: Var = vf.add_var('InitialP_' + name)
    q_initial: Var = vf.add_var('InitialQ_' + name)
    v_initial: Var = vf.add_var('InitialV_' + name)
    ip_initial: Var = vf.add_var('InitialIp_' + name)
    iq_initial: Var = vf.add_var('InitialIq_' + name)
    power_reference: Var = vf.add_var('PowerReference_' + name)
    host.event_dict[p_initial] = power * ratio
    host.event_dict[q_initial] = reactive * ratio
    host.event_dict[v_initial] = voltage
    host.event_dict[ip_initial] = ip_initial_expr
    host.event_dict[iq_initial] = iq_initial_expr
    host.event_dict[power_reference] = p_initial
    reactive_reference: Expr = q_initial
    if plant_settings is not None:
        plant_order: Var = vf.add_var('PlantReactiveOrder_' + name)
        host.event_dict[plant_order] = q_initial
        plant: RmsModelTemplate = build_repca1_reactive_plant_template(vf, name + ' plant', plant_settings)
        plant_ports: list[Var] = list(plant.block.in_vars)
        plant_signals: tuple[Expr, ...] = (reactive * ratio, plant_order, voltage, v_initial, power * ratio)
        for port, signal in zip(plant_ports, plant_signals, strict=True):
            substitute_component_input(plant.block, port, signal)
        host.add(plant.block)
        reactive_reference = plant.block.out_vars[0]
    else:
        pass
    active_reference: Expr = power_reference
    if plant_active_settings is not None:
        if plant_active_settings.frequency_enabled and (plant_active_settings.ddn != 0. or plant_active_settings.dup != 0.):
            raise ValueError('REECB1 plant frequency control requires a live bus-frequency measurement')
        else:
            pass
        active_plant: RmsModelTemplate = build_repca1_active_plant_template(
            vf, name + ' plant active', plant_active_settings)
        active_ports: list[Var] = list(active_plant.block.in_vars)
        active_signals: tuple[Expr, ...] = (power * ratio, power_reference, Const(1.), Const(1.))
        for port, signal in zip(active_ports, active_signals, strict=True):
            substitute_component_input(active_plant.block, port, signal)
        host.add(active_plant.block)
        if plant_active_settings.frequency_enabled:
            active_reference = active_plant.block.out_vars[0]
        else:
            pass
    else:
        pass
    ports: list[Var] = list(controller.in_vars)
    signals: tuple[Expr, ...] = (p_initial, q_initial, v_initial, ip_initial, -iq_initial,
                                  voltage, power * ratio, reactive_reference, reactive * ratio, active_reference)
    for port, signal in zip(ports, signals, strict=True):
        substitute_component_input(controller, port, signal)
    host.event_dict.pop(commands[0])
    host.event_dict.pop(commands[1])
    host.algebraic_vars.extend(commands)
    host.algebraic_eqs.append(commands[0] - controller.out_vars[1])
    host.algebraic_eqs.append(commands[1] - controller.out_vars[0])
    host.init_eqs[commands[0]] = ip_initial
    host.init_eqs[commands[1]] = iq_initial
    host.init_eqs[host.state_vars[1]] = iq_initial
    host.add(controller)
    return host_template


def connect_reecb1_irradiance(template: RmsModelTemplate, irradiance: RmsModelTemplate) -> None:
    """Drive the local PV power reference from an irradiance-to-power component.

    Both components are consumed by this connection. The irradiance block must
    have embedded profiles so the completed generator has no open profile ports.
    Its initial output should match the solved generator power on machine base.

    :param template: Connected REGCA1/REECB1 generator template.
    :param irradiance: Irradiance-to-power template with one power output.
    :raises ValueError: Missing reference or incompatible profile interface.
    """
    host: Block = template.block
    profile: Block = irradiance.block
    references: list[Var] = list(variable for variable in host.event_dict
                                 if variable.name.startswith('PowerReference_'))
    if len(references) != 1 or len(profile.out_vars) != 1 or profile.in_vars:
        raise ValueError('PV irradiance connection requires one local reference and two embedded profiles')
    else:
        reference: Var = references[0]
        host.event_dict.pop(reference)
        host.algebraic_vars.append(reference)
        host.algebraic_eqs.append(reference - profile.out_vars[0])
        host.init_eqs[reference] = profile.out_vars[0]
        host.add(profile)
