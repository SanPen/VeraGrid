# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL CurrentLimitValue, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Current limit phasor computation for REGFMA1 current limiters."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_regfma1_current_limit_value_template(
    vf: VarFactory,
    name: str | None = None,
    R_a: float = 1e-3,
    X_d: float = 0.2,
    Imax: float = 2.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 CurrentLimitValue algebraic block.

    Computes the limited current phasor of magnitude ``Imax`` at the angle of
    the current ``(E - V) / (R_a + R_e + j*X_d)``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R_a: Internal source resistance in pu on machine base.
    :param X_d: Internal source d-axis reactance in pu on machine base.
    :param Imax: Inverter allowable maximum output current in pu on machine base.
    :return: Algebraic current-limit phasor template.
    :raises ValueError: Nonfinite parameters or negative current limit.
    """
    if not (math.isfinite(R_a) and math.isfinite(X_d) and math.isfinite(Imax)):
        raise ValueError('CurrentLimitValue parameters must be finite')
    elif Imax < 0.0:
        raise ValueError('CurrentLimitValue Imax must be nonnegative')
    else:
        pass

    instance_name: str = 'CurrentLimitValue' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare parameters for source impedance and current limit.
    r_a: Var = c.parameter('R_a', R_a)
    x_d: Var = c.parameter('X_d', X_d)
    i_max: Var = c.parameter('Imax', Imax)

    # Expose terminal voltage, internal voltage, and virtual resistance inputs.
    v_mag: Var = c.input('V', Const(1.0))
    v_ang: Var = c.input('anglev', Const(0.0))
    e_mag: Var = c.input('Emag', Const(1.1))
    e_ang: Var = c.input('Eang', Const(0.01))
    r_e: Var = c.input('R_e', Const(0.0))

    # Compute total series resistance R = R_a + R_e and voltage drop E - V.
    r_tot_expr: Expr = r_a + r_e
    r_tot: Var = c.algebraic('R', r_tot_expr, r_tot_expr)
    d_er: Expr = e_mag * sym.cos(e_ang) - v_mag * sym.cos(v_ang)
    d_ei: Expr = e_mag * sym.sin(e_ang) - v_mag * sym.sin(v_ang)

    # Solve (R + j*X_d) * (ire + j*iim) = d_er + j*d_ei explicitly.
    z2: Expr = r_tot ** 2 + x_d ** 2
    i_re_expr: Expr = sym.safe_divide(d_er * r_tot + d_ei * x_d, z2, Const(1.0))
    i_im_expr: Expr = sym.safe_divide(d_ei * r_tot - d_er * x_d, z2, Const(1.0))
    i_re: Var = c.algebraic('ire', i_re_expr, i_re_expr)
    i_im: Var = c.algebraic('iim', i_im_expr, i_im_expr)

    # Output limited current magnitude, angle, and rectangular components.
    i_max_mag: Var = c.algebraic('ImaxMag', i_max, i_max)
    i_max_ang_expr: Expr = sym.atan2(i_im, i_re)
    i_max_ang: Var = c.algebraic('ImaxAng', i_max_ang_expr, i_max_ang_expr)
    i_max_re_expr: Expr = i_max * sym.cos(i_max_ang)
    i_max_im_expr: Expr = i_max * sym.sin(i_max_ang)
    i_max_re: Var = c.algebraic('ImaxRe', i_max_re_expr, i_max_re_expr)
    i_max_im: Var = c.algebraic('ImaxIm', i_max_im_expr, i_max_im_expr)

    return c.finish(
        (i_max_re, i_max_im, i_max_ang, i_max_mag),
        'REGFMA1 current limit phasor calculation',
    )
