# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL CurrentSourceReImInput, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Ideal current source with rectangular current inputs (CurrentSourceReImInput)."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_current_source_re_im_input_template(
    vf: VarFactory,
    name: str | None = None,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build an ideal RMS current source driven by real/imaginary current inputs.

    Models ``CurrentSourceReImInput``: pin currents ``p.ir = iRe`` and
    ``p.ii = iIm`` (flowing into the source) map to VeraGrid bus current
    injections ``Ir = -iRe`` and ``Ii = -iIm``. Note that ``P`` and ``Q`` on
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
        raise ValueError("CurrentSourceReImInput S_b must be finite and positive")
    else:
        pass

    label: str = "CurrentSourceReImInput" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=label)
    template.tpe = DeviceType.GeneratorDevice

    # Bus terminal voltage inputs and power/current injection outputs.
    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)
    p_inj: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    q_inj: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)
    ir_inj: Var = vf.add_var("Ir", reference=VarPowerFlowReferenceType.Ir)
    ii_inj: Var = vf.add_var("Ii", reference=VarPowerFlowReferenceType.Ii)

    # External rectangular current inputs (pin sign: into the component).
    i_re: Var = vf.add_var("iRe")
    i_im: Var = vf.add_var("iIm")

    # bus voltage magnitude and angle outputs.
    v_out: Var = vf.add_var("v")
    angle_out: Var = vf.add_var("angle")

    # System base power parameter retained for interface fidelity.
    s_b_var: Var = vf.add_var("S_b")

    # Map pin current inputs to injected currents and compute injected power.
    algebraic_vars: list[Var] = list((p_inj, q_inj, ir_inj, ii_inj, v_out, angle_out))
    algebraic_eqs: list[Expr] = list((
        ir_inj + i_re,
        ii_inj + i_im,
        p_inj - vm * (sym.cos(va) * ir_inj + sym.sin(va) * ii_inj),
        q_inj - vm * (sym.sin(va) * ir_inj - sym.cos(va) * ii_inj),
        v_out - vm,
        angle_out - va,
    ))

    parameters: dict[Var, Const] = dict((
        (s_b_var, vf.add_const(float(S_b))),
    ))
    init_eqs: dict[Var, Expr] = dict((
        (i_re, Const(0.0)),
        (i_im, Const(0.0)),
        (ir_inj, -i_re),
        (ii_inj, -i_im),
        (v_out, vm),
        (angle_out, va),
    ))

    in_vars: list[Var] = list((vm, va, i_re, i_im))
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
