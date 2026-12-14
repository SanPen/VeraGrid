# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL PVBus, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""PVBus model ported as a VeraGrid RMS generator template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_pv_bus_template(
    vf: VarFactory,
    name: str | None = None,
    v_0: float = 1.0,
    angle_0: float = 0.0,
    P_0: float = 1e6,
    Q_0: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the PVBus RMS template.

    Holds active power injection at ``P_0 / S_b`` and terminal voltage
    magnitude at ``v_0``, leaving reactive power ``Q`` and voltage angle
    ``Va`` free to be determined by the network equations.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param v_0: Terminal voltage magnitude setpoint in p.u.
    :param angle_0: Initial voltage angle guess in radians.
    :param P_0: Active power injection setpoint in W.
    :param Q_0: Initial reactive power guess in var.
    :param S_b: System base power in VA.
    :return: Configured PV-bus RMS generator template.
    :raises ValueError: If parameters are non-finite or out of range.
    """
    if not (
        math.isfinite(v_0)
        and math.isfinite(angle_0)
        and math.isfinite(P_0)
        and math.isfinite(Q_0)
        and math.isfinite(S_b)
    ):
        raise ValueError("PVBus parameters must be finite.")
    elif v_0 < 0.0 or S_b <= 0.0:
        raise ValueError("PVBus requires v_0 >= 0 and S_b > 0.")
    else:
        pass

    model_name: str = "PVBus" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.GeneratorDevice

    # Bus terminal polar voltage inputs.
    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)

    # Per-unit active and reactive power injected into the network.
    p_pu: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    q_pu: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)

    # Power-flow parameters.
    v0_param: Var = vf.add_var("v_0")
    angle0_param: Var = vf.add_var("angle_0")
    p0_param: Var = vf.add_var("P_0")
    q0_param: Var = vf.add_var("Q_0")
    sb_param: Var = vf.add_var("S_b")

    event_dict: dict[Var, Expr] = dict()
    event_dict[v0_param] = vf.add_const(v_0)
    event_dict[angle0_param] = vf.add_const(angle_0)
    event_dict[p0_param] = vf.add_const(P_0)
    event_dict[q0_param] = vf.add_const(Q_0)
    event_dict[sb_param] = vf.add_const(S_b)

    # Hold P = P_0 / S_b and Vm = v_0; Q and Va are solved by the network.
    algebraic_eqs: list[Expr] = list((
        p_pu - p0_param / sb_param,
        vm - v0_param,
    ))

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vm] = v0_param
    init_eqs[va] = angle0_param
    init_eqs[p_pu] = p0_param / sb_param
    init_eqs[q_pu] = q0_param / sb_param

    mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    mapping[VarPowerFlowReferenceType.Vm] = vm
    mapping[VarPowerFlowReferenceType.Va] = va
    mapping[VarPowerFlowReferenceType.P] = p_pu
    mapping[VarPowerFlowReferenceType.Q] = q_pu

    block: Block = Block(
        algebraic_vars=list((p_pu, q_pu)),
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vm, va)),
        out_vars=list((p_pu, q_pu)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=mapping,
    )
    block.name = model_name
    template.block = block
    template.comment = "OpenIPSL PVBus RMS template"
    return template
