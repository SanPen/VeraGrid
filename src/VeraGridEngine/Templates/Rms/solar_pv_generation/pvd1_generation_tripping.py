# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL GenerationTripping, copyright 2016-2026
# Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Voltage/frequency generation tripping and partial reconnection for WECC PVD1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import bool_and, reset
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_pvd1_generation_tripping_template(
    vf: VarFactory,
    name: str | None = None,
    lv0: float = 0.88,
    lv1: float = 0.9,
    lv2: float = 1.1,
    lv3: float = 1.2,
    recov: float = 1.0,
    t_filter: float = 1e-2,
) -> RmsModelTemplate:
    """Build the WECC PVD1 voltage/frequency tripping and recovery block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param lv0: Lower trip threshold (full disconnect below lv0).
    :param lv1: Lower partial-trip threshold.
    :param lv2: Upper partial-trip threshold.
    :param lv3: Upper trip threshold (full disconnect above lv3).
    :param recov: Fraction of disconnected generation allowed to reconnect.
    :param t_filter: Min/max tracking filter time constant in seconds.
    :return: Single-input, two-output (TrpLow, TrpHigh) template.
    :raises ValueError: Nonfinite parameters, nonpositive filter time, or non-increasing thresholds.
    """
    values: tuple[float, ...] = (lv0, lv1, lv2, lv3, recov, t_filter)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("GenerationTripping parameters must be finite")
    elif t_filter <= 0.0:
        raise ValueError("GenerationTripping t_filter must be positive")
    elif not (lv0 < lv1 <= lv2 < lv3):
        raise ValueError("GenerationTripping thresholds must satisfy lv0 < lv1 <= lv2 < lv3")
    else:
        pass

    instance_name: str = "GenerationTripping" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    lv0_var: Var = c.parameter("Lv0", lv0)
    lv1_var: Var = c.parameter("Lv1", lv1)
    lv2_var: Var = c.parameter("Lv2", lv2)
    lv3_var: Var = c.parameter("Lv3", lv3)
    recov_var: Var = c.parameter("recov", recov)
    t_filter_var: Var = c.parameter("Tfilter", t_filter)

    # Open input: monitored voltage or frequency in per unit (1.0 at equilibrium).
    u: Var = c.input("u", Const(1.0))

    # Track the running minimum umin (bounded below by Lv0) and maximum umax (bounded above by Lv3).
    umin_raw: Var = vf.add_var(name=f"umin_{instance_name}")
    track_min: Expr = sym.heaviside(umin_raw - u) * sym.heaviside(umin_raw - lv0_var)
    umin: Var = c.differential(umin_raw, track_min * (u - umin_raw) / t_filter_var, lv1_var)

    umax_raw: Var = vf.add_var(name=f"umax_{instance_name}")
    track_max: Expr = sym.heaviside(u - umax_raw) * sym.heaviside(lv3_var - umax_raw)
    umax: Var = c.differential(umax_raw, track_max * (u - umax_raw) / t_filter_var, lv2_var)

    # Reinitialize umin/umax on threshold crossings matching the Modelica when clauses.
    c.block.procedural_logic.append(
        reset(
            var=umin,
            rst=bool_and(u <= lv1_var, umin > lv1_var),
            val=lv1_var,
            name=f"ResetUmin_{instance_name}",
        )
    )
    c.block.procedural_logic.append(
        reset(
            var=umax,
            rst=bool_and(u >= lv2_var, umax < lv2_var),
            val=lv2_var,
            name=f"ResetUmax_{instance_name}",
        )
    )

    # Piecewise-linear low-side tripping multiplier TrpLow.
    below_lv0: Expr = sym.heaviside(lv0_var - u)
    below_lv1: Expr = sym.heaviside(lv1_var - u)
    in_lv0_lv1: Expr = (Const(1.0) - below_lv0) * below_lv1
    at_or_above_lv1: Expr = Const(1.0) - below_lv1
    low_span: Expr = lv1_var - lv0_var
    u_above_umin: Expr = sym.heaviside(u - umin)
    umin_below_lv1: Expr = sym.heaviside(lv1_var - umin)

    trp_low_mid: Expr = (umin - lv0_var + u_above_umin * recov_var * (u - umin)) / low_span
    trp_low_high: Expr = (
        (Const(1.0) - umin_below_lv1)
        + umin_below_lv1 * (umin - lv0_var + recov_var * (lv1_var - umin)) / low_span
    )
    trp_low_expr: Expr = in_lv0_lv1 * trp_low_mid + at_or_above_lv1 * trp_low_high
    trp_low: Var = c.algebraic("TrpLow", trp_low_expr, Const(1.0))

    # Piecewise-linear high-side tripping multiplier TrpHigh.
    above_lv3: Expr = sym.heaviside(u - lv3_var)
    above_lv2: Expr = sym.heaviside(u - lv2_var)
    in_lv2_lv3: Expr = (Const(1.0) - above_lv3) * above_lv2
    at_or_below_lv2: Expr = Const(1.0) - above_lv2
    high_span: Expr = lv3_var - lv2_var
    u_below_umax: Expr = sym.heaviside(umax - u)
    umax_above_lv2: Expr = sym.heaviside(umax - lv2_var)

    trp_high_mid: Expr = (lv3_var - umax + u_below_umax * recov_var * (umax - u)) / high_span
    trp_high_low: Expr = (
        (Const(1.0) - umax_above_lv2)
        + umax_above_lv2 * (lv3_var - umax + recov_var * (umax - lv2_var)) / high_span
    )
    trp_high_expr: Expr = in_lv2_lv3 * trp_high_mid + at_or_below_lv2 * trp_high_low
    trp_high: Var = c.algebraic("TrpHigh", trp_high_expr, Const(1.0))

    return c.finish((trp_low, trp_high), "WECC PVD1 voltage/frequency generation tripping")
