# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Static Shunt and ControllableShunt governance of their constant-impedance EMT equivalent.

A shunt set to a constant-impedance equivalent derives its EMT block from its
own per-phase admittance ``y = G + jB`` (B > 0 capacitive) and connection when
the EMT problem is built, like the built-in EMT shunt of PowerFactory ElmShnt.
The Load builder is reused with ``P = G`` and ``Q = -B`` at 1 pu, so B > 0
gives R-C, B < 0 gives R-L and B = 0 gives R. These tests drive the public
workflow: native grid, balanced or three-phase PF, EMT problem, DAE
trapezoidal run and native save/reopen.

NeutralStar is not exercised, for the same four-wire reason as the Load tests.
"""

import zipfile
from pathlib import Path

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import LogEntry, Logger
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Events.emt_events_group import EmtEventsGroup
from VeraGridEngine.Devices.Parents.shunt_parent import ShuntParent
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.Simulations.EMT.emt_options import EmtOptions
from VeraGridEngine.Simulations.EMT.emt_solver_factory import build_emt_solver
from VeraGridEngine.Simulations.EMT.problems.emt_problem_dae import EmtProblemDae, EmtTopologyError
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Templates.Emt.synchronous_machines.thevenin_equivalent_emt_generator_template import (
    get_generator_thevenin_rl_emt_template_with_ref,
)
from VeraGridEngine.enumerations import (
    DynamicIntegrationMethod,
    EmtImpedanceEquivalent,
    EmtInitializationMethod,
    EmtInitializationStatus,
    EmtSolverTypes,
    RlcTopology,
    ShuntConnectionType,
    ShuntControlMode,
    TheveninSourceVoltageMode,
    VarPowerFlowReferenceType,
)
from tests.EMT.test_emt_initialization_workflow import evaluate_algebraic_residual_inf
from tests.EMT.test_load_emt_equivalent import (
    SYSTEM_BASE_MVA,
    FREQUENCY_HZ,
    OMEGA,
    STEP_S,
    HORIZON_S,
    SOLVER_TOLERANCE,
    PHASES,
    branch_admittance,
    analytic_admittance,
    model_component_values,
    solve_power_flow,
    balanced_load_case,
    topology_of,
)

FIXED_MESSAGE: str = "EMT constant-impedance shunt equivalent fixed at initialization from the shunt admittance"
PHASE_MESSAGE: str = "EMT constant-impedance shunt phase element"
CONTROLLED_MESSAGE: str = ("ControllableShunt has no fixed PF admittance in this mode or connection; "
                           "EMT keeps its template model")
CURRENT_KEYS: tuple[VarPowerFlowReferenceType, ...] = (
    VarPowerFlowReferenceType.i_A, VarPowerFlowReferenceType.i_B, VarPowerFlowReferenceType.i_C)
PHASE_G_MW: tuple[float, float, float] = (10.0, 10.0, 10.0)
EQUIVALENTS: tuple[EmtImpedanceEquivalent, EmtImpedanceEquivalent] = (
    EmtImpedanceEquivalent.ConstantZParallel, EmtImpedanceEquivalent.ConstantZSeries)


class ShuntRun:
    """Observed EMT run of one shunt case.

    :ivar times: Simulation time grid in s.
    :ivar currents: Shunt injected ABC currents in pu, one column per phase.
    :ivar phase_voltages: Solved PF ABC bus voltage phasors in pu.
    :ivar pf_results: Power-flow results used by the EMT problem.
    :ivar problem: Assembled EMT problem.
    """
    __slots__ = ("times", "currents", "phase_voltages", "pf_results", "problem")

    def __init__(self, times: np.ndarray, currents: np.ndarray, phase_voltages: np.ndarray,
                 pf_results: object, problem: EmtProblemDae) -> None:
        """
        Store one run.

        :param times: Simulation time grid in s.
        :param currents: Shunt injected ABC currents in pu.
        :param phase_voltages: Solved PF ABC voltage phasors in pu.
        :param pf_results: Power-flow results.
        :param problem: Assembled EMT problem.
        :return: None.
        """
        self.times: np.ndarray = times
        self.currents: np.ndarray = currents
        self.phase_voltages: np.ndarray = phase_voltages
        self.pf_results: object = pf_results
        self.problem: EmtProblemDae = problem


def build_source_grid(three_phase: bool) -> tuple[gce.MultiCircuit, gce.Bus]:
    """Build one slack bus fed by a Thevenin source with a persisted template.

    :param three_phase: Prepare the source for a three-phase PF seed.
    :return: Native grid and its bus.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(name="Shunt EMT equivalent", Sbase=SYSTEM_BASE_MVA,
                                              fbase=FREQUENCY_HZ)
    bus: gce.Bus = grid.add_bus(gce.Bus(name="Bus", Vnom=230.0, is_slack=True))
    generator: gce.Generator = grid.add_generator(bus, gce.Generator(
        name="Source", vset=1.02, Snom=500.0, r1=0.01, x1=0.25, r0=0.01, x0=0.25, r2=0.01, x2=0.25,
        freq=FREQUENCY_HZ))
    mode: TheveninSourceVoltageMode = TheveninSourceVoltageMode.Phase if three_phase else TheveninSourceVoltageMode.Balanced
    source_template: EmtModelTemplate = get_generator_thevenin_rl_emt_template_with_ref(
        grid.var_factory, source_voltage_mode=mode)
    grid.add_emt_model(source_template)
    generator.emt_template = source_template
    return grid, bus


