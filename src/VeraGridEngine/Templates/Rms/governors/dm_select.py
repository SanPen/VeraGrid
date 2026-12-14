# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Dm_select, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/Dm_select template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_dm_select_template(
    vf: VarFactory,
    name: str | None = None,
    Dm: float = 0.0,
) -> RmsModelTemplate:
    """Build the GGOV1 speed-dependent maximum power capability selector.

    Computes ``y = speed + 1`` when ``Dm >= 0`` and ``y = (speed + 1)^Dm``
    when ``Dm < 0``, where ``speed`` is shaft speed deviation in per unit.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``Dm_select``.
    :param Dm: Mechanical damping coefficient.
    :return: Single-input, single-output algebraic template.
    :raises ValueError: Nonfinite damping coefficient ``Dm``.
    """
    if not math.isfinite(Dm):
        raise ValueError('Dm_select parameter Dm must be finite')
    else:
        pass

    instance_name: str = 'Dm_select' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare speed deviation input and damping parameter.
    speed: Var = c.input('speed', Const(0.0))
    dm: Var = c.parameter('Dm', Dm)

    # Select linear or power-law speed dependence based on the sign of Dm.
    expr: Expr
    if Dm >= 0.0:
        expr = speed + Const(1.0)
    else:
        expr = (speed + Const(1.0)) ** dm

    y: Var = c.algebraic('y', expr, expr)
    return c.finish((y,), 'GGOV1 speed-dependent maximum power capability selector')
