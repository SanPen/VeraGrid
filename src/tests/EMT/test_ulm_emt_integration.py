"""Check explicit study ownership and solver compatibility for a ULM line."""

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices import Bus, Line, MultiCircuit
from VeraGridEngine.Devices.Events.emt_event import EmtEvent
from VeraGridEngine.Devices.Events.emt_events_group import EmtEventsGroup
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.IO.fmu.fmu_device_integration import CompositeEmtBoundaryUpdater
from VeraGridEngine.Simulations.EMT.ULM_Sim.ulm_model_data import UlmModelData, UlmPoleResidueGroup
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_problem_factory import build_emt_problem
from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
from VeraGridEngine.Simulations.EMT.problems.emt_problem_dae import EmtProblemDae
from VeraGridEngine.Simulations.EMT.problems.emt_problem_template import resolve_solver_boundary_updater
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_results_3ph import PowerFlowResults3Ph
from VeraGridEngine.Templates.Emt.buses.bus_emt_template import get_bus_emt_template
from VeraGridEngine.Templates.Emt.sources.balanced_source_emt_template import get_balanced_3ph_voltage_source_emt_template
from VeraGridEngine.Templates.Emt.line.ulm_line_emt_template import get_ulm_line_emt_template
from VeraGridEngine.Utils.Symbolic.block import Block, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_emt_model
from VeraGridEngine.Utils.emt_boundary_update_wrapper import BoundaryUpdateWrapper
from VeraGridEngine.enumerations import DynamicIntegrationMethod, EmtInitializationMethod, EmtProblemTypes, EmtSolverTypes
from VeraGridEngine.enumerations import VarPowerFlowReferenceType


@pytest.fixture
def grid() -> MultiCircuit:
    """Return a two-bus circuit with one line selecting the ULM shell."""
    grid: MultiCircuit = MultiCircuit()
    bus_from: Bus = Bus(name='From', Vnom=110.0, is_slack=True)
    bus_to: Bus = Bus(name='To', Vnom=110.0)
    grid.add_bus(bus_from)
    grid.add_bus(bus_to)
    line: Line = Line(name='ULM study line', bus_from=bus_from, bus_to=bus_to)
    grid.add_line(obj=line)
    template = get_ulm_line_emt_template(grid.var_factory)
    set_emt_model(device=line, model=template.block, var_factory=grid.var_factory)
    return grid


@pytest.mark.parametrize('provided', (False, True))
def test_ulm_study_requires_exact_active_line_inputs(grid: MultiCircuit, provided: bool) -> None:
    """Reject absent and unused model inputs before creating solver state.

    :param grid: Circuit with a ULM line.
    :param provided: Supply the fit at a stale id instead of leaving it absent.
    :return: None.
    """
    line: Line = grid.lines[0]
    source_block = line.emt_model
    options: EmtOptions = EmtOptions(initialization_method=EmtInitializationMethod.Explicit)
    if provided:
        propagation: UlmPoleResidueGroup = UlmPoleResidueGroup(np.array([-1.0]), 0.1 * np.eye(3)[None], 0.0)
        model: UlmModelData = UlmModelData(('A', 'B', 'C'), (), np.eye(3), (propagation,))
        with pytest.raises(ValueError, match='ULM model inputs do not match active ULM branches: stale-id'):
            build_emt_problem(grid=grid, options=options, ulm_models={line.idtag: model, 'stale-id': model})
    else:
        with pytest.raises(ValueError, match=f'Missing ULM model input for branch: {line.idtag}'):
            build_emt_problem(grid=grid, options=options)
    assert line.emt_model is source_block


def test_ulm_study_rejects_nonexplicit_initialization(grid: MultiCircuit) -> None:
    """Refuse to treat a previously seeded history as a Fourier residual.

    :param grid: Circuit with a ULM line.
    :return: None.
    """
    line: Line = grid.lines[0]
    source_block = line.emt_model
    propagation: UlmPoleResidueGroup = UlmPoleResidueGroup(np.array([-1.0]), 0.1 * np.eye(3)[None], 0.0)
    model: UlmModelData = UlmModelData(('A', 'B', 'C'), (), np.eye(3), (propagation,))
    options: EmtOptions = EmtOptions(initialization_method=EmtInitializationMethod.Auto)
    with pytest.raises(ValueError, match='ULM currently requires Explicit EMT initialization'):
        build_emt_problem(grid=grid, options=options, ulm_models={line.idtag: model})
    assert line.emt_model is source_block


