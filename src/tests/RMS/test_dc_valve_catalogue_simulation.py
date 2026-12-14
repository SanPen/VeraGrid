# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Simulate a DC valve taken from the RMS catalogue and driven through its gate.

The user workflow under test is the one of the dynamic editor: take the
``DC valve`` entry of the RMS catalogue, assign it to a switch between two DC
buses, drive its ``gate`` input from a constant block and block the valve with
an event on that constant during the simulation.
"""

import numpy as np

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.device_template_materialization import (
    build_dynamic_library_device_template,
    create_block_of_type,
)
from VeraGridEngine.Templates.template_catalogue import TemplateCatalogueEntry, get_template_catalogue_entries
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.enumerations import (
    BlockType,
    DeviceType,
    DynamicDeviceTemplateType,
    DynamicSimulationMode,
    VarPowerFlowReferenceType,
)


class DcValveCase:
    """Hold the grid of one DC valve simulation and the objects the test reads."""

    __slots__ = ("grid", "source_bus", "load_bus", "valve")

    def __init__(self, grid: gce.MultiCircuit, source_bus: gce.Bus, load_bus: gce.Bus, valve: gce.Switch) -> None:
        """Store the simulated grid and its devices.

        :param grid: Circuit holding the DC source, the valve and the DC load.
        :param source_bus: DC bus whose voltage the source fixes.
        :param load_bus: DC bus fed only through the valve.
        :param valve: Switch carrying the catalogue valve model.
        :return: None.
        """
        self.grid: gce.MultiCircuit = grid
        self.source_bus: gce.Bus = source_bus
        self.load_bus: gce.Bus = load_bus
        self.valve: gce.Switch = valve


def get_catalogue_valve_entry() -> TemplateCatalogueEntry:
    """Return the RMS catalogue entry of the DC valve.

    :return: Catalogue registration offered to the user in the dynamic library.
    """
    valve_entry: TemplateCatalogueEntry | None = None
    entry: TemplateCatalogueEntry
    for entry in get_template_catalogue_entries(mode=DynamicSimulationMode.RMS):
        if entry.source == DynamicDeviceTemplateType.RMS_DC_VALVE:
            valve_entry = entry
        else:
            pass
    assert valve_entry is not None
    return valve_entry


def build_dc_voltage_source_template(var_factory: VarFactory, voltage_pu: float) -> RmsModelTemplate:
    """Build an ideal DC source that fixes the voltage of its bus.

    :param var_factory: Factory owning the symbolic variables of the circuit.
    :param voltage_pu: Imposed DC voltage.
    :return: Generator template whose power follows from the DC bus balance.
    """
    voltage: Var = var_factory.add_var("Vdc", reference=VarPowerFlowReferenceType.Vdc)
    power: Var = var_factory.add_var("P", reference=VarPowerFlowReferenceType.P)
    setpoint: Var = var_factory.add_var("v_set")

    # The source only imposes the voltage; its power is whatever the network draws.
    template: RmsModelTemplate = RmsModelTemplate(name="Ideal DC voltage source")
    template.tpe = DeviceType.GeneratorDevice
    template.block = Block(
        in_vars=list((voltage,)),
        algebraic_vars=list((power,)),
        algebraic_eqs=list((voltage - setpoint,)),
        parameters=dict(((setpoint, var_factory.add_const(voltage_pu)),)),
        external_mapping=dict((
            (VarPowerFlowReferenceType.Vdc, voltage),
            (VarPowerFlowReferenceType.P, power),
        )),
    )
    return template


def build_dc_conductance_load_template(var_factory: VarFactory, conductance_pu: float) -> RmsModelTemplate:
    """Build a constant-conductance DC load.

    A conductance, unlike a constant power, still has a solution when the
    blocked valve leaves the load bus almost without voltage.

    :param var_factory: Factory owning the symbolic variables of the circuit.
    :param conductance_pu: Load conductance.
    :return: Load template drawing ``conductance * Vdc**2``.
    """
    voltage: Var = var_factory.add_var("Vdc", reference=VarPowerFlowReferenceType.Vdc)
    power: Var = var_factory.add_var("P", reference=VarPowerFlowReferenceType.P)
    conductance: Var = var_factory.add_var("g_load")

    # The bus power uses the generation-positive sign, so a load injects -G*V^2.
    template: RmsModelTemplate = RmsModelTemplate(name="DC conductance load")
    template.tpe = DeviceType.LoadDevice
    template.block = Block(
        in_vars=list((voltage,)),
        algebraic_vars=list((power,)),
        algebraic_eqs=list((power + conductance * voltage * voltage,)),
        parameters=dict(((conductance, var_factory.add_const(conductance_pu)),)),
        external_mapping=dict((
            (VarPowerFlowReferenceType.Vdc, voltage),
            (VarPowerFlowReferenceType.P, power),
        )),
    )
    return template


def build_catalogue_valve_template(var_factory: VarFactory, gate_value: float) -> RmsModelTemplate:
    """Take the valve from the catalogue and drive its gate from a constant block.

    This repeats the editor workflow: the catalogue valve leaves ``gate``
    open, and the user connects a library constant to it.

    :param var_factory: Factory owning the symbolic variables of the circuit.
    :param gate_value: Initial value of the gate constant.
    :return: Valve template with its gate connected.
    """
    template: RmsModelTemplate | None = build_dynamic_library_device_template(
        spec=get_catalogue_valve_entry(),
        var_factory=var_factory,
    )
    assert template is not None
    gate: Var | None = None
    variable: Var
    for variable in template.block.in_vars:
        if variable.name == "gate":
            gate = variable
        else:
            pass
    assert gate is not None

    # A library constant keeps its value in an event parameter, so an event
    # can later change the gate command during the simulation.
    gate_block: Block | None = create_block_of_type(var_factory, BlockType.CONST, "gate")
    assert gate_block is not None
    gate_parameter: Var = list(gate_block.event_dict.keys())[0]
    gate_block.event_dict[gate_parameter] = var_factory.add_const(gate_value)
    template.block.children.append(gate_block)
    var_factory.add_connection(var_to_subs=gate, incoming_var=gate_block.out_vars[0])
    return template


def build_dc_valve_case(load_conductance_pu: float) -> DcValveCase:
    """Build a DC source feeding a DC load through a conducting catalogue valve.

    :param load_conductance_pu: Conductance of the DC load.
    :return: Grid with every device carrying its RMS template.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=100.0)
    source_bus: gce.Bus = gce.Bus(name="DC source bus", Vnom=10.0, is_dc=True, is_slack=True)
    load_bus: gce.Bus = gce.Bus(name="DC load bus", Vnom=10.0, is_dc=True)
    grid.add_bus(source_bus)
    grid.add_bus(load_bus)
    source: gce.Generator = gce.Generator(name="DC source", P=10.0)
    grid.add_generator(source_bus, source)
    load: gce.Load = gce.Load(name="DC load", P=10.0)
    grid.add_load(load_bus, load)
    valve: gce.Switch = gce.Switch(bus_from=source_bus, bus_to=load_bus, name="DC valve")
    grid.add_switch(valve)

    # Every device gets its RMS model the way the editor assigns it.
    source.rms_template = build_dc_voltage_source_template(grid.var_factory, voltage_pu=1.0)
    grid.add_rms_model(source.rms_template)
    load.rms_template = build_dc_conductance_load_template(grid.var_factory, conductance_pu=load_conductance_pu)
    grid.add_rms_model(load.rms_template)
    valve.rms_template = build_catalogue_valve_template(grid.var_factory, gate_value=1.0)
    grid.add_rms_model(valve.rms_template)
    return DcValveCase(grid=grid, source_bus=source_bus, load_bus=load_bus, valve=valve)