def build_shunt_case(phase_g_mw: tuple[float, float, float], phase_b_mvar: tuple[float, float, float],
                     connection: ShuntConnectionType, equivalent: EmtImpedanceEquivalent,
                     three_phase: bool) -> gce.MultiCircuit:
    """Build one source bus feeding one static Shunt with explicit phase admittances.

    :param phase_g_mw: Conductance of phases A, B and C in MW at 1 pu.
    :param phase_b_mvar: Susceptance of phases A, B and C in MVAr at 1 pu (positive capacitive).
    :param connection: Shunt connection.
    :param equivalent: Shunt EMT equivalent selection.
    :param three_phase: Prepare the source for a three-phase PF seed.
    :return: Native grid.
    """
    grid: gce.MultiCircuit
    bus: gce.Bus
    grid, bus = build_source_grid(three_phase)
    shunt: gce.Shunt = grid.add_shunt(bus, gce.Shunt(
        name="Shunt", G=sum(phase_g_mw), B=sum(phase_b_mvar),
        G1=phase_g_mw[0], G2=phase_g_mw[1], G3=phase_g_mw[2],
        B1=phase_b_mvar[0], B2=phase_b_mvar[1], B3=phase_b_mvar[2]))
    shunt.conn = connection
    shunt.emt_equivalent = equivalent
    return grid


def build_problem(grid: gce.MultiCircuit, three_phase: bool) -> tuple[EmtProblemDae, np.ndarray, object, EmtOptions]:
    """Solve the PF and build the explicitly initialized EMT problem.

    :param grid: Native grid.
    :param three_phase: Use the three-phase PF seed.
    :return: Problem, PF ABC voltage phasors, PF results and EMT options.
    """
    results: object
    phase_voltages: np.ndarray
    results, phase_voltages = solve_power_flow(grid, three_phase)
    options: EmtOptions = EmtOptions(
        time_step=STEP_S, simulation_time=HORIZON_S, tolerance=SOLVER_TOLERANCE,
        solver_type=EmtSolverTypes.StructuralCompiled,
        integration_method=DynamicIntegrationMethod.DaeTrapezoidal,
        initialization_method=EmtInitializationMethod.Explicit, verbose=0)
    problem: EmtProblemDae
    if three_phase:
        problem = EmtProblemDae(grid=grid, options=options, pf_results_3ph=results, logger=Logger())
    else:
        problem = EmtProblemDae(grid=grid, options=options, pf_results=results, logger=Logger())
    return problem, phase_voltages, results, options


