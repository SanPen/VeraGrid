# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PQPriority, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""P-Q current priority limiter for WECC PVD1."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_pvd1_pq_priority_template(
    vf: VarFactory,
    name: str | None = None,
    pq_flag: bool = True,
    i_max: float = 1.1,
) -> RmsModelTemplate:
    """Build the WECC PVD1 active/reactive current priority limiter.

    Note: Follows PQPriority.mo literally, where the secondary
    current limit uses ``Imax^2 - Icmd^2`` directly without a square root.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param pq_flag: Priority flag (True for P priority, False for Q priority).
    :param i_max: Maximum allowable total converter current in per unit.
    :return: Two-input (Ip, Iq), two-output (Ipcmd, Iqcmd) template.
    :raises ValueError: Nonfinite or negative maximum current.
    """
    if not math.isfinite(i_max) or i_max < 0.0:
        raise ValueError("PQPriority i_max must be finite and nonnegative")
    else:
        pass

    instance_name: str = "PQPriority" if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    i_max_var: Var = c.parameter("Imax", i_max)

    # Open inputs: unconstrained active and reactive current references.
    ip: Var = c.input("Ip", Const(0.8))
    iq: Var = c.input("Iq", Const(0.0))

    i_max_sq: Expr = i_max_var * i_max_var

    # P priority limits Ip to [0, Imax] first, then limits Iq to +/-(Imax^2 - Ipcmd^2).
    # Q priority limits Iq to [-Imax, Imax] first, then limits Ip to [0, Imax^2 - Iqcmd^2].
    if pq_flag:
        ip_cmd_expr: Expr = sym.hard_sat(ip, Const(0.0), i_max_var)
        ip_cmd: Var = c.algebraic("Ipcmd", ip_cmd_expr, ip_cmd_expr)
        iq_lim: Expr = i_max_sq - ip_cmd * ip_cmd
        iq_cmd_expr: Expr = sym.hard_sat(iq, -iq_lim, iq_lim)
        iq_cmd: Var = c.algebraic("Iqcmd", iq_cmd_expr, iq_cmd_expr)
    else:
        iq_cmd_expr = sym.hard_sat(iq, -i_max_var, i_max_var)
        iq_cmd = c.algebraic("Iqcmd", iq_cmd_expr, iq_cmd_expr)
        ip_lim: Expr = i_max_sq - iq_cmd * iq_cmd
        ip_cmd_expr = sym.hard_sat(ip, Const(0.0), ip_lim)
        ip_cmd = c.algebraic("Ipcmd", ip_cmd_expr, ip_cmd_expr)

    return c.finish((ip_cmd, iq_cmd), "WECC PVD1 P-Q current priority limiter")
