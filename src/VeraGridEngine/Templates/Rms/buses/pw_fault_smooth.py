# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PwFaultSmooth, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Shunt fault applied at t1 and cleared from t2 on with exponential admittance decay."""
from __future__ import annotations

import math
from typing import Dict

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.Utils.procedural_logic import reset
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pw_fault_smooth_template(
        vf: VarFactory,
        name: str | None = None,
        R: float = 1.0e-5,
        X: float = 1.0e-3,
        t1: float = 5.0,
        t2: float = 5.6,
        Tc: float = 1.0e-4,
) -> RmsModelTemplate:
    """Build a smooth-clearing shunt fault RMS template.

    The connected fault admittance fraction k starts at 0, is reinitialized
    to 1 at t1 via procedural reset logic, and decays exponentially with time
    constant Tc for t >= t2.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param R: Fault resistance in pu.
    :param X: Fault reactance in pu.
    :param t1: Fault application time in seconds (must be positive).
    :param t2: Clearing start time in seconds (must exceed t1).
    :param Tc: Clearing decay time constant in seconds (must be positive).
    :return: Configured smooth-clearing shunt fault RMS model template.
    :raises ValueError: If impedance is zero or timing parameters are invalid.
    """
    if not all(math.isfinite(val) for val in (R, X, t1, t2, Tc)):
        raise ValueError("PwFaultSmooth parameters must be finite")
    elif R * R + X * X <= 0.0:
        raise ValueError("PwFaultSmooth requires nonzero fault impedance R + jX")
    elif Tc <= 0.0:
        raise ValueError("PwFaultSmooth requires Tc > 0")
    elif t1 <= 0.0 or t2 <= t1:
        raise ValueError("PwFaultSmooth requires 0 < t1 < t2")
    else:
        pass

    resolved_name: str = "PwFaultSmooth" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=resolved_name)
    template.tpe = DeviceType.ShuntDevice

    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    active_power: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    reactive_power: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)

    k_var: Var = vf.add_var(f"k_{resolved_name}")
    dk_var: Var = vf.add_diff_var(name=f"d_{k_var.name}", base_var=k_var)

    glob_time: Var = vf.add_var(name="glob_time")
    r_var: Var = vf.add_var("R")
    x_var: Var = vf.add_var("X")
    t1_var: Var = vf.add_var("t1")
    t2_var: Var = vf.add_var("t2")
    tc_var: Var = vf.add_var("Tc")

    event_dict: Dict[Var, Expr | Const] = dict()
    event_dict[r_var] = vf.add_const(float(R))
    event_dict[x_var] = vf.add_const(float(X))
    event_dict[t1_var] = vf.add_const(float(t1))
    event_dict[t2_var] = vf.add_const(float(t2))
    event_dict[tc_var] = vf.add_const(float(Tc))

    # Held constant before t2, then decays as exp(-(t - t2) / Tc).
    k_derivative: Expr = sym.heaviside(glob_time - t2_var) * (-k_var / tc_var)

    z_sq: Expr = r_var * r_var + x_var * x_var
    g_fault: Expr = r_var / z_sq
    b_fault: Expr = -x_var / z_sq

    block: Block = Block(
        state_vars=list((k_var,)),
        diff_vars=list((dk_var,)),
        state_eqs=list((k_derivative,)),
        algebraic_vars=list((active_power, reactive_power)),
        algebraic_eqs=list((
            active_power + k_var * g_fault * (vm ** 2),
            reactive_power - k_var * b_fault * (vm ** 2),
        )),
        in_vars=list((vm, va)),
        out_vars=list((active_power, reactive_power, k_var)),
        init_eqs=dict({
            k_var: Const(0.0),
            active_power: Const(0.0),
            reactive_power: Const(0.0),
        }),
    )
    block.name = resolved_name
    block.event_dict = event_dict
    block.procedural_logic.append(
        reset(
            var=k_var,
            rst=glob_time >= t1_var,
            val=Const(1.0),
            name=f"{resolved_name}_reinit",
        )
    )
    block.external_mapping = dict({
        VarPowerFlowReferenceType.Vm: vm,
        VarPowerFlowReferenceType.Va: va,
        VarPowerFlowReferenceType.P: active_power,
        VarPowerFlowReferenceType.Q: reactive_power,
    })

    template.block = block
    template.comment = "OpenIPSL PwFaultSmooth RMS model"
    return template