def run_shunt_case(grid: gce.MultiCircuit, shunt: ShuntParent, three_phase: bool) -> ShuntRun:
    """Solve PF, build and initialize EMT, require a periodic start and integrate one cycle.

    :param grid: Native grid.
    :param shunt: Shunt under test.
    :param three_phase: Use the three-phase PF seed.
    :return: Observed run.
    """
    problem: EmtProblemDae
    phase_voltages: np.ndarray
    results: object
    options: EmtOptions
    problem, phase_voltages, results, options = build_problem(grid, three_phase)
    assert problem.initialization_report is not None
    assert problem.initialization_report.status == EmtInitializationStatus.RESOLVED
    # The equivalent and the source seed agree: no algebraic correction at t=0.
    assert evaluate_algebraic_residual_inf(problem) < SOLVER_TOLERANCE
    shunt_model: Block = problem.get_device_emt_model(shunt)
    current_indices: list[int] = list(problem.get_var_idx(shunt_model.external_mapping[key])
                                      for key in CURRENT_KEYS)
    problem.set_events_group(emt_events_group=EmtEventsGroup())
    solver = build_emt_solver(options=options, problem=problem, t0=0.0, t_end=HORIZON_S, h=STEP_S,
                              method=DynamicIntegrationMethod.DaeTrapezoidal)
    times: np.ndarray
    values: np.ndarray
    derivatives: np.ndarray
    initialized: bool
    converged: bool
    times, values, derivatives, initialized, converged = solver.simulate(boundary_updater=problem)
    assert initialized and converged and np.all(np.isfinite(values))
    return ShuntRun(times=times, currents=values[:, current_indices], phase_voltages=phase_voltages,
                    pf_results=results, problem=problem)


def phase_admittances_pu(phase_g_mw: tuple[float, float, float],
                         phase_b_mvar: tuple[float, float, float]) -> np.ndarray:
    """Return the per-phase admittances on the system base.

    :param phase_g_mw: Conductances in MW at 1 pu.
    :param phase_b_mvar: Susceptances in MVAr at 1 pu.
    :return: Complex admittances of phases A, B and C in pu.
    """
    return (np.array(phase_g_mw) + 1j * np.array(phase_b_mvar)) / SYSTEM_BASE_MVA


def floating_neutral(phase_voltages: np.ndarray, admittances: np.ndarray) -> complex:
    """Return the star point of three linear admittances (KCL at the floating neutral).

    :param phase_voltages: ABC terminal phasors in pu.
    :param admittances: Branch admittances in pu.
    :return: Neutral phasor in pu.
    """
    return complex(np.sum(admittances * phase_voltages) / np.sum(admittances))


def expected_consumption(phase_voltages: np.ndarray, admittances: np.ndarray,
                         connection: ShuntConnectionType) -> np.ndarray:
    """Return the analytic 60 Hz ABC consumption currents on the EMT current base.

    The EMT phase current base is one third of the per-phase PF base, hence
    ``I = 3 y V_branch`` (the Load convention ``I = 3 conj(S)/conj(V)`` with
    ``S = conj(y) |V|^2``). Delta branches ``A->AB``, ``B->BC``, ``C->CA``
    carry one third of the admittance of their first phase, as the
    three-phase PF delta stamp, so ``y`` is the power at 1 pu phase voltage.

    :param phase_voltages: PF ABC voltage phasors in pu.
    :param admittances: Branch admittances in pu.
    :param connection: Shunt connection.
    :return: Consumption current phasors of phases A, B and C in pu.
    """
    if connection == ShuntConnectionType.Delta:
        branch_currents: np.ndarray = admittances * (phase_voltages - np.roll(phase_voltages, -1))
        consumption: np.ndarray = branch_currents - np.roll(branch_currents, 1)
    elif connection == ShuntConnectionType.FloatingStar:
        consumption = 3.0 * admittances * (phase_voltages - floating_neutral(phase_voltages, admittances))
    else:
        consumption = 3.0 * admittances * phase_voltages
    return consumption


def assert_steady_currents(run: ShuntRun, consumption: np.ndarray) -> None:
    """Require the analytic sinusoidal currents from t=0 over one cycle.

    :param run: Observed run.
    :param consumption: Expected consumption phasors of phases A, B and C.
    :return: None.
    """
    expected_currents: np.ndarray = np.sqrt(2.0) * np.imag(
        -consumption[None, :] * np.exp(1j * OMEGA * run.times[:, None]))
    peak: float = float(np.max(np.abs(expected_currents)))
    np.testing.assert_allclose(run.currents[0], expected_currents[0], rtol=0.0, atol=1.0e-6 * peak)
    assert float(np.max(np.abs(run.currents - expected_currents))) < 2.0e-3 * peak


