# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL InfiniteBus, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""InfiniteBus model ported as a VeraGrid RMS generator template."""
from __future__ import annotations

import math
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_infinite_bus_template(
    vf: VarFactory,
    name: str | None = None,
    v_0: float = 1.0,
    angle_0: float = 0.0,
    S_b: float = 100e6,
) -> RmsModelTemplate:
    """Build the InfiniteBus RMS template.

    Holds the connected bus voltage magnitude at ``v_0`` and angle at
    ``angle_0`` while allowing per-unit active and reactive power injections
    ``P`` and ``Q`` to be determined by the network nodal balance. Also exposes
    ``P_W`` and ``Q_var`` scaled by ``S_b`` matching 's SI outputs.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param v_0: Fixed voltage magnitude setpoint in p.u.
    :param angle_0: Fixed voltage angle setpoint in radians.
    :param S_b: System base power in VA.
    :return: Configured infinite-bus RMS generator template.
    :raises ValueError: If parameters are non-finite or out of range.
    """
    if not (math.isfinite(v_0) and math.isfinite(angle_0) and math.isfinite(S_b)):
        raise ValueError("InfiniteBus parameters must be finite.")
    elif v_0 < 0.0 or S_b <= 0.0:
        raise ValueError("InfiniteBus requires v_0 >= 0 and S_b > 0.")
    else:
        pass

    model_name: str = "InfiniteBus" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.GeneratorDevice

    # Bus terminal polar voltage inputs.
    vm: Var = vf.add_var("Vm", reference=VarPowerFlowReferenceType.Vm)
    va: Var = vf.add_var("Va", reference=VarPowerFlowReferenceType.Va)

    # Power injections in p.u. (network interface) and SI units (P, Q).
    p_pu: Var = vf.add_var("P", reference=VarPowerFlowReferenceType.P)
    q_pu: Var = vf.add_var("Q", reference=VarPowerFlowReferenceType.Q)
    p_watt: Var = vf.add_var("P_W")
    q_var: Var = vf.add_var("Q_var")

    # Setpoint and base parameters.
    v0_param: Var = vf.add_var("v_0")
    angle0_param: Var = vf.add_var("angle_0")
    sb_param: Var = vf.add_var("S_b")

    event_dict: dict[Var, Expr] = dict()
    event_dict[v0_param] = vf.add_const(v_0)
    event_dict[angle0_param] = vf.add_const(angle_0)
    event_dict[sb_param] = vf.add_const(S_b)

    # Constrain terminal voltage magnitude and angle; scale power to SI units.
    algebraic_eqs: list[Expr] = list((
        vm - v0_param,
        va - angle0_param,
        p_watt - p_pu * sb_param,
        q_var - q_pu * sb_param,
    ))

    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vm] = v0_param
    init_eqs[va] = angle0_param
    init_eqs[p_pu] = vf.add_const(0.0)
    init_eqs[q_pu] = vf.add_const(0.0)
    init_eqs[p_watt] = p_pu * sb_param
    init_eqs[q_var] = q_pu * sb_param

    mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    mapping[VarPowerFlowReferenceType.Vm] = vm
    mapping[VarPowerFlowReferenceType.Va] = va
    mapping[VarPowerFlowReferenceType.P] = p_pu
    mapping[VarPowerFlowReferenceType.Q] = q_pu

    block: Block = Block(
        algebraic_vars=list((p_pu, q_pu, p_watt, q_var)),
        algebraic_eqs=algebraic_eqs,
        in_vars=list((vm, va)),
        out_vars=list((p_pu, q_pu, p_watt, q_var)),
        init_eqs=init_eqs,
        event_dict=event_dict,
        external_mapping=mapping,
    )
    block.name = model_name
    template.block = block
    template.comment = "OpenIPSL InfiniteBus RMS template"
    return template
