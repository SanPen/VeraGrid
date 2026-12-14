# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PIwithNoVariableLimiter, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PI controller with fixed non-windup limits and voltage-dip freeze for WECC renewables."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_p_iwith_no_variable_limiter_template(
    vf: VarFactory,
    name: str | None = None,
    K_P: float = 1.0,
    K_I: float = 1.0,
    V_RMAX: float = 1.0,
    V_RMIN: float = -1.0,
    y_start: float = 0.0,
    T_aw: float = 1e-4,
) -> RmsModelTemplate:
    """Build the WECC PI controller with fixed limits and continuous anti-windup tapering.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param K_P: Proportional gain.
    :param K_I: Integral gain.
    :param V_RMAX: Maximum regulator output in per unit.
    :param V_RMIN: Minimum regulator output in per unit.
    :param y_start: Initial integrator state value.
    :param T_aw: Anti-windup tapering time constant in seconds (must be positive).
    :return: PI controller template with voltage-dip freeze and fixed output limits.
    :raises ValueError: Nonfinite parameters, inverted limits, or nonpositive T_aw.
    """
    values: tuple[float, float, float, float, float, float] = (
        K_P, K_I, V_RMAX, V_RMIN, y_start, T_aw
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError('PIwithNoVariableLimiter parameters must be finite')
    elif T_aw <= 0.0:
        raise ValueError('PIwithNoVariableLimiter T_aw must be positive')
    elif V_RMIN > V_RMAX:
        raise ValueError('PIwithNoVariableLimiter requires V_RMIN <= V_RMAX')
    else:
        pass

    instance_name: str = 'PIwithNoVariableLimiter' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare controller parameters.
    k_p: Var = c.parameter('K_P', K_P)
    k_i: Var = c.parameter('K_I', K_I)
    v_rmax: Var = c.parameter('V_RMAX', V_RMAX)
    v_rmin: Var = c.parameter('V_RMIN', V_RMIN)
    p_y_start: Var = c.parameter('y_start', y_start)
    t_aw: Var = c.parameter('T_aw', T_aw)

    # Expose inputs: error signal u and Boolean voltage_dip freeze flag (> 0.5 holds integrator).
    u: Var = c.input('u', Const(0.0))
    voltage_dip: Var = c.input('voltage_dip', Const(0.0))

    # Pre-declare integral state so PI_add and anti-windup rate can reference it.
    integral: Var = vf.add_var(name=f'integral_{instance_name}')
    pi_sum: Var = c.algebraic('PI_add', integral + k_p * u, p_y_start + k_p * u)
    y: Var = c.algebraic(
        'y',
        sym.hard_sat(pi_sum, v_rmin, v_rmax),
        sym.hard_sat(p_y_start + k_p * u, v_rmin, v_rmax),
    )

    # Smooth anti-windup rate: full K_I*u inside limits or moving inward, tapering to zero over T_aw*|K_I*u| outside.
    raw_rate: Expr = k_i * u
    lower_bound_rate: Expr = sym.min(Const(0.0), raw_rate + (v_rmin - pi_sum) / t_aw)
    upper_bound_rate: Expr = sym.max(Const(0.0), raw_rate + (v_rmax - pi_sum) / t_aw)
    integral_rate: Expr = sym.min(sym.max(raw_rate, lower_bound_rate), upper_bound_rate)

    # Freeze integrator derivative during a voltage dip (voltage_dip > 0.5).
    not_frozen: Expr = Const(1.0) - sym.heaviside(voltage_dip - Const(0.5))
    c.differential(integral, not_frozen * integral_rate, p_y_start)

    return c.finish((y,), 'PI with no variable limiter for WECC electrical controllers')
