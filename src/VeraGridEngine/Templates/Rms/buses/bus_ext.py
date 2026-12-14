# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL BusExt, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""BusExt model ported as a VeraGrid RMS bus template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_bus_ext_template(
    vf: VarFactory,
    name: str | None = None,
    np: int = 0,
    nn: int = 0,
    v_0: float = 1.0,
    angle_0: float = 0.0,
    V_b: float = 130e3,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the BusExt RMS template.

    In Modelica, ``BusExt`` joins ``np`` left pins and ``nn`` right pins onto
    one electrical node. In VeraGrid, a single bus node already supports an
    arbitrary number of connected branches. When ``np > 0`` or ``nn > 0``, the
    polar magnitude and angle track the nodal phasor; when both are zero, they
    are fixed to zero as in the model.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param np: Number of left-side pin connections.
    :param nn: Number of right-side pin connections.
    :param v_0: Initial bus voltage magnitude in p.u.
    :param angle_0: Initial bus voltage angle in radians.
    :param V_b: Nominal base voltage in V.
    :param S_b: System base power in VA.
    :return: Configured bus RMS model template.
    :raises ValueError: If pin counts are negative or numeric parameters are invalid.
    """
    if np < 0 or nn < 0:
        raise ValueError("BusExt pin counts np and nn must be non-negative.")
    elif not (math.isfinite(v_0) and math.isfinite(angle_0) and math.isfinite(V_b) and math.isfinite(S_b)):
        raise ValueError("BusExt numeric parameters must be finite.")
    elif v_0 < 0.0 or V_b <= 0.0 or S_b <= 0.0:
        raise ValueError("BusExt requires v_0 >= 0, V_b > 0, and S_b > 0.")
    else:
        pass

    model_name: str = "BusExt" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.BusDevice

    # Shared nodal rectangular voltage variables.
    vr: Var = vf.add_var("Vr", reference=VarPowerFlowReferenceType.Vr)
    vi: Var = vf.add_var("Vi", reference=VarPowerFlowReferenceType.Vi)
    v_mag: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    v_ang: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)

    # Power-flow and base parameters.
    v0_param: Var = vf.add_var("v_0")
    angle0_param: Var = vf.add_var("angle_0")
    vb_param: Var = vf.add_var("V_b")
    sb_param: Var = vf.add_var("S_b")

    event_dict: dict[Var, Expr] = dict()
    event_dict[v0_param] = vf.add_const(v_0)
    event_dict[angle0_param] = vf.add_const(angle_0)
    event_dict[vb_param] = vf.add_const(V_b)
    event_dict[sb_param] = vf.add_const(S_b)

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vr] = v0_param * sym.cos(angle0_param)
    init_eqs[vi] = v0_param * sym.sin(angle0_param)

    # Follow BusExt conditional equations for v and angle.
    mag_eq: Expr
    ang_eq: Expr
    if np > 0 or nn > 0:
        mag_eq = v_mag - sym.sqrt(vr ** 2 + vi ** 2)
        ang_eq = v_ang - sym.atan2(vi, vr)
        init_eqs[v_mag] = v0_param
        init_eqs[v_ang] = angle0_param
    else:
        mag_eq = v_mag - vf.add_const(0.0)
        ang_eq = v_ang - vf.add_const(0.0)
        init_eqs[v_mag] = vf.add_const(0.0)
        init_eqs[v_ang] = vf.add_const(0.0)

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
    template.comment = "OpenIPSL BusExt RMS template"
    return template
