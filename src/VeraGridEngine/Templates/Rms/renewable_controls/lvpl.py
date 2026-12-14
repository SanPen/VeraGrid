# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LVPL, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Low-voltage power logic (LVPL) block for PSS/E inverter interfaces."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_lvpl_template(
    vf: VarFactory,
    name: str | None = None,
    Brkpt: float = 0.9,
    Lvpl1: float = 1.22,
    Zerox: float = 0.5,
) -> RmsModelTemplate:
    """Build the LVPL piecewise-linear active power limit curve.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Brkpt: Upper LVPL characteristic voltage in per unit.
    :param Lvpl1: LVPL gain (output ceiling above ``Brkpt``) in per unit.
    :param Zerox: Lower LVPL characteristic voltage in per unit.
    :return: Single-input, single-output LVPL algebraic template.
    :raises ValueError: Nonfinite parameters, ``Zerox >= Brkpt``, or negative ``Lvpl1``.
    """
    values: tuple[float, float, float] = (Brkpt, Lvpl1, Zerox)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('LVPL parameters must be finite')
    elif Zerox >= Brkpt:
        raise ValueError('LVPL requires Zerox < Brkpt')
    elif Lvpl1 < 0.0:
        raise ValueError('LVPL requires nonnegative Lvpl1')
    else:
        pass

    instance_name: str = 'LVPL' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare LVPL characteristic breakpoints and upper gain ceiling.
    brkpt: Var = c.parameter('Brkpt', Brkpt)
    lvpl1: Var = c.parameter('Lvpl1', Lvpl1)
    zerox: Var = c.parameter('Zerox', Zerox)

    # Expose terminal voltage input initialized at nominal 1.0 pu.
    v: Var = c.input('V', Const(1.0))

    # Evaluate piecewise-linear characteristic: 0 below Zerox, Lvpl1 above Brkpt.
    ramp: Expr = (v - zerox) * (lvpl1 / (brkpt - zerox))
    y_expr: Expr = sym.hard_sat(ramp, Const(0.0), lvpl1)
    y: Var = c.algebraic('y', y_expr, y_expr)

    return c.finish((y,), 'Low voltage power logic')
