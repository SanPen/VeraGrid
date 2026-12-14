"""Native induction-machine operating points and disturbed RMS trajectories."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit
from VeraGridEngine.IO.dgs.parser.dynamics.dyn_dgs_parser import DynDgsParser


import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit

import VeraGridEngine.IO.dgs.devices as dgs_dev

from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template
from VeraGridEngine.enumerations import DynamicSimulationMode, GeneratorType, LogSeverity, RmsInitializationMethod
from VeraGridEngine.enumerations import VarPowerFlowReferenceType as Ref

# One representative native case per test; the full set stays outside src/tests (see PROVENANCE.json).
DATA: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmasm_pf2024_20261113/trajectories'


def validate_native_fault_trajectory(native_directory: Path, label: str, motor: int, expected_slip: float | None = None) -> None:
    """Retain native operating-point and fault-response parity through production IO.

    :param native_directory: Unmodified native exports and their traces.
    :param label: Exact case prefix and manifest entry.
    :param motor: Native motor orientation flag.
    :param expected_slip: Prescribed signed load-flow slip, when selected.
    :return: None.
    """
    power_sign: float = 1.0 if motor == 0 else -1.0
    path: Path = native_directory / (label + '.dgs')
    manifest: dict = json.loads((native_directory / 'manifest.json').read_text())
    record: dict = next(row for row in manifest['cases'] if row['label'] == label)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
    logger: Logger = Logger()
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
        dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    machine: Generator = grid.generators[0]
    assert machine.rms_model is not None
    # The fault is a normal network shunt, present before PF/RMS compilation;
    # its event susceptance is exactly the native 50 ohm fault impedance.
    fault: gce.Shunt = gce.Shunt(name='Native comparison fault', G=0., B=0.)
    grid.add_shunt(machine.bus, fault)
    fault.rms_template = get_shunt_template(grid.var_factory, name='Native comparison fault', phasor=False)
    susceptance: Var = next(variable for block in fault.rms_model.get_all_blocks()
        for variable in block.event_dict if variable.name == 'b')
    group: RmsEventsGroup = RmsEventsGroup(name='Native fault comparison')
    grid.add_rms_events_group(group)
    for instant, value in ((.1, -machine.bus.Vnom ** 2 / grid.Sbase / 50.), (.2, 0.)):
        grid.add_rms_event(RmsEvent(device=fault, parameter=susceptance, time=instant,
            value=value, group=group, force_step_alignment=True))
    pf: PowerFlowResults = gce.power_flow(grid, options=gce.PowerFlowOptions(
        tolerance=1e-10, max_iter=100, use_stored_guess=False))
    assert pf.converged
    baseline: np.ndarray = np.genfromtxt(native_directory / (label + '_baseline_powerfactory.csv'), delimiter=',', names=True)
    bus_index: int = grid.buses.index(machine.bus)
    assert abs(abs(pf.voltage[bus_index]) - baseline['voltage_pu'][0]) < 1e-6
    assert abs(pf.gen_q[0] - power_sign * baseline['q_mvar'][0]) < 1e-3
    # Backward Euler introduces visible damping at 1 ms for this fast fixture;
    # the refined step isolates model behavior from that integration error.
    step: float = .00003125 if expected_slip is not None else .000125
    options: RmsOptions = RmsOptions(time_step=step, simulation_time=.4, max_iter=100,
        tolerance=1e-8, initialization_method=RmsInitializationMethod.Explicit, verbose=0)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    problem.set_events_group(group)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(problem=problem,
        t0=0., t_end=.4, h=step, max_iter=100, tolerance=1e-8)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged
    assert np.isfinite(values).all()
    assert times[-1] == pytest.approx(.4)
    if expected_slip is not None:
        speed: Var = next(variable for block in machine.rms_model.get_all_blocks()
            for variable in block.state_vars if variable.name.rsplit('__', 1)[-1] == 'speed')
        assert values[0, problem.uid2idx_vars[speed.uid]] == pytest.approx(1.0 - expected_slip, abs=1e-9)
        extra: Var = next(variable for block in machine.rms_model.get_all_blocks()
            for variable in block.event_dict if variable.name.rsplit('__', 1)[-1] == 'rradd')
        actual_resistance: float = problem.get_eventparams0()[problem.uid2idx_event_params[extra.uid]]
        assert actual_resistance == pytest.approx(record['initial_signals']['s:rradd'], abs=1e-5)
        assert machine.tpe == GeneratorType.Asynchronous
    else:
        pass
    native: np.ndarray = np.genfromtxt(native_directory / (label + '_fault_powerfactory.csv'), delimiter=',', names=True)
    # Native event duplicates represent pre/post-event states; retain the last
    # row and avoid interpolating errors immediately across the discontinuity.
    keep: np.ndarray = np.r_[np.flatnonzero(np.diff(native['time_s']) > 1e-10), len(native) - 1]
    native = native[keep]
    valid: np.ndarray = (np.abs(times - .1) > .002) & (np.abs(times - .2) > .002)
    active_bound: float = .02 if expected_slip is not None else .12
    reactive_bound: float = .025 if expected_slip is not None else .05
    voltage_bound: float = 2.5e-5 if expected_slip is not None else 5e-5
    for reference, column, gain, tolerance in (
        (Ref.P, 'p_mw', power_sign, active_bound),
        (Ref.Q, 'q_mvar', power_sign, reactive_bound),
        (Ref.Vm, 'voltage_pu', 1., voltage_bound),
    ):
        variable: Var = machine.rms_model.external_mapping[reference]
        scaling: float = 1.0 if reference == Ref.Vm else grid.Sbase
        actual: np.ndarray = values[:, problem.uid2idx_vars[variable.uid]] * scaling
        expected: np.ndarray = gain * np.interp(times, native['time_s'], native[column])
        assert np.max(np.abs(actual[valid] - expected[valid])) < tolerance


@pytest.mark.parametrize('motor', (0,))
@pytest.mark.parametrize('cage', (0,))
@pytest.mark.parametrize('displacement', (0,))
@pytest.mark.parametrize('saturation', (0,))
def test_native_rotor_option_fault_trajectory(motor: int, cage: int, displacement: int, saturation: int) -> None:
    """Import a complete native fixture and retain its power-flow and fault response.

    :param motor: Native motor or generator orientation.
    :param saturation: Unsaturated, quadratic or exponential main-flux law.
    :return: None.
    """
    native_directory: Path = DATA / 'boolean_options'
    label: str = 'asm_m' + str(motor) + '_c' + str(cage) + '_d' + str(displacement) + '_s' + str(saturation)
    validate_native_fault_trajectory(native_directory, label, motor)


@pytest.mark.parametrize('motor', (0,))
@pytest.mark.parametrize('slip', (2,))
def test_native_fixed_slip_variable_resistance(motor: int, slip: int) -> None:
    """Reproduce native fixed-slip initialization and the disturbed RMS response.

    :param motor: Native motor orientation flag.
    :param slip: Prescribed slip magnitude in percent.
    :return: None.
    """
    native: Path = DATA / 'variable_resistance'
    label: str = 'variable_m' + str(motor) + '_slip' + str(slip) + '_sat0'
    validate_native_fault_trajectory(native, label, motor, slip * (.01 if motor else -.01))


@pytest.mark.parametrize('label', ('unsupported/asm_double_rotor.dgs',))
def test_unsupported_native_asm_contract_does_not_receive_a_synchronous_fallback(label: str) -> None:
    """Omit unsupported machines with a warning while importing the remaining network.

    :param label: Complete native fixture whose physics is not implemented yet.
    :return: None.
    """
    path: Path = DATA / label
    logger: Logger = Logger()
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
        dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    # This fixture contains one unsupported machine and an independent network.
    # The static machine contract itself rejects unsupported rotor data.
    assert grid.buses
    assert grid.lines
    assert grid.external_grids
    assert not grid.generators
    assert any(entry.severity == LogSeverity.Warning and entry.device_class == 'ElmAsm'
               and entry.device and entry.value
               and 'supports only an unsaturated single cage' in entry.msg
               for entry in logger.entries)


@pytest.mark.parametrize('label', ('asm_055_mot0_rot0_p0_sat0', 'asm_065_mot1_rot0_p0_sat0'))
def test_pq_asm_receives_no_synchronous_rms_fallback(label: str) -> None:
    """Report a PQ-controlled machine as unsupported in RMS instead of simulating it as synchronous.

    The native induction model needs the AS slip law, which a fixed P/Q load flow does not provide.

    :param label: Native contract export whose ElmAsm uses PQ bus control.
    :return: None.
    """
    path: Path = DATA.parent / 'contracts/matrix' / (label + '.dgs')
    logger: Logger = Logger()
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
        dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    assert len(grid.generators) == 1
    machine: Generator = grid.generators[0]
    assert machine.rms_template is None and machine.rms_model.empty()
    assert not machine.active
    assert any(entry.severity == LogSeverity.Warning and entry.device_class == 'ElmAsm'
               and 'Standalone native ElmAsm RMS model unsupported' in entry.msg
               for entry in logger.entries)


def test_incomplete_asm_export_does_not_invent_inertia() -> None:
    """Keep old static-only exports usable without silently inventing RMS parameters.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmasm_pf2024_20261113/elmasm_generator.dgs'
    grid: MultiCircuit = dgs_to_circuit(str(path))
    pf: PowerFlowResults = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100))
    assert pf.converged
    assert grid.generators
    assert all(machine.tpe == GeneratorType.Asynchronous and machine.rms_template is None
               for machine in grid.generators)

    # RMS import must report the missing contract without inventing inertia or
    # attaching a different machine model to make the incomplete export runnable.
    logger: Logger = Logger()
    rms_grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
        dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    assert set(bus.idtag for bus in rms_grid.buses) == set(bus.idtag for bus in grid.buses)
    assert set(line.idtag for line in rms_grid.lines) == set(line.idtag for line in grid.lines)
    assert rms_grid.external_grids
    assert rms_grid.generators
    assert all(not machine.active and machine.rms_model.empty() for machine in rms_grid.generators)
    assert any(entry.severity == LogSeverity.Warning and entry.device_class == 'ElmAsm'
               and entry.device and entry.value and 'ElmAsm RMS' in entry.msg
               for entry in logger.entries)