def assert_logged_elements(run: ShuntRun, shunt: ShuntParent, kinds: tuple[str, str, str]) -> None:
    """Require the fixed-at-initialization entry once and one element entry per phase.

    :param run: Observed run.
    :param shunt: Shunt under test.
    :param kinds: Expected element kind of phases A, B and C.
    :return: None.
    """
    fixed_count: int = 0
    entry: LogEntry
    for entry in run.problem.logger.entries:
        if entry.msg == FIXED_MESSAGE and entry.device == shunt.name:
            fixed_count += 1
            assert entry.value == shunt.emt_equivalent.name
        else:
            pass
    assert fixed_count == 1
    index: int
    for index in range(3):
        assert any(entry.msg == PHASE_MESSAGE and entry.device == shunt.name
                   and entry.device_property == f"phase {PHASES[index]}" and entry.value == kinds[index]
                   for entry in run.problem.logger.entries)


@pytest.mark.parametrize("phase_b,kind", ((5.0, "R-C"), (-5.0, "R-L"), (0.0, "R")))
@pytest.mark.parametrize("connection", (ShuntConnectionType.GroundedStar, ShuntConnectionType.FloatingStar,
                                        ShuntConnectionType.Delta))
@pytest.mark.parametrize("equivalent", EQUIVALENTS)
def test_shunt_governs_constant_impedance_emt_equivalent(phase_b: float, kind: str,
                                                         connection: ShuntConnectionType,
                                                         equivalent: EmtImpedanceEquivalent) -> None:
    """Check the B sign rule, the 60/120 Hz admittance and the periodic three-phase start.

    :param phase_b: Susceptance of every phase in MVAr at 1 pu.
    :param kind: Expected equivalent per the B sign rule.
    :param connection: Shunt connection.
    :param equivalent: Series or parallel equivalent.
    :return: None.
    """
    phase_b_mvar: tuple[float, float, float] = (phase_b, phase_b, phase_b)
    grid: gce.MultiCircuit = build_shunt_case(PHASE_G_MW, phase_b_mvar, connection, equivalent, three_phase=True)
    shunt: gce.Shunt = grid.shunts[0]
    assert shunt.emt_template is None
    run: ShuntRun = run_shunt_case(grid, shunt, three_phase=True)
    topology: RlcTopology = topology_of(equivalent)
    assert_logged_elements(run, shunt, (kind, kind, kind))

    # Runtime components reproduce y at 60 Hz independently of the PF voltage
    # and keep their own topology at 120 Hz, where series and parallel differ.
    admittance: complex = complex(PHASE_G_MW[0], phase_b) / SYSTEM_BASE_MVA
    power: complex = admittance.conjugate()
    # Nominal squared branch voltage: phase voltage for a star, line voltage for a delta.
    voltage_squared: float = 3.0 if connection == ShuntConnectionType.Delta else 1.0
    label: str
    for label in (("AB", "BC", "CA") if connection == ShuntConnectionType.Delta else PHASES):
        resistance: float
        inductance: float | None
        capacitance: float | None
        resistance, inductance, capacitance = model_component_values(run.problem,
                                                                   run.problem.get_device_emt_model(shunt),
                                                                   label)
        assert (inductance is not None, capacitance is not None) == (phase_b < 0.0, phase_b > 0.0)
        harmonic: float
        for harmonic in (1.0, 2.0):
            modeled: complex = branch_admittance(resistance, inductance, capacitance, topology, harmonic * OMEGA)
            expected: complex = analytic_admittance(voltage_squared, power, topology, harmonic)
            assert abs(modeled - expected) <= 1.0e-6 * abs(expected)
        assert abs(branch_admittance(resistance, inductance, capacitance, topology, OMEGA)
                   - 3.0 * admittance / voltage_squared) <= 1.0e-6 * abs(admittance)
        other: RlcTopology = RlcTopology.Parallel if topology == RlcTopology.Series else RlcTopology.Series
        at_120: complex = analytic_admittance(voltage_squared, power, topology, 2.0)
        other_at_120: complex = analytic_admittance(voltage_squared, power, other, 2.0)
        if phase_b == 0.0:
            assert abs(at_120 - other_at_120) <= 1.0e-12 * abs(at_120)
        else:
            assert abs(at_120 - other_at_120) > 0.05 * abs(at_120)

    admittances: np.ndarray = phase_admittances_pu(PHASE_G_MW, phase_b_mvar)
    assert_steady_currents(run, expected_consumption(run.phase_voltages, admittances, connection))


