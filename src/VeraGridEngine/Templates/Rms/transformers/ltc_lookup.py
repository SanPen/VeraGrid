# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LTC_lookup, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Lookup block for load tap changing transformer implementation."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def ltc_lookup_expression(u: Expr, uplim: Expr, downlim: Expr) -> Expr:
    """Build the symbolic three-level lookup expression for an LTC controller.

    Outputs ``1`` when ``u > uplim``, ``-1`` when ``u < downlim``, and ``0``
    inside the closed deadband ``[downlim, uplim]``.

    :param u: Input error signal expression.
    :param uplim: Upper threshold expression.
    :param downlim: Lower threshold expression.
    :return: Symbolic lookup output expression.
    """
    # Strict heaviside indicators give +1 above uplim, -1 below downlim, and 0 in between.
    return sym.heaviside(u - uplim) - sym.heaviside(downlim - u)


def build_ltc_lookup_template(
    vf: VarFactory,
    name: str | None = None,
    uplim: float = 0.01,
    downlim: float = -0.01,
) -> RmsModelTemplate:
    """Build the ``LTC_lookup`` symbolic RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param uplim: Upper deadband threshold.
    :param downlim: Lower deadband threshold.
    :return: Single-input, single-output lookup template.
    :raises ValueError: Nonfinite or misordered lookup thresholds.
    """
    if not math.isfinite(uplim) or not math.isfinite(downlim):
        raise ValueError('LTC_lookup thresholds must be finite')
    elif downlim > uplim:
        raise ValueError('LTC_lookup requires downlim <= uplim')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'LTC_lookup' if name is None else name)
    u: Var = c.input('u', Const(0.0))
    uplim_var: Var = c.parameter('Uplim', uplim)
    downlim_var: Var = c.parameter('Downlim', downlim)

    # Evaluate the three-level lookup both at runtime and for initialization.
    expr: Expr = ltc_lookup_expression(u, uplim_var, downlim_var)
    out: Var = c.algebraic('out', expr, expr)
    return c.finish((out,), 'Lookup block for load tap changing transformer implementation')
