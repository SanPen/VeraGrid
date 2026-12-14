# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Breaker, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Circuit breaker with time or external trigger control."""
from __future__ import annotations

import math
from typing import Dict, List

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def finite_time_or_sentinel(time_value: float, label: str) -> float:
    """Convert positive infinity to a large finite sentinel for symbolic evaluation.

    :param time_value: Switching time in seconds.
    :param label: Parameter name for error reporting.
    :return: Finite time value in seconds.
    :raises ValueError: If the time is NaN or negative infinity.
    """
    if math.isnan(time_value):
        raise ValueError(f"{label} must not be NaN")
    else:
        if math.isinf(time_value):
            if time_value > 0.0:
                return 1.0e12
            else:
                raise ValueError(f"{label} must not be negative infinity")
        else:
            return float(time_value)


def build_breaker_template(
        vf: VarFactory,
        name: str | None = None,
        enableTrigger: bool = False,
        t_o: float = math.inf,
        rc_enabled: bool = False,
        t_rc: float = math.inf,
        enforce_voltage_constraint: bool = True,
) -> RmsModelTemplate:
    """Build an ideal AC circuit breaker RMS template with time or trigger control.

    When closed, the breaker enforces equal terminal voltages and power
    conservation across its sending and receiving terminals. When open, both
    terminal power flows are zeroed while preserving fixed DAE dimensions.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param enableTrigger: If True, use external Boolean Trigger input instead of timers.
    :param t_o: Opening time in seconds when enableTrigger is False.
    :param rc_enabled: If True, enable automatic reclosure at t_rc.
    :param t_rc: Reclosing time in seconds when rc_enabled is True.
    :param enforce_voltage_constraint: Include this connector in the active topology forest.
    :return: Configured circuit breaker RMS model template.
    """
    resolved_name: str = "Breaker" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=resolved_name)
    template.tpe = DeviceType.SwitchDevice

    # Polar terminal voltages at sending (from) and receiving (to) pins.
    vm_from: Var = vf.add_var("Vmf", reference=VarPowerFlowReferenceType.Vmf)
    va_from: Var = vf.add_var("Vaf", reference=VarPowerFlowReferenceType.Vaf)
    vm_to: Var = vf.add_var("Vmt", reference=VarPowerFlowReferenceType.Vmt)
    va_to: Var = vf.add_var("Vat", reference=VarPowerFlowReferenceType.Vat)
    inputs: List[Var] = list((vm_from, va_from, vm_to, va_to))

    # Branch terminal active and reactive powers (positive into the breaker).
    p_from: Var = vf.add_var("Pf", reference=VarPowerFlowReferenceType.Pf)
    p_to: Var = vf.add_var("Pt", reference=VarPowerFlowReferenceType.Pt)
    q_from: Var = vf.add_var("Qf", reference=VarPowerFlowReferenceType.Qf)
    q_to: Var = vf.add_var("Qt", reference=VarPowerFlowReferenceType.Qt)
    open_var: Var = vf.add_var("Open")

    c_topology: Var = vf.add_var(
        "c_topology",
        reference=VarPowerFlowReferenceType.topology_constraint_status,
    )

    event_dict: Dict[Var, Expr | Const] = dict()
    event_dict[c_topology] = vf.add_const(1.0 if enforce_voltage_constraint else 0.0)

    init_eqs: Dict[Var, Expr] = dict()
    open_expr: Expr
    if enableTrigger:
        trigger_var: Var = vf.add_var("Trigger")
        inputs.append(trigger_var)
        init_eqs[trigger_var] = Const(0.0)
        # External trigger active (> 0.5) opens the breaker.
        open_expr = sym.heaviside(trigger_var - Const(0.5))
    else:
        glob_time: Var = vf.add_var(name="glob_time")
        t_o_var: Var = vf.add_var("t_o")
        t_o_finite: float = finite_time_or_sentinel(t_o, "t_o")
        event_dict[t_o_var] = vf.add_const(t_o_finite)
        if rc_enabled:
            t_rc_var: Var = vf.add_var("t_rc")
            t_rc_finite: float = finite_time_or_sentinel(t_rc, "t_rc")
            event_dict[t_rc_var] = vf.add_const(t_rc_finite)
            # Open during [t_o, t_rc) and reclosed from t_rc onward.
            open_expr = sym.heaviside(glob_time - t_o_var) * (
                Const(1.0) - sym.heaviside(glob_time - t_rc_var)
            )
        else:
            open_expr = sym.heaviside(glob_time - t_o_var)

    closed_expr: Expr = Const(1.0) - open_var
    constraint_mode: Expr = closed_expr * c_topology

    init_eqs[p_from] = Const(0.0)
    init_eqs[p_to] = Const(0.0)
    init_eqs[q_from] = Const(0.0)
    init_eqs[q_to] = Const(0.0)
    init_eqs[open_var] = open_expr

    block: Block = Block(
        algebraic_vars=list((p_from, p_to, q_from, q_to, open_var)),
        algebraic_eqs=list((
            constraint_mode * (p_from + p_to) + (Const(1.0) - constraint_mode) * p_from,
            constraint_mode * (q_from + q_to) + (Const(1.0) - constraint_mode) * q_from,
            constraint_mode * (vm_from - vm_to) + (Const(1.0) - constraint_mode) * p_to,
            constraint_mode * (va_from - va_to) + (Const(1.0) - constraint_mode) * q_to,
            open_var - open_expr,
        )),
        in_vars=inputs,
        out_vars=list((p_from, q_from, p_to, q_to, open_var)),
        init_eqs=init_eqs,
    )
    block.name = resolved_name
    block.event_dict = event_dict
    block.external_mapping = dict({
        VarPowerFlowReferenceType.Vmf: vm_from,
        VarPowerFlowReferenceType.Vaf: va_from,
        VarPowerFlowReferenceType.Vmt: vm_to,
        VarPowerFlowReferenceType.Vat: va_to,
        VarPowerFlowReferenceType.Pf: p_from,
        VarPowerFlowReferenceType.Pt: p_to,
        VarPowerFlowReferenceType.Qf: q_from,
        VarPowerFlowReferenceType.Qt: q_to,
        VarPowerFlowReferenceType.topology_constraint_status: c_topology,
    })

    template.block = block
    template.comment = "OpenIPSL Breaker RMS model"
    return template
