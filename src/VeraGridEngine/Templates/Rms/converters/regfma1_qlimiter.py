# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Qlimiter, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Reactive power overload limiter for REGFMA1."""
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


def build_regfma1_qlimiter_template(
    vf: VarFactory,
    name: str | None = None,
    Qmax: float = 0.44,
    Qmin: float = -0.44,
    kpqmax: float = 3.0,
    kiqmax: float = 20.0,
) -> RmsModelTemplate:
    """Build the REGFMA1 Qlimiter reactive power overload controller.

    Implements two parallel PI branches with one-sided output and integrator
    limits: an upper branch driven by ``Qmax - Qfilt`` clamped to ``<= 0``,
    and a lower branch driven by ``Qmin - Qfilt`` clamped to ``>= 0``. Both
    integrators initialize at zero so ``Qlim_out = 0`` while ``Qmin <= Qfilt <= Qmax``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Qmax: Upper reactive power limit in pu.
    :param Qmin: Lower reactive power limit in pu.
    :param kpqmax: Proportional gain of the overload mitigation controller in pu.
    :param kiqmax: Integral gain of the overload mitigation controller in pu/s.
    :return: Reactive power limiter template.
    :raises ValueError: Nonfinite parameters, negative gains, or ``Qmin > Qmax``.
    """
    params: tuple[float, ...] = (Qmax, Qmin, kpqmax, kiqmax)
    if not all(math.isfinite(val) for val in params):
        raise ValueError('Qlimiter parameters must be finite')
    elif Qmin > Qmax:
        raise ValueError('Qlimiter requires Qmin <= Qmax')
    elif kpqmax < 0.0 or kiqmax < 0.0:
        raise ValueError('Qlimiter gains must be nonnegative')
    else:
        pass

    instance_name: str = 'Qlimiter' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare reactive power limits and PI gains.
    q_max: Var = c.parameter('Qmax', Qmax)
    q_min: Var = c.parameter('Qmin', Qmin)
    kp: Var = c.parameter('kpqmax', kpqmax)
    ki: Var = c.parameter('kiqmax', kiqmax)

    # Expose filtered reactive power and compatibility Q0_ini input.
    q_filt: Var = c.input('Qfilt', Const(0.0))
    c.input('Q0_ini', Const(0.0))

    # Upper overload branch: PI on (Qmax - Qfilt), clamped to (-inf, 0].
    err_qmax: Expr = q_max - q_filt
    int_qmax: Var = _upper_limited_integrator(c, 'lim_kiqmax_Qmax', ki * err_qmax)
    pi_qmax: Expr = kp * err_qmax + int_qmax
    lim_qmax_out: Expr = sym.min(pi_qmax, Const(0.0))

    # Lower underload branch: PI on (Qmin - Qfilt), clamped to [0, +inf).
    err_qmin: Expr = q_min - q_filt
    int_qmin: Var = _lower_limited_integrator(c, 'lim_kiqmax_Qmin', ki * err_qmin)
    pi_qmin: Expr = kp * err_qmin + int_qmin
    lim_qmin_out: Expr = sym.max(pi_qmin, Const(0.0))

    # Sum both branches into Qlim_out; at equilibrium within [Qmin, Qmax], Qlim_out = 0.
    q_lim_out: Var = c.algebraic('Qlim_out', lim_qmax_out + lim_qmin_out, Const(0.0))

    return c.finish((q_lim_out,), 'REGFMA1 reactive power limiter')
