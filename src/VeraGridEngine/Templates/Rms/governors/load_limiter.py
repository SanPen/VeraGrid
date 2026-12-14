# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LoadLimiter, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/LoadLimiter template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_load_limiter_template(
    vf: VarFactory,
    name: str | None = None,
    Kturb: float = 1.5,
    Kpload: float = 2.0,
    Kiload: float = 0.67,
    Dm: float = 0.0,
    Wfnl: float = 0.2,
) -> RmsModelTemplate:
    """Build the GE GGOV1 governor/turbine load limiter and temperature control.

    Compares the temperature limit reference ``Wfnl + LDREF / Kturb`` against
    measured exhaust temperature ``TEXM`` and drives a PI controller whose
    integrator initializes to ``(PELEC + Dm) / Kturb + Wfnl`` and whose output
    is upper-clamped at ``1.0`` to produce ``FSRT``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``LoadLimiter``.
    :param Kturb: Nonzero turbine gain in per unit.
    :param Kpload: Load limiter PI proportional gain.
    :param Kiload: Load limiter PI integral gain.
    :param Dm: Mechanical damping coefficient.
    :param Wfnl: No-load fuel flow in per unit.
    :return: Three-input, one-output load limiter template.
    :raises ValueError: Nonfinite parameters or zero turbine gain ``Kturb``.
    """
    if not all(math.isfinite(val) for val in (Kturb, Kpload, Kiload, Dm, Wfnl)):
        raise ValueError('LoadLimiter parameters must be finite')
    elif Kturb == 0.0:
        raise ValueError('LoadLimiter requires nonzero Kturb')
    else:
        pass

    instance_name: str = 'LoadLimiter' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching names and defaults.
    kturb: Var = c.parameter('Kturb', Kturb)
    kpload: Var = c.parameter('Kpload', Kpload)
    kiload: Var = c.parameter('Kiload', Kiload)
    dm: Var = c.parameter('Dm', Dm)
    wfnl: Var = c.parameter('Wfnl', Wfnl)

    # Declare open input ports; TEXM defaults to the zero-error equilibrium.
    ldref: Var = c.input('LDREF', Const(0.5))
    texm: Var = c.input('TEXM', wfnl + ldref / kturb)
    pelec: Var = c.input('PELEC', Const(0.5))

    # Compute temperature/load error: (Wfnl + LDREF / Kturb) - TEXM.
    tlim: Expr = wfnl + ldref / kturb
    diff: Expr = tlim - texm

    # Initialize the PI integrator at the steady-state fuel stroke reference
    # fsr0 = (PELEC + Dm) / Kturb + Wfnl and integrate Kiload * diff.
    s60: Expr = (pelec + dm) / kturb + wfnl
    s6_var: Var = vf.add_var(name=f's6_{instance_name}')
    s6: Var = c.differential(s6_var, kiload * diff, s60)

    # Sum integral and proportional terms and apply the upper limiter at 1.0.
    pi_out: Expr = s6 + kpload * diff
    fsrt: Var = c.algebraic('FSRT', sym.min(pi_out, Const(1.0)), sym.min(s60, Const(1.0)))

    return c.finish((fsrt,), 'GE GGOV1 governor/turbine load limiter and temperature control')
