# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LVACM, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Low-voltage active current management (LVACM) block for PSS/E inverter interfaces."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_lvacm_template(
    vf: VarFactory,
    name: str | None = None,
    lvpnt0: float = 0.4,
    lvpnt1: float = 0.8,
) -> RmsModelTemplate:
    """Build the LVACM piecewise-linear voltage attenuation block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param lvpnt0: Low voltage point for active current management in per unit.
    :param lvpnt1: High voltage point for active current management in per unit.
    :return: Single-input, single-output LVACM algebraic template.
    :raises ValueError: Nonfinite breakpoints or inverted ``lvpnt0 >= lvpnt1``.
    """
    if not math.isfinite(lvpnt0) or not math.isfinite(lvpnt1):
        raise ValueError('LVACM voltage breakpoints must be finite')
    elif lvpnt0 >= lvpnt1:
        raise ValueError('LVACM requires lvpnt0 < lvpnt1')
    else:
        pass

    instance_name: str = 'LVACM' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare breakpoint parameters for the active current attenuation ramp.
    p_lvpnt0: Var = c.parameter('lvpnt0', lvpnt0)
    p_lvpnt1: Var = c.parameter('lvpnt1', lvpnt1)

    # Expose terminal voltage input initialized at nominal 1.0 pu.
    vt: Var = c.input('Vt', Const(1.0))

    # Map Vt linearly from 0 at lvpnt0 to 1 at lvpnt1, clamped outside [lvpnt0, lvpnt1].
    ramp: Expr = (vt - p_lvpnt0) / (p_lvpnt1 - p_lvpnt0)
    y_expr: Expr = sym.hard_sat(ramp, Const(0.0), Const(1.0))
    y: Var = c.algebraic('y', y_expr, y_expr)

    return c.finish((y,), 'Low voltage active current management')
