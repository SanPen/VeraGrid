# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Connect the WT4 converter and electrical controller."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def connect_wt4g1_wt4e1(generator: RmsModelTemplate, controller: RmsModelTemplate,
                         remote_voltage: Var | None = None,
                         use_power_flow_voltage: bool = False) -> RmsModelTemplate:
    """Connect compatible WT4 blocks using their power-flow operating point.

    Both blocks are consumed: their input bindings and the generator block are
    modified in place. The controller references are initialized on the machine
    base from the solved generator power flow.

    :param generator: WT4G1 generator template.
    :param controller: WT4E1 electrical-control template.
    :param remote_voltage: Optional external regulated-bus voltage port.
    :param use_power_flow_voltage: Seed terminal voltage and power from the solved network.
    :return: The generator template with the controller equations attached.
    """
    host: Block = generator.block
    control: Block = controller.block
    host_inputs: list[Var] = list(host.in_vars)
    control_inputs: list[Var] = list(control.in_vars)
    if use_power_flow_voltage:
        host.init_eqs.pop(host_inputs[0], None)
        host.init_eqs.pop(host_inputs[1], None)
        host.init_eqs.pop(host.external_mapping[VarPowerFlowReferenceType.P], None)
        host.init_eqs.pop(host.external_mapping[VarPowerFlowReferenceType.Q], None)
    else:
        pass
    control_parameters: dict[str, Var] = dict((variable.name, variable) for variable in control.event_dict)
    machine_base: Var = host.api_obj_mapping[ParamPowerFlowReferenceType.generator_snom_mva]
    system_base: Var = host.api_obj_mapping[ParamPowerFlowReferenceType.Sbase]
    active_power: Var = host.external_mapping[VarPowerFlowReferenceType.P]
    reactive_power: Var = host.external_mapping[VarPowerFlowReferenceType.Q]
    voltage: Var = host.external_mapping[VarPowerFlowReferenceType.Vm]
    base_ratio: Expr = system_base / machine_base
    control.event_dict[control_parameters['p0_' + controller.name]] = active_power * base_ratio
    control.event_dict[control_parameters['q0_' + controller.name]] = reactive_power * base_ratio
    control.event_dict[control_parameters['v0_' + controller.name]] = voltage
    if remote_voltage is not None:
        if len(control_inputs) != 4:
            raise ValueError('WT4 remote voltage requires a distinct controller input')
        else:
            host.in_vars.append(remote_voltage)
            control.event_dict[control_parameters['vref0_' + controller.name]] = remote_voltage
            substitute_component_input(control, control_inputs[3], remote_voltage)
    else:
        if len(control_inputs) != 3:
            raise ValueError('WT4 controller requires an external regulated-voltage input')
        else:
            pass
    # Resolve each component's current and power signals without removing
    # the network variables that initialize their common operating point.
    substitute_component_input(host, host_inputs[2], control.out_vars[1])
    substitute_component_input(host, host_inputs[3], control.out_vars[0])
    substitute_component_input(control, control_inputs[0], host.out_vars[2])
    substitute_component_input(control, control_inputs[1], host.out_vars[3])
    substitute_component_input(control, control_inputs[2], host.out_vars[4])
    host.state_vars.extend(control.state_vars)
    host.diff_vars.extend(control.diff_vars)
    host.state_eqs.extend(control.state_eqs)
    host.algebraic_vars.extend(control.algebraic_vars)
    host.algebraic_eqs.extend(control.algebraic_eqs)
    host.init_eqs.update(control.init_eqs)
    host.diff_init_eqs.update(control.diff_init_eqs)
    host.post_init_seed_eqs.update(control.post_init_seed_eqs)
    host.event_dict.update(control.event_dict)
    host.parameters.update(control.parameters)
    host.mode_dict.update(control.mode_dict)
    host.state_limits.update(control.state_limits)
    return generator
