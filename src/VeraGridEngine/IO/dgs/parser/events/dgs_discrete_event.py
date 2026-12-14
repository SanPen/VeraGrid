# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Select supported switch commands from the common event declaration."""
from __future__ import annotations

from enum import Enum

from VeraGridEngine.IO.dgs.devices.dgs_events import DgsEventAdapter, DgsEventDeclaration
from VeraGridEngine.Utils.Symbolic.symbolic import Comparison, Expr


class DgsDiscreteEventCommand(Enum):
    """Identify native discrete equipment commands."""

    __slots__ = ()

    Open = "Open"
    Close = "Close"


def get_dgs_switch_command(declaration: DgsEventDeclaration) -> DgsDiscreteEventCommand | None:
    """Validate switch features without creating another event representation.

    :param declaration: Common declaration with interpreted expressions.
    :return: Supported command, or None for unsupported switch features.
    """
    fields: dict[str, str] = declaration.fields
    if declaration.adapter != DgsEventAdapter.Switch or not all(
            key in fields for key in ("target", "name", "i_switch", "dtime")):
        return None
    else:
        pass
    key: str
    for key in ("enable", "trigger", "dtime"):
        expression: Expr | Comparison | None = declaration.expressions.get(key, None)
        if isinstance(expression, (Expr, Comparison)):
            pass
        else:
            return None
    if fields["i_switch"] == "0":
        return DgsDiscreteEventCommand.Open
    elif fields["i_switch"] == "1":
        return DgsDiscreteEventCommand.Close
    else:
        return None
