"""Check interconnections through existing symbolic UIDs and factory edges."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Dynamic.model_interconnections import (
    add_interconnection_block,
    build_interconnection_input_block,
    get_interconnection_variables,
)
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.Symbolic.symbolic_io import duplicate_block
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode, RmsInitializationMethod
from tests.symbolic_block_roundtrip import roundtrip_block


def test_interconnection_uses_source_uid_without_owning_its_equations() -> None:
    """Expose another device's state with no copied state or additional equation.

    :return: None.
    """
    factory: VarFactory = VarFactory()
    source: gce.Generator = gce.Generator(name="Source")
    state: Var = factory.add_var(name="shared_state")
    source.rms_model = Block(state_vars=list((state,)), state_eqs=list((Const(1.0),)))
    root: Block = Block(name="Receiver")
    link: Block = add_interconnection_block(root, factory, source, list((state,)), 20.0, 30.0)
    output: Var = link.out_vars[0]
    assert output.uid == state.uid
    assert output.non_mutable_uid != state.non_mutable_uid
    assert link.state_vars == list()
    assert link.algebraic_vars == list()
    assert link.algebraic_eqs == list()
    assert root.diagram.node_data[link.uid].tpe == BlockType.INTERCONNECTION.name
    assert root.diagram.node_data[link.uid].api_object_name == source.idtag
    assert factory.get_connection_source_non_mutable_uid(output.non_mutable_uid) == state.non_mutable_uid
    restored: Block = roundtrip_block(root)
    assert restored.children[0].out_vars[0].uid == state.uid
    assert restored.diagram.node_data[link.uid].tpe == BlockType.INTERCONNECTION.name


def test_editor_factory_merge_and_template_duplication_preserve_connection() -> None:
    """Use existing factory machinery for editor acceptance and materialization.

    :return: None.
    """
    persistent: VarFactory = VarFactory()
    working: VarFactory = VarFactory()
    state: Var = persistent.add_var(name="shared_state")
    source: gce.Generator = gce.Generator(name="Source")
    root: Block = Block(name="Receiver")
    link: Block = add_interconnection_block(root, working, source, list((state,)))
    incoming: Var = working.add_var(name="controller_input")
    working.register_symbolic_connection(source_var=link.out_vars[0], target_var=incoming)
    controller: Block = Block(name="Controller", in_vars=list((incoming,)))
    root.add(controller)
    persistent.merge_editor_var_factory(working)
    cloned: Block = duplicate_block(root, persistent, preserve_external_network_connections=True)
    assert cloned.children[0].out_vars[0].uid == state.uid
    assert cloned.children[1].in_vars[0].uid == state.uid
    assert len(cloned.children[0].state_vars) == 0


def test_selectable_variables_include_nested_states_and_parameters() -> None:
    """Expose a nested state and parameter through their published ports.

    :return: None.
    """
    factory: VarFactory = VarFactory()
    source: gce.Generator = gce.Generator(name="Source")
    state: Var = factory.add_var(name="state")
    parameter: Var = factory.add_var(name="gain")
    source.rms_model = Block(out_vars=list((state,)), children=list((
        Block(state_vars=list((state,)), parameters=dict(((parameter, Const(2.0)),))),)))

    # A model port does not publish a signal to other devices by itself.
    assert get_interconnection_variables(source, DynamicSimulationMode.RMS) == list()
    publisher: Block = build_interconnection_input_block(var_factory=factory, input_count=2)
    factory.add_connection(var_to_subs=publisher.in_vars[0], incoming_var=state)
    factory.add_connection(var_to_subs=publisher.in_vars[1], incoming_var=parameter)
    source.rms_model.add(publisher)
    source.rms_model.diagram.add_node(name=publisher.name, x=0.0, y=0.0,
                                     tpe=BlockType.INTERCONNECTION_IN.name, device_uid=publisher.uid)

    # The selector exposes each published identity in port order.
    selected: list[Var] = get_interconnection_variables(source, DynamicSimulationMode.RMS)
    assert selected == publisher.out_vars


@pytest.mark.parametrize("reverse_order", (False, True))
def test_rms_cross_device_feedback_has_no_step_delay(reverse_order: bool) -> None:
    """Solve two coupled states jointly regardless of device registration order.

    :param reverse_order: Register the receiving device before the source.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = gce.Bus(name="Slack", Vnom=110.0, is_slack=True)
    grid.add_bus(bus)
    initialize_bus_rms(bus, vf=grid.var_factory)
    first: gce.Generator = gce.Generator(name="First", P=0.0, r1=0.01, x1=0.1)
    second: gce.Generator = gce.Generator(name="Second", P=0.0, r1=0.01, x1=0.1)
    ordered: tuple[gce.Generator, gce.Generator] = (second, first) if reverse_order else (first, second)
    generator: gce.Generator
    for generator in ordered:
        grid.add_generator(bus, generator)
        generator.rms_model = build_thevenin_voltage_source(grid.var_factory, 0.01, 0.1).block
    x: Var = grid.var_factory.add_var(name="x_control")
    y: Var = grid.var_factory.add_var(name="y_control")
    # Both external variables keep the source UID through factory connections.
    y_link: Block = add_interconnection_block(first.rms_model, grid.var_factory, second, list((y,)))
    x_link: Block = add_interconnection_block(second.rms_model, grid.var_factory, first, list((x,)))
    first.rms_model.add(Block(state_vars=list((x,)), state_eqs=list((Const(1.0) + y_link.out_vars[0],)),
                              init_eqs=dict(((x, Const(0.0)),))))
    second.rms_model.add(Block(state_vars=list((y,)), state_eqs=list((x_link.out_vars[0],)),
                               init_eqs=dict(((y, Const(0.0)),))))
    set_rms_model(first, first.rms_model, grid.var_factory)
    set_rms_model(second, second.rms_model, grid.var_factory)
    pf: gce.PowerFlowResults = gce.power_flow(grid)
    assert pf.converged
    options: RmsOptions = RmsOptions(time_step=0.1, simulation_time=0.3,
                                     initialization_method=RmsInitializationMethod.Explicit)
    problem: RmsProblemDae = RmsProblemDae(grid, options, pf, logger=Logger())
    problem.set_events_group(None)
    problem.reset_boundary_update_state(0.0)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.3, h=0.1, max_iter=100)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    expected: np.ndarray = np.zeros((len(times), 2))
    matrix: np.ndarray = np.asarray(((1.0, -0.1), (-0.1, 1.0)))
    index: int
    for index in range(1, len(times)):
        expected[index] = np.linalg.solve(matrix, expected[index - 1] + np.asarray((0.1, 0.0)))
    np.testing.assert_allclose(values[:, problem.uid2idx_vars[x.uid]], expected[:, 0], atol=1e-8)
    np.testing.assert_allclose(values[:, problem.uid2idx_vars[y.uid]], expected[:, 1], atol=1e-8)


