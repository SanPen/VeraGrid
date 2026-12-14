# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL VoltageSourceReImInput, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Ideal voltage source with rectangular voltage inputs (VoltageSourceReImInput)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_voltage_source_re_im_input_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build an ideal RMS voltage source driven by real/imaginary voltage inputs.

    Models ``VoltageSourceReImInput``: enforces terminal voltage
    ``Vm * cos(Va) = vRe`` and ``Vm * sin(Va) = vIm`` while solving for the
    required bus current and power injections. Note that ``P`` and ``Q`` on
    the VeraGrid bus interface are expressed in system per-unit using the
    generator injection convention ``S = V * conj(I_inj)`` rather than 's
    Watt/VAr outputs.

    :param vf: Shared symbolic variable factory.
    :param name: Optional template instance name.
    :param S_b: System base power in VA.
    :return: Configured ``RmsModelTemplate`` for a generator device.
    :raises ValueError: If ``S_b`` is nonfinite or nonpositive.
    """
    # Validate system base power parameter.
    if not math.isfinite(S_b) or S_b <= 0.0:
        raise ValueError("VoltageSourceReImInput S_b must be finite and positive")
    else:
        pass

    label: str = "VoltageSourceReImInput" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Bus terminal voltage inputs and power/current injection outputs.
    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    p_inj: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    q_inj: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)
    ir_inj: Var = vf.add_var("Ir", reference=VarPowerFlowReferenceType.Ir)
    ii_inj: Var = vf.add_var("Ii", reference=VarPowerFlowReferenceType.Ii)

    # External rectangular voltage phasor inputs.
    v_re: Var = vf.add_var("vRe")
    v_im: Var = vf.add_var("vIm")

    # bus voltage magnitude and angle outputs.
    v_out: Var = vf.add_var("v")
    angle_out: Var = vf.add_var("angle")

    # System base power parameter retained for interface fidelity.
    s_b_var: Var = vf.add_var("S_b")

    # Enforce terminal voltage equal to (vRe, vIm) and compute injected power.
    algebraic_vars: list[Var] = list((p_inj, q_inj, ir_inj, ii_inj, v_out, angle_out))
    algebraic_eqs: list[Expr] = list((
        vm * sym.cos(va) - v_re,
        vm * sym.sin(va) - v_im,
        p_inj - vm * (sym.cos(va) * ir_inj + sym.sin(va) * ii_inj),
        q_inj - vm * (sym.sin(va) * ir_inj - sym.cos(va) * ii_inj),
        v_out - sym.sqrt(v_re * v_re + v_im * v_im),
        angle_out - sym.atan2(v_im, v_re),
    ))

    parameters: dict[Var, Const] = dict((
        (s_b_var, vf.add_const(float(S_b))),
    ))
    init_eqs: dict[Var, Expr] = dict((
        (v_re, Const(1.0)),
        (v_im, Const(0.0)),
        (v_out, sym.sqrt(v_re * v_re + v_im * v_im)),
        (angle_out, sym.atan2(v_im, v_re)),
    ))

    in_vars: list[Var] = list((vm, va, v_re, v_im))
    out_vars: list[Var] = list((p_inj, q_inj, ir_inj, ii_inj, v_out, angle_out))

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict((
        (VarPowerFlowReferenceType.P, p_inj),
        (VarPowerFlowReferenceType.Q, q_inj),
        (VarPowerFlowReferenceType.Ir, ir_inj),
        (VarPowerFlowReferenceType.Ii, ii_inj),
        (VarPowerFlowReferenceType.Vm, vm),
        (VarPowerFlowReferenceType.Va, va),
    ))

    block: Block = Block(
        name=label,
        algebraic_vars=algebraic_vars,
        algebraic_eqs=algebraic_eqs,
        parameters=parameters,
        init_eqs=init_eqs,
        in_vars=in_vars,
        out_vars=out_vars,
        external_mapping=external_mapping,
    )
    template.block = block
    return template
