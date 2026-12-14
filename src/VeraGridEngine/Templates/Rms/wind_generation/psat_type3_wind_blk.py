# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL WindBlk, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""WindBlk aerodynamic torque model for PSAT Type 3 wind turbines."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_psat_type3_wind_blk_template(
        vf: VarFactory,
        name: str | None = None,
        vw_base: float = 15.0,
        rho: float = 1.225,
        Sbase: float = 100000000.0,
        l: float = 75.0,
        ngb: float = 0.01123596,
        poles: int = 2,
        freq: float = 50.0,
        wbase: float | None = None,
) -> RmsModelTemplate:
    """Build the PSAT Type-3 aerodynamic wind torque block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param vw_base: Nominal wind speed in m/s.
    :param rho: Air density in kg/m^3.
    :param Sbase: System base apparent power in VA.
    :param l: Rotor blade length in m.
    :param ngb: Gearbox ratio.
    :param poles: Number of pole pairs.
    :param freq: Nominal frequency in Hz.
    :param wbase: Optional angular speed basis in rad/s; defaults to ``2*pi*freq``.
    :return: Three-input, one-output aerodynamic torque template.
    :raises ValueError: Invalid or non-positive aerodynamic parameters.
    """
    effective_wbase: float = 2.0 * math.pi * freq if wbase is None else wbase
    values: tuple[float, ...] = (vw_base, rho, Sbase, l, ngb, float(poles), freq, effective_wbase)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('WindBlk parameters must be finite')
    elif min(vw_base, rho, Sbase, l, ngb, float(poles), freq, effective_wbase) <= 0.0:
        raise ValueError('WindBlk parameters must be positive')
    else:
        pass

    template_name: str = 'WindBlk' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    # Declare physical parameters matching WindBlk.
    vw_base_var: Var = c.parameter('vw_base', vw_base)
    rho_var: Var = c.parameter('rho', rho)
    sbase_var: Var = c.parameter('Sbase', Sbase)
    radapt_var: Var = c.parameter('Radapt', ngb * l)
    wbase_var: Var = c.parameter('wbase', effective_wbase)
    ar_var: Var = c.parameter('Ar', math.pi * l * l)

    # Declare open inputs: normalized wind speed, pitch angle, and rotor speed.
    vw: Var = c.input('vw', Const(1.0))
    theta_p: Var = c.input('theta_p', Const(0.0))
    omega_m: Var = c.input('omega_m', Const(1.0))

    # Compute tip-speed ratio, inverse auxiliary tip-speed ratio, Cp, wind power, and torque.
    lambda_expr: Expr = omega_m * wbase_var * radapt_var / (vw * vw_base_var)
    lam: Var = c.algebraic('lambda', lambda_expr, lambda_expr)

    lambdai_expr: Expr = Const(1.0) / (
        Const(1.0) / (lam + Const(0.08) * theta_p)
        - Const(0.035) / (theta_p * theta_p * theta_p + Const(1.0))
    )
    lambdai: Var = c.algebraic('lambdai', lambdai_expr, lambdai_expr)

    cp_expr: Expr = (
        Const(0.22)
        * (Const(116.0) / lambdai - Const(0.4) * theta_p - Const(5.0))
        * sym.exp(Const(-12.5) / lambdai)
    )
    cp: Var = c.algebraic('cp', cp_expr, cp_expr)

    wind_speed_mps: Expr = vw * vw_base_var
    pw_expr: Expr = (
        Const(0.5)
        * rho_var
        * cp
        * ar_var
        * wind_speed_mps
        * wind_speed_mps
        * wind_speed_mps
        / sbase_var
    )
    pw: Var = c.algebraic('Pw', pw_expr, pw_expr)

    tm_expr: Expr = pw / omega_m
    tm: Var = c.algebraic('Tm', tm_expr, tm_expr)

    return c.finish((tm,), 'OpenIPSL PSAT Type 3 WindBlk aerodynamic torque model')