@pytest.mark.parametrize('motor', (False,))
@pytest.mark.parametrize('resistance,variable_resistance', ((False, False),))
def test_native_elmcomp_command_and_speed_feedback(motor: bool, resistance: bool, variable_resistance: bool) -> None:
    """Bind both native cables and reproduce a mechanical command step.

    :param motor: Select external motor torque rather than generator turbine power.
    :param resistance: Select the external rotor-resistance command.
    :param variable_resistance: Select nonzero prescribed-slip startup resistance.
    :return: None.
    """
    family: str = 'controlled_motor' if motor else 'controlled'
    if resistance:
        family = 'controlled_resistance'
    else:
        pass
    if variable_resistance:
        family = 'controlled_variable_resistance'
    else:
        pass
    prefix: str = 'rradd_var_m' if variable_resistance else 'rradd_m'
    label: str = prefix + str(int(motor)) + '_c0_d0' if resistance else 'asm_controlled'
    native: Path = DATA / family
    logger: Logger = Logger()
    grid: gce.MultiCircuit = dgs_to_circuit(str(native / (label + '.dgs')),
        use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    machine: gce.Generator = grid.generators[0]
    commands: dict[int, Var] = dict()
    for block in machine.rms_model.get_all_blocks():
        for variable in block.event_dict:
            if variable.name.rsplit('__', 1)[-1] == 'dp':
                commands[variable.uid] = variable
            else:
                pass
    if len(commands) != 1:
        raise ValueError('Expected one controller parameter dp: ' + str(list(commands.values())))
    else:
        pass
    group: RmsEventsGroup = RmsEventsGroup(name='Native mechanical command')
    grid.add_rms_events_group(group)
    grid.add_rms_event(RmsEvent(device=machine, parameter=next(iter(commands.values())),
        time=.1, value=.005 if resistance else .01, group=group, force_step_alignment=True))
    pf: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100))
    step: float = .00003125 if motor or resistance else .000125
    options: RmsOptions = RmsOptions(time_step=step, simulation_time=.4, tolerance=1e-8,
        max_iter=100, initialization_method=RmsInitializationMethod.Explicit, verbose=0)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    problem.set_events_group(group)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(problem=problem,
        t0=0., t_end=.4, h=step, max_iter=100, tolerance=1e-8)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert pf.converged and initialized and converged
    assert times[-1] == pytest.approx(.4)
    assert np.isfinite(values).all()
    columns: dict[str, np.ndarray] = dict(time_s=times)
    for name, reference, scale in (('p_mw', Ref.P, grid.Sbase), ('q_mvar', Ref.Q, grid.Sbase), ('voltage_pu', Ref.Vm, 1.)):
        variable: Var = machine.rms_model.external_mapping[reference]
        columns[name] = values[:, problem.uid2idx_vars[variable.uid]] * scale
    command_name: str = 'rradd' if resistance else 'xmdm' if motor else 'pt'
    for name in ('speed', command_name):
        candidates: dict[int, Var] = dict()
        for block in machine.rms_model.get_all_blocks():
            for collection in (block.state_vars, block.algebraic_vars, block.out_vars, block.in_vars):
                for variable in collection:
                    if variable.name.rsplit('__', 1)[-1] == name and variable.uid in problem.uid2idx_vars:
                        candidates[variable.uid] = variable
                    else:
                        pass
        # A cabled signal must have exactly one canonical storage owner.
        assert len(candidates) == 1
        if len(candidates) == 1:
            variable = next(iter(candidates.values()))
            columns['pt' if name == 'xmdm' else name] = values[:, problem.uid2idx_vars[variable.uid]]
        else:
            pass
    native_trace: np.ndarray = np.genfromtxt(native / ((label + '_step_powerfactory.csv') if resistance else 'controlled_step_powerfactory.csv'), delimiter=',', names=True)
    native_command: str = 'rradd' if resistance else 'pt'
    np.testing.assert_array_equal(native_trace[native_command], native_trace['controller_' + native_command])
    np.testing.assert_array_equal(native_trace['speed'], native_trace['controller_speed'])
    keep: np.ndarray = np.r_[np.flatnonzero(np.diff(native_trace['time_s']) > 1e-10), len(native_trace) - 1]
    native_trace = native_trace[keep]
    mask: np.ndarray = np.abs(times - .1) > .002
    for name, actual in columns.items():
        if name != 'time_s':
            sign: float = -1.0 if motor and name in ('p_mw', 'q_mvar') else 1.0
            expected: np.ndarray = sign * np.interp(times, native_trace['time_s'], native_trace[name])
            tolerance: float = .01 if name == 'p_mw' else .001 if name == 'q_mvar' else 1e-6 if name == 'voltage_pu' else 5e-5
            if motor:
                tolerance = .02 if name == 'p_mw' else .0005 if name == 'q_mvar' else 2e-6 if name == 'voltage_pu' else .00013
            else:
                pass
            if resistance:
                tolerance = .003 if name == 'p_mw' else .0003 if name == 'q_mvar' else 3e-7 if name == 'voltage_pu' else 1e-12 if name == 'rradd' else 1.5e-5
            else:
                pass
            assert np.max(np.abs(actual[mask] - expected[mask])) < tolerance
        else:
            pass


