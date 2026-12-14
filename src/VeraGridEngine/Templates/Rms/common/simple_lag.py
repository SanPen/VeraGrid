# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Shared recovery behavior for limited lag outputs."""

from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.Utils.procedural_logic import ResetOnRisingEdgeLogic, reset
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def add_lag_recovery(block: Block, state: Var, signal: Expr, lower: Expr,
                     upper: Expr, name: str) -> None:
    """Reset wound-up lag memory to its limit when its drive reverses.

    :param block: Controller block receiving the recovery action.
    :param state: Unbounded lag state.
    :param signal: Lag input, including its gain.
    :param lower: Lower output limit.
    :param upper: Upper output limit.
    :param name: Unique recovery action name.
    :return: None.
    """
    upper_reversal: Expr = sym.heaviside(state - upper) * sym.heaviside(state - signal)
    lower_reversal: Expr = sym.heaviside(lower - state) * sym.heaviside(signal - state)
    recovery: ResetOnRisingEdgeLogic = reset(
        state, upper_reversal + lower_reversal > Const(0.0), sym.hard_sat(state, lower, upper), name=name)
    # shortcut: reversal is detected at accepted steps; localize events for exact timing.
    recovery.accepted_boundary_only = True
    block.procedural_logic.append(recovery)
