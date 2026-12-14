# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL GeneratorBreaker, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Generator circuit breaker supporting synchronous machines and current-source inverters."""
from __future__ import annotations

import math
from typing import Dict, List

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.buses.breaker import finite_time_or_sentinel
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_generator_breaker_template(
        vf: VarFactory,
        name: str | None = None,
        isCurrentSource: bool = False,
        enableTrigger: bool = False,
        t_o: float = math.inf,
        rc_enabled: bool = False,
        t_rc: float = math.inf,
        vIsolated: float = 1.0,
) -> RmsModelTemplate:
    """Build a generator circuit breaker RMS template.

    Connects a generator terminal (from-side) to a network bus terminal (to-side).
    When open, the network bus draws zero power/current. When isCurrentSource is
    False, the generator terminal is left open-circuit; when True, the isolated
    generator terminal is clamped to (vIsolated, 0) to avoid a series current-source
    singularity.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param isCurrentSource: True for current-injection generators; False for synchronous machines.
    :param enableTrigger: If True, control breaker via external Boolean Trigger input.
    :param t_o: Opening time in seconds when enableTrigger is False.
    :param rc_enabled: If True, enable automatic reclosure at t_rc.
    :param t_rc: Reclosing time in seconds when rc_enabled is True.
    :param vIsolated: Isolated generator terminal voltage magnitude in pu when open.
    :return: Configured generator circuit breaker RMS model template.
    """
    if not math.isfinite(vIsolated) or vIsolated <= 0.0:
        raise ValueError("vIsolated must be finite and positive")
    else:
        pass

    resolved_name: str = "GeneratorBreaker" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=resolved_name)
    template.tpe = DeviceType.SwitchDevice

    # Generator terminal (from-side) and network bus terminal (to-side).
    vm_gen: Var = vf.add_var("Vmf", reference=VarPowerFlowReferenceType.Vmf)
    va_gen: Var = vf.add_var("Vaf", reference=VarPowerFlowReferenceType.Vaf)
    vm_bus: Var = vf.add_var("Vmt", reference=VarPowerFlowReferenceType.Vmt)
    va_bus: Var = vf.add_var("Vat", reference=VarPowerFlowReferenceType.Vat)
    inputs: List[Var] = list((vm_gen, va_gen, vm_bus, va_bus))

    p_gen: Var = vf.add_var("Pf", reference=VarPowerFlowReferenceType.Pf)
    p_bus_in: Var = vf.add_var("Pt", reference=VarPowerFlowReferenceType.Pt)
    q_gen: Var = vf.add_var("Qf", reference=VarPowerFlowReferenceType.Qf)
    q_bus_in: Var = vf.add_var("Qt", reference=VarPowerFlowReferenceType.Qt)

    # Public outputs matching GeneratorBreaker.
    open_var: Var = vf.add_var("open")
    p_bus_out: Var = vf.add_var("P_bus")
    q_bus_out: Var = vf.add_var("Q_bus")

    event_dict: Dict[Var, Expr | Const] = dict()
    init_eqs: Dict[Var, Expr] = dict()

    open_expr: Expr
    if enableTrigger:
        trigger_var: Var = vf.add_var("Trigger")
        inputs.append(trigger_var)
        init_eqs[trigger_var] = Const(0.0)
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
            open_expr = sym.heaviside(glob_time - t_o_var) * (
                Const(1.0) - sym.heaviside(glob_time - t_rc_var)
            )
        else:
            open_expr = sym.heaviside(glob_time - t_o_var)

    closed_expr: Expr = Const(1.0) - open_var

    # Bus side always sees zero power/current when open.
    eq_p_bus: Expr = closed_expr * (p_gen + p_bus_in) + open_var * p_bus_in
    eq_q_bus: Expr = closed_expr * (q_gen + q_bus_in) + open_var * q_bus_in

    # Generator side either clamps to vIsolated (current source) or opens (voltage source).
    eq_gen_1: Expr
    eq_gen_2: Expr
    if isCurrentSource:
        v_iso_var: Var = vf.add_var("vIsolated")
        event_dict[v_iso_var] = vf.add_const(float(vIsolated))
        eq_gen_1 = closed_expr * (vm_gen - vm_bus) + open_var * (vm_gen - v_iso_var)
        eq_gen_2 = closed_expr * (va_gen - va_bus) + open_var * va_gen
    else:
        eq_gen_1 = closed_expr * (vm_gen - vm_bus) + open_var * p_gen
        eq_gen_2 = closed_expr * (va_gen - va_bus) + open_var * q_gen

    init_eqs[p_gen] = Const(0.0)
    init_eqs[p_bus_in] = Const(0.0)
    init_eqs[q_gen] = Const(0.0)
    init_eqs[q_bus_in] = Const(0.0)
    init_eqs[open_var] = open_expr
    init_eqs[p_bus_out] = -p_bus_in
    init_eqs[q_bus_out] = -q_bus_in

    block: Block = Block(
        algebraic_vars=list((
            p_gen,
            p_bus_in,
            q_gen,
            q_bus_in,
            open_var,
            p_bus_out,
            q_bus_out,
        )),
        algebraic_eqs=list((
            eq_p_bus,
            eq_q_bus,
            eq_gen_1,
            eq_gen_2,
            open_var - open_expr,
            p_bus_out + p_bus_in,
            q_bus_out + q_bus_in,
        )),
        in_vars=inputs,
        out_vars=list((open_var, p_bus_out, q_bus_out)),
        init_eqs=init_eqs,
    )
    block.name = resolved_name
    block.event_dict = event_dict
    block.external_mapping = dict({
        VarPowerFlowReferenceType.Vmf: vm_gen,
        VarPowerFlowReferenceType.Vaf: va_gen,
        VarPowerFlowReferenceType.Vmt: vm_bus,
        VarPowerFlowReferenceType.Vat: va_bus,
        VarPowerFlowReferenceType.Pf: p_gen,
        VarPowerFlowReferenceType.Pt: p_bus_in,
        VarPowerFlowReferenceType.Qf: q_gen,
        VarPowerFlowReferenceType.Qt: q_bus_in,
    })

    template.block = block
    template.comment = "OpenIPSL GeneratorBreaker RMS model"
    return template