def get_valve_model_parameter(valve: gce.Switch, name: str) -> float:
    """Return one numeric parameter of the valve model assigned to the switch.

    :param valve: Switch carrying the valve model.
    :param name: Parameter name in the valve equations.
    :return: Parameter value the simulation uses.
    """
    value: float | None = None
    block: Block
    for block in valve.rms_model.get_all_blocks():
        parameter: Var
        constant: Const
        for parameter, constant in block.parameters.items():
            if parameter.name == name:
                value = float(constant.value)
            else:
                pass
    assert value is not None
    return value


def get_gate_parameter(valve: gce.Switch) -> Var:
    """Return the gate constant parameter of the model assigned to the switch.

    Assigning a template copies its block, so events must target the copy.

    :param valve: Switch carrying the valve model.
    :return: Event parameter holding the gate command.
    """
    gate_parameter: Var | None = None
    block: Block
    for block in valve.rms_model.get_all_blocks():
        parameter: Var
        for parameter in block.event_dict.keys():
            if parameter.name == "param_gate":
                gate_parameter = parameter
            else:
                pass
    assert gate_parameter is not None
    return gate_parameter


def test_catalogue_dc_valve_conducts_and_blocks_through_its_gate() -> None:
    """Feed a DC load through the catalogue valve, then block it with a gate event.

    While the gate is positive the valve is its on resistance ``r`` in series
    with the load conductance ``g``: ``V = 1 / (1 + r g)``. Once the gate
    event blocks it, only its off conductance feeds the load:
    ``V = g_off / (g_off + g)``.

    :return: None.
    """
    load_conductance: float = 0.1
    block_time: float = 0.05
    case: DcValveCase = build_dc_valve_case(load_conductance_pu=load_conductance)
    power_flow: gce.PowerFlowResults = gce.power_flow(case.grid)
    assert power_flow.converged

    logger: Logger = Logger()
    options: RmsOptions = RmsOptions(time_step=0.001, simulation_time=0.1)
    problem: RmsProblemDae = RmsProblemDae(case.grid, options, power_flow, logger=logger)

    # Block the valve halfway through by setting the gate constant to zero.
    gate_parameter: Var = get_gate_parameter(case.valve)
    assert gate_parameter.uid in problem.uid2idx_event_params
    group: RmsEventsGroup = RmsEventsGroup(name="Block the DC valve")
    case.grid.add_rms_events_group(group)
    case.grid.add_rms_event(RmsEvent(device=case.valve, parameter=gate_parameter, time=block_time,
                                     value=0.0, group=group, force_step_alignment=True))
    problem.set_events_group(group)

    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.1, h=0.001, max_iter=50, tolerance=1e-10)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized, str(logger)
    assert converged, str(logger)
    assert np.isfinite(values).all()

    # Read the load voltage and the valve current along the simulation.
    load_voltage_var: Var = case.load_bus.rms_model.external_mapping[VarPowerFlowReferenceType.Vdc]
    current_var: Var = case.valve.rms_model.external_mapping[VarPowerFlowReferenceType.If_dc]
    load_voltage: np.ndarray = values[:, problem.uid2idx_vars[load_voltage_var.uid]]
    current: np.ndarray = values[:, problem.uid2idx_vars[current_var.uid]]
    conducting: np.ndarray = times < block_time - 1e-9
    blocked: np.ndarray = times > block_time + 1e-9
    assert conducting.any()
    assert blocked.any()

    # The expected values use the resistance and leakage the catalogue valve starts with.
    resistance: float = get_valve_model_parameter(case.valve, "r")
    off_conductance: float = get_valve_model_parameter(case.valve, "g_off")
    conducting_voltage: float = 1.0 / (1.0 + resistance * load_conductance)
    blocked_voltage: float = off_conductance / (off_conductance + load_conductance)
    np.testing.assert_allclose(load_voltage[conducting], conducting_voltage, rtol=1e-8)
    np.testing.assert_allclose(current[conducting], load_conductance * conducting_voltage, rtol=1e-8)
    np.testing.assert_allclose(load_voltage[blocked], blocked_voltage, rtol=1e-6)
    np.testing.assert_allclose(current[blocked], load_conductance * blocked_voltage, rtol=1e-6)
