# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VirtualResistorLimitedVoltage, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Internal voltage behind source impedance for REGFMA1 virtual-resistor limiter."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_regfma1_virtual_resistor_limited_voltage_template(
    vf: VarFactory,
    name: str | None = None,
    R_a: float = 1e-3,
    X_d: float = 0.2,
    Imax: float = 2.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 VirtualResistorLimitedVoltage algebraic limiter block.

    Implements ``PartialLimitedVoltage`` extended with
    ``E = V + ((R_a + j*X_d) / (R_a + R_e + j*X_d)) * (Edroop - V)``
    when ``|Edroop - V| > Imax * |R_a + j*X_d|``, and passes through the droop
    command ``(Emag, Eang)`` otherwise.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R_a: Internal source resistance in pu on machine base.
    :param X_d: Internal source d-axis reactance in pu on machine base.
    :param Imax: Maximum transient current magnitude in pu on machine base.
    :return: Algebraic virtual-resistor limited voltage template.
    :raises ValueError: Nonfinite parameters or negative current limit.
    """
    if not (math.isfinite(R_a) and math.isfinite(X_d) and math.isfinite(Imax)):
        raise ValueError('VirtualResistorLimitedVoltage parameters must be finite')
    elif Imax < 0.0:
        raise ValueError('VirtualResistorLimitedVoltage Imax must be nonnegative')
    else:
        pass

    instance_name: str = 'VirtualResistorLimitedVoltage' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare parameters for source impedance and maximum current magnitude.
    r_a: Var = c.parameter('R_a', R_a)
    x_d: Var = c.parameter('X_d', X_d)
    i_max: Var = c.parameter('Imax', Imax)

    # Expose droop command, terminal voltage, and virtual resistance inputs.
    e_mag: Var = c.input('Emag', Const(1.0))
    e_ang: Var = c.input('Eang', Const(0.0))
    v_mag: Var = c.input('V', Const(1.0))
    v_ang: Var = c.input('anglev', Const(0.0))
    r_e: Var = c.input('R_e', Const(0.0))

    # Compute voltage difference Edroop - V across the source impedance.
    d_er_expr: Expr = e_mag * sym.cos(e_ang) - v_mag * sym.cos(v_ang)
    d_ei_expr: Expr = e_mag * sym.sin(e_ang) - v_mag * sym.sin(v_ang)
    d_er: Var = c.algebraic('dEr', d_er_expr, d_er_expr)
    d_ei: Var = c.algebraic('dEi', d_ei_expr, d_ei_expr)
    d_e2_expr: Expr = d_er ** 2 + d_ei ** 2
    d_e2: Var = c.algebraic('dE2', d_e2_expr, d_e2_expr)

    # Compute complex divider ratio c = (R_a + j*X_d) / (R_a + R_e + j*X_d).
    r_tot: Expr = r_a + r_e
    denom: Expr = r_tot ** 2 + x_d ** 2
    cr_expr: Expr = sym.safe_divide(r_a * r_tot + x_d ** 2, denom, Const(1.0))
    ci_expr: Expr = sym.safe_divide(x_d * r_e, denom, Const(1.0))
    cr: Var = c.algebraic('cr', cr_expr, cr_expr)
    ci: Var = c.algebraic('ci', ci_expr, ci_expr)

    # Compute limited internal voltage E = V + c * (Edroop - V).
    elr_expr: Expr = v_mag * sym.cos(v_ang) + cr * d_er - ci * d_ei
    eli_expr: Expr = v_mag * sym.sin(v_ang) + cr * d_ei + ci * d_er
    elr: Var = c.algebraic('Elr', elr_expr, elr_expr)
    eli: Var = c.algebraic('Eli', eli_expr, eli_expr)

    # Select limited voltage when unlimited current exceeds Imax (noEvent boundary).
    z_a2: Expr = r_a ** 2 + x_d ** 2
    limited: Expr = sym.heaviside(d_e2 - (i_max ** 2) * z_a2)

    # Output magnitude and angle relative to Eang so angle tracking remains continuous.
    e_lim_mag_expr: Expr = (Const(1.0) - limited) * e_mag + limited * sym.sqrt(elr ** 2 + eli ** 2)
    rel_ang_expr: Expr = sym.atan2(
        eli * sym.cos(e_ang) - elr * sym.sin(e_ang),
        elr * sym.cos(e_ang) + eli * sym.sin(e_ang),
    )
    e_lim_ang_expr: Expr = e_ang + limited * rel_ang_expr

    # At initialization (initial() in Modelica), outputs equal the droop command.
    e_lim_mag: Var = c.algebraic('ElimMag', e_lim_mag_expr, e_mag)
    e_lim_ang: Var = c.algebraic('ElimAng', e_lim_ang_expr, e_ang)

    return c.finish((e_lim_mag, e_lim_ang), 'REGFMA1 virtual-resistor current-limited internal voltage')
