# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL SelectLogic, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""SelectLogic excitation limiter voltage selection block."""
from __future__ import annotations

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_select_logic_template(
    vf: VarFactory,
    name: str | None = None,
) -> RmsModelTemplate:
    """Build the SelectLogic algebraic selector template.

    Implements ``Vout = V3`` when ``VOEL > 0``, else ``V2`` when
    ``VUEL > 0``, else ``V1``. ``VERR`` is exposed as an open input port
    matching the interface.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :return: Six-input (V1, V2, V3, VOEL, VUEL, VERR), one-output (Vout) template.
    """
    label: str = "SelectLogic" if name is None else name
    c: ControlRealization = ControlRealization(vf, label)

    # Declare open input ports matching SelectLogic.
    v1: Var = c.input("V1", Const(0.0))
    v2: Var = c.input("V2", Const(0.0))
    v3: Var = c.input("V3", Const(0.0))
    voel: Var = c.input("VOEL", Const(0.0))
    vuel: Var = c.input("VUEL", Const(0.0))
    verr: Var = c.input("VERR", Const(0.0))
    _ = verr

    # Heaviside is 1.0 only for strictly positive inputs, matching > 0.
    oel_active: Expr = sym.heaviside(voel)
    uel_active: Expr = sym.heaviside(vuel)
    inner_select: Expr = uel_active * v2 + (Const(1.0) - uel_active) * v1
    vout_expr: Expr = oel_active * v3 + (Const(1.0) - oel_active) * inner_select

    vout: Var = c.algebraic("Vout", vout_expr, vout_expr)
    return c.finish((vout,), "Selection of voltage signal depending on the Excitation limiters")
