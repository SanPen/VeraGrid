# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Expr, Var, heaviside
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType


def build_dc_valve_rms_template(vfactory: VarFactory, resistance_pu: float = 1e-3,
                                off_conductance_pu: float = 1e-6) -> RmsModelTemplate:
    """Build a gate-controlled, initially blocked two-terminal DC valve.

    A blocked valve is not an ideal open circuit: it conducts through its off
    conductance. Without it, a DC island behind blocked valves has no
    electrical connection and its voltage is undetermined.

    :param vfactory: Symbolic variable factory shared by the circuit.
    :param resistance_pu: On resistance on the common terminal voltage base.
        The default is the value a catalogue valve starts with.
    :param off_conductance_pu: Off conductance of the blocked valve on the same base.
        The default is the value a catalogue valve starts with.
    :return: RMS switch template with terminal powers and a scalar gate input.
    """
    name: str = "DGS gate-controlled DC valve"
    voltage_from: Var = vfactory.add_var("Vdcf", reference=VarPowerFlowReferenceType.Vmf)
    voltage_to: Var = vfactory.add_var("Vdct", reference=VarPowerFlowReferenceType.Vmt)
    current: Var = vfactory.add_var("If_dc")
    power_from: Var = vfactory.add_var("Pf", reference=VarPowerFlowReferenceType.Pf)
    power_to: Var = vfactory.add_var("Pt", reference=VarPowerFlowReferenceType.Pt)
    gate: Var = vfactory.add_var("gate")
    resistance: Var = vfactory.add_var("r")
    off_conductance: Var = vfactory.add_var("g_off")

    # Keep one equation in both modes. A blocked valve leaks through its off
    # conductance, and a conducting valve imposes its on-resistance drop.
    # The terminal powers follow the current in both modes.
    conducts: Expr = heaviside(gate)
    terminal_power_from: Expr = voltage_from * current
    terminal_power_to: Expr = -voltage_to * current
    inputs: list[Var] = list((voltage_from, voltage_to, gate))
    outputs: list[Var] = list((power_from, power_to))

    # The valve starts blocked, so its initial current is the leakage current.
    initial: dict[Var, Expr] = dict((
        (current, off_conductance * (voltage_from - voltage_to)),
        (power_from, terminal_power_from),
        (power_to, terminal_power_to),
    ))
    parameters: dict[Var, Const] = dict((
        (resistance, vfactory.add_const(resistance_pu)),
        (off_conductance, vfactory.add_const(off_conductance_pu)),
    ))
    equations: Block = Block(
        name=name,
        in_vars=inputs.copy(),
        out_vars=outputs.copy(),
        algebraic_vars=list((current, power_from, power_to)),
        algebraic_eqs=list((
            (1.0 - conducts) * (current - off_conductance * (voltage_from - voltage_to))
            + conducts * (resistance * current - (voltage_from - voltage_to)),
            power_from - terminal_power_from,
            power_to - terminal_power_to,
        )),
        parameters=parameters,
        init_eqs=initial,
        post_init_seed_eqs=initial.copy(),
    )

    # Connect the terminal powers through the ordinary RMS branch interface.
    template: RmsModelTemplate = RmsModelTemplate(name=name)
    template.tpe = DeviceType.SwitchDevice
    template.block = Block(
        children=list((equations,)),
        in_vars=inputs,
        out_vars=outputs,
        external_mapping=dict((
            (VarPowerFlowReferenceType.Vmf, voltage_from),
            (VarPowerFlowReferenceType.Vmt, voltage_to),
            (VarPowerFlowReferenceType.If_dc, current),
            (VarPowerFlowReferenceType.Pf, power_from),
            (VarPowerFlowReferenceType.Pt, power_to),
        )),
    )
    return template
