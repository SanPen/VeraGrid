# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Legacy REGFMA1 reactive-power limiter."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_qlimiter import build_regfma1_qlimiter_template
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var


def build_regfma1_legacy_qlimiter_template(
        vf: VarFactory, name: str | None = None, Qmax: float = .44,
        Qmin: float = -.44, kpqmax: float = 3., kiqmax: float = 20.,
) -> RmsModelTemplate:
    """Build the legacy reactive limiter with its original initial integrals.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Qmax: Upper reactive-power bound.
    :param Qmin: Lower reactive-power bound.
    :param kpqmax: Proportional gain for both branches.
    :param kiqmax: Integral gain for both branches.
    :return: Two-input legacy reactive-power limiter.
    """
    template: RmsModelTemplate = build_regfma1_qlimiter_template(vf, name, Qmax, Qmin, kpqmax, kiqmax)
    instance_name: str = 'Qlimiter' if name is None else name
    variables: dict[str, Var] = dict((variable.name, variable) for variable in template.block.event_dict)
    initial: Var = template.block.in_vars[1]
    # Unlike the newer component, the legacy source initializes from Q0.
    template.block.init_eqs[template.block.state_vars[0]] = variables['Qmax_' + instance_name] - initial
    template.block.init_eqs[template.block.state_vars[1]] = variables['Qmin_' + instance_name] - initial
    equation: BinOp = template.block.algebraic_eqs[0]
    template.block.init_eqs[template.block.out_vars[0]] = equation.right
    return template
