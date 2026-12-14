# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TGTypeII, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Turbine Governor Type II (TGTypeII)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_tg_type_ii_template(
    vf: VarFactory,
    name: str | None = None,
    wref: float = 1.0,
    R: float = 0.2,
    pmax0: float = 1.0,
    pmin0: float = 0.0,
    Ts: float = 0.1,
    T3: float = -0.1,
    S_b: float = 100e6,
    Sn: float = 20e6,
) -> RmsModelTemplate:
    """Build the TGTypeII turbine governor template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param wref: Reference speed in per-unit.
    :param R: Droop on nominal machine base in per-unit.
    :param pmax0: Maximum turbine output on machine base in per-unit.
    :param pmin0: Minimum turbine output on machine base in per-unit.
    :param Ts: Governor time constant in seconds.
    :param T3: Transient gain time constant in seconds.
    :param S_b: System base power in VA.
    :param Sn: Nominal machine power in VA.
    :return: Two-input (w, pm0), single-output (pm) turbine governor template.
    :raises ValueError: Nonfinite parameters, invalid bases/droop, or negative Ts.
    """
    values: tuple[float, ...] = (wref, R, pmax0, pmin0, Ts, T3, S_b, Sn)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("TGTypeII parameters must be finite")
    elif R == 0.0 or S_b <= 0.0 or Sn <= 0.0:
        raise ValueError("TGTypeII requires non-zero droop R and positive S_b, Sn")
    elif pmin0 > pmax0:
        raise ValueError("TGTypeII pmin0 must not exceed pmax0")
    elif Ts < 0.0:
        raise ValueError("TGTypeII time constant Ts must be nonnegative")
    else:
        pass

    label: str = "TGTypeII" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters.
    wref_p: Var = c.parameter("wref", wref)
    r_p: Var = c.parameter("R", R)
    pmax0_p: Var = c.parameter("pmax0", pmax0)
    pmin0_p: Var = c.parameter("pmin0", pmin0)
    ts_p: Var = c.parameter("Ts", Ts)
    t3_p: Var = c.parameter("T3", T3)
    sb_p: Var = c.parameter("S_b", S_b)
    sn_p: Var = c.parameter("Sn", Sn)

    # Convert droop and output limits from machine base Sn to system base S_b.
    ro_expr: Expr = r_p * sb_p / sn_p
    pmax_expr: Expr = pmax0_p * sn_p / sb_p
    pmin_expr: Expr = pmin0_p * sn_p / sb_p

    # Declare inputs: rotor speed w and initial mechanical power pm0.
    w: Var = c.input("w", wref_p)
    pm0: Var = c.input("pm0", Const(0.5) * (pmin_expr + pmax_expr))

    # Droop gain on speed error followed by (1 + s*T3) / (1 + s*Ts) lead-lag.
    droop_sig: Var = c.algebraic("droop_sig", (wref_p - w) / ro_expr, Const(0.0))
    tf_out: Var = c.lead_lag("tf_out", droop_sig, t3_p, ts_p, T3, Ts, Const(0.0))

    # Add steady-state power reference pm0 and clamp to system-base limits.
    pm_unlim: Expr = pm0 + tf_out
    pm: Var = c.algebraic("pm", sym.hard_sat(pm_unlim, pmin_expr, pmax_expr), sym.hard_sat(pm0, pmin_expr, pmax_expr))

    return c.finish((pm,), "OpenIPSL PSAT Turbine Governor Type II (TGTypeII)")
