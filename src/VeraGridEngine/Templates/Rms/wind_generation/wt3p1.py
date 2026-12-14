# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Type-3 wind pitch control with independently limited power compensation."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wt3p1_template(vf: VarFactory, name: str | None = None,
                         tp: float = .3, kpp: float = 150., kip: float = 25.,
                         kpc: float = 3., kic: float = 30., theta_min: float = 0.,
                         theta_max: float = 27., rate_max: float = 10., pset: float = 1.,
                         initial_pitch: float = 0., initial_power: float = 1.) -> RmsModelTemplate:
    """Build speed and power PI paths driving a bounded blade actuator.

    The speed integrator is unrestricted and the power-compensation integral
    has a zero lower stop. The actuator input is limited before division by
    ``tp``; blade position has separate bounds. The host supplies turbine
    speed, reference speed and power order; initial pitch comes from the turbine.

    :param vf: Shared symbolic variable factory.
    :param name: Optional component name.
    :param tp: Positive blade response time in seconds.
    :param kpp: Speed-error proportional gain.
    :param kip: Speed-error integral gain.
    :param kpc: Power-error proportional gain.
    :param kic: Power-error integral gain.
    :param theta_min: Minimum blade angle in degrees.
    :param theta_max: Maximum blade angle in degrees.
    :param rate_max: Positive symmetric limit applied to actuator input.
    :param pset: Power-compensation reference in per unit.
    :param initial_pitch: Operating-point blade angle in degrees.
    :param initial_power: Initial power order in per unit.
    :return: Three-input, one-output controller template.
    :raises ValueError: Invalid gain, timing, rate or initial angle.
    """
    values: tuple[float, ...] = (tp, kpp, kip, kpc, kic, theta_min, theta_max,
                                 rate_max, pset, initial_pitch, initial_power)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('WT3P1 coefficients must be finite')
    elif tp <= 0 or rate_max <= 0 or min(kpp, kip, kpc, kic) < 0:
        raise ValueError('WT3P1 requires positive response time and rate and nonnegative gains')
    elif not theta_min < theta_max or not theta_min <= initial_pitch <= theta_max:
        raise ValueError('WT3P1 pitch limits or initial angle are invalid')
    else:
        pass
    control: ControlRealization = ControlRealization(vf, 'WT3P1' if name is None else name)
    speed: Var = control.input('TurbineSpeedPu', Const(1.))
    speed_reference: Var = control.input('SpeedReferencePu', speed)
    power_order: Var = control.input('PowerOrderPu', Const(initial_power))
    pitch_start: Var = control.parameter('InitialPitchDeg', initial_pitch)
    power_start: Var = control.parameter('InitialPowerPu', initial_power)
    power_setpoint: Var = control.parameter('PSET', pset)
    response_time: Var = control.parameter('TP', tp)
    speed_p: Var = control.parameter('KPP', kpp)
    speed_i: Var = control.parameter('KIP', kip)
    power_p: Var = control.parameter('KPC', kpc)
    power_i: Var = control.parameter('KIC', kic)
    lower: Var = control.parameter('ThetaMin', theta_min)
    upper: Var = control.parameter('ThetaMax', theta_max)
    rate: Var = control.parameter('PitchRateMax', rate_max)
    pitch: Var = vf.add_var('BladePitchDeg_' + control.name)
    speed_integral: Var = vf.add_var('PitchSpeedIntegral_' + control.name)
    power_integral: Var = vf.add_var('PitchPowerIntegral_' + control.name)
    speed_error: Expr = speed - speed_reference
    power_error: Expr = power_order - power_setpoint
    demand: Expr = speed_p * speed_error + speed_integral + power_p * power_error + power_integral
    speed_rate: Expr = speed_i * speed_error
    raw_power_rate: Expr = power_i * power_error
    power_rate: Expr = raw_power_rate * (
        Const(1.) - (Const(1.) - sym.heaviside(power_integral)) * sym.heaviside(-raw_power_rate)
    )
    control.differential(pitch, sym.hard_sat(demand - pitch, -rate, rate) / response_time,
                         pitch_start, lower, upper)
    control.differential(speed_integral, speed_rate, pitch_start - power_p * (power_start - power_setpoint))
    control.differential(power_integral, power_rate, Const(0.))
    return control.finish((pitch,), 'Type-3 wind pitch controller')
