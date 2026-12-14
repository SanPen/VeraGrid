# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PitchControl, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PitchControl block for PSAT Type 3 wind turbines."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_psat_type3_pitch_control_template(
        vf: VarFactory,
        name: str | None = None,
        Kp: float = 10.0,
        Tp: float = 3.0,
        theta_p0: float = 0.0,
        theta_p_min: float = 0.0,
        theta_p_max: float = 0.78539816339,
) -> RmsModelTemplate:
    """Build the PSAT Type-3 quantized pitch controller.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Kp: Pitch control proportional gain.
    :param Tp: Pitch control actuator time constant in seconds.
    :param theta_p0: Reference initial pitch angle in radians.
    :param theta_p_min: Lower pitch angle limit in radians.
    :param theta_p_max: Upper pitch angle limit in radians.
    :return: One-input, one-output pitch controller template.
    :raises ValueError: Invalid gain, negative time constant, or inconsistent limits.
    """
    values: tuple[float, ...] = (Kp, Tp, theta_p0, theta_p_min, theta_p_max)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('PitchControl parameters must be finite')
    elif Kp < 0.0 or Tp < 0.0 or theta_p_min > theta_p_max:
        raise ValueError('PitchControl requires nonnegative Kp, Tp and ordered pitch limits')
    else:
        pass

    template_name: str = 'PitchControl' if name is None else name
    c: ControlRealization = ControlRealization(vf, template_name)

    kp_var: Var = c.parameter('Kp', Kp)
    tp_var: Var = c.parameter('Tp', Tp)
    theta_min_var: Var = c.parameter('theta_p_min', theta_p_min)
    theta_max_var: Var = c.parameter('theta_p_max', theta_p_max)

    # Open rotor-speed input initialized at nominal 1.0 pu.
    omega_m: Var = c.input('omega_m', Const(1.0))

    # Quantized speed deviation phi = ceil(0.5 * floor(1000 * (omega_m - 1) * 2)) / 1000.
    phi_expr: Expr = (
        sym.ceil(Const(0.5) * sym.floor(Const(1000.0) * (omega_m - Const(1.0)) * Const(2.0)))
        / Const(1000.0)
    )
    phi: Var = c.algebraic('phi', phi_expr, phi_expr)

    demand_expr: Expr = kp_var * phi
    initial_pitch: Expr = sym.hard_sat(demand_expr, theta_min_var, theta_max_var)

    # Non-windup first-order pitch actuator (reduces to static limiter when Tp == 0).
    theta_p: Var
    if Tp == 0.0:
        theta_p = c.algebraic('theta_p', initial_pitch, initial_pitch)
    else:
        theta_state: Var = vf.add_var(name=f'theta_p_{template_name}')
        theta_p = c.differential(
            theta_state,
            (demand_expr - theta_state) / tp_var,
            initial_pitch,
            theta_min_var,
            theta_max_var,
        )

    return c.finish((theta_p,), 'OpenIPSL PSAT Type 3 PitchControl model')
