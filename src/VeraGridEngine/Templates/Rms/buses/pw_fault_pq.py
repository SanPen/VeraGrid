# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PwFaultPQ, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Transitory shunt short-circuit fault with active and reactive power outputs."""
from __future__ import annotations

import math
from typing import Dict

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pw_fault_pq_template(
        vf: VarFactory,
        name: str | None = None,
        R: float = 1.0e-5,
        X: float = 1.0e-3,
        t1: float = 5.0,
        t2: float = 5.6,
) -> RmsModelTemplate:
    """Build a transitory shunt short-circuit fault RMS template with P/Q outputs.

    Reproduces the PwFaultPQ formulation and exposes active and
    reactive power supplied to the fault as outputs, while injecting their
    negatives into the connected bus.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R: Fault resistance in pu.
    :param X: Fault reactance in pu (must be nonzero).
    :param t1: Fault start time in seconds.
    :param t2: Fault end time in seconds.
    :return: Configured shunt fault RMS model template.
    :raises ValueError: If parameters are nonfinite or X is zero.
    """
    if not all(math.isfinite(val) for val in (R, X, t1, t2)):
        raise ValueError("PwFaultPQ parameters must be finite")
    elif X == 0.0:
        raise ValueError("PwFaultPQ requires nonzero reactance X")
    else:
        pass

    resolved_name: str = "PwFaultPQ" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=resolved_name)
    template.tpe = DeviceType.ShuntDevice

    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    p_bus: Var = vf.add_var("P_bus", reference=VarPowerFlowReferenceType.P)
    q_bus: Var = vf.add_var("Q_bus", reference=VarPowerFlowReferenceType.Q)
    p_fault: Var = vf.add_var("P")
    q_fault: Var = vf.add_var("Q")

    glob_time: Var = vf.add_var(name="glob_time")
    r_var: Var = vf.add_var("R")
    x_var: Var = vf.add_var("X")
    t1_var: Var = vf.add_var("t1")
    t2_var: Var = vf.add_var("t2")

    event_dict: Dict[Var, Expr | Const] = dict()
    event_dict[r_var] = vf.add_const(float(R))
    event_dict[x_var] = vf.add_const(float(X))
    event_dict[t1_var] = vf.add_const(float(t1))
    event_dict[t2_var] = vf.add_const(float(t2))

    # Convert polar bus voltage to rectangular components for the fault current equations.
    vr: Expr = vm * sym.cos(va)
    vi: Expr = vm * sym.sin(va)
    active_expr: Expr = sym.heaviside(glob_time - t1_var) * (
        Const(1.0) - sym.heaviside(glob_time - t2_var)
    )
    ii_expr: Expr = active_expr * (r_var * vi - x_var * vr) / (x_var * x_var + r_var * r_var)
    ir_expr: Expr = active_expr * (vi - r_var * ii_expr) / x_var
    p_fault_expr: Expr = vr * ir_expr + vi * ii_expr
    q_fault_expr: Expr = -vr * ii_expr + vi * ir_expr

    block: Block = Block(
        algebraic_vars=list((p_bus, q_bus, p_fault, q_fault)),
        algebraic_eqs=list((
            p_bus + p_fault_expr,
            q_bus + q_fault_expr,
            p_fault - p_fault_expr,
            q_fault - q_fault_expr,
        )),
        in_vars=list((vm, va)),
        out_vars=list((p_fault, q_fault)),
        init_eqs=dict({
            p_bus: Const(0.0),
            q_bus: Const(0.0),
            p_fault: Const(0.0),
            q_fault: Const(0.0),
        }),
    )
    block.name = resolved_name
    block.event_dict = event_dict
    block.external_mapping = dict({
        VarPowerFlowReferenceType.Vm: vm,
        VarPowerFlowReferenceType.Va: va,
        VarPowerFlowReferenceType.P: p_bus,
        VarPowerFlowReferenceType.Q: q_bus,
    })

    template.block = block
    template.comment = "OpenIPSL PwFaultPQ RMS model"
    return template
