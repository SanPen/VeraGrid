# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL ActivePowerController, copyright 2016-2026
# Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Active power PI controller with FRT tracking for PV plants."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_active_power_controller_template(
    vf: VarFactory,
    name: str | None = None,
    k: float = 0.005,
    t: float = 0.03,
    yo_min: float = 0.0,
    yo_max: float = 1.0,
    id0: float = 0.6,
) -> RmsModelTemplate:
    """Build the PV active power PI controller with FRT reduction.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param k: Proportional gain of the PI controller.
    :param t: Integration time constant in seconds (zero disables the integrator).
    :param yo_min: Minimum d-axis current limit in per unit.
    :param yo_max: Maximum d-axis current limit in per unit.
    :param id0: Initial d-axis current in per unit.
    :return: Two-input, four-output active power controller template.
    :raises ValueError: Nonfinite parameters, negative time constant, or invalid limits.
    """
    values: tuple[float, ...] = (k, t, yo_min, yo_max, id0)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("ActivePowerController parameters must be finite")
    elif t < 0.0:
        raise ValueError("ActivePowerController integration time constant must be nonnegative")
    elif yo_min > yo_max:
        raise ValueError("ActivePowerController yo_min must not exceed yo_max")
    else:
        pass

    instance_name: str = "ActivePowerController" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare runtime parameters matching the Modelica block interface.
    k_var: Var = c.parameter("K", k)
    t_var: Var = c.parameter("T", t)
    yo_min_var: Var = c.parameter("yo_min", yo_min)
    yo_max_var: Var = c.parameter("yo_max", yo_max)
    id0_var: Var = c.parameter("id0", id0)

    # Open inputs: error signal yi (0 at equilibrium) and FRT reduction factor pred (1 in normal operation).
    yi: Var = c.input("yi", Const(0.0))
    pred: Var = c.input("pred", Const(1.0))

    # Proportional path and conditional non-windup integrator state x.
    p_term: Expr = k_var * yi
    if t > 0.0:
        x_raw: Var = vf.add_var(name=f"x_{instance_name}")
        x_var: Var = c.differential(x_raw, (k_var / t_var) * yi, id0_var, yo_min_var, yo_max_var)
    else:
        x_var = c.algebraic("x", Const(0.0), Const(0.0))

    # Primary PI output yo1 saturated to [yo_min, yo_max].
    yo1: Var = c.algebraic(
        "yo1",
        sym.hard_sat(p_term + x_var, yo_min_var, yo_max_var),
        sym.hard_sat(x_var, yo_min_var, yo_max_var),
    )

    # FRT activation indicator: 1 when pred < 1, 0 when pred >= 1.
    is_frt: Expr = sym.heaviside(Const(1.0) - pred)

    # Tracking integrator follows yo1 during FRT (pred < 1) and freezes otherwise.
    tracker_raw: Var = vf.add_var(name=f"tracker_{instance_name}")
    tracker: Var = c.differential(
        tracker_raw,
        is_frt * (yo1 - tracker_raw) / Const(0.1),
        id0_var,
    )

    # Scaled FRT output yo2 saturated to [yo_min, yo_max].
    yo2: Var = c.algebraic(
        "yo2",
        sym.hard_sat(tracker * pred, yo_min_var, yo_max_var),
        sym.hard_sat(id0_var * pred, yo_min_var, yo_max_var),
    )

    # Final output takes min(yo1, yo2) during FRT and yo1 in normal operation.
    yo_expr: Expr = is_frt * sym.min(yo1, yo2) + (Const(1.0) - is_frt) * yo1
    yo: Var = c.algebraic("yo", yo_expr, yo_expr)

    return c.finish((yo, yo1, yo2, x_var), "DIgSILENT PV active power PI controller")