@pytest.mark.parametrize("connection", (ShuntConnectionType.FloatingStar, ShuntConnectionType.NeutralStar))
@pytest.mark.parametrize("equivalent", EQUIVALENTS)
def test_floating_star_mixed_sign_starts_from_pf3_shunt_neutral(equivalent: EmtImpedanceEquivalent,
                                                                connection: ShuntConnectionType) -> None:
    """Give each phase its own element and start a floating star at the PF3 shunt neutral.

    Phase A has B>0 (R-C), phase B B<0 (R-L) and phase C B=0 (R). A NeutralStar
    without a neutral conductor is stamped by PF3 as the same floating star.

    :param equivalent: Series or parallel equivalent.
    :param connection: FloatingStar, or NeutralStar without neutral conductor.
    :return: None.
    """
    phase_b_mvar: tuple[float, float, float] = (15.0, -15.0, 0.0)
    grid: gce.MultiCircuit = build_shunt_case(PHASE_G_MW, phase_b_mvar, connection, equivalent, three_phase=True)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.phN = False
    run: ShuntRun = run_shunt_case(grid, shunt, three_phase=True)
    assert_logged_elements(run, shunt, ("R-C", "R-L", "R"))
    admittances: np.ndarray = phase_admittances_pu(PHASE_G_MW, phase_b_mvar)
    # The neutral the equivalent starts from is the one PF3 publishes.
    neutral: complex = floating_neutral(run.phase_voltages, admittances)
    assert abs(complex(run.pf_results.shunt_Vn[0]) - neutral) < 1.0e-9
    assert abs(neutral - complex(np.mean(run.phase_voltages))) > 0.05
    assert_steady_currents(run, expected_consumption(run.phase_voltages, admittances,
                                                     ShuntConnectionType.FloatingStar))
    assert float(np.max(np.abs(np.sum(run.currents, axis=1)))) < SOLVER_TOLERANCE


def test_discrete_controllable_shunt_uses_power_flow_step() -> None:
    """Size a discrete ControllableShunt at the cumulative step admittance the PF uses.

    :return: None.
    """
    grid: gce.MultiCircuit
    bus: gce.Bus
    grid, bus = build_source_grid(three_phase=True)
    shunt: gce.ControllableShunt = grid.add_controllable_shunt(bus, gce.ControllableShunt(
        name="Bank", number_of_steps=3, step=2, g_per_step=5.0, b_per_step=10.0,
        control_mode=ShuntControlMode.Discrete, vset=1.02, vmin=0.5, vmax=1.5))
    shunt.emt_equivalent = EmtImpedanceEquivalent.ConstantZSeries
    run: ShuntRun = run_shunt_case(grid, shunt, three_phase=True)
    assert int(shunt.get_step_at(None, scn_idx=0)) == 2
    assert_logged_elements(run, shunt, ("R-C", "R-C", "R-C"))
    assert not any(entry.msg == CONTROLLED_MESSAGE for entry in run.problem.logger.entries)
    # Step 2 switches the first two 5 MW + 10 MVAr blocks on, split over three phases.
    admittances: np.ndarray = np.full(3, complex(10.0, 20.0) / (3.0 * SYSTEM_BASE_MVA))
    label: str
    for label in PHASES:
        resistance: float
        inductance: float | None
        capacitance: float | None
        resistance, inductance, capacitance = model_component_values(run.problem,
                                                                   run.problem.get_device_emt_model(shunt),
                                                                   label)
        modeled: complex = branch_admittance(resistance, inductance, capacitance, RlcTopology.Series, OMEGA)
        assert abs(modeled - 3.0 * admittances[0]) <= 1.0e-6 * abs(admittances[0])
    assert_steady_currents(run, expected_consumption(run.phase_voltages, admittances,
                                                     ShuntConnectionType.GroundedStar))


