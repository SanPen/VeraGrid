# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TGTypeV, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Turbine Governor Type V (TGTypeV)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_tg_type_v_template(
    vf: VarFactory,
    name: str | None = None,
    Tg: float = 0.05,
    gmax: float = 1.0,
    gmin: float = 0.0,
    vmax: float = 0.1,
    vmin: float = -0.1,
    Tp: float = 0.05,
    Tw: float = 1.0,
    Kp: float = 1.0,
    Ki: float = 0.1,
    sigma: float = 0.04,
    Pref: float = 0.5,
) -> RmsModelTemplate:
    """Build the TGTypeV nonlinear hydro turbine and PI governor template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Tg: Servomotor droop in per-unit.
    :param gmax: Maximum gate opening in per-unit.
    :param gmin: Minimum gate opening in per-unit.
    :param vmax: Maximum gate opening rate in per-unit/s.
    :param vmin: Minimum gate opening rate in per-unit/s.
    :param Tp: Pilot valve time constant in seconds.
    :param Tw: Water starting time in seconds.
    :param Kp: Proportional droop gain in pu/pu.
    :param Ki: Integral droop gain in pu/pu.
    :param sigma: Permanent speed droop in pu/pu.
    :param Pref: Initial active power reference in per-unit.
    :return: Three-input (w, pref, wref), single-output (Pm) hydro governor template.
    :raises ValueError: Invalid or nonfinite parameters.
    """
    values: tuple[float, ...] = (Tg, gmax, gmin, vmax, vmin, Tp, Tw, Kp, Ki, sigma, Pref)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("TGTypeV parameters must be finite")
    elif Tg == 0.0:
        raise ValueError("TGTypeV servomotor droop Tg must be non-zero")
    elif gmin > gmax or vmin > vmax:
        raise ValueError("TGTypeV requires gmin <= gmax and vmin <= vmax")
    elif Tp < 0.0 or Tw <= 0.0:
        raise ValueError("TGTypeV requires Tp >= 0 and Tw > 0")
    elif Tp == 0.0 and 1.0 + sigma * Kp == 0.0:
        raise ValueError("TGTypeV requires 1 + sigma * Kp != 0 when Tp == 0")
    else:
        pass

    label: str = "TGTypeV" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters.
    tg_p: Var = c.parameter("Tg", Tg)
    gmax_p: Var = c.parameter("gmax", gmax)
    gmin_p: Var = c.parameter("gmin", gmin)
    vmax_p: Var = c.parameter("vmax", vmax)
    vmin_p: Var = c.parameter("vmin", vmin)
    tp_p: Var = c.parameter("Tp", Tp)
    tw_p: Var = c.parameter("Tw", Tw)
    kp_p: Var = c.parameter("Kp", Kp)
    ki_p: Var = c.parameter("Ki", Ki)
    sigma_p: Var = c.parameter("sigma", sigma)
    pref_init_p: Var = c.parameter("Pref", Pref)

    # Expose inputs: rotor speed w (first for linearized_response), pref, and wref.
    w: Var = c.input("w", Const(1.0))
    pref: Var = c.input("pref", pref_init_p)
    wref: Var = c.input("wref", Const(1.0))

    # PI integrator state x4 and pilot valve state/algebraic signal x5.
    x4_state: Var = vf.add_var(name=f"x4_{label}")
    if Tp == 0.0:
        # Solve x5 = (wref - w) - sigma * (x4 + Kp * x5 - pref) explicitly.
        x5_expr: Expr = ((wref - w) - sigma_p * (x4_state - pref)) / (Const(1.0) + sigma_p * kp_p)
        x5_sig: Var = c.algebraic("x5", x5_expr, Const(0.0))
        c.differential(x4_state, ki_p * x5_sig, pref_init_p)
        pi_out: Var = c.algebraic("pi_out", x4_state + kp_p * x5_sig, pref_init_p)
    else:
        x5_state: Var = vf.add_var(name=f"x5_{label}")
        c.differential(x4_state, ki_p * x5_state, pref_init_p)
        pi_out = c.algebraic("pi_out", x4_state + kp_p * x5_state, pref_init_p)
        pilot_input: Expr = (wref - w) - sigma_p * (pi_out - pref)
        c.differential(x5_state, (pilot_input - x5_state) / tp_p, Const(0.0))

    # Servomotor rate limiter, gate integrator, and gate position limiter.
    x0_state: Var = vf.add_var(name=f"x0_{label}")
    gate_g: Var = c.algebraic(
        "G",
        sym.hard_sat(x0_state, gmin_p, gmax_p),
        sym.hard_sat(pref_init_p, gmin_p, gmax_p),
    )
    rate_demand: Expr = (pi_out - gate_g) / tg_p
    gate_rate: Var = c.algebraic("gate_rate", sym.hard_sat(rate_demand, vmin_p, vmax_p), Const(0.0))
    c.differential(x0_state, gate_rate, pref_init_p)

    # Nonlinear hydro turbine water-column dynamics: der(q) = (1 - (q / G)^2) / Tw.
    q_state: Var = vf.add_var(name=f"q_{label}")
    head_ratio_sq: Var = c.algebraic(
        "head_ratio_sq",
        (q_state / gate_g) * (q_state / gate_g),
        (pref_init_p / sym.hard_sat(pref_init_p, gmin_p, gmax_p))
        * (pref_init_p / sym.hard_sat(pref_init_p, gmin_p, gmax_p)),
    )
    c.differential(q_state, (Const(1.0) - head_ratio_sq) / tw_p, pref_init_p)

    # Mechanical power output Pm = q * (q / G)^2.
    pm: Var = c.algebraic("Pm", q_state * head_ratio_sq, pref_init_p)

    return c.finish((pm,), "OpenIPSL PSAT Turbine Governor Type V (TGTypeV)")
