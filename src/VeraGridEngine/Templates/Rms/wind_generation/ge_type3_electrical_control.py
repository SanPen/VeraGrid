# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Wind.GE.Type_3.Electrical_Control.Electrical_Control,
# copyright 2016-2026 Luigi Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""GE Type 3 wind turbine electrical control model."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_lim_exc_s1 import (
    LimExcS1Mode,
    build_lim_exc_s1_expression,
)
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym


def build_ge_type3_electrical_control_template(
        vf: VarFactory,
        name: str | None = None,
        qmax: float = 1.0,
        qmin: float = 0.0,
        KQi: float = 1.0,
        Qbase: float = 50000000.0,
        ex_x0_0: float = 1.0,
        ex_x1_0: float = 1.0,
        KVi: float = 1.0,
        xiqmax: float = 1.0,
        xiqmin: float = 1.0,
) -> RmsModelTemplate:
    """Build the ``Wind.GE.Type_3.Electrical_Control.Electrical_Control`` template.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param qmax: Maximum reactive power command in pu.
    :param qmin: Minimum reactive power command in pu.
    :param KQi: Reactive-power integrator gain.
    :param Qbase: Reactive-power base for scaling ``Qord``.
    :param ex_x0_0: Initial state value for the reactive-power integrator.
    :param ex_x1_0: Initial state value for the exciter integrator.
    :param KVi: Voltage-error gain.
    :param xiqmax: Upper excitation offset limit in pu.
    :param xiqmin: Lower excitation offset limit in pu.
    :return: Four-input, two-output electrical control template.
    :raises ValueError: Nonfinite parameters, zero ``Qbase``, or inconsistent limits.
    """
    values: tuple[float, ...] = (qmax, qmin, KQi, Qbase, ex_x0_0, ex_x1_0, KVi, xiqmax, xiqmin)
    if not all(math.isfinite(value) for value in values):
        raise ValueError('Electrical_Control parameters must be finite')
    elif qmin > qmax or xiqmin > xiqmax:
        raise ValueError('Electrical_Control requires qmin <= qmax and xiqmin <= xiqmax')
    elif Qbase == 0.0:
        raise ValueError('Electrical_Control requires nonzero Qbase')
    else:
        pass

    template_name: str = 'Electrical_Control' if name is None else name
    ctrl: ControlRealization = ControlRealization(vf, template_name)

    qmax_var: Var = ctrl.parameter('qmax', qmax)
    qmin_var: Var = ctrl.parameter('qmin', qmin)
    kqi_var: Var = ctrl.parameter('KQi', KQi)
    qbase_var: Var = ctrl.parameter('Qbase', Qbase)
    ex_x0_0_var: Var = ctrl.parameter('ex_x0_0', ex_x0_0)
    ex_x1_0_var: Var = ctrl.parameter('ex_x1_0', ex_x1_0)
    kvi_var: Var = ctrl.parameter('KVi', KVi)
    xiqmax_var: Var = ctrl.parameter('xiqmax', xiqmax)
    xiqmin_var: Var = ctrl.parameter('xiqmin', xiqmin)

    # Seed inputs so both integrators start with zero derivatives at equilibrium.
    qgen_in: Var = ctrl.input('Qgen', sym.hard_sat(Const(0.0), qmin_var, qmax_var))
    qord_in: Var = ctrl.input('Qord', Const(0.0))
    pord_in: Var = ctrl.input('Pord', Const(0.5))
    vterm_in: Var = ctrl.input('Vterm', ex_x0_0_var)

    # Active-power path: Ipcmd = min(Pord / Vterm, 1.1).
    ipcmd_expr: Expr = sym.min(pord_in / vterm_in, Const(1.1))
    ipcmd_out: Var = ctrl.algebraic('Ipcmd', ipcmd_expr, ipcmd_expr)

    # Reactive-power outer loop: limIntegrator1 integrates KQi * (sat(Qord / Qbase) - Qgen).
    q_cmd_pu: Expr = sym.hard_sat(qord_in / qbase_var, qmin_var, qmax_var)
    q_error: Expr = q_cmd_pu - qgen_in
    ex_x0_state: Var = vf.add_var(name=f'ex_x0_{template_name}')
    ctrl.differential(
        ex_x0_state,
        kqi_var * q_error,
        ex_x0_0_var,
        Const(-99999.0),
        Const(99999.0),
    )

    # Inner voltage loop: anti-windup gate (typpe=1) feeds integrator1, followed by saturation (typpe=2).
    vref_inner: Expr = kvi_var * (ex_x0_state - vterm_in)
    ex_x1_state: Var = vf.add_var(name=f'ex_x1_{template_name}')
    efd_out: Var = vf.add_var(name=f'Efd_{template_name}')

    gate_expr: Expr = build_lim_exc_s1_expression(
        efd=efd_out,
        vt=vterm_in,
        vref=vref_inner,
        xiqmin=xiqmin_var,
        xiqmax=xiqmax_var,
        mode=LimExcS1Mode.ANTI_WINDUP_GATE,
    )
    ctrl.differential(ex_x1_state, gate_expr, ex_x1_0_var)

    efd_expr: Expr = build_lim_exc_s1_expression(
        efd=Const(0.0),
        vt=vterm_in,
        vref=ex_x1_state,
        xiqmin=xiqmin_var,
        xiqmax=xiqmax_var,
        mode=LimExcS1Mode.TERMINAL_SATURATION,
    )
    ctrl.block.algebraic_vars.append(efd_out)
    ctrl.block.algebraic_eqs.append(efd_out - efd_expr)
    ctrl.block.init_eqs[efd_out] = efd_expr

    return ctrl.finish((ipcmd_out, efd_out), 'GE Type 3 wind machine electrical control')
