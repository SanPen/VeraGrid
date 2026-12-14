# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VoltsHertzController, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Volts/Hertz controller logic for a variable speed drive (VoltsHertzController).

Deviation from :
    In , ``Speed_Sensor``, ``integrator``, and ``firstOrder`` use fixed
    transient startup ``y_start`` values (``0.1*1.9*pi*fn``, ``0``, and ``m0``).
    Here, ``Speed_Sensor`` is initialized to ``motor_speed``, ``integrator`` to
    ``0``, and ``firstOrder`` (``m``) to ``hard_sat(Kf * we, 0, 1)`` so that the
    template starts at steady-state DAE equilibrium for any valid parameters.
    The unconnected ``Vc -> gain2(1/V_b)`` branch is preserved as the ``Vc``
    input port (and ``V_b`` parameter) without affecting ``we`` or ``m``.
"""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_volts_hertz_controller_template(
    vf: VarFactory,
    name: str | None = None,
    f_max: float = 80.0,
    f_min: float = 40.0,
    m0: float = 0.1,
    Tr: float = 0.01,
    Kp: float = 5.0,
    Ki: float = 0.1,
    fn: float = 50.0,
    V_b: float = 400e3,
    Tm: float = 0.01,
) -> RmsModelTemplate:
    """Build the Volts/Hertz controller template for a variable speed drive.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param f_max: Maximum input voltage frequency in Hz.
    :param f_min: Minimum input voltage frequency in Hz.
    :param m0: Nominal initial PWM modulation index parameter.
    :param Tr: Speed sensor filter lag time constant in seconds.
    :param Kp: PI proportional gain.
    :param Ki: PI integral gain.
    :param fn: Nominal system frequency in Hz.
    :param V_b: Base voltage in V (from pfComponent).
    :param Tm: PWM modulation first-order filter time constant in seconds.
    :return: Three-input, two-output Volts/Hertz controller template.
    :raises ValueError: If any parameter is nonfinite or outside valid physical bounds.
    """
    values: tuple[float, ...] = (f_max, f_min, m0, Tr, Kp, Ki, fn, V_b, Tm)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('VoltsHertzController parameters must be finite')
    elif f_min < 0.0 or f_max < f_min:
        raise ValueError('VoltsHertzController requires 0 <= f_min <= f_max')
    elif Tr < 0.0 or Tm < 0.0:
        raise ValueError('VoltsHertzController time constants Tr and Tm must be nonnegative')
    elif fn <= 0.0 or V_b <= 0.0:
        raise ValueError('VoltsHertzController nominal frequency fn and base voltage V_b must be positive')
    else:
        pass

    instance_name: str = 'VoltsHertzController' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching VoltsHertzController and pfComponent.
    f_max_var: Var = c.parameter('f_max', f_max)
    f_min_var: Var = c.parameter('f_min', f_min)
    c.parameter('m0', m0)
    tr_var: Var = c.parameter('Tr', Tr)
    kp_var: Var = c.parameter('Kp', Kp)
    ki_var: Var = c.parameter('Ki', Ki)
    fn_var: Var = c.parameter('fn', fn)
    v_b_var: Var = c.parameter('V_b', V_b)
    tm_var: Var = c.parameter('Tm', Tm)

    # Derived frequency limits and V/f ratio constant Kf = 1 / (2 * pi * fn).
    two_pi: Const = Const(2.0 * math.pi)
    we_max: Expr = two_pi * f_max_var
    we_min: Expr = two_pi * f_min_var
    kf: Expr = Const(1.0) / (two_pi * fn_var)

    # Equilibrium speed seed inside [we_min, we_max] and below nominal 2*pi*fn when possible.
    w_init: Expr = Const(math.pi) * (f_min_var + sym.min(fn_var, f_max_var))

    # Declare open input ports: motor_speed, Vc, and W_ref.
    motor_speed: Var = c.input('motor_speed', w_init)
    c.input('Vc', v_b_var)
    w_ref: Var = c.input('W_ref', w_init)

    # Filter measured motor speed through SimpleLag(K=1, T=Tr).
    speed_filtered: Var = c.lag('SpeedSensor', motor_speed, tr_var, Tr, motor_speed)

    # Compute speed tracking error W_ref - Speed_Sensor.y and apply PI control.
    speed_error: Expr = w_ref - speed_filtered
    integrator_state: Var = vf.add_var(name='Integrator_' + instance_name)
    c.differential(integrator_state, ki_var * speed_error, Const(0.0))

    # Add filtered speed feedforward and PI output, then clamp to [we_min, we_max].
    we_unclamped: Expr = speed_filtered + kp_var * speed_error + integrator_state
    we: Var = c.algebraic('we', sym.hard_sat(we_unclamped, we_min, we_max), sym.hard_sat(w_init, we_min, we_max))

    # Scale synchronous speed by Kf, clamp modulation demand to [0, 1], and filter with FirstOrder(T=Tm).
    m_demand: Expr = sym.hard_sat(kf * we, Const(0.0), Const(1.0))
    m: Var = c.lag('m', m_demand, tm_var, Tm, m_demand)

    return c.finish((we, m), 'OpenIPSL Volts/Hertz controller for variable speed drive')
