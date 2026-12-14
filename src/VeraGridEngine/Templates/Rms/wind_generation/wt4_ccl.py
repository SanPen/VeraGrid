# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.PSSE.Submodels.CCL, copyright
# 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Converter current limit (CCL) submodel for PSSE Type 4 wind generators."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_wt4_ccl_template(
        vf: VarFactory,
        name: str | None = None,
        Qmax: float = 0.4,
        pqflag: bool = False,
        ImaxTD: float = 1.7,
        Iphl: float = 1.11,
        Iqhl: float = 1.11,
) -> RmsModelTemplate:
    """Build the PSSE Type 4 converter current limit (CCL) algebraic block.

    Computes dynamic active and reactive current limits ``IQmin``, ``IQmax``,
    and ``IPmax`` from terminal voltage and current commands, respecting either
    Q-priority (``pqflag=False``) or P-priority (``pqflag=True``).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param Qmax: Maximum reactive power capability in per unit.
    :param pqflag: Priority flag (False for Q-priority, True for P-priority).
    :param ImaxTD: Total converter current limit in per unit.
    :param Iphl: Hard active current limit in per unit.
    :param Iqhl: Hard reactive current limit in per unit.
    :return: Three-input, three-output algebraic current-limiter template.
    :raises ValueError: Invalid or nonfinite parameters.
    """
    values: tuple[float, ...] = (Qmax, ImaxTD, Iphl, Iqhl)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('CCL parameters must be finite')
    elif ImaxTD < 0.0 or Iphl < 0.0 or Iqhl < 0.0:
        raise ValueError('CCL current limits must be nonnegative')
    elif not isinstance(pqflag, bool):
        raise ValueError('CCL pqflag must be a Boolean')
    else:
        pass

    c: ControlRealization = ControlRealization(vf, 'WT4_CCL' if name is None else name)

    # Declare open input ports with nominal equilibrium guesses.
    ip_cmd: Var = c.input('IpCMD', Const(0.0))
    iq_cmd: Var = c.input('IqCMD', Const(0.0))
    vt: Var = c.input('Vt', Const(1.0))

    # Declare runtime parameters.
    qmax_p: Var = c.parameter('Qmax', Qmax)
    imax_td_p: Var = c.parameter('ImaxTD', ImaxTD)
    iphl_p: Var = c.parameter('Iphl', Iphl)
    iqhl_p: Var = c.parameter('Iqhl', Iqhl)

    # Voltage-dependent reactive current ceiling from Qmax.
    iqmax_v: Expr = (qmax_p - Const(1.6)) * (vt - Const(1.0)) + qmax_p
    iq_hard_lim: Expr = sym.min(iqhl_p, iqmax_v)

    if pqflag:
        # P-priority: active current takes precedence up to min(Iphl, ImaxTD),
        # and remaining converter capacity bounds reactive current.
        avail_q: Expr = sym.sqrt(sym.max(imax_td_p * imax_td_p - ip_cmd * ip_cmd, Const(0.0)))
        iq_max_expr: Expr = sym.min(avail_q, iq_hard_lim)
        ip_max_expr: Expr = sym.min(iphl_p, imax_td_p)
    else:
        # Q-priority: reactive current takes precedence up to min(Iqhl, iqmax_v, ImaxTD),
        # and remaining converter capacity bounds active current.
        avail_p: Expr = sym.sqrt(sym.max(imax_td_p * imax_td_p - iq_cmd * iq_cmd, Const(0.0)))
        iq_max_expr = sym.min(iq_hard_lim, imax_td_p)
        ip_max_expr = sym.min(avail_p, iphl_p)

    iq_max: Var = c.algebraic('IQmax', iq_max_expr, iq_max_expr)
    iq_min: Var = c.algebraic('IQmin', -iq_max, -iq_max)
    ip_max: Var = c.algebraic('IPmax', ip_max_expr, ip_max_expr)

    return c.finish((iq_min, iq_max, ip_max), 'PSSE Type 4 wind converter current limit (CCL)')
