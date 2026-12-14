# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL CurrentLimitLogicREECA, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Current limit logic for the REECA electrical controller."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_current_limit_logic_reeca_template(
    vf: VarFactory,
    name: str | None = None,
    start_ii: float = 0.0,
    start_ir: float = 0.0,
    Imax: float = 1.0,
) -> RmsModelTemplate:
    """Build the REECA circular and voltage-dependent current limit logic.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param start_ii: Starting reactive current value from Iqcmd in per unit.
    :param start_ir: Starting active current value from Ipcmd in per unit.
    :param Imax: Maximum total converter current in per unit.
    :return: Current limit logic template with four limit outputs.
    :raises ValueError: Nonfinite parameters or negative maximum current.
    """
    values: tuple[float, float, float] = (start_ii, start_ir, Imax)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('CurrentLimitLogicREECA parameters must be finite')
    elif Imax < 0.0:
        raise ValueError('CurrentLimitLogicREECA Imax must be nonnegative')
    else:
        pass

    instance_name: str = 'CurrentLimitLogicREECA' if name is None else name
    c: ControlRealization = ControlRealization(vf, instance_name)

    # Declare parameters including power-flow current seeds for standalone initialization.
    p_start_ii: Var = c.parameter('start_ii', start_ii)
    p_start_ir: Var = c.parameter('start_ir', start_ir)
    i_max: Var = c.parameter('Imax', Imax)

    # Expose inputs; pqflag is encoded as > 0.5 for P-priority (true) and <= 0.5 for Q-priority (false).
    vdl1_out: Var = c.input('VDL1_out', i_max)
    pqflag: Var = c.input('pqflag', Const(0.0))
    vdl2_out: Var = c.input('VDL2_out', i_max)
    iq_cmd: Var = c.input('Iqcmd', p_start_ii)
    ip_cmd: Var = c.input('Ipcmd', p_start_ir)

    # Select priority axis: 1.0 when pqflag is true (active current priority), 0.0 when false (reactive priority).
    is_p_priority: Expr = sym.heaviside(pqflag - Const(0.5))
    is_q_priority: Expr = Const(1.0) - is_p_priority

    # Compute remaining squared current capacity after subtracting the priority axis command.
    ipre_expr: Expr = (
        is_q_priority * (i_max * i_max - iq_cmd * iq_cmd)
        + is_p_priority * (i_max * i_max - ip_cmd * ip_cmd)
    )
    i_pre: Var = c.algebraic('Ipre', ipre_expr, ipre_expr)

    # Clamp negative iterates to zero before sqrt so solver iterates near the circle boundary stay real.
    ipost_expr: Expr = sym.sqrt(sym.max(i_pre, Const(0.0)))
    i_post: Var = c.algebraic('Ipost', ipost_expr, ipost_expr)

    # Combine circular current limit with voltage-dependent limits VDL1 and VDL2.
    iq_max_expr: Expr = (
        is_q_priority * sym.min(vdl1_out, i_max)
        + is_p_priority * sym.min(i_post, vdl1_out)
    )
    iq_max: Var = c.algebraic('Iqmax', iq_max_expr, iq_max_expr)
    iq_min: Var = c.algebraic('Iqmin', -iq_max, -iq_max)

    ip_max_expr: Expr = (
        is_q_priority * sym.min(i_post, vdl2_out)
        + is_p_priority * sym.min(vdl2_out, i_max)
    )
    ip_max: Var = c.algebraic('Ipmax', ip_max_expr, ip_max_expr)
    ip_min: Var = c.algebraic('Ipmin', Const(0.0), Const(0.0))

    return c.finish((iq_max, iq_min, ip_max, ip_min), 'Current limit logic for REECA')