@pytest.mark.parametrize("mode", (ShuntControlMode.Continuous, ShuntControlMode.QVDroop))
def test_pf_controlled_shunt_keeps_template_path(mode: ShuntControlMode) -> None:
    """Keep the previous template path when the PF controller sets the admittance.

    The PF stamps only part of the static admittance for these modes, so no
    fixed equivalent exists: the build matches the Template selection and warns.

    :param mode: PF-controlled mode.
    :return: None.
    """
    initial_states: list[np.ndarray] = list()
    equivalent: EmtImpedanceEquivalent
    for equivalent in (EmtImpedanceEquivalent.Template, EmtImpedanceEquivalent.ConstantZSeries):
        grid: gce.MultiCircuit
        bus: gce.Bus
        grid, bus = build_source_grid(three_phase=False)
        shunt: gce.ControllableShunt = grid.add_controllable_shunt(bus, gce.ControllableShunt(
            name="Svc", G=30.0, B=-15.0, control_mode=mode, qdroop=10.0))
        shunt.emt_equivalent = equivalent
        model: Block = shunt.emt_model
        problem: EmtProblemDae
        problem, _, _, _ = build_problem(grid, three_phase=False)
        assert shunt.emt_model is model and model.empty()
        assert not any(entry.msg in (FIXED_MESSAGE, PHASE_MESSAGE) for entry in problem.logger.entries)
        warned: bool = any(entry.msg == CONTROLLED_MESSAGE and entry.device == shunt.name
                           and entry.value == mode.value for entry in problem.logger.entries)
        assert warned == (equivalent != EmtImpedanceEquivalent.Template)
        initial_states.append(problem.get_x0())
    np.testing.assert_allclose(initial_states[1], initial_states[0], rtol=0.0, atol=0.0)


@pytest.mark.parametrize("connection", (ShuntConnectionType.GroundedStar, ShuntConnectionType.Delta))
def test_controllable_shunt_follows_pf3_stamp_with_disabled_phase(connection: ShuntConnectionType) -> None:
    """Stamp a non-locked ControllableShunt on all phases, as the PF3 compiler does.

    PF3 splits the scalar admittance over the three phases whatever the phase
    flags and stamps a delta as an equal floating star; the equivalent and the
    source seed must reproduce that stamp to start periodically.

    :param connection: Static connection of the shunt.
    :return: None.
    """
    grid: gce.MultiCircuit
    bus: gce.Bus
    grid, bus = build_source_grid(three_phase=True)
    shunt: gce.ControllableShunt = grid.add_controllable_shunt(bus, gce.ControllableShunt(
        name="Bank", G=30.0, B=15.0, control_mode=ShuntControlMode.ReactivePower))
    shunt.conn = connection
    shunt.phB = False
    shunt.emt_equivalent = EmtImpedanceEquivalent.ConstantZParallel
    run: ShuntRun = run_shunt_case(grid, shunt, three_phase=True)
    assert_logged_elements(run, shunt, ("R-C", "R-C", "R-C"))
    admittances: np.ndarray = np.full(3, complex(30.0, 15.0) / (3.0 * SYSTEM_BASE_MVA))
    stamped: ShuntConnectionType = (ShuntConnectionType.GroundedStar
                                    if connection == ShuntConnectionType.GroundedStar
                                    else ShuntConnectionType.FloatingStar)
    assert_steady_currents(run, expected_consumption(run.phase_voltages, admittances, stamped))


def test_kw_shunt_matches_mw_shunt() -> None:
    """Convert kW/kvar admittances like the power flow before sizing the equivalent.

    A locked ControllableShunt is used because its three-phase PF stamp applies
    ``use_kw``; the fixed Shunt three-phase stamp does not (existing PF3 limit).

    :return: None.
    """
    runs: list[ShuntRun] = list()
    use_kw: bool
    for use_kw in (False, True):
        scale: float = 1000.0 if use_kw else 1.0
        grid: gce.MultiCircuit
        bus: gce.Bus
        grid, bus = build_source_grid(three_phase=True)
        shunt: gce.ControllableShunt = grid.add_controllable_shunt(bus, gce.ControllableShunt(
            name="Bank", G=30.0 * scale, B=15.0 * scale, control_mode=ShuntControlMode.Locked))
        shunt.use_kw = use_kw
        shunt.emt_equivalent = EmtImpedanceEquivalent.ConstantZParallel
        runs.append(run_shunt_case(grid, shunt, three_phase=True))
    admittances: np.ndarray = np.full(3, complex(30.0, 15.0) / (3.0 * SYSTEM_BASE_MVA))
    run: ShuntRun
    for run in runs:
        assert_steady_currents(run, expected_consumption(run.phase_voltages, admittances,
                                                         ShuntConnectionType.GroundedStar))
    np.testing.assert_allclose(runs[1].currents, runs[0].currents, rtol=0.0, atol=1.0e-10)


