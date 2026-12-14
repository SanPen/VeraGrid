# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL InternalBus, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""InternalBus model ported as a VeraGrid RMS two-port branch template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_internal_bus_template(
    vf: VarFactory,
    name: str | None = None,
    M_b: float = 120e6,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the InternalBus RMS template for base-power conversion.

    Connects a machine-base terminal (from-side ``Vmf, Vaf, Pf, Qf``) to a
    system-base terminal (to-side ``Vmt, Vat, Pt, Qt``) with identical voltages
    and power scaled by ``CoB = M_b / S_b``: ``Pf * CoB + Pt = 0`` and
    ``Qf * CoB + Qt = 0``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param M_b: Machine base power rating in VA.
    :param S_b: System base power rating in VA.
    :return: Configured two-port base-change RMS template.
    :raises ValueError: If ``M_b`` or ``S_b`` is non-finite or non-positive.
    """
    if not (math.isfinite(M_b) and math.isfinite(S_b)):
        raise ValueError("InternalBus base powers M_b and S_b must be finite.")
    elif M_b <= 0.0 or S_b <= 0.0:
        raise ValueError("InternalBus base powers M_b and S_b must be positive.")
    else:
        pass

    model_name: str = "InternalBus" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.LineDevice

    # From-side (machine base p) and to-side (system base n) polar voltages.
    vmf: Var = vf.add_var("Vmf", reference=VarPowerFlowReferenceType.Vmf)
    vaf: Var = vf.add_var("Vaf", reference=VarPowerFlowReferenceType.Vaf)
    vmt: Var = vf.add_var("Vmt", reference=VarPowerFlowReferenceType.Vmt)
    vat: Var = vf.add_var("Vat", reference=VarPowerFlowReferenceType.Vat)

    # Terminal powers leaving the from-side and to-side buses.
    pf: Var = vf.add_var("Pf", reference=VarPowerFlowReferenceType.Pf)
    qf: Var = vf.add_var("Qf", reference=VarPowerFlowReferenceType.Qf)
    pt: Var = vf.add_var("Pt", reference=VarPowerFlowReferenceType.Pt)
    qt: Var = vf.add_var("Qt", reference=VarPowerFlowReferenceType.Qt)

    # Base power parameters and change-of-base factor CoB = M_b / S_b.
    mb_param: Var = vf.add_var("M_b")
    sb_param: Var = vf.add_var("S_b")
    event_dict: dict[Var, Expr] = dict()
    event_dict[mb_param] = vf.add_const(M_b)
    event_dict[sb_param] = vf.add_const(S_b)

    cob: Expr = mb_param / sb_param
    algebraic_eqs: list[Expr] = list((
        vmt - vmf,
        vat - vaf,
        pf * cob + pt,
        qf * cob + qt,
    ))

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vmf] = vf.add_const(1.0)
    init_eqs[vaf] = vf.add_const(0.0)
    init_eqs[vmt] = vmf
    init_eqs[vat] = vaf
    init_eqs[pf] = vf.add_const(0.0)
    init_eqs[qf] = vf.add_const(0.0)
    init_eqs[pt] = -pf * cob
    init_eqs[qt] = -qf * cob

    mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    mapping[VarPowerFlowReferenceType.Vmf] = vmf
    mapping[VarPowerFlowReferenceType.Vaf] = vaf
    mapping[VarPowerFlowReferenceType.Vmt] = vmt
    mapping[VarPowerFlowReferenceType.Vat] = vat
    mapping[VarPowerFlowReferenceType.Pf] = pf
    mapping[VarPowerFlowReferenceType.Qf] = qf
    mapping[VarPowerFlowReferenceType.Pt] = pt
    mapping[VarPowerFlowReferenceType.Qt] = qt

    block: Block = Block(
        algebraic_vars=list((pf, qf, pt, qt)),
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vmf, vaf, vmt, vat)),
        out_vars=list((pf, qf, pt, qt)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=mapping,
    )
    block.name = model_name
    template.block = block
    template.comment = "OpenIPSL InternalBus RMS template"
    return template
