# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TGTypeIV, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Turbine Governor Type IV (TGTypeIV)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_tg_type_iv_template(
    vf: VarFactory,
    name: str | None = None,
    wref: float = 1.0,
    Tg: float = 0.05,
    gmax: float = 1.0,
    gmin: float = 0.0,
    vmax: float = 0.1,
    vmin: float = -0.1,
    Tp: float = 0.05,
    Tr: float = 5.0,
    sigma: float = 0.04,
    delta: float = 0.3,
    Tw: float = 1.0,
    a11: float = 0.5,
    a13: float = 1.0,
    a21: float = 1.5,
    a23: float = 1.0,
    Kp: float = 1.0,
    Ki: float = 0.1,
    Pref: float = 0.5,
) -> RmsModelTemplate:
    """Build the TGTypeIV linear hydro turbine and PI governor template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param wref: Reference speed in per-unit.
    :param Tg: Pilot valve droop in per-unit.
    :param gmax: Maximum gate opening in per-unit.
    :param gmin: Minimum gate opening in per-unit.
    :param vmax: Maximum gate opening rate in per-unit/s.
    :param vmin: Minimum gate opening rate in per-unit/s.
    :param Tp: Pilot valve time constant in seconds.
    :param Tr: Dashpot time constant in seconds.
    :param sigma: Permanent speed droop in pu/pu.
    :param delta: Transient speed droop in pu/pu.
    :param Tw: Water starting time in seconds.
    :param a11: Derivative of flow rate vs. turbine head.
    :param a13: Derivative of flow rate vs. gate position.
    :param a21: Derivative of torque vs. turbine head.
    :param a23: Derivative of torque vs. gate position.
    :param Kp: Proportional droop gain.
    :param Ki: Integral droop gain.
    :param Pref: Active power reference in per-unit.
    :return: Single-input (w), single-output (Pm) hydro turbine governor template.
    :raises ValueError: Invalid or nonfinite parameters.
    """
    values: tuple[float, ...] = (
        wref, Tg, gmax, gmin, vmax, vmin, Tp, Tr, sigma, delta, Tw, a11, a13, a21, a23, Kp, Ki, Pref,
    )
    if not all(math.isfinite(value) for value in values):
        raise ValueError("TGTypeIV parameters must be finite")
    elif Tg == 0.0 or a11 == 0.0 or a23 == 0.0:
        raise ValueError("TGTypeIV requires non-zero Tg, a11, and a23")
    elif gmin > gmax or vmin > vmax:
        raise ValueError("TGTypeIV requires gmin <= gmax and vmin <= vmax")
    elif Tp < 0.0 or Tr <= 0.0 or Tw <= 0.0:
        raise ValueError("TGTypeIV requires Tp >= 0, Tr > 0, and Tw > 0")
    else:
        pass

    label: str = "TGTypeIV" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters.
    wref_p: Var = c.parameter("wref", wref)
    tg_p: Var = c.parameter("Tg", Tg)
    gmax_p: Var = c.parameter("gmax", gmax)
    gmin_p: Var = c.parameter("gmin", gmin)
    vmax_p: Var = c.parameter("vmax", vmax)
    vmin_p: Var = c.parameter("vmin", vmin)
    tp_p: Var = c.parameter("Tp", Tp)
    tr_p: Var = c.parameter("Tr", Tr)
    sigma_p: Var = c.parameter("sigma", sigma)
    delta_p: Var = c.parameter("delta", delta)
    tw_p: Var = c.parameter("Tw", Tw)
    a11_p: Var = c.parameter("a11", a11)
    a13_p: Var = c.parameter("a13", a13)
    a21_p: Var = c.parameter("a21", a21)
    a23_p: Var = c.parameter("a23", a23)
    kp_p: Var = c.parameter("Kp", Kp)
    ki_p: Var = c.parameter("Ki", Ki)
    pref_p: Var = c.parameter("Pref", Pref)

    # Steady-state gate position and initial integrator values.
    g0_expr: Expr = pref_p / a23_p
    int1_init: Expr = sigma_p * g0_expr
    int4_init: Expr = tr_p * g0_expr
    int5_init: Expr = (a13_p * a21_p / a11_p) * g0_expr

    # Rotor speed input initialized at wref.
    w: Var = c.input("w", wref_p)

    # PI controller on speed error (wref - w).
    dw: Var = c.algebraic("dw", wref_p - w, Const(0.0))
    x1_state: Var = vf.add_var(name=f"x1_{label}")
    c.differential(x1_state, ki_p * dw, int1_init)
    pi_out: Var = c.algebraic("pi_out", kp_p * dw + x1_state, int1_init)

    # Pre-declare dashpot and gate states to close feedback loops.
    x4_state: Var = vf.add_var(name=f"x4_{label}")
    x3_state: Var = vf.add_var(name=f"x3_{label}")
    gate_g: Var = c.algebraic(
        "gate_g",
        sym.hard_sat(x3_state, gmin_p, gmax_p),
        sym.hard_sat(g0_expr, gmin_p, gmax_p),
    )

    # Pilot valve lag with permanent and transient droop feedback.
    add3_expr: Expr = pi_out - (delta_p + sigma_p) * gate_g + (delta_p / tr_p) * x4_state
    x2_pilot: Var = c.lag("x2", add3_expr / tg_p, tp_p, Tp, Const(0.0))

    # Rate limiter and gate opening integrator.
    v_rate: Var = c.algebraic("v", sym.hard_sat(x2_pilot, vmin_p, vmax_p), Const(0.0))
    c.differential(x3_state, v_rate, g0_expr)

    # Dashpot integrator: der(x4) = gate_g - x4 / Tr.
    c.differential(x4_state, gate_g - x4_state / tr_p, int4_init)

    # Linear hydro turbine water-hammer lag.
    x5_turbine: Var = c.lag(
        "x5",
        (a13_p * a21_p / a11_p) * gate_g,
        a11_p * tw_p,
        abs(a11) * Tw,
        int5_init,
    )

    # Mechanical power output Pm.
    g6_gain: Expr = (a11_p * a23_p - a13_p * a21_p) / a11_p
    pm_init: Expr = g6_gain * sym.hard_sat(g0_expr, gmin_p, gmax_p) + int5_init
    pm: Var = c.algebraic("Pm", g6_gain * gate_g + x5_turbine, pm_init)

    return c.finish((pm,), "OpenIPSL PSAT Turbine Governor Type IV (TGTypeIV)")