def test_delta_shunt_with_one_phase_is_rejected() -> None:
    """Reject an invalid delta shunt without initializing EMT at a different demand.

    :return: None.
    """
    grid: gce.MultiCircuit = build_shunt_case(PHASE_G_MW, (5.0, 5.0, 5.0), ShuntConnectionType.Delta,
                                              EmtImpedanceEquivalent.ConstantZSeries, three_phase=False)
    shunt: gce.Shunt = grid.shunts[0]
    shunt.phB = False
    shunt.phC = False
    with pytest.raises(EmtTopologyError) as error:
        build_problem(grid, three_phase=False)
    assert str(error.value) == (
        f"EMT constant-impedance delta shunt '{shunt.name}' requires at least two active phases; found 1."
    )
    assert shunt.emt_model.empty()


def test_template_default_leaves_shunt_model_untouched() -> None:
    """Keep the Template default: no derived model and no equivalent log entries.

    :return: None.
    """
    assert gce.Shunt().emt_equivalent == EmtImpedanceEquivalent.Template
    assert gce.ControllableShunt().emt_equivalent == EmtImpedanceEquivalent.Template
    grid: gce.MultiCircuit = build_shunt_case(PHASE_G_MW, (5.0, 5.0, 5.0), ShuntConnectionType.GroundedStar,
                                              EmtImpedanceEquivalent.Template, three_phase=False)
    shunt: gce.Shunt = grid.shunts[0]
    model: Block = shunt.emt_model
    problem: EmtProblemDae
    problem, _, _, _ = build_problem(grid, three_phase=False)
    assert shunt.emt_model is model and model.empty()
    assert not any(entry.msg in (FIXED_MESSAGE, PHASE_MESSAGE) for entry in problem.logger.entries)


def test_saved_after_run_keeps_only_selection_and_opens_load_values(tmp_path: Path) -> None:
    """Persist only the selections, with the value strings files saved before the rename use.

    :param tmp_path: Native archive directory.
    :return: None.
    """
    original: gce.MultiCircuit = build_shunt_case(PHASE_G_MW, (5.0, 5.0, 5.0), ShuntConnectionType.GroundedStar,
                                                  EmtImpedanceEquivalent.ConstantZSeries, three_phase=True)
    first: ShuntRun = run_shunt_case(original, original.shunts[0], three_phase=True)
    assert not first.problem.get_device_emt_model(original.shunts[0]).empty()
    assert original.shunts[0].emt_model.empty()
    path: Path = tmp_path / "shunt-emt-equivalent.veragrid"
    assert not FileSave(circuit=original, file_name=str(path)).save().has_errors()
    # A Load file keeps the value strings persisted before the enum was shared.
    load_path: Path = tmp_path / "load-emt-equivalent.veragrid"
    load_grid: gce.MultiCircuit = balanced_load_case(25.0, ShuntConnectionType.GroundedStar,
                                                     EmtImpedanceEquivalent.ConstantZParallel)
    assert not FileSave(circuit=load_grid, file_name=str(load_path)).save().has_errors()
    archive: zipfile.ZipFile
    stored: bytes = b""
    archive_path: Path
    for archive_path in (path, load_path):
        with zipfile.ZipFile(archive_path) as archive:
            member: str
            for member in archive.namelist():
                content: bytes = archive.read(member)
                assert b"constant_z_emt" not in content, member
                stored += content
    assert b"Constant Z series" in stored and b"Constant Z parallel" in stored
    loaded_load_grid: gce.MultiCircuit | None = FileOpen(str(load_path)).open()
    assert loaded_load_grid is not None
    assert loaded_load_grid.loads[0].emt_equivalent == EmtImpedanceEquivalent.ConstantZParallel
    loaded: gce.MultiCircuit | None = FileOpen(str(path)).open()
    assert loaded is not None
    assert loaded.shunts[0].emt_equivalent == EmtImpedanceEquivalent.ConstantZSeries
    assert loaded.shunts[0].emt_template is None
    assert loaded.shunts[0].emt_model.empty()
    second: ShuntRun = run_shunt_case(loaded, loaded.shunts[0], three_phase=True)
    np.testing.assert_allclose(second.times, first.times, rtol=0.0, atol=1.0e-15)
    np.testing.assert_allclose(second.currents, first.currents, rtol=0.0, atol=1.0e-10)
