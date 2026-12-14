# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL NoLimit, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Pass-through (no current limit) block for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_regfma1_no_limit_template(
    vf: VarFactory,
    name: str | None = None,
    R_a: float = 1e-3,
    X_d: float = 0.2,
    Imax: float = 2.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 NoLimit pass-through current limiter interface.

    Passes the droop voltage command ``(Emag, Eang)`` directly to
    ``(ElimMag, ElimAng)`` while reporting ``I_unlim`` and ``I_mag``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R_a: Internal source resistance in pu on machine base.
    :param X_d: Internal source d-axis reactance in pu on machine base.
    :param Imax: Maximum transient current magnitude in pu on machine base.
    :return: Algebraic pass-through current limiter template.
    :raises ValueError: Nonfinite parameters or negative current limit.
    """
    if not (math.isfinite(R_a) and math.isfinite(X_d) and math.isfinite(Imax)):
        raise ValueError('NoLimit parameters must be finite')
    elif Imax < 0.0:
        raise ValueError('NoLimit Imax must be nonnegative')
    elif R_a == 0.0 and X_d == 0.0:
        raise ValueError('NoLimit source impedance must be nonzero')
    else:
        pass

    instance_name: str = 'NoLimit' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare PartialCurrentLimiter parameters.
    r_a: Var = c.parameter('R_a', R_a)
    x_d: Var = c.parameter('X_d', X_d)
    i_max: Var = c.parameter('Imax', Imax)

    # Expose droop voltage command and terminal voltage inputs.
    e_mag: Var = c.input('Emag', Const(1.0))
    e_ang: Var = c.input('Eang', Const(0.0))
    v_mag: Var = c.input('V', Const(1.0))
    v_ang: Var = c.input('anglev', Const(0.0))

    # Pass droop voltage command through unchanged.
    e_lim_mag: Var = c.algebraic('ElimMag', e_mag, e_mag)
    e_lim_ang: Var = c.algebraic('ElimAng', e_ang, e_ang)

    # Compute PartialCurrentLimiter diagnostic currents I_unlim and I_mag.
    z_a: Expr = sym.sqrt(r_a ** 2 + x_d ** 2)
    d_er: Expr = e_mag * sym.cos(e_ang) - v_mag * sym.cos(v_ang)
    d_ei: Expr = e_mag * sym.sin(e_ang) - v_mag * sym.sin(v_ang)
    i_unlim_expr: Expr = sym.safe_divide(sym.sqrt(d_er ** 2 + d_ei ** 2), z_a, Const(1.0))
    i_unlim: Var = c.algebraic('I_unlim', i_unlim_expr, i_unlim_expr)
    c.algebraic('I_mag', i_unlim_expr, i_unlim_expr)
    c.algebraic('limited', sym.heaviside(i_unlim - i_max), sym.heaviside(i_unlim - i_max))

    return c.finish((e_lim_mag, e_lim_ang), 'REGFMA1 no-limit current limiter pass-through')
