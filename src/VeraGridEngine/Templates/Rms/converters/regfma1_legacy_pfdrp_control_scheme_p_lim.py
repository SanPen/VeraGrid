# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Legacy REGFMA1 active-power and frequency droop control."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_pfdrp_control_scheme_p_lim import build_regfma1_pfdrp_control_scheme_p_lim_template
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_regfma1_legacy_pfdrp_control_scheme_p_lim_template(
        vf: VarFactory, name: str | None = None, f0: float = 50., mp: float = .005,
        Tr: float = .01, Pmax: float = .9, Pmin: float = 0.,
        kppmax: float = .01, kipmax: float = .1,
) -> RmsModelTemplate:
    """Build the P-f droop scheme with the legacy active limiter.

    The historical upstream base-class path is absent from the source tree;
    the surviving base is used with the legacy limiter's equations.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param f0: Nominal system frequency in hertz.
    :param mp: Active-power droop gain.
    :param Tr: Active-power filter time constant.
    :param Pmax: Upper active-power bound.
    :param Pmin: Lower active-power bound.
    :param kppmax: Proportional limiter gain.
    :param kipmax: Upper integral limiter gain.
    :return: Droop controller with legacy active-power limiting.
    """
    template: RmsModelTemplate = build_regfma1_pfdrp_control_scheme_p_lim_template(
        vf, name, f0, mp, Tr, Pmax, Pmin, kppmax, kipmax)
    instance: str = 'PfdrpControlSchemePLim' if name is None else name
    variables: dict[str, Var] = dict((variable.name, variable) for variable in template.block.event_dict)
    upper: Var = next(variable for variable in template.block.state_vars
                      if variable.name == 'lim_kipmax_Pmax_' + instance + '_plimiter')
    lower: Var = next(variable for variable in template.block.state_vars
                      if variable.name == 'lim_kipmax_Pmin_' + instance + '_plimiter')
    initial: Var = template.block.in_vars[0]
    template.block.init_eqs[upper] = variables['Pmax_' + instance] - initial
    template.block.init_eqs[lower] = variables['Pmin_' + instance] - initial
    lower_index: int = template.block.state_vars.index(lower)
    substitutions: dict[Expr | str, Expr] = {variables['kipmax_' + instance]: Const(1.)}
    template.block.state_eqs[lower_index] = template.block.state_eqs[lower_index].subs(substitutions)
    limiter_output: Var = next(variable for variable in template.block.algebraic_vars
                               if variable.name == 'Plim_out_' + instance + '_plimiter')
    limiter_index: int = template.block.algebraic_vars.index(limiter_output)
    template.block.init_eqs[limiter_output] = template.block.algebraic_eqs[limiter_index].right
    return template
