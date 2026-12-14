# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL R_select, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Controls/PSSE/TG/BaseClasses/GGOV1/R_select template."""
from __future__ import annotations

from enum import IntEnum

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


class RSelectMode(IntEnum):
    """Feedback signal selector for GGOV1 and GGOV1DU droop control."""

    GOVERNOR_OUTPUT = -2
    VALVE_STROKE = -1
    ISOCHRONOUS = 0
    ELECTRICAL_POWER = 1


def r_select_expression(
    r_select: int | RSelectMode,
    pelect: Expr,
    valve_stroke: Expr,
    governor_output: Expr,
) -> Expr:
    """Select the droop feedback expression according to ``Rselect``.

    Reproduces the ``R_select`` equation:
    ``1 -> Pelect``, ``-1 -> ValveStroke``, ``-2 -> GovernorOutput``, ``0 -> 0``.

    :param r_select: Droop feedback mode selector.
    :param pelect: Filtered electrical power feedback signal.
    :param valve_stroke: Fuel valve stroke feedback signal.
    :param governor_output: Governor output feedback signal.
    :return: Selected feedback expression.
    :raises ValueError: Unsupported ``Rselect`` value.
    """
    if r_select == RSelectMode.ELECTRICAL_POWER:
        return pelect
    elif r_select == RSelectMode.VALVE_STROKE:
        return valve_stroke
    elif r_select == RSelectMode.GOVERNOR_OUTPUT:
        return governor_output
    elif r_select == RSelectMode.ISOCHRONOUS:
        return Const(0.0)
    else:
        raise ValueError('Rselect must be one of {-2, -1, 0, 1}')


def build_r_select_template(
    vf: VarFactory,
    name: str | None = None,
    Rselect: int | RSelectMode = RSelectMode.ISOCHRONOUS,
) -> RmsModelTemplate:
    """Build the GGOV1/GGOV1DU droop feedback selector block.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name, defaulting to ``R_select``.
    :param Rselect: Feedback signal selector (``1`` Pelect, ``0`` isochronous,
        ``-1`` ValveStroke, ``-2`` GovernorOutput).
    :return: Three-input, one-output algebraic selector template.
    :raises ValueError: Invalid ``Rselect`` value outside ``{-2, -1, 0, 1}``.
    """
    instance_name: str = 'R_select' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare open feedback input ports.
    pelect: Var = c.input('Pelect', Const(0.0))
    valve_stroke: Var = c.input('ValveStroke', Const(0.0))
    governor_output: Var = c.input('GovernorOutput', Const(0.0))

    # Select the active droop feedback path.
    selected: Expr = r_select_expression(Rselect, pelect, valve_stroke, governor_output)
    y: Var = c.algebraic('y', selected, selected)
    return c.finish((y,), 'GGOV1 and GGOV1DU droop feedback signal selector')
