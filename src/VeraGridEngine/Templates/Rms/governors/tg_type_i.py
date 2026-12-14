# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL TGTypeI, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PSAT Turbine Governor Type I (TGTypeI)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_tg_type_i_template(
    vf: VarFactory,
    name: str | None = None,
    wref: float = 1.0,
    pref: float = 0.5,
    R: float = 0.05,
    pmax: float = 1.2,
    pmin: float = 0.0,
    Ts: float = 0.2,
    Tc: float = 0.3,
    T3: float = 0.1,
    T4: float = 0.2,
    T5: float = 5.0,
) -> RmsModelTemplate:
    """Build the TGTypeI steam/reheat turbine governor template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param wref: Speed reference in per-unit.
    :param pref: Active power reference in per-unit.
    :param R: Droop in per-unit.
    :param pmax: Maximum turbine output in per-unit.
    :param pmin: Minimum turbine output in per-unit.
    :param Ts: Governor time constant in seconds.
    :param Tc: Servo time constant in seconds.
    :param T3: Transient gain time constant in seconds.
    :param T4: Power fraction time constant in seconds.
    :param T5: Reheat time constant in seconds.
    :return: Single-input, single-output turbine governor template.
    :raises ValueError: Invalid parameter values or non-positive droop.
    """
    values: tuple[float, ...] = (wref, pref, R, pmax, pmin, Ts, Tc, T3, T4, T5)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("TGTypeI parameters must be finite")
    elif R == 0.0:
        raise ValueError("TGTypeI droop R must be non-zero")
    elif pmin > pmax:
        raise ValueError("TGTypeI pmin must not exceed pmax")
    elif min(Ts, Tc, T5) < 0.0:
        raise ValueError("TGTypeI time constants Ts, Tc, T5 must be nonnegative")
    else:
        pass

    label: str = "TGTypeI" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare runtime parameters so operating-point changes propagate symbolically.
    wref_p: Var = c.parameter("wref", wref)
    pref_p: Var = c.parameter("pref", pref)
    r_p: Var = c.parameter("R", R)
    pmax_p: Var = c.parameter("pmax", pmax)
    pmin_p: Var = c.parameter("pmin", pmin)
    ts_p: Var = c.parameter("Ts", Ts)
    tc_p: Var = c.parameter("Tc", Tc)
    t3_p: Var = c.parameter("T3", T3)
    t4_p: Var = c.parameter("T4", T4)
    t5_p: Var = c.parameter("T5", T5)

    # Expose rotor speed input initialized at the speed reference.
    w: Var = c.input("w", wref_p)

    # Compute droop-adjusted power demand and clamp to turbine limits.
    pinstar_expr: Expr = pref_p + (wref_p - w) / r_p
    pinstar: Var = c.algebraic("pinstar", pinstar_expr, pref_p)
    pin_init: Expr = sym.hard_sat(pref_p, pmin_p, pmax_p)
    pin: Var = c.algebraic("pin", sym.hard_sat(pinstar, pmin_p, pmax_p), pin_init)

    # Governor lag stage: der(xg1) = (pin - xg1) / Ts.
    xg1: Var = c.lag("xg1", pin, ts_p, Ts, pin_init)

    # Servo lead-lag stage: (1 + s*T3) / (1 + s*Tc).
    xg2_out: Var = c.lead_lag("xg2_out", xg1, t3_p, tc_p, T3, Tc, pin_init)

    # Reheat lead-lag stage: (1 + s*T4) / (1 + s*T5) producing mechanical power pm.
    pm: Var = c.lead_lag("pm", xg2_out, t4_p, t5_p, T4, T5, pin_init)

    return c.finish((pm,), "OpenIPSL PSAT Turbine Governor Type I (TGTypeI)")
