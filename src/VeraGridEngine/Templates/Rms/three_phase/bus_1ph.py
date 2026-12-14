# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Bus_1Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase.Buses.Bus_1Ph single-phase bus RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_bus_1ph_template(
    vf: VarFactory,
    name: str | None = None,
    V_1: float = 1.0,
    angle_1: float = 0.0,
) -> RmsModelTemplate:
    """Build the single-phase bus RMS template.

    Represents a single-phase node with rectangular phasor voltage ``(vr1, vi1)``
    and algebraic polar outputs ``(V1, angle1)``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param V_1: Initial voltage magnitude for phase 1 in p.u.
    :param angle_1: Initial voltage angle for phase 1 in rad.
    :return: Configured single-phase bus RMS model template.
    :raises ValueError: If any parameter is not finite.
    """
    if not (math.isfinite(V_1) and math.isfinite(angle_1)):
        raise ValueError("Bus_1Ph parameters must be finite.")
    else:
        pass

    model_name: str = "Bus_1Ph" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.BusDevice

    # Power-flow initialization parameters for phase 1.
    v1_param: Var = vf.add_var("V_1")
    angle1_param: Var = vf.add_var("angle_1")
    parameters: dict[Var, Const] = dict()
    parameters[v1_param] = Const(float(V_1))
    parameters[angle1_param] = Const(float(angle_1))

    # Rectangular phasor voltage variables and polar bus observables.
    vr1: Var = vf.add_var("vr1", reference=VarPowerFlowReferenceType.Vr)
    vi1: Var = vf.add_var("vi1", reference=VarPowerFlowReferenceType.Vi)
    v1_mag: Var = vf.add_var("V1", reference=VarPowerFlowReferenceType.Vm)
    angle1_rad: Var = vf.add_var("angle1", reference=VarPowerFlowReferenceType.Va)

    # Polar magnitude and angle are algebraically tied to the rectangular phasor.
    algebraic_eqs: list[Expr] = list((
        v1_mag - sym.sqrt(vr1 ** 2 + vi1 ** 2),
        angle1_rad - sym.atan2(vi1, vr1),
    ))
    algebraic_vars: list[Var] = list((vr1, vi1, v1_mag, angle1_rad))
    out_vars: list[Var] = list((vr1, vi1, v1_mag, angle1_rad))

    # Initialize rectangular components from power-flow start values, then polar outputs.
    init_eqs: dict[Var, Expr] = dict()
    init_eqs[vr1] = v1_param * sym.cos(angle1_param)
    init_eqs[vi1] = v1_param * sym.sin(angle1_param)
    init_eqs[v1_mag] = sym.sqrt(vr1 ** 2 + vi1 ** 2)
    init_eqs[angle1_rad] = sym.atan2(vi1, vr1)

    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()
    external_mapping[VarPowerFlowReferenceType.Vr] = vr1
    external_mapping[VarPowerFlowReferenceType.Vi] = vi1
    external_mapping[VarPowerFlowReferenceType.Vm] = v1_mag
    external_mapping[VarPowerFlowReferenceType.Va] = angle1_rad

    block: Block = Block(
        algebraic_eqs=algebraic_eqs,
        algebraic_vars=algebraic_vars,
        out_vars=out_vars,
        init_eqs=init_eqs,
        external_mapping=external_mapping,
    )
    block.name = model_name
    block.parameters = parameters
    template.block = block
    return template
