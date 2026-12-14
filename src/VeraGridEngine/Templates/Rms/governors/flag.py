# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Flag, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/Flag template."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_flag_template(
    vf: VarFactory,
    name: str | None = None,
    Flag: int = 1,
) -> RmsModelTemplate:
    """Build the GGOV1 fuel-source speed-dependence flag block.

    Outputs ``speed + 1`` when ``Flag == 1`` (diesel-like flow proportional to
    speed) and ``1`` when ``Flag == 0`` (gas-turbine flow independent of speed).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``Flag``.
    :param Flag: Fuel source switch (``0`` independent of speed, ``1`` proportional).
    :return: Single-input, single-output algebraic template.
    :raises ValueError: Invalid ``Flag`` value outside ``{0, 1}``.
    """
    if Flag not in (0, 1):
        raise ValueError('Flag parameter must be 0 or 1')
    else:
        pass

    instance_name: str = 'Flag' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare shaft speed deviation input.
    speed: Var = c.input('speed', Const(0.0))

    # Select speed-proportional or constant unit multiplier.
    expr: Expr
    if Flag == 1:
        expr = speed + Const(1.0)
    else:
        expr = Const(1.0)

    y: Var = c.algebraic('y', expr, expr)
    return c.finish((y,), 'GGOV1 fuel-source speed-dependence switch')