@pytest.mark.parametrize('noncanonical', (False, True), ids=('equal-bases-abc', 'unequal-bases-cab'))
@pytest.mark.parametrize('problem_type', (EmtProblemTypes.CurrentBalance, EmtProblemTypes.Multilinear))
@pytest.mark.parametrize('solver_type', (EmtSolverTypes.Symbolic, EmtSolverTypes.Automatic,
                                         EmtSolverTypes.StructuralAD, EmtSolverTypes.StructuralCompiled))
def test_ulm_study_tracks_independent_fixed_step_orbit(grid: MultiCircuit, problem_type: EmtProblemTypes,
                                                      solver_type: EmtSolverTypes, noncanonical: bool) -> None:
    """Check physical currents and voltages on a short orbit, including a restart.

    :param grid: Circuit with a ULM line.
    :param problem_type: Native EMT problem formulation.
    :param solver_type: Native solver consuming the shared boundary lifecycle.
    :param noncanonical: Use unequal terminal voltage bases and CAB fit coordinates.
    :return: None.
    """
    line: Line = grid.lines[0]
    source_block: Block = line.emt_model
    h: float = 1e-4
    omega: float = 2.0 * np.pi * grid.fBase
    pole: float = -4000.0
    phase_eye: np.ndarray = np.eye(3)
    labels: tuple[str, ...]
    order: np.ndarray
    yc: np.ndarray
    residues: np.ndarray
    if noncanonical:
        line.bus_to.Vnom = 66.0
        labels = ('C', 'A', 'B')
        order = np.array([2, 0, 1])
        yc = np.diag((0.002, 0.003, 0.004))
        residues = np.diag((620.0, 650.0, 680.0)) + 40.0 * np.ones((3, 3))
    else:
        labels = ('A', 'B', 'C')
        order = np.arange(3)
        yc = phase_eye * 0.003
        residues = 650.0 * phase_eye + 40.0 * np.ones((3, 3))
    permutation: tuple[np.ndarray, np.ndarray] = np.ix_(order, order)
    propagation: UlmPoleResidueGroup = UlmPoleResidueGroup(np.array([pole]), residues[permutation][None], 0.5 * h)
    model: UlmModelData = UlmModelData(labels, (), yc[permutation], (propagation,))
    # Independent quadrature for the propagation factor on the sampled orbit.
    nodes: np.ndarray
    weights: np.ndarray
    nodes, weights = np.polynomial.legendre.leggauss(12)
    advance: complex = complex(np.exp(1j * omega * h))
    integral: complex = 0j
    for left, right in ((-h, -0.5 * h), (-0.5 * h, 0.0)):
        t: np.ndarray = 0.5 * (right + left + (right - left) * nodes)
        position: np.ndarray = t / h - 0.5
        lower: np.ndarray = np.floor(position)
        fraction: np.ndarray = position - lower
        sample: np.ndarray = advance ** lower * (1.0 - fraction + fraction * advance)
        integral += complex(0.5 * (right - left) * (weights @ (sample * np.exp(-pole * t))))
    transport: np.ndarray = residues * integral / (1.0 - np.exp(pole * h) / advance)
    terminal_si: np.ndarray = np.linalg.solve(np.block([[phase_eye, transport], [transport, phase_eye]]),
                                              np.block([[yc, -transport @ yc], [-transport @ yc, yc]]))
    terminal_kv: np.ndarray = np.repeat((line.bus_from.Vnom, line.bus_to.Vnom), 3)
    reciprocal_si: np.ndarray = 0.5 * (terminal_si + terminal_si.T)
    terminal_pu: np.ndarray = reciprocal_si * np.outer(terminal_kv, terminal_kv) / grid.Sbase
    source_gains: np.ndarray = np.repeat((0.3, 0.45), 3)
    source_angles: np.ndarray = np.array([14.0, -106.0, 134.0, -23.0, -143.0, 97.0])
    source_phasor: np.ndarray = np.repeat((1.1, 0.82), 3) * np.exp(1j * np.deg2rad(source_angles)) / np.sqrt(2.0)
    voltage: np.ndarray = np.linalg.solve(terminal_pu + np.diag(source_gains), source_gains * source_phasor)
    current: np.ndarray = source_gains * (source_phasor - voltage)

    # Supply physical terminal powers and RMS sine phasors through the normal PF3 boundary.
    geometry: gce.OverheadLineType = gce.create_known_abc_overhead_template(
        name='ULM ABC geometry', z_nabc=phase_eye * (0.01 + 0.03j), ysh_nabc=np.zeros((3, 3), dtype=complex),
        phases=np.arange(1, 4), Vnom=line.bus_from.Vnom, frequency=grid.fBase)
    grid.add_overhead_line(geometry)
    line.apply_template(geometry, grid.Sbase, grid.fBase, gce.Logger())
    generators: list[Generator] = list()
    for end, bus in enumerate((line.bus_from, line.bus_to)):
        get_bus_emt_template(grid, bus)
        generator: Generator = Generator(name=f'ULM Norton source {end}', Snom=grid.Sbase)
        grid.add_generator(bus=bus, api_obj=generator)
        generators.append(generator)
        source: Block = get_balanced_3ph_voltage_source_emt_template(
            vf=grid.var_factory, amplitude_value=float(np.sqrt(2.0) * abs(source_phasor[3 * end])), frequency_hz=grid.fBase,
            phase_a_deg=float(source_angles[3 * end]), source_conductance_value=float(source_gains[3 * end]),
            name=generator.name).block
        set_emt_model(device=generator, model=source, var_factory=grid.var_factory)
    # Scheduling an unchanged amplitude exercises the aligned boundary without
    # changing the independent network orbit. Only native modes force a step.
    source_model: Block = generators[0].emt_model
    amplitude: Var = next(parameter for parameter in source_model.event_dict if parameter.name == 'V_amp')
    source_model.mode_dict[amplitude] = source_model.event_dict.pop(amplitude)
    event_group: EmtEventsGroup = EmtEventsGroup(name='Aligned ULM no-op')
    grid.add_emt_events_group(event_group)
    grid.add_emt_event(EmtEvent(device=generators[0], parameter=amplitude, time=h,
        value=float(np.sqrt(2.0) * abs(source_phasor[0])), group=event_group, force_step_alignment=True))
    empty: np.ndarray = np.zeros(0, dtype=str)
    pf: PowerFlowResults3Ph = PowerFlowResults3Ph(n=6, m=3, n_hvdc=0, n_vsc=0, n_gen=2, n_batt=0, n_sh=0, n_load=0,
        bus_names=np.array([line.bus_from.name, line.bus_to.name]), branch_names=np.array([line.name]),
        hvdc_names=empty, vsc_names=empty, gen_names=np.array([generator.name for generator in generators]),
        batt_names=empty, sh_names=empty, load_names=empty, bus_types=np.array([3, 1]))
    rows: tuple[tuple[np.ndarray, ...], ...] = (
        (pf.voltage_A, pf.Sf_A, pf.St_A, pf.If_A, pf.It_A, pf.Sbus_A, pf.gen_q_A),
        (pf.voltage_B, pf.Sf_B, pf.St_B, pf.If_B, pf.It_B, pf.Sbus_B, pf.gen_q_B),
        (pf.voltage_C, pf.Sf_C, pf.St_C, pf.If_C, pf.It_C, pf.Sbus_C, pf.gen_q_C),
    )
    for phase, (v, sf, st, i_from, i_to, s_bus, q_gen) in enumerate(rows):
        v[:] = voltage[phase::3]
        i_from[0], i_to[0] = current[phase::3]
        s_bus[:] = grid.Sbase / 3.0 * v * current[phase::3].conj()
        sf[0], st[0] = s_bus
        q_gen[:] = s_bus.imag
    pf.F, pf.T = np.array([0]), np.array([1])
    options: EmtOptions = EmtOptions(time_step=h, simulation_time=8 * h, solver_type=solver_type, problem_type=problem_type,
        initialization_method=EmtInitializationMethod.Explicit, integration_method=DynamicIntegrationMethod.DaeTrapezoidal)
    source_keys: tuple[int, ...] = tuple(parameter.uid for parameter in source_block.event_dict)
    problem: EmtProblemDae = build_emt_problem(grid=grid, options=options, pf_results_3ph=pf, ulm_models={line.idtag: model})
    problem.set_events_group(event_group)
    assert problem.get_next_forced_event_time(0.0, h) == h
    assert line.emt_model is source_block
    assert tuple(parameter.uid for parameter in source_block.event_dict) == source_keys
    original_params: np.ndarray = problem.event_params_values.copy()
    with pytest.raises(ValueError, match='EMT problem requires its own boundary updater'):
        resolve_solver_boundary_updater(problem, BoundaryUpdateWrapper(), 0.0)
    np.testing.assert_array_equal(problem.event_params_values, original_params)
    v_refs: tuple[VarPowerFlowReferenceType, ...] = (VarPowerFlowReferenceType.v_A, VarPowerFlowReferenceType.v_B, VarPowerFlowReferenceType.v_C)
    i_refs: tuple[VarPowerFlowReferenceType, ...] = (VarPowerFlowReferenceType.i_A, VarPowerFlowReferenceType.i_B, VarPowerFlowReferenceType.i_C)
    indices: list[int] = list()
    for devices, refs in (((line.bus_from, line.bus_to), v_refs), (generators, i_refs)):
        for device in devices:
            for reference in refs:
                variable: Var | None = device.emt_model.external_mapping.get(reference)
                assert isinstance(variable, Var)
                indices.append(problem.uid2idx_vars[variable.uid])
    orbit: np.ndarray = np.concatenate((voltage, current))
    np.testing.assert_allclose(problem.get_x0()[indices], np.sqrt(2.0) * orbit.imag, atol=1e-9, rtol=0.0)
    # The driver may compose the owned updater with FMU adapters. The empty
    # composition isolates the shared lifecycle from any particular FMU model.
    composite: CompositeEmtBoundaryUpdater = CompositeEmtBoundaryUpdater(problem, list(), list())
    for updater in (problem, problem, composite):
        solver = build_emt_solver(options=options, problem=problem, t0=0.0, t_end=options.simulation_time,
                                  h=h, method=options.integration_method)
        times, trajectory, _, initialized, converged = solver.simulate(boundary_updater=updater)
        assert initialized and converged
        np.testing.assert_allclose(times, np.arange(9) * h, atol=1e-13, rtol=0.0)
        expected: np.ndarray = np.sqrt(2.0) * (np.exp(1j * omega * times[:, None]) * orbit).imag
        np.testing.assert_allclose(trajectory[:, indices], expected, atol=1e-8, rtol=0.0)

    # An exhausted Newton budget must stop at the first rejection, not move
    # the fixed-step history clock to an unaccepted time.
    reject_options: EmtOptions = EmtOptions(time_step=h, simulation_time=8 * h, solver_type=solver_type,
        problem_type=problem_type, initialization_method=EmtInitializationMethod.Explicit,
        integration_method=DynamicIntegrationMethod.DaeTrapezoidal, init_newton_max_iter=0)
    reject_solver = build_emt_solver(options=reject_options, problem=problem, t0=0.0,
        t_end=reject_options.simulation_time, h=h, method=reject_options.integration_method)
    times, trajectory, _, _, converged = reject_solver.simulate(boundary_updater=problem)
    assert not converged
    np.testing.assert_array_equal(times, np.zeros(1))
    np.testing.assert_allclose(trajectory[0, indices], np.sqrt(2.0) * orbit.imag, atol=1e-9, rtol=0.0)
    after_rejection: np.ndarray = problem.event_params_values.copy()
    problem.update(0.0, trajectory[0], after_rejection)
    history_indices: list[int] = [problem.uid2idx_event_params[uid] for uid in source_keys]
    np.testing.assert_array_equal(after_rejection[history_indices], original_params[history_indices])
    if solver_type == EmtSolverTypes.Symbolic:
        stats: dict[str, object] = reject_solver.get_last_runtime_stats()
        assert stats['failed_substeps'] == 1
        assert stats['first_failed_time_s'] == h
    else:
        pass

    # An API-defined event may bypass the editor; reject it without changing
    # the previously active group or the retained history vector.
    forbidden: EmtEventsGroup = EmtEventsGroup(name='Invalid ULM history event')
    grid.add_emt_events_group(forbidden)
    history_parameter: Var = next(parameter for parameter in source_block.event_dict if parameter.name == 'Ih_f_A')
    grid.add_emt_event(EmtEvent(device=line, parameter=history_parameter, time=h, value=2.0, group=forbidden))
    before_group_change: np.ndarray = problem.event_params_values.copy()
    with pytest.raises(ValueError, match='ULM Norton history parameters cannot be targeted by EMT events'):
        problem.set_events_group(forbidden)
    np.testing.assert_array_equal(problem.event_params_values, before_group_change)
    assert problem.get_next_forced_event_time(0.0, h) == h
