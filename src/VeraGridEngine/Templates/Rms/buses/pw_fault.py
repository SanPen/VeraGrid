# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PwFault, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Transitory shunt short-circuit fault on a bus."""
from __future__ import annotations

import math
import sys
from typing import Dict, List

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pw_fault_template(
        vf: VarFactory,
        name: str | None = None,
        R: float = 0.0,
        X: float = 0.0,
        t1: float = 5.0,
        t2: float = 5.6,
) -> RmsModelTemplate:
    """Build a transitory shunt short-circuit fault RMS template.

    Connects a fault impedance R + jX to ground during [t1, t2). When both R
    and X are smaller than machine epsilon, a bolted fault is applied by
    clamping the bus voltage to (1e-10, 0).

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R: Fault resistance in pu.
    :param X: Fault reactance in pu.
    :param t1: Fault start time in seconds.
    :param t2: Fault end time in seconds.
    :return: Configured shunt fault RMS model template.
    :raises ValueError: If any parameter is nonfinite.
    """
    if not all(math.isfinite(val) for val in (R, X, t1, t2)):
        raise ValueError("PwFault parameters must be finite")
    else:
        pass

    resolved_name: str = "PwFault" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=resolved_name)
    template.tpe = DeviceType.ShuntDevice

    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    active_power: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    reactive_power: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)

    glob_time: Var = vf.add_var(name="glob_time")
    t1_var: Var = vf.add_var("t1")
    t2_var: Var = vf.add_var("t2")

    event_dict: Dict[Var, Expr | Const] = dict()
    event_dict[t1_var] = vf.add_const(float(t1))
    event_dict[t2_var] = vf.add_const(float(t2))

    # Active only on (t1, t2].
    active_expr: Expr = sym.heaviside(glob_time - t1_var) * (
        Const(1.0) - sym.heaviside(glob_time - t2_var)
    )
    inactive_expr: Expr = Const(1.0) - active_expr

    ground: bool = abs(R) < sys.float_info.epsilon and abs(X) < sys.float_info.epsilon
    algebraic_eqs: List[Expr]
    if ground:
        # Bolted fault clamps polar voltage to (1e-10, 0) while active.
        algebraic_eqs = list((
            inactive_expr * active_power + active_expr * (vm - Const(1.0e-10)),
            inactive_expr * reactive_power + active_expr * va,
        ))
    else:
        r_var: Var = vf.add_var("R")
        x_var: Var = vf.add_var("X")
        event_dict[r_var] = vf.add_const(float(R))
        event_dict[x_var] = vf.add_const(float(X))
        z_sq: Expr = r_var * r_var + x_var * x_var
        g_fault: Expr = r_var / z_sq
        b_fault: Expr = -x_var / z_sq
        # Shunt injection into the bus is negative of power consumed by the fault.
        algebraic_eqs = list((
            active_power + active_expr * g_fault * (vm ** 2),
            reactive_power - active_expr * b_fault * (vm ** 2),
        ))

    block: Block = Block(
        algebraic_vars=list((active_power, reactive_power)),
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vm, va)),
        out_vars=list((active_power, reactive_power)),
        init_eqs=dict({
            active_power: Const(0.0),
            reactive_power: Const(0.0),
        }),
    )
    block.name = resolved_name
    block.event_dict = event_dict
    block.external_mapping = dict({
        VarPowerFlowReferenceType.Vm: vm,
        VarPowerFlowReferenceType.Va: va,
        VarPowerFlowReferenceType.P: active_power,
        VarPowerFlowReferenceType.Q: reactive_power,
    })

    template.block = block
    template.comment = "OpenIPSL PwFault RMS model"
    return template
