# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PVModule (DIgSILENT), copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Single PV module I-V characteristic for PV plants."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def solve_initial_irradiance(
    p_init: float,
    umpp_stc: float,
    impp_stc: float,
    e_stc: float,
) -> float:
    """Solve ``Impp(E) * Umpp(E) = P_init`` at STC temperature for constant irradiance.

    :param p_init: Initial module active power in watts.
    :param umpp_stc: STC maximum-power-point voltage in volts.
    :param impp_stc: STC maximum-power-point current in amperes.
    :param e_stc: Standard test condition irradiance in W/m^2.
    :return: Equivalent irradiance in W/m^2.
    """
    if p_init <= 0.0:
        return 0.0
    else:
        rhs: float = p_init * e_stc * math.log(e_stc) / (umpp_stc * impp_stc)
        e_val: float = e_stc * (p_init / (umpp_stc * impp_stc))
        if e_val <= 1.01:
            e_val = 1.01
        else:
            pass
        for _ in range(30):
            f_val: float = e_val * math.log(e_val) - rhs
            df_val: float = math.log(e_val) + 1.0
            step: float = f_val / df_val
            e_val = max(1.0001, e_val - step)
            if abs(step) < 1e-12:
                break
            else:
                pass
        return e_val


def build_pv_module_template(
    vf: VarFactory,
    name: str | None = None,
    u0_stc: float = 43.8,
    umpp_stc: float = 35.0,
    impp_stc: float = 4.58,
    isc_stc: float = 5.0,
    au: float = -0.0039,
    ai: float = 0.0004,
    use_input_e: bool = False,
    use_input_theta: bool = False,
    p_init: float = 160.3,
    e_stc: float = 1000.0,
    theta_stc: float = 298.15,
) -> RmsModelTemplate:
    """Build the single PV module algebraic I-V model.

    When ``use_input_e`` is False, the constant irradiance is solved at build
    time from ``P_init = Impp(E) * Umpp(E)`` at ``theta_STC`` (in the source model,
    ``initial equation: der(local_E) = 0`` solves ``local_E`` at ``t=0``).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param u0_stc: Open-circuit voltage at STC in volts.
    :param umpp_stc: MPP voltage at STC in volts.
    :param impp_stc: MPP current at STC in amperes.
    :param isc_stc: Short-circuit current at STC in amperes.
    :param au: Voltage temperature correction coefficient in 1/K.
    :param ai: Current temperature correction coefficient in 1/K.
    :param use_input_e: If True, expose irradiance ``E`` as an input port.
    :param use_input_theta: If True, expose cell temperature ``theta`` as an input port.
    :param p_init: Initial active power per module in watts (used when ``use_input_e`` is False).
    :param e_stc: Standard test condition irradiance in W/m^2.
    :param theta_stc: Standard test condition temperature in Kelvin.
    :return: Algebraic PV module template with outputs ``(I, Umpp)``.
    :raises ValueError: Invalid STC ratings or nonfinite parameters.
    """
    values: tuple[float, ...] = (
        u0_stc, umpp_stc, impp_stc, isc_stc, au, ai, p_init, e_stc, theta_stc,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("PVModule parameters must be finite")
    elif u0_stc <= umpp_stc or umpp_stc <= 0.0:
        raise ValueError("PVModule requires 0 < Umpp_stc < U0_stc")
    elif isc_stc <= impp_stc or impp_stc <= 0.0:
        raise ValueError("PVModule requires 0 < Impp_stc < Isc_stc")
    elif e_stc <= 1.0 or theta_stc <= 0.0 or p_init < 0.0:
        raise ValueError("PVModule E_STC > 1, theta_STC > 0, and P_init >= 0 required")
    else:
        pass

    instance_name: str = "PVModule" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    u0_stc_var: Var = c.parameter("U0_stc", u0_stc)
    umpp_stc_var: Var = c.parameter("Umpp_stc", umpp_stc)
    impp_stc_var: Var = c.parameter("Impp_stc", impp_stc)
    isc_stc_var: Var = c.parameter("Isc_stc", isc_stc)
    au_var: Var = c.parameter("au", au)
    ai_var: Var = c.parameter("ai", ai)
    e_stc_var: Var = c.parameter("E_STC", e_stc)
    theta_stc_var: Var = c.parameter("theta_STC", theta_stc)

    # Open input U (module terminal voltage), initialized at STC MPP voltage.
    u_in: Var = c.input("U", umpp_stc_var)

    # Optional irradiance input E or constant solved from P_init.
    if use_input_e:
        local_e: Var = c.input("E", e_stc_var)
    else:
        e_const_val: float = solve_initial_irradiance(p_init, umpp_stc, impp_stc, e_stc)
        local_e = c.parameter("E_const", e_const_val)

    # Optional cell temperature input theta or constant theta_STC.
    if use_input_theta:
        local_theta: Var = c.input("theta", theta_stc_var)
    else:
        local_theta = theta_stc_var

    # Temperature correction factors around 25 degC (298.15 K).
    d_theta: Expr = local_theta - Const(298.15)
    temp_corr_u: Expr = Const(1.0) + au_var * d_theta
    temp_corr_i: Expr = Const(1.0) + ai_var * d_theta

    # Irradiance scaling (active only when E > 1 W/m^2).
    e_gt_1: Expr = sym.heaviside(local_e - Const(1.0))
    ln_e_quot: Expr = e_gt_1 * sym.log(sym.max(local_e, Const(1.0))) / sym.log(e_stc_var)

    u0: Var = c.algebraic("U0", u0_stc_var * ln_e_quot * temp_corr_u, u0_stc_var * ln_e_quot * temp_corr_u)
    isc: Var = c.algebraic(
        "Isc",
        e_gt_1 * isc_stc_var * (local_e / e_stc_var) * temp_corr_i,
        e_gt_1 * isc_stc_var * (local_e / e_stc_var) * temp_corr_i,
    )
    umpp_expr: Expr = umpp_stc_var * ln_e_quot * temp_corr_u
    umpp: Var = c.algebraic("Umpp", umpp_expr, umpp_expr)
    impp_expr: Expr = e_gt_1 * impp_stc_var * (local_e / e_stc_var) * temp_corr_i
    impp: Var = c.algebraic("Impp", impp_expr, impp_expr)

    # Exponential I-V curve coefficients c1 and c2 with zero-irradiance guards.
    u0_pos: Expr = sym.heaviside(u0 - Const(1e-9))
    c1: Expr = u0_pos * (umpp - u0) + (Const(1.0) - u0_pos) * Const(1.0)
    c1_neg: Expr = sym.heaviside(-c1 - Const(1e-9))
    ratio: Expr = sym.min(sym.safe_divide(impp, isc, Const(1.0)), Const(1.0 - 1e-9))
    c2: Expr = u0_pos * c1_neg * sym.safe_divide(sym.log(Const(1.0) - ratio), c1, Const(1.0))

    # Module output current with blocking diode clamping at zero.
    i_expr: Expr = sym.max(isc * (Const(1.0) - sym.exp(c2 * (sym.min(u0, u_in) - u0))), Const(0.0))
    i_out: Var = c.algebraic("I", i_expr, i_expr)

    return c.finish((i_out, umpp), "DIgSILENT single PV module")
