# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Electrical_Control.lim_exc_s1,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Exciter limiter block for GE Type 3 wind turbine electrical control."""
from __future__ import annotations

from enum import Enum
import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


class LimExcS1Mode(Enum):
    """Operating mode of the GE Type 3 exciter limiter block."""

    DISABLED = 0
    ANTI_WINDUP_GATE = 1
    TERMINAL_SATURATION = 2


def resolve_lim_exc_s1_mode(typpe: int | LimExcS1Mode) -> LimExcS1Mode:
    """Convert an integer or enum selector into a ``LimExcS1Mode`` value.

    :param typpe: ``typpe`` selector (0, 1, or 2) or enum member.
    :return: Validated limiter mode enum.
    """
    if isinstance(typpe, LimExcS1Mode):
        return typpe
    elif typpe == 1:
        return LimExcS1Mode.ANTI_WINDUP_GATE
    elif typpe == 2:
        return LimExcS1Mode.TERMINAL_SATURATION
    else:
        return LimExcS1Mode.DISABLED


def build_lim_exc_s1_expression(
        efd: Expr,
        vt: Expr,
        vref: Expr,
        xiqmin: Expr,
        xiqmax: Expr,
        mode: LimExcS1Mode,
) -> Expr:
    """Build the symbolic output expression for ``lim_exc_s1``.

    In ``ANTI_WINDUP_GATE`` mode (``typpe == 1``), the reference signal is
    zeroed whenever ``efd`` is at or beyond either terminal-offset limit and
    ``vref`` pushes further outward. In ``TERMINAL_SATURATION`` mode
    (``typpe == 2``), ``vref`` is clamped between ``vt + xiqmin`` and
    ``vt + xiqmax``. Any other mode yields zero.

    :param efd: Excitation voltage input expression.
    :param vt: Terminal voltage input expression.
    :param vref: Reference voltage input expression.
    :param xiqmin: Lower reactive-current voltage offset parameter.
    :param xiqmax: Upper reactive-current voltage offset parameter.
    :param mode: Limiter operating mode.
    :return: Symbolic output expression ``y``.
    """
    if mode is LimExcS1Mode.ANTI_WINDUP_GATE:
        # Block positive drive at or above Vt + xiqmax and negative drive at or below Vt + xiqmin.
        upper_blocked: Expr = (
            (Const(1.0) - sym.heaviside((vt + xiqmax) - efd))
            * (Const(1.0) - sym.heaviside(-vref))
        )
        lower_blocked: Expr = (
            (Const(1.0) - sym.heaviside(efd - (vt + xiqmin)))
            * (Const(1.0) - sym.heaviside(vref))
        )
        gate: Expr = Const(1.0) - sym.max(upper_blocked, lower_blocked)
        return vref * gate
    elif mode is LimExcS1Mode.TERMINAL_SATURATION:
        return sym.hard_sat(vref, vt + xiqmin, vt + xiqmax)
    else:
        return Const(0.0)


def build_ge_type3_lim_exc_s1_template(
        vf: VarFactory,
        name: str | None = None,
        xiqmin: float = 1.0,
        xiqmax: float = 1.0,
        typpe: int | LimExcS1Mode = 1,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Electrical_Control.lim_exc_s1`` template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param xiqmin: Lower excitation offset limit in pu.
    :param xiqmax: Upper excitation offset limit in pu.
    :param typpe: Limiter mode selector (0 disabled, 1 anti-windup gate, 2 saturation).
    :return: Three-input, one-output exciter limiter template.
    :raises ValueError: Nonfinite parameters or inconsistent limits.
    """
    if not math.isfinite(xiqmin) or not math.isfinite(xiqmax):
        raise ValueError('lim_exc_s1 limits must be finite')
    elif xiqmin > xiqmax:
        raise ValueError('lim_exc_s1 requires xiqmin <= xiqmax')
    else:
        pass

    mode: LimExcS1Mode = resolve_lim_exc_s1_mode(typpe)
    ctrl: ControlRealization = ControlRealization(vf, 'lim_exc_s1' if name is None else name)
    xiqmin_var: Var = ctrl.parameter('xiqmin', xiqmin)
    xiqmax_var: Var = ctrl.parameter('xiqmax', xiqmax)

    # Seed inputs at a consistent operating point where Vref=0 gives y=0.
    efd_in: Var = ctrl.input('Efd', Const(1.0))
    vt_in: Var = ctrl.input('Vt', Const(1.0))
    vref_in: Var = ctrl.input('Vref', Const(0.0))

    y_expr: Expr = build_lim_exc_s1_expression(
        efd=efd_in,
        vt=vt_in,
        vref=vref_in,
        xiqmin=xiqmin_var,
        xiqmax=xiqmax_var,
        mode=mode,
    )
    y_init: Expr = build_lim_exc_s1_expression(
        efd=efd_in,
        vt=vt_in,
        vref=vref_in,
        xiqmin=xiqmin_var,
        xiqmax=xiqmax_var,
        mode=mode,
    )
    y_out: Var = ctrl.algebraic('y', y_expr, y_init)
    return ctrl.finish((y_out,), 'GE Type 3 wind exciter limiter block (lim_exc_s1)')
