# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Plimiter, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Active power overload limiter for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def _upper_limited_integrator(
    control: ControlRealization,
    state_name: str,
    raw_derivative: Expr,
) -> Var:
    """Build an integrator with non-windup upper limit at zero.

    Models ``LimIntegrator(outMax=0, outMin=-inf, y_start=0)``: the state
    integrates downward when ``raw_derivative < 0`` and freezes at ``0`` when
    ``state >= 0`` and ``raw_derivative > 0``.

    :param control: Parent controller realization.
    :param state_name: State variable name prefix.
    :param raw_derivative: Unconstrained time derivative ``k * u``.
    :return: Differential state variable initialized to zero.
    """
    state: Var = control.vf.add_var(name=f'{state_name}_{control.name}')
    at_or_above_upper: Expr = Const(1.0) - sym.heaviside(Const(0.0) - state)
    moving_above_upper: Expr = sym.heaviside(raw_derivative)
    gate: Expr = Const(1.0) - at_or_above_upper * moving_above_upper
    return control.differential(state, gate * raw_derivative, Const(0.0))


def _lower_limited_integrator(
    control: ControlRealization,
    state_name: str,
    raw_derivative: Expr,
) -> Var:
    """Build an integrator with non-windup lower limit at zero.

    Models ``LimIntegrator(outMax=inf, outMin=0, y_start=0)``: the state
    integrates upward when ``raw_derivative > 0`` and freezes at ``0`` when
    ``state <= 0`` and ``raw_derivative < 0``.

    :param control: Parent controller realization.
    :param state_name: State variable name prefix.
    :param raw_derivative: Unconstrained time derivative ``k * u``.
    :return: Differential state variable initialized to zero.
    """
    state: Var = control.vf.add_var(name=f'{state_name}_{control.name}')
    at_or_below_lower: Expr = Const(1.0) - sym.heaviside(state - Const(0.0))
    moving_below_lower: Expr = sym.heaviside(-raw_derivative)
    gate: Expr = Const(1.0) - at_or_below_lower * moving_below_lower
    return control.differential(state, gate * raw_derivative, Const(0.0))


def build_regfma1_plimiter_template(
    vf: VarFactory,
    name: str | None = None,
    Pmax: float = 0.9,
    Pmin: float = 0.0,
    kppmax: float = 0.01,
    kipmax: float = 0.1,
) -> RmsModelTemplate:
    """Build the REGFMA1 Plimiter active power overload controller.

    Implements two parallel PI branches with one-sided output and integrator
    limits: an upper branch driven by ``Pmax - Pfilt`` clamped to ``<= 0``,
    and a lower branch driven by ``Pmin - Pfilt`` clamped to ``>= 0``. Both
    integrators initialize at zero so ``Plim_out = 0`` while ``Pmin <= Pfilt <= Pmax``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Pmax: Upper active power limit in pu.
    :param Pmin: Lower active power limit in pu.
    :param kppmax: Proportional gain of the overload mitigation controller in pu.
    :param kipmax: Integral gain of the overload mitigation controller in pu/s.
    :return: Active power limiter template.
    :raises ValueError: Nonfinite parameters, negative gains, or ``Pmin > Pmax``.
    """
    params: tuple[float, ...] = (Pmax, Pmin, kppmax, kipmax)
    if not all(math.isfinite(val) for val in params):
        raise ValueError('Plimiter parameters must be finite')
    elif Pmin > Pmax:
        raise ValueError('Plimiter requires Pmin <= Pmax')
    elif kppmax < 0.0 or kipmax < 0.0:
        raise ValueError('Plimiter gains must be nonnegative')
    else:
        pass

    instance_name: str = 'Plimiter' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare active power limits and PI gains.
    p_max: Var = c.parameter('Pmax', Pmax)
    p_min: Var = c.parameter('Pmin', Pmin)
    kp: Var = c.parameter('kppmax', kppmax)
    ki: Var = c.parameter('kipmax', kipmax)

    # Expose filtered active power and compatibility P0_ini input.
    p_filt: Var = c.input('Pfilt', Const(0.0))
    c.input('P0_ini', Const(0.0))

    # Upper overload branch: PI on (Pmax - Pfilt), clamped to (-inf, 0].
    err_pmax: Expr = p_max - p_filt
    int_pmax: Var = _upper_limited_integrator(c, 'lim_kipmax_Pmax', ki * err_pmax)
    pi_pmax: Expr = kp * err_pmax + int_pmax
    lim_pmax_out: Expr = sym.min(pi_pmax, Const(0.0))

    # Lower underload branch: PI on (Pmin - Pfilt), clamped to [0, +inf).
    err_pmin: Expr = p_min - p_filt
    int_pmin: Var = _lower_limited_integrator(c, 'lim_kipmax_Pmin', ki * err_pmin)
    pi_pmin: Expr = kp * err_pmin + int_pmin
    lim_pmin_out: Expr = sym.max(pi_pmin, Const(0.0))

    # Sum both branches into Plim_out; at equilibrium within [Pmin, Pmax], Plim_out = 0.
    p_lim_out: Var = c.algebraic('Plim_out', lim_pmax_out + lim_pmin_out, Const(0.0))

    return c.finish((p_lim_out,), 'REGFMA1 active power limiter')