def test_native_variable_resistance_rms_persistence(tmp_path: Path) -> None:
    """Retain fixed-slip startup behavior through the existing project IO schema.

    :param tmp_path: Isolated project output directory.
    :return: None.
    """
    native: Path = DATA / 'variable_resistance/variable_m0_slip2_sat0.dgs'
    grid: gce.MultiCircuit = dgs_to_circuit(str(native),
        use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS)
    path: Path = tmp_path / 'variable_rms.veragrid'
    gce.save_file(grid, str(path))
    reopened: gce.MultiCircuit = gce.open_file(str(path))
    assert reopened.generators[0].rms_model is not None
    assert reopened.generators[0].tpe == GeneratorType.Asynchronous
    pf: gce.PowerFlowResults = gce.power_flow(reopened, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100))
    options: RmsOptions = RmsOptions(time_step=.000125, simulation_time=.01, tolerance=1e-8,
        max_iter=100, initialization_method=RmsInitializationMethod.Explicit, verbose=0)
    problem: RmsProblemDae = RmsProblemDae(grid=reopened, options=options, pf_results=pf, logger=Logger())
    group: RmsEventsGroup = RmsEventsGroup(name='Reopened baseline')
    reopened.add_rms_events_group(group)
    problem.set_events_group(group)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(problem=problem, t0=0., t_end=.01,
        h=.000125, max_iter=100, tolerance=1e-8)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert pf.converged and initialized and converged and np.isfinite(values).all()
    assert np.max(np.abs(values[-1] - values[0])) < 1e-7


