# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PFdrp, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Active power-frequency droop controller for REGFMA1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_regfma1_p_fdrp_template(
    vf: VarFactory,
    name: str | None = None,
    f0: float = 50.0,
    mp: float = 0.005,
) -> RmsModelTemplate:
    """Build the REGFMA1 PFdrp active power-frequency droop controller.

    Computes ``omega_dev = mp * (Pref - Pfilt) + Plim_in``,
    ``omega_droop = omega0 * (1 + omega_dev)`` where ``omega0 = 2 * pi * f0``,
    and integrates ``d(delta_droop)/dt = omega0 * omega_dev`` initialized at
    ``Edelta0``. Note that ``f0`` defaults to ``50.0`` Hz matching
    ``Electrical.SystemBase.fn``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param f0: Nominal system frequency in Hz.
    :param mp: P-f droop gain in pu.
    :return: P-f droop controller template.
    :raises ValueError: Nonfinite parameters or nonpositive nominal frequency.
    """
    if not (math.isfinite(f0) and math.isfinite(mp)):
        raise ValueError('PFdrp parameters must be finite')
    elif f0 <= 0.0:
        raise ValueError('PFdrp nominal frequency f0 must be positive')
    else:
        pass

    instance_name: str = 'PFdrp' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare nominal frequency and P-f droop gain parameters.
    f0_var: Var = c.parameter('f0', f0)
    mp_var: Var = c.parameter('mp', mp)
    omega0: Expr = Const(2.0 * math.pi) * f0_var

    # Expose filtered active power, power reference, limiter input, and initial angle.
    p_filt: Var = c.input('Pfilt', Const(0.0))
    p_ref: Var = c.input('Pref', Const(0.0))
    p_lim_in: Var = c.input('Plim_in', Const(0.0))
    e_delta0: Var = c.input('Edelta0', Const(0.0))

    # Compute per-unit speed deviation and angular frequency in rad/s.
    omega_dev_expr: Expr = mp_var * (p_ref - p_filt) + p_lim_in
    omega_dev: Var = c.algebraic('omega_dev', omega_dev_expr, omega_dev_expr)
    omega_droop_expr: Expr = omega0 * (Const(1.0) + omega_dev)
    omega_droop: Var = c.algebraic('omega_droop', omega_droop_expr, omega_droop_expr)

    # Integrate angular frequency deviation to obtain internal voltage angle delta_droop.
    delta_droop: Var = c.vf.add_var(name=f'delta_droop_{instance_name}')
    c.differential(delta_droop, omega0 * omega_dev, e_delta0)

    return c.finish(
        (omega_droop, omega_dev, delta_droop),
        'REGFMA1 active power-frequency droop controller',
    )