def test_interconnection_survives_veragrid_archive(tmp_path: Path) -> None:
    """Persist device selection, output UID and factory connections together.

    :param tmp_path: Temporary archive directory.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    bus: gce.Bus = gce.Bus(name="Bus", Vnom=110.0)
    grid.add_bus(bus)
    source: gce.Generator = gce.Generator(name="Source")
    receiver: gce.Generator = gce.Generator(name="Receiver")
    grid.add_generator(bus, source)
    grid.add_generator(bus, receiver)
    state: Var = grid.var_factory.add_var(name="shared_state")
    source.rms_model = Block(state_vars=list((state,)), state_eqs=list((Const(1.0),)))
    link: Block = add_interconnection_block(receiver.rms_model, grid.var_factory, source, list((state,)))
    path: Path = tmp_path / "interconnected.veragrid"
    gce.save_file(grid, str(path))
    restored: gce.MultiCircuit = gce.open_file(str(path))
    restored_source: gce.Generator = next(device for device in restored.generators if device.name == "Source")
    restored_receiver: gce.Generator = next(device for device in restored.generators if device.name == "Receiver")
    restored_link: Block = restored_receiver.rms_model.children[0]
    assert restored_link.out_vars[0].uid == restored_source.rms_model.state_vars[0].uid
    assert restored_receiver.rms_model.diagram.node_data[link.uid].api_object_name == restored_source.idtag
    assert restored.var_factory.get_connection_source_non_mutable_uid(restored_link.out_vars[0].non_mutable_uid) == state.non_mutable_uid
