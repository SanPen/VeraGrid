# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TGTypeVI, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Turbine Governor Type VI (TGTypeVI)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_tg_type_vi_template(
    vf: VarFactory,
    name: str | None = None,
    gmax: float = 0.97518,
    gmin: float = 0.01,
    vmax: float = 0.1,
    vmin: float = -0.1,
    Ta: float = 0.07,
    Tw: float = 2.67,
    beta: float = 0.1,
    Kp: float = 1.163,
    Ki: float = 0.105,
    Kd: float = 0.0,
    Td: float = 0.01,
    Rp: float = 0.05,
    Ka: float = 3.33333,
    dref: float = 0.0,
    po: float = 0.5,
) -> RmsModelTemplate:
    """Build the TGTypeVI nonlinear hydro turbine and PID governor template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param gmax: Maximum gate opening in per-unit.
    :param gmin: Minimum gate opening in per-unit.
    :param vmax: Maximum gate opening rate in per-unit/s.
    :param vmin: Minimum gate opening rate in per-unit/s.
    :param Ta: Pilot valve time constant in seconds.
    :param Tw: Water starting time in seconds.
    :param beta: Transient speed droop in pu/pu.
    :param Kp: Proportional droop gain in pu/pu.
    :param Ki: Integral droop gain.
    :param Kd: Derivative droop gain in seconds.
    :param Td: Derivative droop filter time constant in seconds.
    :param Rp: Permanent droop in pu/pu.
    :param Ka: Pilot valve gain in pu/pu.
    :param dref: Feedback selector (power feedback when < 0.5, gate feedback when >= 0.5).
    :param po: Initial mechanical/active power in per-unit.
    :return: Four-input (we, wref, pe, pref), single-output (Pm) hydro governor template.
    :raises ValueError: Invalid or nonfinite parameters.
    """
    values: tuple[float, ...] = (gmax, gmin, vmax, vmin, Ta, Tw, beta, Kp, Ki, Kd, Td, Rp, Ka, dref, po)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("TGTypeVI parameters must be finite")
    elif gmin >= gmax:
        raise ValueError("TGTypeVI requires gmin < gmax")
    elif vmin > vmax:
        raise ValueError("TGTypeVI requires vmin <= vmax")
    elif Ta < 0.0 or Tw <= 0.0 or Td < 0.0:
        raise ValueError("TGTypeVI requires Ta >= 0, Tw > 0, and Td >= 0")
    elif Td == 0.0 and Kd != 0.0:
        raise ValueError("TGTypeVI requires Kd == 0 when Td == 0")
    elif gmin <= 0.0 and po <= 0.0:
        raise ValueError("TGTypeVI requires positive initial gate opening")
    else:
        pass

    label: str = "TGTypeVI" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters.
    gmax_p: Var = c.parameter("gmax", gmax)
    gmin_p: Var = c.parameter("gmin", gmin)
    vmax_p: Var = c.parameter("vmax", vmax)
    vmin_p: Var = c.parameter("vmin", vmin)
    ta_p: Var = c.parameter("Ta", Ta)
    tw_p: Var = c.parameter("Tw", Tw)
    beta_p: Var = c.parameter("beta", beta)
    kp_p: Var = c.parameter("Kp", Kp)
    ki_p: Var = c.parameter("Ki", Ki)
    kd_p: Var = c.parameter("Kd", Kd)
    td_p: Var = c.parameter("Td", Td)
    rp_p: Var = c.parameter("Rp", Rp)
    ka_p: Var = c.parameter("Ka", Ka)
    dref_p: Var = c.parameter("dref", dref)
    po_p: Var = c.parameter("po", po)

    # Compute initial gate opening and feedback selector condition (1 when dref >= 0.5, else 0).
    gate_span: Expr = gmax_p - gmin_p
    gate_unclamped_init: Expr = po_p * gate_span
    gate_raw_init: Expr = sym.hard_sat(gate_unclamped_init, gmin_p, gmax_p)
    gate_norm_init: Expr = gate_raw_init / gate_span
    sw_cond: Expr = Const(1.0) - sym.heaviside(Const(0.5) - dref_p)
    wref_init: Expr = Const(1.0) + sw_cond * rp_p * gate_raw_init

    # Expose inputs: rotor speed we first so linearized_response perturbs it.
    we: Var = c.input("we", Const(1.0))
    wref: Var = c.input("wref", wref_init)
    pe: Var = c.input("pe", po_p)
    pref: Var = c.input("pref", po_p)

    # Pre-declare servomotor integrator state so the feedback switch and servo loop can reference it.
    x_gate_state: Var = vf.add_var(name=f"x_gate_{label}")
    gate_raw: Var = c.algebraic("gate_raw", sym.hard_sat(x_gate_state, gmin_p, gmax_p), gate_raw_init)
    gate_g: Var = c.algebraic("G", gate_raw / gate_span, gate_norm_init)

    # Select gate feedback (dref >= 0.5) or electrical power error feedback (dref < 0.5).
    switch_out: Var = c.algebraic(
        "switch_out",
        sw_cond * gate_raw + (Const(1.0) - sw_cond) * (pe - pref),
        sw_cond * gate_raw_init,
    )
    err: Var = c.algebraic("err", (wref - we) - rp_p * switch_out, Const(0.0))

    # PID controller: proportional, integral, and filtered derivative paths.
    x_pi_state: Var = vf.add_var(name=f"x_pi_{label}")
    c.differential(x_pi_state, ki_p * err, gate_unclamped_init)
    if Td == 0.0:
        deriv_out: Expr = Const(0.0)
    else:
        deriv_out = c.washout("Derivative", err, td_p, Td, kd_p / td_p, Const(0.0))
    pi_out: Var = c.algebraic("pi_out", kp_p * err + x_pi_state + deriv_out, gate_unclamped_init)

    # Servomotor: pilot valve first-order lag Ka / (1 + s*Ta), rate limiter, and gate integrator.
    servo_err: Var = c.algebraic("servo_err", pi_out - gate_raw, gate_unclamped_init - gate_raw_init)
    pilot_out: Var = c.lag("PilotValve", ka_p * servo_err, ta_p, Ta, ka_p * (gate_unclamped_init - gate_raw_init))
    gate_rate: Var = c.algebraic("gate_rate", sym.hard_sat(pilot_out, vmin_p, vmax_p), Const(0.0))
    c.differential(x_gate_state, gate_rate, gate_unclamped_init)

    # Nonlinear hydro turbine water-column dynamics with transient speed droop beta * (we - 1).
    q_state: Var = vf.add_var(name=f"q_{label}")
    q_over_g_init: Expr = po_p / gate_norm_init
    head_init: Expr = q_over_g_init * q_over_g_init
    q_over_g: Var = c.algebraic("q_over_g", q_state / gate_g, q_over_g_init)
    head: Var = c.algebraic("head", q_over_g * q_over_g - beta_p * (we - Const(1.0)), head_init)
    c.differential(q_state, (Const(1.0) - head) / tw_p, po_p)

    # Mechanical power output Pm = q * ((q / G)^2 - beta * (we - 1)).
    pm: Var = c.algebraic("Pm", q_state * head, po_p * head_init)

    return c.finish((pm,), "OpenIPSL PSAT Turbine Governor Type VI (TGTypeVI)")
