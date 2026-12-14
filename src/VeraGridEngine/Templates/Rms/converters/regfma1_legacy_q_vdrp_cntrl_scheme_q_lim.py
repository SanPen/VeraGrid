# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Legacy REGFMA1 reactive-power and voltage droop control."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_q_vdrp_cntrl_scheme_q_lim import build_regfma1_q_vdrp_cntrl_scheme_q_lim_template
from VeraGridEngine.Utils.Symbolic.symbolic import Var


def build_regfma1_legacy_q_vdrp_cntrl_scheme_q_lim_template(
        vf: VarFactory, name: str | None = None, Tr: float = .01,
        Tvf: float | None = None, EMax: float = 1.15, EMin: float = 0.,
        QVFlag_val_k: bool = True, VFlag_val_k: bool = True,
        kpv: float = .01, kiv: float = 5.86, mq: float = .05,
        Qmax: float = .44, Qmin: float = -.44,
        kpqmax: float = 1., kiqmax: float = 20.,
) -> RmsModelTemplate:
    """Build the Q-v droop scheme with legacy reactive-limiter initialization.

    The historical upstream base-class path is absent from the source tree;
    the surviving base is used with the legacy limiter's equations.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Tr: Reactive-power measurement filter time.
    :param Tvf: Voltage measurement filter time, or ``Tr`` when omitted.
    :param EMax: Upper internal-voltage bound.
    :param EMin: Lower internal-voltage bound.
    :param QVFlag_val_k: Reference selector.
    :param VFlag_val_k: Voltage regulator selector.
    :param kpv: Voltage proportional gain.
    :param kiv: Voltage integral gain.
    :param mq: Reactive-power droop gain.
    :param Qmax: Upper reactive-power bound.
    :param Qmin: Lower reactive-power bound.
    :param kpqmax: Limiter proportional gain.
    :param kiqmax: Limiter integral gain.
    :return: Droop controller with legacy reactive-power limiting.
    """
    template: RmsModelTemplate = build_regfma1_q_vdrp_cntrl_scheme_q_lim_template(
        vf, name, Tr, Tvf, EMax, EMin, QVFlag_val_k, VFlag_val_k,
        kpv, kiv, mq, Qmax, Qmin, kpqmax, kiqmax)
    instance: str = 'QVdrpCntrlSchemeQLim' if name is None else name
    variables: dict[str, Var] = dict((variable.name, variable) for variable in template.block.event_dict)
    upper: Var = next(variable for variable in template.block.state_vars
                      if variable.name == 'lim_kiqmax_Qmax_' + instance + '_qlimiter')
    lower: Var = next(variable for variable in template.block.state_vars
                      if variable.name == 'lim_kiqmax_Qmin_' + instance + '_qlimiter')
    initial: Var = template.block.in_vars[0]
    template.block.init_eqs[upper] = variables['Qmax_' + instance] - initial
    template.block.init_eqs[lower] = variables['Qmin_' + instance] - initial
    limiter_output: Var = next(variable for variable in template.block.algebraic_vars
                               if variable.name == 'Qlim_out_' + instance + '_qlimiter')
    limiter_index: int = template.block.algebraic_vars.index(limiter_output)
    template.block.init_eqs[limiter_output] = template.block.algebraic_eqs[limiter_index].right
    return template
