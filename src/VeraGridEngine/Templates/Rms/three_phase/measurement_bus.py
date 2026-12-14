# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL MeasurementBus, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase.Buses.MeasurementBus three-phase measurement bus RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_measurement_bus_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the three-phase power measurement bus RMS template.

    Models an ideal series-connected three-phase measurement bus: input pins
    ``(p4, p5, p6)`` are tied to output pins ``(p1, p2, p3)`` with zero
    voltage drop and conserved current, while per-phase active and reactive
    powers are reported in Watts/var and in system-base p.u.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param S_b: Three-phase system base apparent power in VA.
    :return: Configured three-phase measurement bus RMS model template.
    :raises ValueError: If ``S_b`` is not finite or not positive.
    """
    if not math.isfinite(S_b) or S_b <= 0.0:
        raise ValueError("MeasurementBus S_b must be finite and positive.")
    else:
        pass

    model_name: str = "MeasurementBus" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.BusDevice

    s_b_param: Var = vf.add_var("S_b")
    s_p_expr: Expr = s_b_param / Const(3.0)
    parameters: dict[Var, Const] = dict()
    parameters[s_b_param] = Const(float(S_b))

    in_vars: list[Var] = list()
    algebraic_eqs: list[Expr] = list()
    algebraic_vars: list[Var] = list()
    out_vars: list[Var] = list()
    init_eqs: dict[Var, Expr] = dict()
    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()

    phase_specs: tuple[
        tuple[str, str, str, float, float, VarPowerFlowReferenceType, VarPowerFlowReferenceType],
        ...,
    ] = (
        ("1", "4", "a", 1.0, 0.0, VarPowerFlowReferenceType.P_A, VarPowerFlowReferenceType.Q_A),
        ("2", "5", "b", -0.5, -math.sqrt(3.0) / 2.0, VarPowerFlowReferenceType.P_B, VarPowerFlowReferenceType.Q_B),
        ("3", "6", "c", -0.5, math.sqrt(3.0) / 2.0, VarPowerFlowReferenceType.P_C, VarPowerFlowReferenceType.Q_C),
    )

    out_idx: str
    in_idx: str
    lower_ph: str
    vr_init: float
    vi_init: float
    p_ref: VarPowerFlowReferenceType
    q_ref: VarPowerFlowReferenceType
    for out_idx, in_idx, lower_ph, vr_init, vi_init, p_ref, q_ref in phase_specs:
        # Output-side pin voltages and currents (p1, p2, p3).
        vr_out: Var = vf.add_var("vr" + out_idx)
        vi_out: Var = vf.add_var("vi" + out_idx)
        ir_out: Var = vf.add_var("ir" + out_idx)
        ii_out: Var = vf.add_var("ii" + out_idx)
        in_vars.extend((vr_out, vi_out, ir_out, ii_out))

        init_eqs[vr_out] = Const(vr_init)
        init_eqs[vi_out] = Const(vi_init)
        init_eqs[ir_out] = Const(0.0)
        init_eqs[ii_out] = Const(0.0)

        # Input-side pin voltages and currents (p4, p5, p6) connected to output pins.
        vr_in: Var = vf.add_var("vr" + in_idx)
        vi_in: Var = vf.add_var("vi" + in_idx)
        ir_in: Var = vf.add_var("ir" + in_idx)
        ii_in: Var = vf.add_var("ii" + in_idx)

        algebraic_eqs.append(vr_in - vr_out)
        algebraic_eqs.append(vi_in - vi_out)
        algebraic_eqs.append(ir_in + ir_out)
        algebraic_eqs.append(ii_in + ii_out)
        algebraic_vars.extend((vr_in, vi_in, ir_in, ii_in))

        init_eqs[vr_in] = vr_out
        init_eqs[vi_in] = vi_out
        init_eqs[ir_in] = -ir_out
        init_eqs[ii_in] = -ii_out

        # Per-phase power in Watts/var and per-unit on system three-phase base S_b.
        p_w: Var = vf.add_var("P" + lower_ph)
        q_var: Var = vf.add_var("Q" + lower_ph)
        p_pu: Var = vf.add_var("p" + lower_ph, reference=p_ref)
        q_pu: Var = vf.add_var("q" + lower_ph, reference=q_ref)

        p_w_expr: Expr = -(vr_out * ir_out + vi_out * ii_out) * s_p_expr
        q_var_expr: Expr = -(vr_out * ii_out - vi_out * ir_out) * s_p_expr
        p_pu_expr: Expr = p_w / s_b_param
        q_pu_expr: Expr = q_var / s_b_param

        algebraic_eqs.append(p_w - p_w_expr)
        algebraic_eqs.append(q_var - q_var_expr)
        algebraic_eqs.append(p_pu - p_pu_expr)
        algebraic_eqs.append(q_pu - q_pu_expr)
        algebraic_vars.extend((p_w, q_var, p_pu, q_pu))
        out_vars.extend((p_pu, q_pu))

        init_eqs[p_w] = p_w_expr
        init_eqs[q_var] = q_var_expr
        init_eqs[p_pu] = p_pu_expr
        init_eqs[q_pu] = q_pu_expr

        external_mapping[p_ref] = p_pu
        external_mapping[q_ref] = q_pu

    block: Block = Block(
        algebraic_eqs=algebraic_eqs,
        algebraic_vars=algebraic_vars,
        in_vars=in_vars,
        out_vars=out_vars,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    block.name = model_name
    block.parameters = parameters
    template.block = block
    return template
