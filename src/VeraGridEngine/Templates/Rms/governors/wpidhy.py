# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""WPIDHY hydro governor and water-column model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.governors.wehgov_turbine import piecewise_linear_expr
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wpidhy_template(
        vf: VarFactory, name: str | None = None, T_REG: float = 1., REG: float = -.05,
        K_P: float = 2., K_I: float = .5, K_D: float = 0., T_A: float = .025,
        T_W: float = 2.3, T_B: float = .1, VELMX: float = .1, VELMN: float = -.132,
        GATMX: float = 1., GATMN: float = 0., PMAX: float = 1., PMIN: float = 0.,
        D: float = 2., G0: float = .08, G1: float = .3, G2: float = .75,
        P1: float = .25, P2: float = .75, P3: float = 1.,
) -> RmsModelTemplate:
    """Build the source hydro PID, rate-limited gate and water-column dynamics.

    The source freezes its power reference at initial electrical power and
    leaves its gate integrator unconstrained behind the gate-position limiter.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param T_REG: Electrical power feedback filter time.
    :param REG: Electrical power feedback gain.
    :param K_P: Proportional governor gain.
    :param K_I: Integral governor gain.
    :param K_D: Derivative governor gain.
    :param T_A: Two governor filter time constants.
    :param T_W: Water inertia time constant.
    :param T_B: Gate derivative-filter time constant.
    :param VELMX: Maximum gate opening velocity.
    :param VELMN: Minimum gate closing velocity.
    :param GATMX: Maximum gate opening.
    :param GATMN: Minimum gate opening.
    :param PMAX: Maximum water-power output.
    :param PMIN: Minimum water-power output.
    :param D: Turbine damping gain.
    :param G0: No-load gate opening.
    :param G1: First intermediate gate opening.
    :param G2: Second intermediate gate opening.
    :param P1: Power corresponding to G1.
    :param P2: Power corresponding to G2.
    :param P3: Power corresponding to fully open gate.
    :return: Two-input hydro governor template.
    :raises ValueError: Nonfinite or invalid parameters.
    """
    values: tuple[float, ...] = (T_REG, REG, K_P, K_I, K_D, T_A, T_W, T_B, VELMX, VELMN,
                                 GATMX, GATMN, PMAX, PMIN, D, G0, G1, G2, P1, P2, P3)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('WPIDHY parameters must be finite')
    elif min(T_REG, T_A) < 0 or T_W <= 0 or T_B < 0:
        raise ValueError('WPIDHY filter times must be nonnegative and water time positive')
    elif VELMN > VELMX or GATMN > GATMX or PMIN > PMAX:
        raise ValueError('WPIDHY limits must be ordered')
    elif not (G0 < G1 < G2 < 1 and 0 < P1 < P2 < P3):
        raise ValueError('WPIDHY gate and power curve points must increase')
    else:
        pass
    c: ControlRealization = ControlRealization(vf, 'WPIDHY' if name is None else name)
    speed: Var = c.input('SPEED', Const(0.))
    power: Var = c.input('PELEC', Const(.5))
    reference: Var = vf.add_var('InitialPower_' + c.name)
    c.block.event_dict[reference] = power
    reg: Var = c.parameter('REG', REG)
    t_reg: Var = c.parameter('T_REG', T_REG)
    kp: Var = c.parameter('K_P', K_P)
    ki: Var = c.parameter('K_I', K_I)
    kd: Var = c.parameter('K_D', K_D)
    t_a: Var = c.parameter('T_A', T_A)
    t_b: Var = c.parameter('T_B', T_B)
    t_w: Var = c.parameter('T_W', T_W)
    velocity_min: Var = c.parameter('VELMN', VELMN)
    velocity_max: Var = c.parameter('VELMX', VELMX)
    gate_min: Var = c.parameter('GATMN', GATMN)
    gate_max: Var = c.parameter('GATMX', GATMX)
    power_min: Var = c.parameter('PMIN', PMIN)
    power_max: Var = c.parameter('PMAX', PMAX)
    damping: Var = c.parameter('D', D)
    # Invert the gate curve at the reference power to seed the gate integrator.
    gate_start: Expr = piecewise_linear_expr(reference, (0., P1, P2, P3), (G0, G1, G2, 1.))
    filtered_power: Var = c.lag('PowerFeedback', reg * (power - reference), t_reg, T_REG, Const(0.))
    error: Expr = filtered_power - speed
    integral: Var = vf.add_var('Integral_' + c.name)
    c.differential(integral, ki * error, Const(0.))
    derivative: Var = c.washout('Derivative', error, Const(.01), .01, kd / Const(.01), Const(0.))
    command: Expr = kp * error + integral + derivative
    filter_one: Var = c.lag('Filter1', command, t_a, T_A, Const(0.))
    filter_two: Var = c.lag('Filter2', filter_one, t_a, T_A, Const(0.))
    if T_B == 0:
        gate_velocity: Expr = filter_two
    else:
        gate_velocity = c.washout('GateDerivative', filter_two, t_b, T_B, Const(1.) / t_b, Const(0.))
    gate: Var = vf.add_var('GateIntegrator_' + c.name)
    c.differential(gate, sym.hard_sat(gate_velocity, velocity_min, velocity_max), gate_start)
    limited_gate: Expr = sym.hard_sat(gate, gate_min, gate_max)
    gate_power: Expr = piecewise_linear_expr(limited_gate, (G0, G1, G2, 1.), (0., P1, P2, P3))
    water: Var = c.lead_lag('Water', gate_power, -t_w, t_w / Const(2.), -T_W, T_W / 2., reference)
    output_expr: Expr = sym.hard_sat(water, power_min, power_max) - damping * speed
    output: Var = c.algebraic('PMECH', output_expr, output_expr)
    return c.finish((output,), 'WPIDHY hydro governor')
