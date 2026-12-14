# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TGTypeIII, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Turbine Governor Type III (TGTypeIII)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_tg_type_iii_template(
    vf: VarFactory,
    name: str | None = None,
    P_0: float = 0.5,
    wref: float = 1.0,
    Tg: float = 0.05,
    gmax: float = 1.0,
    gmin: float = 0.0,
    vmax: float = 0.1,
    vmin: float = -0.1,
    Tp: float = 0.05,
    Tr: float = 5.0,
    delta: float = 0.3,
    sigma: float = 0.04,
    Tw: float = 1.0,
    a11: float = 0.5,
    a13: float = 1.0,
    a21: float = 1.5,
    a23: float = 1.0,
) -> RmsModelTemplate:
    """Build the TGTypeIII linear hydro turbine and governor template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param P_0: Initial active power in per-unit.
    :param wref: Reference speed in per-unit.
    :param Tg: Pilot valve droop in per-unit.
    :param gmax: Maximum gate opening in per-unit.
    :param gmin: Minimum gate opening in per-unit.
    :param vmax: Maximum gate opening rate in per-unit/s.
    :param vmin: Minimum gate opening rate in per-unit/s.
    :param Tp: Pilot valve time constant in seconds.
    :param Tr: Dashpot time constant in seconds.
    :param delta: Transient speed droop in pu/pu.
    :param sigma: Permanent speed droop in pu/pu.
    :param Tw: Water starting time in seconds.
    :param a11: Derivative of flow rate vs. turbine head.
    :param a13: Derivative of flow rate vs. gate position.
    :param a21: Derivative of torque vs. turbine head.
    :param a23: Derivative of torque vs. gate position.
    :return: Single-input (w), single-output (pm) hydro turbine governor template.
    :raises ValueError: Invalid or nonfinite parameters.
    """
    values: tuple[float, ...] = (
        P_0, wref, Tg, gmax, gmin, vmax, vmin, Tp, Tr, delta, sigma, Tw, a11, a13, a21, a23,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("TGTypeIII parameters must be finite")
    elif Tg == 0.0 or a11 == 0.0 or a23 == 0.0:
        raise ValueError("TGTypeIII requires non-zero Tg, a11, and a23")
    elif gmin > gmax or vmin > vmax:
        raise ValueError("TGTypeIII requires gmin <= gmax and vmin <= vmax")
    elif Tp < 0.0 or Tr <= 0.0 or Tw <= 0.0:
        raise ValueError("TGTypeIII requires Tp >= 0, Tr > 0, and Tw > 0")
    else:
        pass

    label: str = "TGTypeIII" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters.
    p0_p: Var = c.parameter("P_0", P_0)
    wref_p: Var = c.parameter("wref", wref)
    tg_p: Var = c.parameter("Tg", Tg)
    gmax_p: Var = c.parameter("gmax", gmax)
    gmin_p: Var = c.parameter("gmin", gmin)
    vmax_p: Var = c.parameter("vmax", vmax)
    vmin_p: Var = c.parameter("vmin", vmin)
    tp_p: Var = c.parameter("Tp", Tp)
    tr_p: Var = c.parameter("Tr", Tr)
    delta_p: Var = c.parameter("delta", delta)
    sigma_p: Var = c.parameter("sigma", sigma)
    tw_p: Var = c.parameter("Tw", Tw)
    a11_p: Var = c.parameter("a11", a11)
    a13_p: Var = c.parameter("a13", a13)
    a21_p: Var = c.parameter("a21", a21)
    a23_p: Var = c.parameter("a23", a23)

    # Steady-state gate position and initial turbine state.
    g0_expr: Expr = p0_p / a23_p
    int3_init: Expr = (a13_p * a21_p / a11_p) * g0_expr

    # Rotor speed input initialized at wref.
    w: Var = c.input("w", wref_p)

    # Pre-declare dashpot and gate-variation signals to close the feedback loops.
    x2_state: Var = vf.add_var(name=f"x2_{label}")
    x0_state: Var = vf.add_var(name=f"x0_{label}")
    delta_g: Var = c.algebraic(
        "deltaG",
        sym.hard_sat(x0_state, gmin_p - g0_expr, gmax_p - g0_expr),
        sym.hard_sat(Const(0.0), gmin_p - g0_expr, gmax_p - g0_expr),
    )

    # Speed error plus permanent and transient droop feedback.
    add3_expr: Expr = (wref_p - w) - (delta_p + sigma_p) * delta_g + (delta_p / tr_p) * x2_state
    x1_pilot: Var = c.lag("x1", add3_expr / tg_p, tp_p, Tp, Const(0.0))

    # Gate opening rate limiter and gate position integrator.
    gate_rate: Var = c.algebraic("gate_rate", sym.hard_sat(x1_pilot, vmin_p, vmax_p), Const(0.0))
    c.differential(x0_state, gate_rate, Const(0.0))

    # Dashpot integrator: der(x2) = deltaG - x2 / Tr.
    c.differential(x2_state, delta_g - x2_state / tr_p, Const(0.0))

    # Total gate opening G = G_0 + deltaG.
    gate_g: Var = c.algebraic("G", g0_expr + delta_g, g0_expr + sym.hard_sat(Const(0.0), gmin_p - g0_expr, gmax_p - g0_expr))

    # Linear hydro turbine water-hammer lag: der(x3) = (a13*a21/(a11^2*Tw))*G - x3/(a11*Tw).
    x3_turbine: Var = c.lag(
        "x3",
        (a13_p * a21_p / a11_p) * gate_g,
        a11_p * tw_p,
        abs(a11) * Tw,
        int3_init,
    )

    # Mechanical power output pm = ((a11*a23 - a13*a21)/a11)*G + x3.
    g6_gain: Expr = (a11_p * a23_p - a13_p * a21_p) / a11_p
    pm: Var = c.algebraic("pm", g6_gain * gate_g + x3_turbine, g6_gain * g0_expr + int3_init)

    return c.finish((pm,), "OpenIPSL PSAT Turbine Governor Type III (TGTypeIII)")
