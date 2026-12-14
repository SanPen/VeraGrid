# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Legacy REGFMA1 active-power limiter."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_regfma1_legacy_plimiter_template(
        vf: VarFactory, name: str | None = None, Pmax: float = .9,
        Pmin: float = 0., kppmax: float = .01, kipmax: float = .1,
) -> RmsModelTemplate:
    """Build the legacy active-power limiter, retaining its original initialization.

    The lower integrator has unit gain in the legacy source; its upper
    counterpart uses ``kipmax``. Initial states can lie outside their limits
    because the source explicitly disables limit enforcement at initialization.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Pmax: Upper active-power bound.
    :param Pmin: Lower active-power bound.
    :param kppmax: Proportional gain for both branches.
    :param kipmax: Upper-branch integral gain.
    :return: Two-input legacy active-power limiter.
    :raises ValueError: Parameters are nonfinite or bounds are reversed.
    """
    if not all(math.isfinite(value) for value in (Pmax, Pmin, kppmax, kipmax)) or Pmin > Pmax:
        raise ValueError('Legacy power limiter requires finite parameters and ordered bounds')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'LegacyPlimiter' if name is None else name)
    filtered: Var = control.input('Pfilt', Const(0.))
    initial: Var = control.input('P0_ini', Const(0.))
    upper: Var = control.parameter('Pmax', Pmax)
    lower: Var = control.parameter('Pmin', Pmin)
    kp: Var = control.parameter('kppmax', kppmax)
    ki: Var = control.parameter('kipmax', kipmax)
    upper_state: Var = vf.add_var('UpperIntegral_' + control.name)
    lower_state: Var = vf.add_var('LowerIntegral_' + control.name)
    upper_rate: Expr = ki * (upper - filtered)
    lower_rate: Expr = lower - filtered
    # The source's integrators stop only when the derivative points outwards.
    upper_gate: Expr = Const(1.) - (Const(1.) - sym.heaviside(-upper_state)) * sym.heaviside(upper_rate)
    lower_gate: Expr = Const(1.) - (Const(1.) - sym.heaviside(lower_state)) * sym.heaviside(-lower_rate)
    control.differential(upper_state, upper_gate * upper_rate, upper - initial)
    control.differential(lower_state, lower_gate * lower_rate, lower - initial)
    output_expr: Expr = (sym.min(kp * (upper - filtered) + upper_state, Const(0.))
                         + sym.max(kp * (lower - filtered) + lower_state, Const(0.)))
    output: Var = control.algebraic('Plim_out', output_expr, output_expr)
    return control.finish((output,), 'Legacy REGFMA1 active-power limiter')
