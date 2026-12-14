# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PSSTypeIII, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Power System Stabilizer Type III (PSSTypeIII).

The non-guarded lag resets its wound-up state at the first accepted step
after reversal. Event localization within a step is not yet available.
"""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.common.simple_lag import add_lag_recovery
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_pss_type_iii_template(
    vf: VarFactory,
    name: str | None = None,
    Kw: float = 9.5,
    Tw: float = 1.41,
    T1: float = 0.03,
    T2: float = 0.0015,
    T3: float = 0.35,
    T4: float = 0.08,
    Tc: float = 0.001,
    vsmax: float = 0.02,
    vsmin: float = -0.02,
    use_windup_guard: bool = True,
) -> RmsModelTemplate:
    """Build the PSAT Type III second-order transfer-function power system stabilizer template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Kw: Stabilizer gain in pu/pu.
    :param Tw: Washout time constant in seconds.
    :param T1: Second-order numerator s^2 coefficient in s^2.
    :param T2: Second-order denominator s^2 coefficient in s^2.
    :param T3: First-order numerator s coefficient in seconds.
    :param T4: First-order denominator s coefficient in seconds.
    :param Tc: Output limiter lag time constant in seconds.
    :param vsmax: Upper stabilizer output limit in pu.
    :param vsmin: Lower stabilizer output limit in pu.
    :param use_windup_guard: True for directional anti-windup lag, False for windup lag with clipped output.
    :return: Single-input, one-output PSS Type III template.
    :raises ValueError: Nonfinite parameters, invalid time constants, improper transfer function, or inverted limits.
    """
    values: tuple[float, ...] = (Kw, Tw, T1, T2, T3, T4, Tc, vsmax, vsmin)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('PSSTypeIII parameters must be finite')
    elif Tw <= 0.0 or min(T1, T2, T3, T4, Tc) < 0.0 or vsmin > vsmax:
        raise ValueError('PSSTypeIII requires Tw > 0, nonnegative filter/lag times, and vsmin <= vsmax')
    elif T2 == 0.0 and T1 != 0.0:
        raise ValueError('PSSTypeIII requires T1 == 0 when T2 == 0 for a proper transfer function')
    else:
        pass

    instance_name: str = 'PSSTypeIII' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Expose rotor speed input signal.
    vs1: Var = c.input('vs1', Const(1.0))

    # Declare runtime parameters.
    kw: Var = c.parameter('Kw', Kw)
    tw: Var = c.parameter('Tw', Tw)
    t1: Var = c.parameter('T1', T1)
    t2: Var = c.parameter('T2', T2)
    t3: Var = c.parameter('T3', T3)
    t4: Var = c.parameter('T4', T4)
    tc: Var = c.parameter('Tc', Tc)
    vs_max: Var = c.parameter('vsmax', vsmax)
    vs_min: Var = c.parameter('vsmin', vsmin)

    # Washout stage: Kw * Tw * s / (1 + Tw * s).
    washed: Var = c.washout('Washout', vs1, tw, Tw, kw, vs1)

    # Second-order transfer function (T1*s^2 + T3*s + 1) / (T2*s^2 + T4*s + 1).
    tf_out: Var
    if T2 == 0.0:
        # Reduce to first-order lead-lag when T2 == 0 (and T1 == 0).
        tf_out = c.lead_lag('TransferFunction', washed, t3, t4, T3, T4, Const(0.0))
    else:
        # Realize in controllable canonical form without differentiating the input:
        # dx1/dt = x2, T2 * dx2/dt = u - x1 - T4 * x2,
        # y = (T1/T2) * u + (1 - T1/T2) * x1 + (T3 - T1*T4/T2) * x2.
        x1: Var = vf.add_var(name='TransferState1_' + instance_name)
        x2: Var = vf.add_var(name='TransferState2_' + instance_name)
        c.differential(x1, x2, Const(0.0))
        c.differential(x2, (washed - x1 - t4 * x2) / t2, Const(0.0))
        b2_ratio: Expr = t1 / t2
        tf_expr: Expr = b2_ratio * washed + (Const(1.0) - b2_ratio) * x1 + (t3 - b2_ratio * t4) * x2
        tf_out = c.algebraic('TransferFunction', tf_expr, Const(0.0))

    # Apply the output lag limiter, holding the state at bounds when windup guard is active.
    initial_lim: Expr = sym.hard_sat(Const(0.0), vs_min, vs_max)
    lag_state: Var
    if use_windup_guard:
        lag_state = c.lag('LimiterLag', tf_out, tc, Tc, initial_lim, lower=vs_min, upper=vs_max)
    else:
        lag_state = c.lag('LimiterLag', tf_out, tc, Tc, initial_lim)
        if Tc > 0.0:
            add_lag_recovery(c.block, lag_state, tf_out, vs_min, vs_max,
                             name='LimiterRecovery_' + instance_name)
        else:
            pass

    # Clip the output explicitly to guard against small numerical step overshoot.
    vref: Var = c.algebraic('Vref', sym.hard_sat(lag_state, vs_min, vs_max), initial_lim)
    return c.finish((vref,), 'PSAT Power System Stabilizer Type III')
