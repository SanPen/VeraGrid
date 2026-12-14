# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VRe, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Virtual resistance computation for REGFMA1 current limiter."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_regfma1_v_re_template(
    vf: VarFactory,
    name: str | None = None,
    R_a: float = 1e-3,
    X_d: float = 0.2,
    Imax: float = 2.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 VRe virtual resistance algebraic block.

    Computes ``R_e = sqrt(|E - V|^2 / Imax^2 - X_d^2) - R_a`` when
    ``|E - V| / |R_a + j*X_d| > Imax``, and ``0`` otherwise.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R_a: Internal source resistance in pu on machine base.
    :param X_d: Internal source d-axis reactance in pu on machine base.
    :param Imax: Inverter allowable maximum output current in pu on machine base.
    :return: Algebraic virtual-resistance template.
    :raises ValueError: Nonfinite parameters, negative resistance, or nonpositive Imax.
    """
    if not (math.isfinite(R_a) and math.isfinite(X_d) and math.isfinite(Imax)):
        raise ValueError('VRe parameters must be finite')
    elif R_a < 0.0 or Imax <= 0.0:
        raise ValueError('VRe requires nonnegative R_a and positive Imax')
    else:
        pass

    instance_name: str = 'VRe' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare parameters for source impedance and maximum current.
    r_a: Var = c.parameter('R_a', R_a)
    x_d: Var = c.parameter('X_d', X_d)
    i_max: Var = c.parameter('Imax', Imax)

    # Expose droop voltage command and terminal voltage inputs.
    e_mag: Var = c.input('Emag', Const(1.0))
    e_ang: Var = c.input('Eang', Const(0.0))
    v_mag: Var = c.input('V', Const(1.0))
    v_ang: Var = c.input('anglev', Const(0.0))

    # Compute |E - V|^2 via law of cosines and required squared impedance |E - V|^2 / Imax^2.
    numval_expr: Expr = e_mag ** 2 + v_mag ** 2 - Const(2.0) * e_mag * v_mag * sym.cos(e_ang - v_ang)
    numval: Var = c.algebraic('numval', numval_expr, numval_expr)
    divres_expr: Expr = numval / (i_max ** 2)
    divres: Var = c.algebraic('divres', divres_expr, divres_expr)
    ra2pxd2_expr: Expr = r_a ** 2 + x_d ** 2
    ra2pxd2: Var = c.algebraic('Ra2pXd2', ra2pxd2_expr, ra2pxd2_expr)
    subsval_expr: Expr = divres - ra2pxd2
    subsval: Var = c.algebraic('subsval', subsval_expr, subsval_expr)

    # Evaluate continuous virtual resistance without event (zero below Imax).
    r_e_active: Expr = sym.sqrt(sym.max(divres - x_d ** 2, r_a ** 2)) - r_a
    r_e_expr: Expr = sym.heaviside(subsval) * r_e_active
    r_e: Var = c.algebraic('R_e', r_e_expr, r_e_expr)

    return c.finish((r_e,), 'REGFMA1 virtual resistance computation')
