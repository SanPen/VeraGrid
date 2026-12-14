# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Network-connected photovoltaic array, DC link, and inverter controls."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_controller import build_controller_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_dc_bus_bar import build_dc_bus_bar_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_array import build_pv_array_template
from VeraGridEngine.Templates.Rms.solar_pv_generation.elm_genstat import build_elm_genstat_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType


def build_pv_plant_template(
        vf: VarFactory, name: str | None = None, m_b: float = 1., s_b: float = 100.,
        p_0: float = .44884, q_0: float = 0., v_0: float = 1., angle_0: float = 0.,
        n_series: int = 20, n_parallel: int = 140, tr: float = .01,
        u0_stc: float = 43.8, umpp_stc: float = 35., impp_stc: float = 4.58,
        isc_stc: float = 5., au: float = -.0039, ai: float = .0004,
        capacitance: float = .0015, kp: float = .005, tip: float = .03,
        trm: float = .001, tmpp: float = 5., id_min: float = 0., id_max: float = 1.,
        u_min: float = 200., iq_min: float = -1., iq_max: float = 1.,
        deadband: float = .1, k_frt: float = 2., i_eeg: bool = False,
        max_abs_cur: float = 1., max_iq: float = 1.,
) -> RmsModelTemplate:
    """Build the network-connected PV plant.

    Power and base arguments use MW and MVA; the array and DC link use watts,
    volts and amperes. Source ``P_0`` and ``Q_0`` are fixed initial settings,
    and must agree with the solved power flow for a steady initial condition.
    Like the source, this assembly has no PLL dynamics or FRT active-power
    reduction path; irradiance and temperature use their internal defaults.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param m_b: Plant base power in MVA.
    :param s_b: System base power in MVA.
    :param p_0: Initial generated active power in MW.
    :param q_0: Initial generated reactive power in MVAr.
    :param v_0: Initial terminal voltage magnitude.
    :param angle_0: Initial terminal voltage phase.
    :param n_series: Number of series PV modules.
    :param n_parallel: Number of parallel module strings.
    :param tr: PV array voltage-filter time in seconds.
    :param u0_stc: PV module open-circuit voltage at standard conditions.
    :param umpp_stc: PV module maximum-power voltage at standard conditions.
    :param impp_stc: PV module maximum-power current at standard conditions.
    :param isc_stc: PV module short-circuit current at standard conditions.
    :param au: PV voltage temperature coefficient.
    :param ai: PV current temperature coefficient.
    :param capacitance: DC link capacitance in farads.
    :param kp: Active current controller proportional gain.
    :param tip: Active controller integration time.
    :param trm: Controller measurement delay in seconds.
    :param tmpp: Maximum-power tracker delay in seconds.
    :param id_min: Minimum active current.
    :param id_max: Maximum active current.
    :param u_min: Minimum DC reference voltage in volts.
    :param iq_min: Minimum reactive current.
    :param iq_max: Maximum reactive current.
    :param deadband: Voltage-support deadband.
    :param k_frt: Fault-support gain.
    :param i_eeg: Fault-support characteristic selector.
    :param max_abs_cur: Converter current magnitude ceiling.
    :param max_iq: Normal reactive current ceiling.
    :return: Network generator with converter control and DC-link dynamics.
    :raises ValueError: Invalid base, operating point or component settings.
    """
    if not all(math.isfinite(value) for value in (m_b, s_b, p_0, q_0, v_0, angle_0)):
        raise ValueError('PV plant base and initial conditions must be finite')
    elif m_b <= 0. or s_b <= 0. or p_0 <= 0. or v_0 <= 0.:
        raise ValueError('PV plant requires positive bases, active power and initial voltage')
    else:
        pass
    instance: str = 'PVPlant' if name is None else name
    generator: RmsModelTemplate = build_elm_genstat_template(
        vf, name=instance, M_b=m_b, S_b=s_b, P_0=p_0, Q_0=q_0, v_0=v_0, angle_0=angle_0)
    host: Block = generator.block
    control: Block = build_controller_template(
        vf, name=instance + '_control', kp=kp, tip=tip, tr=trm, tmpp=tmpp,
        id_min=id_min, id_max=id_max, u_min=u_min, iq_min=iq_min, iq_max=iq_max,
        deadband=deadband, k_frt=k_frt, i_eeg=i_eeg, max_abs_cur=max_abs_cur,
        max_iq=max_iq, uac0=v_0, id0=p_0 / (m_b * v_0), iq0=-q_0 / (m_b * v_0),
    ).block
    array: Block = build_pv_array_template(
        vf, name=instance + '_array', p_init=p_0 * 1e6, n_series=n_series,
        n_parallel=n_parallel, tr=tr, u0_stc=u0_stc, umpp_stc=umpp_stc,
        impp_stc=impp_stc, isc_stc=isc_stc, au=au, ai=ai,
    ).block
    busbar: Block = build_dc_bus_bar_template(vf, name=instance + '_dc', c=capacitance).block
    host_inputs: list[Var] = list(host.in_vars)
    control_inputs: list[Var] = list(control.in_vars)
    array_inputs: list[Var] = list(array.in_vars)
    busbar_inputs: list[Var] = list(busbar.in_vars)
    dc_voltage: Var = busbar.out_vars[0]
    system_base: Var = host.api_obj_mapping[ParamPowerFlowReferenceType.Sbase]
    converter_power: Expr = host.out_vars[0] * system_base * Const(1e6)
    # Initialize the DC link at MPP, consistent with the source steady-state
    # capacitor equation and avoiding a circular explicit initialization.
    busbar.init_eqs[dc_voltage] = array.out_vars[1]
    substitute_component_input(array, array_inputs[0], dc_voltage)
    substitute_component_input(busbar, busbar_inputs[0], converter_power)
    substitute_component_input(busbar, busbar_inputs[1], array.out_vars[0])
    substitute_component_input(control, control_inputs[0], array.out_vars[1])
    substitute_component_input(control, control_inputs[1], host.out_vars[3])
    # Child controller blocks also read the reduction signal, so retain its
    # identity as an initialized constant instead of substituting only the root.
    control.in_vars.remove(control_inputs[2])
    control.init_eqs.pop(control_inputs[2], None)
    control.event_dict[control_inputs[2]] = Const(1.)
    substitute_component_input(control, control_inputs[3], dc_voltage)
    substitute_component_input(host, host_inputs[2], control.out_vars[0])
    substitute_component_input(host, host_inputs[3], control.out_vars[1])
    host.add(control)
    host.add(array)
    host.add(busbar)
    generator.comment = 'OpenIPSL DIgSILENT PV plant, with constant weather and no PLL dynamics'
    return generator