@pytest.mark.parametrize('parallel_count', (1, 2))
@pytest.mark.parametrize('composite_status', (None, 0, 1))
def test_standalone_asm_is_constructed_during_rms_preparation(
        parallel_count: int, composite_status: int | None) -> None:
    """Separate physical conversion from RMS equations for native parallel machines.

    :param parallel_count: Number of physical machines sharing one exported row.
    :param composite_status: Absent, active or inactive composite ownership.
    :return: None.
    """
    path: Path = DATA / 'variable_resistance/variable_m0_slip2_sat0.dgs'
    source: DgsCircuit = DgsCircuit()
    source.parse_dgs(str(path))
    grid: MultiCircuit = dgs_to_circuit(str(path))
    machine: Generator = grid.generators[0]
    assert machine.rms_model.empty()
    assert machine.rms_template is None
    if parallel_count == 2:
        # Expanded instances resolve the same source while keeping distinct states.
        machine.idtag = source.elmasms[0].ID + ':1'
        duplicate: Generator = Generator(name='Second parallel machine',
                                         idtag=source.elmasms[0].ID + ':2', tpe=GeneratorType.Asynchronous)
        grid.add_generator(machine.bus, duplicate)
    else:
        pass
    logger: Logger = Logger()
    if composite_status is not None:
        composite: dgs_dev.ElmComp = dgs_dev.ElmComp()
        composite.ID = 'induction_controller'
        composite.outserv = composite_status
        composite.pelm = list((source.elmasms[0].ID,))
        source.elmcomps.append(composite)
    else:
        pass
    parser: DynDgsParser = DynDgsParser(source, grid, DynamicSimulationMode.RMS, logger)
    parser.prepare_dgs_circuit_for_rms()
    if composite_status == 0:
        # Pending or failed controllers cannot be replaced by standalone physics.
        assert all(item.rms_model.empty() for item in grid.generators)
        return
    else:
        pass
    assert all(not item.rms_model.empty() and item.rms_model.state_vars for item in grid.generators)
    models: list[object] = list(item.rms_model for item in grid.generators)
    state_uids: list[set[int]] = list(set(variable.uid for variable in item.rms_model.state_vars)
                                    for item in grid.generators)
    if parallel_count == 2:
        assert state_uids[0].isdisjoint(state_uids[1])
    else:
        pass
    parser.prepare_dgs_circuit_for_rms()
    assert all(item.rms_model is model for item, model in zip(grid.generators, models))
