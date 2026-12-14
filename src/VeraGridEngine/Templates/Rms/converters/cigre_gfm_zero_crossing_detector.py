# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Derived from OpenIPSL; see ../OPENIPSL_LICENSE.txt.
"""Fault switch command with current-zero opening."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.procedural_logic import bool_and, bool_eor, bool_not, flipflop, sampled_value
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var


def build_cigre_gfm_zero_crossing_detector_template(
        vf: VarFactory, name: str | None = None,
) -> RmsModelTemplate:
    """Close on a fault-command edge and open at the next current crossing.

    A crossing concurrent with the falling command is ignored because the
    detector becomes enabled at that boundary. The host must provide
    instantaneous current and locate its sign crossings at solver boundaries.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Two-input breaker-command template.
    """
    control: ControlRealization = ControlRealization(vf, 'ZeroCrossingDetector' if name is None else name)
    command: Var = control.input('u', Const(0.))
    current: Var = control.input('u1', Const(0.))
    previous_command: Var = vf.add_var('PreviousCommand_' + control.name)
    previous_sign: Var = vf.add_var('PreviousCurrentSign_' + control.name)
    pending: Var = vf.add_var('OpeningPending_' + control.name)
    closed: Var = vf.add_var('Closed_' + control.name)
    control.block.mode_dict[previous_command] = Const(0.)
    control.block.mode_dict[previous_sign] = Const(0.)
    control.block.mode_dict[pending] = Const(0.)
    control.block.mode_dict[closed] = Const(0.)
    active: Expr = command >= Const(.5)
    positive: Expr = current >= Const(0.)
    rising: Expr = bool_and(active, bool_not(previous_command))
    falling: Expr = bool_and(previous_command, bool_not(active))
    crossing: Expr = bool_and(pending, bool_not(active), bool_not(falling), bool_eor(previous_sign, positive))
    # Latches observe the previous sign before the boundary samples change.
    control.block.procedural_logic.append(flipflop(rising, crossing, closed))
    control.block.procedural_logic.append(flipflop(falling, bool_not(closed), pending))
    control.block.procedural_logic.append(sampled_value(previous_command, active))
    control.block.procedural_logic.append(sampled_value(previous_sign, positive))
    output: Var = control.algebraic('y', closed, Const(0.))
    return control.finish((output,), 'Fault switch command with current-zero opening')
