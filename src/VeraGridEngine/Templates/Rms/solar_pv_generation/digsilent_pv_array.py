# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Photovoltaic array built from the single-module characteristic."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.excitation_systems.ac9c_power_exciter import substitute_component_input
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_pv_module import (
    solve_initial_irradiance, build_pv_module_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_pv_array_template(
        vf: VarFactory, name: str | None = None, p_init: float = 448840.,
        n_series: int = 20, n_parallel: int = 140, tr: float = .01,
        u0_stc: float = 43.8, umpp_stc: float = 35., impp_stc: float = 4.58,
        isc_stc: float = 5., au: float = -.0039, ai: float = .0004,
        use_input_e: bool = False, use_input_theta: bool = False,
) -> RmsModelTemplate:
    """Build a voltage-filtered series/parallel PV module array.

    Optional weather ports follow the source ordering: irradiance then cell
    temperature when enabled. Without an irradiance port the module computes
    its constant irradiance from the requested array operating power.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param p_init: Initial array maximum power in watts.
    :param n_series: Number of series modules.
    :param n_parallel: Number of parallel module strings.
    :param tr: Array-voltage filter time constant in seconds.
    :param u0_stc: Open-circuit module voltage at standard conditions.
    :param umpp_stc: Module maximum-power voltage at standard conditions.
    :param impp_stc: Module maximum-power current at standard conditions.
    :param isc_stc: Module short-circuit current at standard conditions.
    :param au: Voltage temperature coefficient per kelvin.
    :param ai: Current temperature coefficient per kelvin.
    :param use_input_e: Expose an irradiance input in W/m².
    :param use_input_theta: Expose a module temperature input in kelvin.
    :return: Array-voltage input and array-current and MPP-voltage outputs.
    :raises ValueError: Invalid array dimensions or time constant.
    """
    if not isinstance(n_series, int) or not isinstance(n_parallel, int) or min(n_series, n_parallel) <= 0:
        raise ValueError('PV array requires positive integer series and parallel module counts')
    elif not math.isfinite(tr) or tr < 0.:
        raise ValueError('PV array voltage-filter time must be nonnegative and finite')
    else:
        pass
    instance: str = 'PVArray' if name is None else name
    p_module: float = p_init / (n_series * n_parallel)
    module: Block = build_pv_module_template(
        vf, name=instance + '_module', u0_stc=u0_stc, umpp_stc=umpp_stc,
        impp_stc=impp_stc, isc_stc=isc_stc, au=au, ai=ai,
        use_input_e=use_input_e, use_input_theta=use_input_theta, p_init=p_module,
    ).block
    irradiance: float = 1000. if use_input_e else solve_initial_irradiance(p_module, umpp_stc, impp_stc, 1000.)
    initial_mpp: float = umpp_stc * math.log(max(irradiance, 1.)) / math.log(1000.)
    control: ControlRealization = ControlRealization(vf, instance)
    voltage: Var = control.input('Uarray', Const(n_series * initial_mpp))
    time: Var = control.parameter('Tr', tr)
    series: Var = control.parameter('Nseries', float(n_series))
    parallel: Var = control.parameter('Nparallel', float(n_parallel))
    filtered_voltage: Var = control.lag('FilteredVoltage', voltage, time, tr, voltage)
    module_inputs: list[Var] = list(module.in_vars)
    substitute_component_input(module, module_inputs[0], filtered_voltage / series)
    input_index: int = 1
    if use_input_e:
        irradiance_input: Var = control.input('Irradiance', Const(1000.))
        substitute_component_input(module, module_inputs[input_index], irradiance_input)
        input_index += 1
    else:
        pass
    if use_input_theta:
        temperature_input: Var = control.input('Temperature', Const(298.15))
        substitute_component_input(module, module_inputs[input_index], temperature_input)
    else:
        pass
    current_expr: Expr = parallel * module.out_vars[0]
    mpp_expr: Expr = series * module.out_vars[1]
    current: Var = control.algebraic('Iarray', current_expr, current_expr)
    mpp: Var = control.algebraic('Vmpp_array', mpp_expr, mpp_expr)
    template: RmsModelTemplate = control.finish((current, mpp), 'OpenIPSL DIgSILENT PV array')
    template.block.state_vars.extend(module.state_vars)
    template.block.diff_vars.extend(module.diff_vars)
    template.block.state_eqs.extend(module.state_eqs)
    template.block.algebraic_vars.extend(module.algebraic_vars)
    template.block.algebraic_eqs.extend(module.algebraic_eqs)
    template.block.init_eqs.update(module.init_eqs)
    template.block.event_dict.update(module.event_dict)
    template.block.parameters.update(module.parameters)
    return template
