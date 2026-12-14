# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PSSTypeI, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Power System Stabilizer Type I (PSSTypeI).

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


def build_pss_type_i_template(
    vf: VarFactory,
    name: str | None = None,
    Kw: float = 5.0,
    Kp: float = -0.1,
    Kv: float = 0.1,
    vsmax: float = 0.02,
    vsmin: float = -0.02,
    Tw: float = 10.0,
    Tc: float = 0.001,
    use_windup_guard: bool = True,
) -> RmsModelTemplate:
    """Build the PSAT Type I three-input power system stabilizer template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Kw: Rotor speed stabilizer gain in pu/pu.
    :param Kp: Active power gain in pu/pu.
    :param Kv: Bus voltage magnitude gain in pu/pu.
    :param vsmax: Upper stabilizer output limit in pu.
    :param vsmin: Lower stabilizer output limit in pu.
    :param Tw: Washout time constant in seconds.
    :param Tc: Output limiter lag time constant in seconds.
    :param use_windup_guard: True for directional anti-windup lag, False for windup lag with clipped output.
    :return: Four-input, one-output PSS Type I template.
    :raises ValueError: Nonfinite parameters, nonpositive Tw, negative Tc, or inverted limits.
    """
    values: tuple[float, ...] = (Kw, Kp, Kv, vsmax, vsmin, Tw, Tc)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('PSSTypeI parameters must be finite')
    elif Tw <= 0.0 or Tc < 0.0 or vsmin > vsmax:
        raise ValueError('PSSTypeI requires Tw > 0, Tc >= 0, and vsmin <= vsmax')
    else:
        pass

    instance_name: str = 'PSSTypeI' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Expose speed, active power, terminal voltage, and AVR reference inputs.
    w: Var = c.input('w', Const(1.0))
    pg: Var = c.input('Pg', Const(0.0))
    vg: Var = c.input('Vg', Const(1.0))
    vref0: Var = c.input('vref0', Const(1.0))

    # Declare runtime parameters so they remain tunable via event_dict.
    kw: Var = c.parameter('Kw', Kw)
    kp: Var = c.parameter('Kp', Kp)
    kv: Var = c.parameter('Kv', Kv)
    vs_max: Var = c.parameter('vsmax', vsmax)
    vs_min: Var = c.parameter('vsmin', vsmin)
    tw: Var = c.parameter('Tw', Tw)
    tc: Var = c.parameter('Tc', Tc)

    # Sum weighted inputs and pass through the Tw*s / (1 + Tw*s) washout filter.
    combined: Expr = kw * w + kp * pg + kv * vg
    washed: Var = c.washout('Washout', combined, tw, Tw, Const(1.0), combined)

    # Apply the output lag limiter, holding the state at bounds when windup guard is active.
    initial_lim: Expr = sym.hard_sat(Const(0.0), vs_min, vs_max)
    lag_state: Var
    if use_windup_guard:
        lag_state = c.lag('LimiterLag', washed, tc, Tc, initial_lim, lower=vs_min, upper=vs_max)
    else:
        lag_state = c.lag('LimiterLag', washed, tc, Tc, initial_lim)
        if Tc > 0.0:
            add_lag_recovery(c.block, lag_state, washed, vs_min, vs_max,
                             name='LimiterRecovery_' + instance_name)
        else:
            pass

    # Clip the output explicitly to guard against small numerical step overshoot.
    vs_lim: Var = c.algebraic('StabilizerSignal', sym.hard_sat(lag_state, vs_min, vs_max), initial_lim)

    # Add the stabilizer signal to the baseline AVR voltage reference.
    vref: Var = c.algebraic('Vref', vref0 + vs_lim, vref0 + initial_lim)
    return c.finish((vref,), 'PSAT Power System Stabilizer Type I')
