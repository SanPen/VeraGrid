# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# Model structure derived from OpenIPSL Bus_3Ph, copyright 2016-2026 Luigi
# Vanfretti, ALSETLab and contributors; see ../OPENIPSL_LICENSE.txt.
"""ThreePhase.Buses.Bus_3Ph three-phase bus RMS template."""
from __future__ import annotations

import math

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var
import VeraGridEngine.Utils.Symbolic.symbolic as sym
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_bus_3ph_template(
    vf: VarFactory,
    name: str | None = None,
    V_A: float = 1.0,
    V_B: float = 1.0,
    V_C: float = 1.0,
    angle_A: float = 0.0,
    angle_B: float = -2.0 * math.pi / 3.0,
    angle_C: float = 2.0 * math.pi / 3.0,
) -> RmsModelTemplate:
    """Build the three-phase bus RMS template.

    Represents a three-phase node with per-phase rectangular phasor voltages
    ``(vr1, vi1, vr2, vi2, vr3, vi3)`` and algebraic polar outputs
    ``(Va, angle_a, Vb, angle_b, Vc, angle_c)``.

    :param vf: Shared symbolic variable factory.
    :param name: Optional instance name.
    :param V_A: Initial voltage magnitude for phase A in p.u.
    :param V_B: Initial voltage magnitude for phase B in p.u.
    :param V_C: Initial voltage magnitude for phase C in p.u.
    :param angle_A: Initial voltage angle for phase A in rad.
    :param angle_B: Initial voltage angle for phase B in rad.
    :param angle_C: Initial voltage angle for phase C in rad.
    :return: Configured three-phase bus RMS model template.
    :raises ValueError: If any parameter is not finite.
    """
    values: tuple[float, ...] = (V_A, V_B, V_C, angle_A, angle_B, angle_C)
    if not all(math.isfinite(val) for val in values):
        raise ValueError("Bus_3Ph parameters must be finite.")
    else:
        pass

    model_name: str = "Bus_3Ph" if name is None else name
    template: RmsModelTemplate = RmsModelTemplate(name=model_name)
    template.tpe = DeviceType.BusDevice

    parameters: dict[Var, Const] = dict()
    algebraic_eqs: list[Expr] = list()
    algebraic_vars: list[Var] = list()
    out_vars: list[Var] = list()
    init_eqs: dict[Var, Expr] = dict()
    external_mapping: dict[VarPowerFlowReferenceType, Var] = dict()

    phase_specs: tuple[tuple[str, str, str, float, float, VarPowerFlowReferenceType], ...] = (
        ("1", "A", "a", V_A, angle_A, VarPowerFlowReferenceType.Vm_A),
        ("2", "B", "b", V_B, angle_B, VarPowerFlowReferenceType.Vm_B),
        ("3", "C", "c", V_C, angle_C, VarPowerFlowReferenceType.Vm_C),
    )

    pin_idx: str
    upper_ph: str
    lower_ph: str
    v_init: float
    ang_init: float
    vm_ref: VarPowerFlowReferenceType
    for pin_idx, upper_ph, lower_ph, v_init, ang_init, vm_ref in phase_specs:
        # Power-flow initialization parameters per phase.
        v_param: Var = vf.add_var("V_" + upper_ph)
        ang_param: Var = vf.add_var("angle_" + upper_ph)
        parameters[v_param] = Const(float(v_init))
        parameters[ang_param] = Const(float(ang_init))

        # Rectangular phasor voltage and polar observables per phase.
        vr: Var = vf.add_var("vr" + pin_idx)
        vi: Var = vf.add_var("vi" + pin_idx)
        v_mag: Var = vf.add_var("V" + lower_ph, reference=vm_ref)
        ang_rad: Var = vf.add_var("angle_" + lower_ph)

        algebraic_eqs.append(v_mag - sym.sqrt(vr ** 2 + vi ** 2))
        algebraic_eqs.append(ang_rad - sym.atan2(vi, vr))
        algebraic_vars.extend((vr, vi, v_mag, ang_rad))
        out_vars.extend((vr, vi, v_mag, ang_rad))

        init_eqs[vr] = v_param * sym.cos(ang_param)
        init_eqs[vi] = v_param * sym.sin(ang_param)
        init_eqs[v_mag] = sym.sqrt(vr ** 2 + vi ** 2)
        init_eqs[ang_rad] = sym.atan2(vi, vr)

        external_mapping[vm_ref] = v_mag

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
