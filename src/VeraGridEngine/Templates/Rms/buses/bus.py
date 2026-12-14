# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Bus, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""Bus model ported as a VeraGrid RMS bus template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_bus_template(
    vf: VarFactory,
    name: str | None = None,
    v_0: float = 1.0,
    angle_0: float = 0.0,
) -> RmsModelTemplate:
    """Build the Bus RMS template.

    Represents an electrical bus with rectangular phasor coordinates ``Vr``,
    ``Vi`` and derived polar voltage magnitude ``Vm`` and angle ``Va``.
    Zero shunt current injection (``p.ir = 0``, ``p.ii = 0`` in Modelica) is
    implicit in VeraGrid's nodal network balance.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param v_0: Initial bus voltage magnitude in p.u.
    :param angle_0: Initial bus voltage angle in radians.
    :return: Configured bus RMS model template.
    :raises ValueError: If ``v_0`` or ``angle_0`` is non-finite or ``v_0 < 0``.
    """
    if not (math.isfinite(v_0) and math.isfinite(angle_0)):
        raise ValueError("Bus initial voltage magnitude and angle must be finite.")
    elif v_0 < 0.0:
        raise ValueError("Bus initial voltage magnitude v_0 must be non-negative.")
    else:
        pass

    model_name: str = "Bus" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.BusDevice

    # Nodal rectangular voltage variables owned by the bus (solved by network KCL).
    vr: Var = vf.add_var("Vr", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var("Vi", reference=VarPowerFlowReferenceType.Vi)

    # Derived polar voltage magnitude and angle matching Bus equations.
    v_mag: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    v_ang: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)

    # Power-flow initialization parameters.
    v0_param: Var = vf.add_var("v_0")
    angle0_param: Var = vf.add_var("angle_0")
    event_dict: dict[Var, Expr] = dict()
    event_dict[v0_param] = vf.add_const(v_0)
    event_dict[angle0_param] = vf.add_const(angle_0)

    # Polar coordinates from rectangular phasor components.
    mag_eq: Expr = v_mag - sym.sqrt(vr ** 2 + vi ** 2)
    ang_eq: Expr = v_ang - sym.atan2(vi, vr)

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vr] = v0_param * sym.cos(angle0_param)
    init_eqs[vi] = v0_param * sym.sin(angle0_param)
    init_eqs[v_mag] = v0_param
    init_eqs[v_ang] = angle0_param

    mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    mapping[VarPowerFlowReferenceType.Vr] = vr
    mapping[VarPowerFlowReferenceType.Vi] = vi
    mapping[VarPowerFlowReferenceType.Vm] = v_mag
    mapping[VarPowerFlowReferenceType.Va] = v_ang

    block: Block = Block(
        algebraic_vars=list((vr, vi, v_mag, v_ang)),
        algebraic_eqs=list((mag_eq, ang_eq)),
        out_vars=list((v_mag, v_ang)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=mapping,
    )
    block.name = model_name
    template.block = block
    template.comment = "OpenIPSL Bus RMS template"
    return template
