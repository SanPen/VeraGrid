# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""REGFMA1 light grid-forming converter without power or fault limits."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gfm import build_vsi_ofor_gfm_template
from VeraGridEngine.Templates.Rms.converters.regfma1_p_fdrp_scheme import build_regfma1_p_fdrp_scheme_template
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp_cntrl_scheme import build_regfma1_q_vdrp_cntrl_scheme_template
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var


def connect_regfma1_droops(template: RmsModelTemplate, active: Block, reactive: Block) -> RmsModelTemplate:
    """Connect grid-forming source measurements to active and reactive controls.

    :param template: Grid-forming voltage-source template.
    :param active: Active-power droop block.
    :param reactive: Reactive-power droop block.
    :return: Source template with the two droop blocks connected.
    """
    host: Block = template.block
    source_inputs: list[Var] = list(host.in_vars)
    source_outputs: list[Var] = list(host.out_vars)
    active_inputs: list[Var] = list(active.in_vars)
    reactive_inputs: list[Var] = list(reactive.in_vars)
    machine_base: Var = next(variable for variable in host.parameters if variable.name == 'M_b')
    system_base: Var = next(variable for variable in host.parameters if variable.name == 'S_b')
    base_ratio: Expr = system_base / machine_base
    # Connect measured powers on machine base and initial signal constants.
    substitute_component_input(active, active_inputs[0], source_outputs[8] / machine_base)
    substitute_component_input(active, active_inputs[1], source_outputs[7])
    substitute_component_input(active, active_inputs[2], source_outputs[0] * base_ratio)
    substitute_component_input(reactive, reactive_inputs[0], source_outputs[9] / machine_base)
    substitute_component_input(reactive, reactive_inputs[1], source_outputs[6])
    substitute_component_input(reactive, reactive_inputs[2], source_outputs[10])
    substitute_component_input(reactive, reactive_inputs[3], source_outputs[1] * base_ratio)
    substitute_component_input(reactive, reactive_inputs[4], source_outputs[4])
    substitute_component_input(host, source_inputs[2], reactive.out_vars[0])
    substitute_component_input(host, source_inputs[3], active.out_vars[2])
    # Preserve the external references and merge controller equations.
    controller: Block
    for controller in (active, reactive):
        host.in_vars.extend(controller.in_vars)
        host.state_vars.extend(controller.state_vars)
        host.diff_vars.extend(controller.diff_vars)
        host.state_eqs.extend(controller.state_eqs)
        host.algebraic_vars.extend(controller.algebraic_vars)
        host.algebraic_eqs.extend(controller.algebraic_eqs)
        host.init_eqs.update(controller.init_eqs)
        host.event_dict.update(controller.event_dict)
        host.parameters.update(controller.parameters)
    host.out_vars = list((source_outputs[0], source_outputs[1], source_outputs[4], source_outputs[5],
                          source_outputs[2], source_outputs[3], active.out_vars[3], reactive.out_vars[1],
                          active.out_vars[0], active.out_vars[1]))
    return template


def build_regfma1_light_template(
        vf: VarFactory, name: str | None = None, S_b: float = 100e6, M_b: float = 100e6,
        R_a: float = .001, X_d: float = .2, P_0: float = 40e6, Q_0: float = 5.416582e6,
        v_0: float = 1., f0: float = 50., mp: float = .01, Tr: float = .1,
        qTr: float = .01, Tvf: float | None = None, EMax: float = 1.15, EMin: float = 0.,
        kpv: float = .01, kiv: float = 5.86, mq: float = .01,
) -> RmsModelTemplate:
    """Build the unprotected voltage source with P-f and Q-v droop controls.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: System power base in VA.
    :param M_b: Source rating in VA.
    :param R_a: Machine-base source resistance.
    :param X_d: Machine-base source reactance.
    :param P_0: Initial active-power constant in watts.
    :param Q_0: Initial reactive-power constant in vars.
    :param v_0: Initial terminal voltage magnitude.
    :param f0: Synchronous frequency in hertz.
    :param mp: Active-power frequency droop.
    :param Tr: Active-power measurement time constant.
    :param qTr: Reactive-power measurement time constant.
    :param Tvf: Voltage measurement time constant, or qTr when omitted.
    :param EMax: Upper internal-voltage command.
    :param EMin: Lower internal-voltage command.
    :param kpv: Voltage proportional gain.
    :param kiv: Voltage integral gain.
    :param mq: Reactive-power voltage droop.
    :return: Network-connected REGFMA1 light converter.
    """
    label: str = 'REGFMA1Light' if name is None else name
    template: RmsModelTemplate = build_vsi_ofor_gfm_template(vf, label, S_b, M_b, R_a, X_d, P_0, Q_0, v_0)
    active: Block = build_regfma1_p_fdrp_scheme_template(vf, label + '_Pdroop', f0, mp, Tr).block
    reactive: Block = build_regfma1_q_vdrp_cntrl_scheme_template(
        vf, label + '_Qdroop', qTr, Tvf, EMax, EMin, True, True, kpv, kiv, mq).block
    connect_regfma1_droops(template, active, reactive)
    template.comment = 'OpenIPSL REGFMA1 light grid-forming converter'
    return template
