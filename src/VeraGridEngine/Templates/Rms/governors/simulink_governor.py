# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Controls.Simulink.TG.Governor, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Speed governor model for hydro turbines (Simulink TG Governor)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_simulink_governor_template(vf: VarFactory, name: str | None = None,
                                     D: float = 0.04, p0: float = 0.5) -> RmsModelTemplate:
    """Build the Simulink-derived hydro turbine speed governor template.

    Reproduces ``Electrical.Controls.Simulink.TG.Governor``: a speed
    and droop-compensated power error feeds a PI controller whose output drives
    a rate-limited, position-limited servomotor producing gate opening ``z``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param D: Permanent speed droop in per unit.
    :param p0: Initial electrical power / gate opening in per unit, in ``[0, 1]``.
    :return: Three-input, one-output governor template.
    :raises ValueError: Nonfinite parameters, negative droop, or ``p0`` outside ``[0, 1]``.
    """
    # Validate parameters before constructing any symbolic variables.
    if not math.isfinite(D) or not math.isfinite(p0):
        raise ValueError('Governor parameters D and p0 must be finite')
    elif D < 0.0:
        raise ValueError('Permanent speed droop D must be nonnegative')
    elif p0 < 0.0 or p0 > 1.0:
        raise ValueError('Initial power p0 must lie within gate limits [0, 1]')
    else:
        pass

    instance_name: str = 'SimulinkGovernor' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare model parameters.
    droop_param: Var = c.parameter('D', D)
    p0_param: Var = c.parameter('p0', p0)

    # Expose open input ports initialized to steady-state equilibrium.
    omega: Var = c.input('Omega', Const(1.0))
    pm_set: Var = c.input('Pm_set', p0_param)
    pe: Var = c.input('Pe', p0_param)

    # Filter measured electrical power with SimpleLag1 (K=1, T=2, y_start=p0).
    pe_filtered: Var = c.lag('PeFiltered', pe, Const(2.0), 2.0, p0_param)

    # Compute droop-weighted power error and speed error: (1 - Omega) + D * (Pm_set - Pe_filtered).
    power_error: Expr = pm_set - pe_filtered
    speed_error: Expr = Const(1.0) - omega
    control_error: Var = c.algebraic('ControlError', speed_error + droop_param * power_error, Const(0.0))

    # PI controller: proportional gain 2 and integral gain 0.4 initialized at p0.
    pi_integral: Var = vf.add_var(name='PiIntegral_' + instance_name)
    c.differential(pi_integral, Const(0.4) * control_error, p0_param)
    pi_output: Var = c.algebraic('PiOutput', Const(2.0) * control_error + pi_integral, p0_param)

    # Servomotor: feedback loop with gain 5, rate limiter [-0.1, 0.1], and limited integrator [0, 1].
    z: Var = vf.add_var(name='z_' + instance_name)
    rate_demand: Expr = sym.hard_sat(Const(5.0) * (pi_output - z), Const(-0.1), Const(0.1))
    c.differential(z, rate_demand, p0_param, Const(0.0), Const(1.0))

    return c.finish((z,), 'Speed governor model for hydro turbines')
