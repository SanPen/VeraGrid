# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL LTC_switch, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Switch block for load tap changing transformer implementation."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def ltc_switch_expression(signal_in: Expr, ltc_in: Expr, normal_in: Expr) -> Expr:
    """Build the symbolic two-way switch expression for an LTC controller.

    Selects ``ltc_in`` when ``signal_in > 0`` and ``normal_in`` otherwise.

    :param signal_in: Switching control signal.
    :param ltc_in: Output selected when ``signal_in > 0``.
    :param normal_in: Output selected when ``signal_in <= 0``.
    :return: Symbolic switched output expression.
    """
    # heaviside(signal_in) is 1 iff signal_in > 0, matching Modelica's Signalin > 0 branch.
    select_ltc: Expr = sym.heaviside(signal_in)
    return select_ltc * ltc_in + (Const(1.0) - select_ltc) * normal_in


def build_ltc_switch_template(
    vf: VarFactory,
    name: str | None = None,
) -> RmsModelTemplate:
    """Build the ``LTC_switch`` symbolic RMS template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Three-input, single-output switch template.
    """
    c: ControlRealization = ControlRealization(vf, 'LTC_switch' if name is None else name)
    signal_in: Var = c.input('Signalin', Const(0.0))
    ltc_in: Var = c.input('LTCin', Const(0.0))
    normal_in: Var = c.input('Normalin', Const(0.0))

    # Select between active tap-change command and normal (no-change) input.
    expr: Expr = ltc_switch_expression(signal_in, ltc_in, normal_in)
    r: Var = c.algebraic('r', expr, expr)
    return c.finish((r,), 'Switch block for load tap changing transformer implementation')
