# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LTC_deadband, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Deadband block for load tap changing transformer implementation."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def ltc_deadband_expression(u: Expr, uplim: Expr, downlim: Expr) -> Expr:
    """Build the symbolic deadband output expression for an LTC controller.

    Outputs ``1`` when ``u > uplim`` or ``u < downlim``, and ``-100`` inside
    the closed deadband ``[downlim, uplim]``.

    :param u: Input error signal expression.
    :param uplim: Upper deadband threshold expression.
    :param downlim: Lower deadband threshold expression.
    :return: Symbolic deadband output expression.
    """
    # VeraGrid's heaviside(x) is 1 only for strictly positive x, so the two
    # indicators are mutually exclusive whenever downlim <= uplim.
    outside: Expr = sym.heaviside(u - uplim) + sym.heaviside(downlim - u)
    return Const(-100.0) + Const(101.0) * outside


def build_ltc_deadband_template(
    vf: VarFactory,
    name: str | None = None,
    uplim: float = 0.01,
    downlim: float = -0.01,
) -> RmsModelTemplate:
    """Build the ``LTC_deadband`` symbolic RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param uplim: Upper deadband threshold.
    :param downlim: Lower deadband threshold.
    :return: Single-input, single-output deadband template.
    :raises ValueError: Nonfinite or misordered deadband thresholds.
    """
    if not math.isfinite(uplim) or not math.isfinite(downlim):
        raise ValueError('LTC_deadband thresholds must be finite')
    elif downlim > uplim:
        raise ValueError('LTC_deadband requires downlim <= uplim')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'LTC_deadband' if name is None else name)
    u: Var = c.input('u', Const(0.0))
    uplim_var: Var = c.parameter('Uplim', uplim)
    downlim_var: Var = c.parameter('Downlim', downlim)

    # Evaluate the deadband both at runtime and for equilibrium initialization.
    expr: Expr = ltc_deadband_expression(u, uplim_var, downlim_var)
    signal: Var = c.algebraic('signal', expr, expr)
    return c.finish((signal,), 'Deadband block for load tap changing transformer implementation')
