# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LoadLimiterDU, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/LoadLimiterDU template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_load_limiter_du_template(
    vf: VarFactory,
    name: str | None = None,
    Kturb: float = 1.5,
    Kpload: float = 2.0,
    Kiload: float = 0.67,
    Dm: float = 0.0,
    Wfnl: float = 0.2,
    Vmax: float = 1.0,
    Vmin: float = 0.15,
) -> RmsModelTemplate:
    """Build the GE GGOV1DU governor/turbine load limiter and temperature control.

    Extends :func:`build_load_limiter_template` by clamping the PI integrator
    output between ``Vmin`` and ``Vmax`` before summing with the proportional
    term and applying the upper output limiter at ``1.0``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``LoadLimiterDU``.
    :param Kturb: Nonzero turbine gain in per unit.
    :param Kpload: Load limiter PI proportional gain.
    :param Kiload: Load limiter PI integral gain.
    :param Dm: Mechanical damping coefficient.
    :param Wfnl: No-load fuel flow in per unit.
    :param Vmax: Maximum valve position limit on the integrator output.
    :param Vmin: Minimum valve position limit on the integrator output.
    :return: Three-input, one-output GGOV1DU load limiter template.
    :raises ValueError: Nonfinite parameters, zero ``Kturb``, or ``Vmin > Vmax``.
    """
    if not all(math.isfinite(val) for val in (Kturb, Kpload, Kiload, Dm, Wfnl, Vmax, Vmin)):
        raise ValueError('LoadLimiterDU parameters must be finite')
    elif Kturb == 0.0:
        raise ValueError('LoadLimiterDU requires nonzero Kturb')
    elif Vmin > Vmax:
        raise ValueError('LoadLimiterDU requires Vmin <= Vmax')
    else:
        pass

    instance_name: str = 'LoadLimiterDU' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching names and defaults.
    kturb: Var = c.parameter('Kturb', Kturb)
    kpload: Var = c.parameter('Kpload', Kpload)
    kiload: Var = c.parameter('Kiload', Kiload)
    dm: Var = c.parameter('Dm', Dm)
    wfnl: Var = c.parameter('Wfnl', Wfnl)
    vmax: Var = c.parameter('Vmax', Vmax)
    vmin: Var = c.parameter('Vmin', Vmin)

    # Declare open input ports; TEXM defaults to the zero-error equilibrium.
    ldref: Var = c.input('LDREF', Const(0.5))
    texm: Var = c.input('TEXM', wfnl + ldref / kturb)
    pelec: Var = c.input('PELEC', Const(0.5))

    # Compute temperature/load error: (Wfnl + LDREF / Kturb) - TEXM.
    tlim: Expr = wfnl + ldref / kturb
    diff: Expr = tlim - texm

    # Unlimited integrator s6 initialized at fsr0 = (PELEC + Dm) / Kturb + Wfnl,
    # followed by the valve-position limiter [Vmin, Vmax] before the PI sum.
    s60: Expr = (pelec + dm) / kturb + wfnl
    s6_var: Var = vf.add_var(name=f's6_{instance_name}')
    s6: Var = c.differential(s6_var, kiload * diff, s60)
    s6_limited: Expr = sym.hard_sat(s6, vmin, vmax)

    # Sum limited integral and proportional terms and clamp upper output at 1.0.
    pi_out: Expr = s6_limited + kpload * diff
    fsrt_init: Expr = sym.min(sym.hard_sat(s60, vmin, vmax), Const(1.0))
    fsrt: Var = c.algebraic('FSRT', sym.min(pi_out, Const(1.0)), fsrt_init)

    return c.finish((fsrt,), 'GE GGOV1DU governor/turbine load limiter and temperature control')
