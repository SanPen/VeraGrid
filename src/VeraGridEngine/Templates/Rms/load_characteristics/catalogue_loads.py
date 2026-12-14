# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Catalogue load builders initialized from the assigned solved load."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.load import build_load_template
from VeraGridEngine.Templates.Rms.load_characteristics.pq import build_pq_template
from VeraGridEngine.Templates.Rms.load_characteristics.zip import build_zip_template
from VeraGridEngine.Templates.Rms.load_characteristics.mixed import build_mixed_template
from VeraGridEngine.Templates.Rms.load_characteristics.frequency_dependent import build_frequency_dependent_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_generic_non_linear import build_load_generic_non_linear_template
from VeraGridEngine.IO.cim.cgmes.dynamics.schema import GenericNonLinearLoadModelKind
from VeraGridEngine.Templates.Rms.load_characteristics.voltage_dependent import build_voltage_dependent_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_switch import build_load_switch_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_variation import build_load_variation_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import ParamPowerFlowReferenceType, VarPowerFlowReferenceType


def _initialize_from_solved_load(template: RmsModelTemplate) -> RmsModelTemplate:
    """Set retained ZIP coefficients from generation-positive solved P/Q.

    :param template: Source-compatible default load.
    :return: The configured template.
    """
    block: Block = template.block
    active: Var = block.external_mapping[VarPowerFlowReferenceType.P]
    reactive: Var = block.external_mapping[VarPowerFlowReferenceType.Q]
    del block.init_eqs[active]
    del block.init_eqs[reactive]
    voltage: Var = block.external_mapping[VarPowerFlowReferenceType.Vm]
    del block.init_eqs[voltage]
    initial_current: Var = next(var for var in block.event_dict if var.name.startswith('S_I_re_'))
    initial_admittance: Var = next(var for var in block.event_dict if var.name.startswith('S_Y_im_'))
    block.event_dict[initial_current] = -active / voltage
    block.event_dict[initial_admittance] = -reactive / (voltage * voltage)
    return template


def build_catalogue_load_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build a ZIP load initialized at its assigned power-flow operating point.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Initialized load template.
    """
    return _initialize_from_solved_load(build_load_template(vf, name=name))


def build_catalogue_load_switch_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build a switched ZIP load initialized at its solved operating point.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Initialized load template.
    """
    return _initialize_from_solved_load(build_load_switch_template(vf, name=name))


def build_catalogue_load_variation_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build a varying ZIP load initialized at its solved operating point.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Initialized load template.
    """
    return _initialize_from_solved_load(build_load_variation_template(vf, name=name))


def _adapt_psat_load(template: RmsModelTemplate, vf: VarFactory, normalize_pq: bool) -> RmsModelTemplate:
    """Adapt a PSAT load to generation-positive solved network injections.

    :param template: Source-compatible load template.
    :param vf: Shared variable factory.
    :param normalize_pq: Normalize threshold-mode PQ to its initial voltage.
    :return: Adapted template.
    """
    block: Block = template.block
    active: Var = block.external_mapping[VarPowerFlowReferenceType.P]
    reactive: Var = block.external_mapping[VarPowerFlowReferenceType.Q]
    voltage: Var = block.external_mapping[VarPowerFlowReferenceType.Vm]
    angle: Var = block.external_mapping[VarPowerFlowReferenceType.Va]
    injected_active: Var = vf.add_var('P_injection_' + template.name, reference=VarPowerFlowReferenceType.P)
    injected_reactive: Var = vf.add_var('Q_injection_' + template.name, reference=VarPowerFlowReferenceType.Q)
    block.external_mapping[VarPowerFlowReferenceType.P] = injected_active
    block.external_mapping[VarPowerFlowReferenceType.Q] = injected_reactive
    block.algebraic_vars.extend([injected_active, injected_reactive])
    block.algebraic_eqs.extend([injected_active - (-active), injected_reactive - (-reactive)])
    del block.init_eqs[voltage]
    del block.init_eqs[angle]
    p0: Var = next(var for var in block.event_dict if var.name.startswith('P_0_'))
    q0: Var = next(var for var in block.event_dict if var.name.startswith('Q_0_'))
    v0: Var = next(var for var in block.event_dict if var.name.startswith('v_0_'))
    sb: Var = next(var for var in block.event_dict if var.name.startswith('S_b_'))
    factor: Expr
    if normalize_pq:
        vmax: Var = next(var for var in block.event_dict if var.name.startswith('Vmax_'))
        vmin: Var = next(var for var in block.event_dict if var.name.startswith('Vmin_'))
        above: Expr = sym.heaviside(voltage - vmax)
        below: Expr = sym.heaviside(vmin - voltage)
        factor = (above * (voltage / vmax) ** Const(2.) + below * (voltage / vmin) ** Const(2.)
                  + Const(1.) - above - below)
    else:
        factor = Const(1.)
    block.event_dict[p0] = -injected_active * sb / factor
    block.event_dict[q0] = -injected_reactive * sb / factor
    block.event_dict[v0] = voltage
    return template


def build_catalogue_psat_voltage_dependent_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build a PSAT voltage-dependent load at the solved network injection.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Adapted voltage-dependent load.
    """
    return _adapt_psat_load(build_voltage_dependent_template(vf, name=name), vf, False)


