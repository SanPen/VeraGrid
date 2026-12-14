# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PIDGovernorDU, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/PIDGovernorDU template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.governors.r_select import RSelectMode, r_select_expression
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_pid_governor_du_template(
    vf: VarFactory,
    name: str | None = None,
    Rselect: int | RSelectMode = RSelectMode.ELECTRICAL_POWER,
    R: float = 0.04,
    T_pelec: float = 1.0,
    maxerr: float = 0.05,
    minerr: float = -0.05,
    Kpgov: float = 10.0,
    Kigov: float = 2.0,
    Kdgov: float = 0.0,
    Tdgov: float = 1.0,
    Kturb: float = 1.5,
    Wfnl: float = 0.2,
    Kimw: float = 0.0,
    db: float = 0.0,
    Dm: float = 0.0,
) -> RmsModelTemplate:
    """Build the GE GGOV1DU general governor frequency controller.

    Matches :func:`build_pid_governor_template` except that the integral
    state ``s2`` tracks ``GOVOUT1`` with gain ``Kigov / Kpgov``:
    ``der(s2) = (Kigov / Kpgov) * (GOVOUT1 - s2)``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``PIDGovernorDU``.
    :param Rselect: Droop feedback signal selector (``1``, ``0``, ``-1``, ``-2``).
    :param R: Permanent droop in per unit.
    :param T_pelec: Electrical power transducer lag time constant in seconds.
    :param maxerr: Upper speed error limit in per unit.
    :param minerr: Lower speed error limit in per unit.
    :param Kpgov: Governor proportional gain (must be nonzero).
    :param Kigov: Governor integral gain.
    :param Kdgov: Governor derivative gain.
    :param Tdgov: Governor derivative filter time constant in seconds.
    :param Kturb: Turbine gain in per unit (must be nonzero).
    :param Wfnl: No-load fuel flow in per unit.
    :param Kimw: Power controller (reset) integral gain.
    :param db: Symmetric speed-error deadband half-width in per unit.
    :param Dm: Mechanical damping coefficient.
    :return: Six-input, one-output PIDGovernorDU template.
    :raises ValueError: Invalid parameter values.
    """
    params: tuple[float, ...] = (
        R, T_pelec, maxerr, minerr, Kpgov, Kigov, Kdgov, Tdgov, Kturb, Wfnl, Kimw, db, Dm
    )
    if not all(math.isfinite(val) for val in params):
        raise ValueError('PIDGovernorDU parameters must be finite')
    elif T_pelec < 0.0 or Tdgov <= 0.0 or db < 0.0 or R < 0.0:
        raise ValueError('PIDGovernorDU requires T_pelec >= 0, Tdgov > 0, db >= 0, and R >= 0')
    elif minerr > maxerr:
        raise ValueError('PIDGovernorDU requires minerr <= maxerr')
    elif Kpgov == 0.0 or Kturb == 0.0:
        raise ValueError('PIDGovernorDU requires nonzero Kpgov and Kturb')
    else:
        pass

    instance_name: str = 'PIDGovernorDU' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching names and defaults.
    r_param: Var = c.parameter('R', R)
    t_pelec: Var = c.parameter('T_pelec', T_pelec)
    max_err: Var = c.parameter('maxerr', maxerr)
    min_err: Var = c.parameter('minerr', minerr)
    kpgov: Var = c.parameter('Kpgov', Kpgov)
    kigov: Var = c.parameter('Kigov', Kigov)
    kdgov: Var = c.parameter('Kdgov', Kdgov)
    tdgov: Var = c.parameter('Tdgov', Tdgov)
    kturb: Var = c.parameter('Kturb', Kturb)
    wfnl: Var = c.parameter('Wfnl', Wfnl)
    kimw: Var = c.parameter('Kimw', Kimw)
    db_param: Var = c.parameter('db', db)
    dm: Var = c.parameter('Dm', Dm)

    # Declare open input ports and equilibrium initializations.
    speed: Var = c.input('SPEED', Const(0.0))
    pelec: Var = c.input('PELEC', Const(0.5))
    pmw_set: Var = c.input('PMW_SET', pelec)
    fsr0: Expr = (pelec + dm) / kturb + wfnl
    vstroke: Var = c.input('VSTROKE', fsr0)
    govout1: Var = c.input('GOVOUT1', fsr0)
    rselect_init: Expr = r_select_expression(Rselect, pelec, vstroke, govout1)
    p_ref: Var = c.input('P_REF', r_param * rselect_init)

    # Electrical power transducer lag s0 (reduces to algebraic when T_pelec == 0).
    s0: Var = c.lag('s0', pelec, t_pelec, T_pelec, pelec)

    # Droop feedback selection and permanent droop gain.
    rselect_out: Expr = r_select_expression(Rselect, s0, vstroke, govout1)
    droop_feedback: Expr = r_param * rselect_out

    # Limited power controller reset integrator s7 with symmetric bounds +-1.1 * R.
    s7_var: Var = vf.add_var(name=f's7_{instance_name}')
    s7_limit: Expr = Const(1.1) * r_param
    s7: Var = c.differential(s7_var, kimw * (pmw_set - s0), Const(0.0), -s7_limit, s7_limit)

    # Speed-error summing junction, deadband, and error limiter.
    raw_error: Expr = p_ref + s7 - speed - droop_feedback
    deadzone_out: Expr
    if db > 0.0:
        deadzone_out = sym.max(raw_error - db_param, Const(0.0)) + sym.min(raw_error + db_param, Const(0.0))
    else:
        deadzone_out = raw_error
    serror: Var = c.algebraic('serror', sym.hard_sat(deadzone_out, min_err, max_err), Const(0.0))

    # Parallel PD + tracking integrator s2: der(s2) = (Kigov / Kpgov) * (GOVOUT1 - s2).
    s1: Var = c.washout('s1', serror, tdgov, Tdgov, kdgov / tdgov, Const(0.0))
    s2_var: Var = vf.add_var(name=f's2_{instance_name}')
    s2: Var = c.differential(s2_var, (kigov / kpgov) * (govout1 - s2_var), fsr0)

    fsrn: Var = c.algebraic('FSRN', s1 + kpgov * serror + s2, fsr0)
    return c.finish((fsrn,), 'GE GGOV1DU general governor frequency controller')
