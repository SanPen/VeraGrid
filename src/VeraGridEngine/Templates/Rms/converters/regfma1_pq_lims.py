# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""REGFMA1 converter with active and reactive power overload limiters."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gfm import build_vsi_ofor_gfm_template
from VeraGridEngine.Templates.Rms.converters.regfma1_light import connect_regfma1_droops
from VeraGridEngine.Templates.Rms.converters.regfma1_pfdrp_control_scheme_p_lim import build_regfma1_pfdrp_control_scheme_p_lim_template
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp_cntrl_scheme_q_lim import build_regfma1_q_vdrp_cntrl_scheme_q_lim_template
from VeraGridEngine.Templates.Rms.converters.regfma1_clamp_or_virtual_resistor import build_regfma1_clamp_or_virtual_resistor_template
from VeraGridEngine.Templates.Rms.converters.vsi_ofor_gf_mw_fcl import FaultCurrentLimitMode
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var


def connect_regfma1_fault_limiter(template: RmsModelTemplate, vf: VarFactory, R_a: float,
                                    X_d: float, Imax: float, mode: FaultCurrentLimitMode,
                                    report_commanded_voltage: bool = False) -> RmsModelTemplate:
    """Place the source limiter between the droop commands and voltage source.

    :param template: Connected P/Q droop converter.
    :param vf: Shared symbolic variable factory.
    :param R_a: Machine-base resistance.
    :param X_d: Machine-base reactance.
    :param Imax: Machine-base current limit.
    :param mode: Clamp or virtual-resistor strategy.
    :param report_commanded_voltage: Expose droop voltage rather than limited source voltage.
    :return: Source template with the current limiter connected.
    """
    if not isinstance(mode, FaultCurrentLimitMode):
        raise ValueError('Fault current limiter mode is invalid')
    else:
        pass
    host: Block = template.block
    droop_voltage: Var = next(variable for variable in host.algebraic_vars if variable.name.startswith('Edroop_'))
    droop_angle: Var = next(variable for variable in host.state_vars if variable.name.startswith('delta_droop_'))
    limiter: Block = build_regfma1_clamp_or_virtual_resistor_template(
        vf, template.name + '_currentLimiter', R_a, X_d, Imax,
        useVirtualResistor=mode is FaultCurrentLimitMode.VIRTUAL_RESISTOR).block
    source_resistance: Var = next(variable for variable in host.parameters if variable.name == 'R_a')
    source_reactance: Var = next(variable for variable in host.parameters if variable.name == 'X_d')
    limiter_resistance: Var = next(variable for variable in limiter.event_dict if variable.name.startswith('R_a_'))
    limiter_reactance: Var = next(variable for variable in limiter.event_dict if variable.name.startswith('X_d_'))
    limiter.event_dict[limiter_resistance] = source_resistance
    limiter.event_dict[limiter_reactance] = source_reactance
    ports: list[Var] = list(limiter.in_vars)
    substitute_component_input(limiter, ports[0], droop_voltage)
    substitute_component_input(limiter, ports[1], droop_angle)
    substitute_component_input(limiter, ports[2], host.in_vars[0])
    substitute_component_input(limiter, ports[3], host.in_vars[1])
    substitution: dict[Expr | str, Expr] = dict(((droop_voltage, limiter.out_vars[0]),
                                               (droop_angle, limiter.out_vars[1])))
    # Only the source phasor equations change; the controls keep their own signals.
    host.algebraic_eqs[2] = host.algebraic_eqs[2].subs(substitution)
    host.algebraic_eqs[3] = host.algebraic_eqs[3].subs(substitution)
    if report_commanded_voltage:
        # Internal-limiter variants report the unlimited droop command.
        host.algebraic_eqs[4] = host.out_vars[4] - droop_voltage
        host.algebraic_eqs[5] = host.out_vars[5] - droop_angle
    else:
        pass
    host.algebraic_vars.extend(limiter.algebraic_vars)
    host.algebraic_eqs.extend(limiter.algebraic_eqs)
    host.init_eqs.update(limiter.init_eqs)
    host.event_dict.update(limiter.event_dict)
    host.parameters.update(limiter.parameters)
    return template


def build_regfma1_pq_lims_template(
        vf: VarFactory, name: str | None = None, S_b: float = 100e6, M_b: float = 100e6,
        R_a: float = .001, X_d: float = .2, P_0: float = 40e6, Q_0: float = 5.416582e6,
        v_0: float = 1., f0: float = 50., mp: float = .01, Tr: float = .1,
        qTr: float = .01, Tvf: float | None = None, EMax: float = 1.15, EMin: float = 0.,
        kpv: float = .01, kiv: float = 5.86, mq: float = .01,
        Pmax: float = .9, Pmin: float = 0., kppmax: float = .01, kipmax: float = .1,
        Qmax: float = .44, Qmin: float = -.44, kpqmax: float = 1., kiqmax: float = 20.,
        QVFlag_val_k: bool = True, VFlag_val_k: bool = True,
) -> RmsModelTemplate:
    """Build the grid-forming source with P and Q overload controls.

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
    :param Pmax: Upper active-power limit.
    :param Pmin: Lower active-power limit.
    :param kppmax: Active overload proportional gain.
    :param kipmax: Active overload integral gain.
    :param Qmax: Upper reactive-power limit.
    :param Qmin: Lower reactive-power limit.
    :param kpqmax: Reactive overload proportional gain.
    :param kiqmax: Reactive overload integral gain.
    :param QVFlag_val_k: Select the source Q reference mode.
    :param VFlag_val_k: Select the source voltage-control mode.
    :return: Network-connected REGFMA1 with P/Q limiters.
    """
    label: str = 'REGFMA1PQLims' if name is None else name
    template: RmsModelTemplate = build_vsi_ofor_gfm_template(vf, label, S_b, M_b, R_a, X_d, P_0, Q_0, v_0)
    active: Block = build_regfma1_pfdrp_control_scheme_p_lim_template(
        vf, label + '_Pdroop', f0, mp, Tr, Pmax, Pmin, kppmax, kipmax).block
    reactive: Block = build_regfma1_q_vdrp_cntrl_scheme_q_lim_template(
        vf, label + '_Qdroop', qTr, Tvf, EMax, EMin, QVFlag_val_k, VFlag_val_k,
        kpv, kiv, mq, Qmax, Qmin, kpqmax, kiqmax).block
    connect_regfma1_droops(template, active, reactive)
    template.comment = 'OpenIPSL REGFMA1 grid-forming converter with P/Q limiters'
    return template