def build_catalogue_psat_pq_limited_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build a PSAT PQ load with quadratic behavior outside voltage limits.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Adapted voltage-limited PQ load.
    """
    return _adapt_psat_load(build_pq_template(vf, name=name, forcePQ=False), vf, True)


def build_catalogue_psat_mixed_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build the PSAT Mixed load using the solved network operating point.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Adapted mixed load.
    """
    return _adapt_psat_frequency_load(build_mixed_template(vf, name=name), vf)


def _adapt_psat_frequency_load(template: RmsModelTemplate, vf: VarFactory) -> RmsModelTemplate:
    """Set solved angle and actual base frequency on a frequency-sensitive load.

    :param template: Source-compatible frequency-sensitive load.
    :param vf: Shared variable factory.
    :return: Adapted frequency-sensitive load.
    """
    template = _adapt_psat_load(template, vf, False)
    block: Block = template.block
    angle: Var = block.external_mapping[VarPowerFlowReferenceType.Va]
    angle0: Var = next(var for var in block.event_dict if var.name.startswith('angle_0_'))
    frequency: Var = next(var for var in block.event_dict if var.name.startswith('fn_'))
    block.event_dict[angle0] = angle
    block.api_obj_mapping[ParamPowerFlowReferenceType.freq] = frequency
    return template



def build_catalogue_exponential_recovery_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Configure the existing generic recovery model from the solved load.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Existing recovery model with catalogue defaults.
    """
    template: RmsModelTemplate = build_load_generic_non_linear_template(
        vfactory=vf, name=name, model_kind=GenericNonLinearLoadModelKind.exponentialRecovery,
    )
    parameter_block: Block = template.block.children[0]
    runtime: Block = template.block.children[1]
    active: Var = runtime.external_mapping[VarPowerFlowReferenceType.P]
    reactive: Var = runtime.external_mapping[VarPowerFlowReferenceType.Q]
    voltage: Var = runtime.external_mapping[VarPowerFlowReferenceType.Vm]
    p0: Var = next(var for var in parameter_block.event_dict if var.name.startswith('LoadGenericNonLinear.P0_'))
    q0: Var = next(var for var in parameter_block.event_dict if var.name.startswith('LoadGenericNonLinear.Q0_'))
    v0: Var = next(var for var in parameter_block.event_dict if var.name.startswith('LoadGenericNonLinear.V0_'))
    del parameter_block.api_obj_mapping[ParamPowerFlowReferenceType.Pl0]
    del parameter_block.api_obj_mapping[ParamPowerFlowReferenceType.Ql0]
    del runtime.init_eqs[active]
    del runtime.init_eqs[reactive]
    parameter_block.event_dict[p0] = active
    parameter_block.event_dict[q0] = reactive
    parameter_block.event_dict[v0] = voltage
    defaults: dict[str, float] = {'tp': 1., 'tq': 1., 'ls': 2., 'lt': 1.5, 'bs': 2., 'bt': 1.5}
    for key, value in defaults.items():
        parameter: Var = next(var for var in parameter_block.event_dict
                              if var.name.startswith('LoadGenericNonLinear.' + key + '_'))
        parameter_block.event_dict[parameter] = vf.add_const(value)
    return template


def build_catalogue_psat_frequency_dependent_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build the PSAT frequency-dependent load at its solved operating point.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Adapted frequency-dependent load.
    """
    return _adapt_psat_frequency_load(build_frequency_dependent_template(vf, name=name), vf)


def build_catalogue_psat_zip_template(vf: VarFactory, name: str | None = None) -> RmsModelTemplate:
    """Build the PSAT ZIP load at its solved network operating point.

    :param vf: Shared variable factory.
    :param name: Optional model name.
    :return: Adapted ZIP load.
    """
    template: RmsModelTemplate = _adapt_psat_load(build_zip_template(vf, name=name), vf, False)
    block: Block = template.block
    p0: Var = next(var for var in block.event_dict if var.name.startswith('P_0_'))
    q0: Var = next(var for var in block.event_dict if var.name.startswith('Q_0_'))
    pz: Var = next(var for var in block.event_dict if var.name.startswith('Pz_'))
    pi: Var = next(var for var in block.event_dict if var.name.startswith('Pi_'))
    pp: Var = next(var for var in block.event_dict if var.name.startswith('Pp_'))
    qz: Var = next(var for var in block.event_dict if var.name.startswith('Qz_'))
    qi: Var = next(var for var in block.event_dict if var.name.startswith('Qi_'))
    qp: Var = next(var for var in block.event_dict if var.name.startswith('Qp_'))
    block.event_dict[p0] = block.event_dict[p0] / (pz + pi + pp)
    block.event_dict[q0] = block.event_dict[q0] / (qz + qi + qp)
    return template
