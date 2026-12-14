# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL SLDWindV, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Dynamic reactive current support during faults (SLDWindV characteristic)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_sld_wind_v_template(
    vf: VarFactory,
    name: str | None = None,
    deadband: float = 0.1,
    k_frt: float = 2.0,
) -> RmsModelTemplate:
    """Build the SLDWindV fault-ride-through reactive current characteristic.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param deadband: Voltage deviation deadband in per unit.
    :param k_frt: Proportional gain for dynamic AC voltage support.
    :return: Single-input, single-output algebraic controller template.
    :raises ValueError: Nonfinite parameters or negative deadband.
    """
    if not math.isfinite(deadband) or not math.isfinite(k_frt):
        raise ValueError("SLDWindV parameters must be finite")
    elif deadband < 0.0:
        raise ValueError("SLDWindV deadband must be nonnegative")
    else:
        pass

    instance_name: str = "SLDWindV" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    deadband_var: Var = c.parameter("Deadband", deadband)
    k_frt_var: Var = c.parameter("K_FRT", k_frt)

    # Open input: AC voltage deviation duac (zero at equilibrium).
    duac: Var = c.input("duac", Const(0.0))

    # Compute signed direction normalized by max(|duac|, Deadband) and scale excess over Deadband.
    duac_abs: Expr = sym.abs(duac)
    excess: Expr = duac_abs - deadband_var
    denom: Expr = sym.max(duac_abs, deadband_var)
    direction: Expr = sym.safe_divide(duac, denom, Const(1.0))
    diq_expr: Expr = k_frt_var * excess * direction

    diq: Var = c.algebraic("diq", diq_expr, Const(0.0))

    return c.finish((diq,), "DIgSILENT SLDWindV fault-ride-through reactive current characteristic")
