# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.problems import rms_problem_template
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_numba_comp import RmsProblemDae as RmsProblemDaeNumba
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae_full_vectorized import RmsProblemDaeFullVec
from VeraGridEngine.Utils.procedural_logic import ResetOnRisingEdgeLogic
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.numerical.adaptive_bdf12 import AdaptiveBdf12Integration
from VeraGridEngine.Simulations.Rms.numerical.adaptive_bdf15 import AdaptiveBdf15Integration
from tests.RMS.test_rms_terminal_power_assembly import build_supported_vectorized_ac_load_case
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.enumerations import DynamicEventTransitionType
from VeraGridEngine.enumerations import DynamicIntegrationMethod
from VeraGridEngine.enumerations import RmsInitializationMethod
import VeraGridEngine.api as gce


def _find_name_in_block(name: str, block: Block) -> Var | None:
    """
    Find one variable by name inside a block hierarchy.

    The real RMS script resolves event targets and plotted outputs by variable
    name. The test uses the same lookup strategy so that it exercises the exact
    runtime parameter path used by the load ramp script instead of relying on a
    synthetic standalone block.

    :param name: Variable name to locate.
    :param block: Root block to inspect.
    :return: Matching variable or ``None``.
    """
    variable: Var

    for variable in block.algebraic_vars + block.state_vars + list(block.event_dict.keys()):
        if name == variable.name:
            return variable
        else:
            pass

    child_block: Block

    for child_block in block.children:
        child_result: Var | None = _find_name_in_block(name=name, block=child_block)
        if child_result is not None:
            return child_result
        else:
            pass

    return None


def _build_real_load_ramp_problem(
        mode_owned: bool = False,
        transition_type: DynamicEventTransitionType = DynamicEventTransitionType.Ramp,
        model_logic: bool = False,
        problem_cls: type = RmsProblemDae,
        logger: Logger | None = None,
        event_time: float = 0.1,
        force_step_alignment: bool = False,
        event_specs: tuple[tuple[DynamicEventTransitionType, float, float, float], ...] | None = None,
) -> tuple[RmsProblemDae, Var, Var]:
    """
    Build the real RMS load-model scenario used by the debugging script.

    The failure was not in a generic symbolic ramp expression alone. It depended
    on how the RMS load template registers ``Pl0`` through ``event_dict`` and on
    how the RMS problem classifies that parameter. The test therefore reproduces
    the actual device-model chain so the classification, compilation and runtime
    evaluation stages are all exercised together.

    :param mode_owned: Declare ``Pl0`` as a retained mode, as importers do for model-written parameters.
    :param transition_type: Transition profile of the user event.
    :param model_logic: Let model procedural logic also write ``Pl0``.
    :param problem_cls: RMS DAE problem implementation under test.
    :param logger: Logger receiving configuration warnings.
    :param event_time: Start time of the user event.
    :param force_step_alignment: Ask the solvers to land a step on the event time.
    :param event_specs: Several user events as (transition, start, end, value), replacing the single one.
    :return: Prepared problem, runtime event parameter and algebraic load output.
    """
    grid: MultiCircuit = gce.MultiCircuit(Sbase=100.0, fbase=50.0)
    bus_slack: Bus = gce.Bus(name="Bus0", Vnom=10.0, is_slack=True)
    bus_load: Bus = gce.Bus(name="Bus1", Vnom=10.0)
    load: Load = gce.Load(P=9.999999, Q=0.999999)
    event_group: RmsEventsGroup = RmsEventsGroup(name="rms_ramp_demo")

    grid.add_bus(bus_slack)
    grid.add_bus(bus_load)
    grid.add_load(bus=bus_load, api_obj=load)
    grid.add_rms_events_group(event_group)

    bus: Bus

    for bus in grid.buses:
        initialize_bus_rms(bus, vf=grid.var_factory)

    load_model: Block = get_load_rms_template(grid.var_factory).block
    set_rms_model(device=load, model=load_model, var_factory=grid.var_factory)

    parameter_pl0: Var | None = _find_name_in_block(name="Pl0", block=load_model)
    output_pl: Var | None = _find_name_in_block(name="Pl", block=load_model)

    if parameter_pl0 is None:
        raise AssertionError("Expected load event parameter 'Pl0' was not found.")
    else:
        pass

    if output_pl is None:
        raise AssertionError("Expected load algebraic output 'Pl' was not found.")
    else:
        pass

    owner: Block = next(block for block in load_model.get_all_blocks() if parameter_pl0 in block.event_dict)
    if mode_owned:
        # A parameter written at solver boundaries is declared as a retained mode.
        owner.mode_dict[parameter_pl0] = owner.event_dict.pop(parameter_pl0)
    else:
        pass
    if model_logic:
        # The rising edge never happens: only the declared write ownership matters. Committing on
        # accepted boundaries makes the reset own its target, as importer-built model events do.
        owner.procedural_logic.append(ResetOnRisingEdgeLogic(
            target_var_name=parameter_pl0.name, target_var_uid=parameter_pl0.uid,
            reset_expr=Const(0.0) > Const(1.0), value_expr=Const(-0.2), name="model reset",
            accepted_boundary_only=True))
    else:
        pass

    event: RmsEvent = RmsEvent(device=load,
                               parameter=parameter_pl0,
                               time=event_time,
                               end_time=0.2,
                               value=-0.06,
                               group=event_group,
                               force_step_alignment=force_step_alignment,
                               transition_type=transition_type)
    if event_specs is None:
        grid.add_rms_event(event)
    else:
        for transition, start, end, value in event_specs:
            grid.add_rms_event(RmsEvent(device=load, parameter=parameter_pl0, time=start, end_time=end, value=value,
                                        group=event_group, transition_type=transition))

    options_pf = gce.PowerFlowOptions(solver_type=gce.SolverType.NR,
                                      retry_with_other_methods=False,
                                      verbose=0,
                                      initialize_with_existing_solution=True,
                                      tolerance=1e-6,
                                      max_iter=25,
                                      control_q=False,
                                      control_taps_modules=True,
                                      control_taps_phase=True,
                                      control_remote_voltage=True,
                                      orthogonalize_controls=True,
                                      apply_temperature_correction=True,
                                      branch_impedance_tolerance_mode=gce.BranchImpedanceMode.Specified,
                                      distributed_slack=False,
                                      ignore_single_node_islands=False,
                                      trust_radius=1.0,
                                      backtracking_parameter=0.05,
                                      use_stored_guess=False,
                                      initialize_angles=False,
                                      generate_report=False)
    pf_results = gce.power_flow(grid, options=options_pf, scn_idx=0)

    options_rms: RmsOptions = RmsOptions(time_step=1.0e-3,
                                         simulation_time=1.0,
                                         tolerance=1.0e-6,
                                         integration_method=DynamicIntegrationMethod.DaeBackEuler,
                                         initialization_method=RmsInitializationMethod.Explicit,
                                         use_init_values=False,
                                         max_iter=1000,
                                         verbose=0)

    problem: RmsProblemDae = problem_cls(grid=grid,
                                         options=options_rms,
                                         pf_results=pf_results,
                                         logger=logger)
    problem.set_events_group(event_group)
    problem.reset_boundary_update_state(0.0)

    return problem, parameter_pl0, output_pl


def _evaluate_runtime_trace(problem: RmsProblemDae,
                            runtime_parameter: Var,
                            time_values: np.ndarray) -> np.ndarray:
    """
    Evaluate one compiled RMS runtime parameter trace.

    The runtime event-parameter function is the canonical source that tells
    whether the solver sees a step or a ramp. The test samples this function at
    explicit times so the expected linear profile can be checked numerically.

    :param problem: Prepared RMS problem.
    :param runtime_parameter: Runtime parameter to inspect.
    :param time_values: Sample times.
    :return: Evaluated runtime trace.
    """
    runtime_index: int = problem.uid2idx_event_params[runtime_parameter.uid]
    trace: np.ndarray = np.zeros(len(time_values), dtype=float)
    sample_index: int = 0

    while sample_index < len(time_values):
        runtime_values: np.ndarray = problem._variable_parameters_values.copy()
        runtime_values = problem.def_event_params_fn(runtime_values, float(time_values[sample_index]))
        trace[sample_index] = float(runtime_values[runtime_index])
        sample_index += 1

    return trace


def _evaluate_algebraic_output_trace(problem: RmsProblemDae,
                                     runtime_parameter: Var,
                                     algebraic_output: Var,
                                     time_values: np.ndarray) -> np.ndarray:
    """
    Evaluate the algebraic load output driven by one runtime ramp parameter.

    The real bug report came from the plotted load power, not only from the raw
    runtime parameter. This helper therefore propagates the sampled runtime value
    into the algebraic equation of the load block so the test confirms that the
    downstream symbolic equation sees the same ramp.

    :param problem: Prepared RMS problem.
    :param runtime_parameter: Runtime parameter to sample.
    :param algebraic_output: Algebraic output depending on the runtime parameter.
    :param time_values: Sample times.
    :return: Evaluated algebraic output trace.
    """
    runtime_index: int = problem.uid2idx_event_params[runtime_parameter.uid]
    output_index: int = problem.get_var_idx(algebraic_output)
    trace: np.ndarray = np.zeros(len(time_values), dtype=float)
    state_vector: np.ndarray = problem.get_x0().copy()
    sample_index: int = 0

    while sample_index < len(time_values):
        runtime_values: np.ndarray = problem._variable_parameters_values.copy()
        runtime_values = problem.def_event_params_fn(runtime_values, float(time_values[sample_index]))
        state_vector[output_index] = float(runtime_values[runtime_index])
        trace[sample_index] = float(state_vector[output_index])
        sample_index += 1

    return trace


def test_rms_load_ramp_event_is_classified_as_continuous() -> None:
    """
    Verify that the real RMS load parameter follows the continuous event path.

    The historical bug came from classifying ``Pl0`` as a discrete parameter
    because its initialization expression referenced the algebraic load output.
    This assertion guards the exact registration state required for a continuous
    ramp to exist at all.

    :return: None.
    """
    problem: RmsProblemDae
    runtime_parameter: Var
    algebraic_output: Var

    problem, runtime_parameter, algebraic_output = _build_real_load_ramp_problem()

    assert runtime_parameter.uid in problem._continuous_event_parameter_uids
    assert runtime_parameter.uid not in problem._discrete_event_parameter_uids
    assert problem.uid2idx_event_params[runtime_parameter.uid] < problem.get_variable_parameter_number()
    assert algebraic_output.uid in problem.uid2idx_vars


def test_rms_load_ramp_runtime_trace_matches_expected_linear_profile() -> None:
    """
    Verify exact runtime samples for the real RMS load ramp event.

    The event starts from the initialized steady-state load power near ``-0.1``
    pu, ramps linearly to ``-0.06`` pu on ``[0.1, 0.2]`` seconds, and then holds
    the final value. Exact sample checks make the test sensitive to regressions
    that would otherwise still satisfy a vague intermediate-value assertion.

    :return: None.
    """
    problem: RmsProblemDae
    runtime_parameter: Var
    algebraic_output: Var
    time_values: np.ndarray = np.array([0.0, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25], dtype=float)
    trace: np.ndarray
    expected_trace: np.ndarray

    problem, runtime_parameter, algebraic_output = _build_real_load_ramp_problem()
    trace = _evaluate_runtime_trace(problem=problem,
                                    runtime_parameter=runtime_parameter,
                                    time_values=time_values)
    expected_trace = np.array([-0.09999999,
                               -0.09999999,
                               -0.0899999925,
                               -0.079999995,
                               -0.0699999975,
                               -0.06,
                               -0.06], dtype=float)

    assert np.allclose(trace, expected_trace, atol=1.0e-9, rtol=0.0)


def test_rms_load_ramp_algebraic_output_matches_runtime_parameter() -> None:
    """
    Verify that the load algebraic output follows the ramped runtime parameter.

    A correct fix must not stop at compiling the runtime parameter alone. The
    consuming algebraic equation ``Pl - Pl0 = 0`` must see the same values so the
    plotted load power uses the continuous ramp rather than a step-latched proxy.

    :return: None.
    """
    problem: RmsProblemDae
    runtime_parameter: Var
    algebraic_output: Var
    time_values: np.ndarray = np.array([0.0, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25], dtype=float)
    runtime_trace: np.ndarray
    output_trace: np.ndarray

    problem, runtime_parameter, algebraic_output = _build_real_load_ramp_problem()
    runtime_trace = _evaluate_runtime_trace(problem=problem,
                                            runtime_parameter=runtime_parameter,
                                            time_values=time_values)
    output_trace = _evaluate_algebraic_output_trace(problem=problem,
                                                    runtime_parameter=runtime_parameter,
                                                    algebraic_output=algebraic_output,
                                                    time_values=time_values)

    assert np.allclose(output_trace, runtime_trace, atol=1.0e-12, rtol=0.0)


# Left out on this two-bus case: RmsProblemDaeVec's Jacobian templates reject a mode parameter on
# the load model, and the native full-vectorized problem rejects the bus without a branch.
RMS_DAE_PROBLEMS: tuple[type, ...] = (RmsProblemDae, RmsProblemDaeFullVec, RmsProblemDaeNumba)


def _runtime_value(problem: RmsProblemDae, runtime_parameter: Var, t: float) -> float:
    """
    Advance the runtime parameters to one time and read one of them.

    :param problem: Prepared RMS problem.
    :param runtime_parameter: Runtime parameter to read.
    :param t: Simulation time.
    :return: Runtime parameter value.
    """
    problem.update_variable_params(t, x_snapshot=problem.get_x0().copy())
    return float(problem._variable_parameters_values[problem.uid2idx_event_params[runtime_parameter.uid]])


@pytest.mark.parametrize("problem_cls", RMS_DAE_PROBLEMS, ids=("dae", "full_vectorized", "dae_numba"))
def test_rms_ramp_event_on_retained_mode_is_applied(problem_cls: type) -> None:
    """
    A user ramp on a retained mode parameter reaches its final value and is reported.

    Mode parameters only change at solver boundaries, so the ramp cannot be
    interpolated; it keeps the established Step fallback with an explicit warning
    instead of being dropped.

    :param problem_cls: RMS DAE problem implementation under test.
    :return: None.
    """
    logger: Logger = Logger()
    problem, runtime_parameter, _ = _build_real_load_ramp_problem(
        mode_owned=True, problem_cls=problem_cls, logger=logger)

    assert runtime_parameter.uid in problem._discrete_event_parameter_uids
    assert _runtime_value(problem, runtime_parameter, 0.0) == pytest.approx(-0.09999999, abs=1e-9)
    assert _runtime_value(problem, runtime_parameter, 0.25) == pytest.approx(-0.06, abs=1e-9)
    assert any("Ramp" in entry.msg and entry.device == runtime_parameter.name for entry in logger.entries)


@pytest.mark.parametrize("problem_cls", RMS_DAE_PROBLEMS, ids=("dae", "full_vectorized", "dae_numba"))
@pytest.mark.parametrize("model_logic", (False, True))
def test_rms_event_on_model_written_parameter_is_reported(problem_cls: type, model_logic: bool) -> None:
    """
    A user event on a parameter that model logic also writes is reported once.

    The model logic is applied after the scheduled events at each boundary, so it
    overrides the user value whenever both act; the user must be told.

    :param problem_cls: RMS DAE problem implementation under test.
    :param model_logic: Whether model procedural logic writes the event parameter.
    :return: None.
    """
    logger: Logger = Logger()
    problem, runtime_parameter, _ = _build_real_load_ramp_problem(
        mode_owned=True, transition_type=DynamicEventTransitionType.Step, model_logic=model_logic,
        problem_cls=problem_cls, logger=logger)

    reports: list[str] = [entry.msg for entry in logger.entries
                          if "procedural logic" in entry.msg and entry.device == runtime_parameter.name]
    assert len(reports) == (1 if model_logic else 0)
    assert _runtime_value(problem, runtime_parameter, 0.25) == pytest.approx(-0.06, abs=1e-9)


@pytest.mark.parametrize("problem_cls", RMS_DAE_PROBLEMS, ids=("dae", "full_vectorized", "dae_numba"))
@pytest.mark.parametrize("transition_type", (DynamicEventTransitionType.Step, DynamicEventTransitionType.Ramp))
def test_rms_aligned_event_on_continuous_parameter_is_a_forced_time(
        problem_cls: type, transition_type: DynamicEventTransitionType) -> None:
    """
    An aligned user event on a continuous parameter is a forced time for every integrator.

    All fixed-step integrators land their local steps on get_next_forced_event_time;
    an aligned event off the step grid must be returned there, not only to BDF1/5.

    :param problem_cls: RMS DAE problem implementation under test.
    :param transition_type: Transition profile of the user event.
    :return: None.
    """
    problem, runtime_parameter, _ = _build_real_load_ramp_problem(
        transition_type=transition_type, problem_cls=problem_cls, event_time=0.1005, force_step_alignment=True)

    assert runtime_parameter.uid in problem._continuous_event_parameter_uids
    assert problem.get_next_forced_event_time(0.1, 0.101) == pytest.approx(0.1005, abs=1e-15)
    assert problem.get_next_forced_event_time(0.1005, 0.101) is None
    assert problem.get_next_forced_event_time(0.0, 0.1) is None


@pytest.mark.parametrize("problem_cls", RMS_DAE_PROBLEMS, ids=("dae", "full_vectorized", "dae_numba"))
def test_rms_aligned_event_on_the_grid_leaves_no_residual_step(problem_cls: type) -> None:
    """
    An aligned event on the step grid is answered as the step target itself.

    Late in a run the grid time t0 + (k + 1) * h and the event time differ by
    a few ulps; answering the event time would add a local step of that size.

    :param problem_cls: RMS DAE problem implementation under test.
    :return: None.
    """
    problem, _, _ = _build_real_load_ramp_problem(
        transition_type=DynamicEventTransitionType.Step, problem_cls=problem_cls, event_time=16.016,
        force_step_alignment=True)
    grid_target: float = 0.0 + float(16015 + 1) * 1.0e-3
    assert grid_target != 16.016

    assert problem.get_next_forced_event_time(16.015, grid_target) == grid_target
    assert problem.get_next_forced_event_time(grid_target, 16.017) is None
    assert problem.get_next_forced_event_time(16.016 - 4.0e-15, 16.017) is None


def test_rms_backward_euler_lands_on_aligned_event_off_the_grid(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Backward Euler splits the macro step at an aligned event that is off its grid.

    Uses the established generator, line and load case so that the simulation
    really initializes and converges.

    :param monkeypatch: Records the times at which the runtime parameters are evaluated.
    :return: None.
    """
    grid, pf_results = build_supported_vectorized_ac_load_case()
    load: Load = grid.loads[0]
    parameter_pl0: Var | None = _find_name_in_block(name="Pl0", block=load.rms_model)
    assert parameter_pl0 is not None
    event_group: RmsEventsGroup = RmsEventsGroup(name="aligned")
    grid.add_rms_events_group(event_group)
    grid.add_rms_event(RmsEvent(device=load, parameter=parameter_pl0, time=0.1005, value=-0.12, group=event_group,
                                force_step_alignment=True, transition_type=DynamicEventTransitionType.Step))
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf_results)
    problem.set_events_group(event_group)
    parameter_index: int = problem.uid2idx_event_params[parameter_pl0.uid]
    evaluated: list[tuple[float, float]] = list()
    update = RmsProblemDae.update_variable_params

    def record(self: RmsProblemDae, t: float, x_snapshot: np.ndarray | None = None,
               scheduled_t: float | None = None) -> None:
        update(self, t, x_snapshot=x_snapshot, scheduled_t=scheduled_t)
        evaluated.append((float(t), float(self._variable_parameters_values[parameter_index])))

    monkeypatch.setattr(RmsProblemDae, "update_variable_params", record)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=0.102, h=0.001, max_iter=25)
    _, values, initialized, converged = solver.simulate()

    assert initialized and converged and np.all(np.isfinite(values))
    assert any(abs(t - 0.1005) <= 1e-12 for t, _ in evaluated)
    # The RMS convention keeps the initialized pre-event value up to and at the event time.
    baseline: float = evaluated[0][1]
    assert baseline != pytest.approx(-0.12, abs=1e-3)
    assert all(value == pytest.approx(baseline, abs=1e-12) for t, value in evaluated if t <= 0.1005 + 1e-12)
    assert all(value == pytest.approx(-0.12, abs=1e-9) for t, value in evaluated if t > 0.1005 + 1e-12)
    assert any(t > 0.1005 + 1e-12 for t, _ in evaluated)



def _build_mode_event_case(event_time: float, force_step_alignment: bool) -> tuple[RmsProblemDae, int]:
    """
    Build the generator, line and load case with Pl0 as a retained mode and one user step on it.

    :param event_time: Event instant.
    :param force_step_alignment: Whether the solvers must land on the event.
    :return: Prepared problem and the runtime index of Pl0.
    """
    grid, pf_results = build_supported_vectorized_ac_load_case()
    load: Load = grid.loads[0]
    parameter_pl0: Var | None = _find_name_in_block(name="Pl0", block=load.rms_model)
    assert parameter_pl0 is not None
    owner: Block = next(block for block in load.rms_model.get_all_blocks() if parameter_pl0 in block.event_dict)
    owner.mode_dict[parameter_pl0] = owner.event_dict.pop(parameter_pl0)
    event_group: RmsEventsGroup = RmsEventsGroup(name="mode")
    grid.add_rms_events_group(event_group)
    grid.add_rms_event(RmsEvent(device=load, parameter=parameter_pl0, time=event_time, value=-0.12, group=event_group,
                                force_step_alignment=force_step_alignment,
                                transition_type=DynamicEventTransitionType.Step))
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf_results)
    problem.set_events_group(event_group)
    assert parameter_pl0.uid in problem._discrete_event_parameter_uids
    return problem, problem.uid2idx_event_params[parameter_pl0.uid]


def _record_parameter_updates(monkeypatch: pytest.MonkeyPatch, parameter_index: int) -> list[tuple[float, float, float]]:
    """
    Record (t, scheduled time, value) of one runtime parameter at every update.

    :param monkeypatch: Pytest monkeypatch fixture.
    :param parameter_index: Runtime parameter index.
    :return: List filled during the simulation.
    """
    evaluated: list[tuple[float, float, float]] = list()
    update = RmsProblemDae.update_variable_params

    def record(self: RmsProblemDae, t: float, x_snapshot: np.ndarray | None = None,
               scheduled_t: float | None = None) -> None:
        update(self, t, x_snapshot=x_snapshot, scheduled_t=scheduled_t)
        accepted: float = float(t) if scheduled_t is None else float(scheduled_t)
        evaluated.append((float(t), accepted, float(self._variable_parameters_values[parameter_index])))

    monkeypatch.setattr(RmsProblemDae, "update_variable_params", record)
    return evaluated


RMS_INTEGRATORS: tuple[type, ...] = (BackEulerImplicitIntegration, AdaptiveBdf12Integration, AdaptiveBdf15Integration)


def _record_newton_parameter(monkeypatch: pytest.MonkeyPatch, integrator_cls: type, problem: RmsProblemDae,
                             parameter_index: int) -> list[tuple[float, float]]:
    """
    Record (end of the step being solved, parameter value) at every Newton solve.

    Backward Euler evaluates the parameters once per step at its end; the BDF
    integrators are recorded inside the solve itself, so a restart evaluation at
    the accepted point (which must see the right limit) is not mistaken for it.

    :param monkeypatch: Pytest monkeypatch fixture.
    :param integrator_cls: RMS integrator under test.
    :param problem: Problem whose parameter is recorded.
    :param parameter_index: Runtime parameter index.
    :return: List filled during the simulation.
    """
    solved: list[tuple[float, float]] = list()
    if integrator_cls is AdaptiveBdf12Integration:
        candidate = AdaptiveBdf12Integration._candidate

        def record_bdf12(self, current, previous, previous_h, step, now, evaluation_time):
            solved.append((float(now + step), float(problem._variable_parameters_values[parameter_index])))
            return candidate(self, current, previous, previous_h, step, now, evaluation_time)

        monkeypatch.setattr(AdaptiveBdf12Integration, "_candidate", record_bdf12)
    elif integrator_cls is AdaptiveBdf15Integration:
        newton = AdaptiveBdf15Integration._newton

        def record_bdf15(self, evaluation_time, prediction, derivative):
            solved.append((float(evaluation_time), float(problem._variable_parameters_values[parameter_index])))
            return newton(self, evaluation_time, prediction, derivative)

        monkeypatch.setattr(AdaptiveBdf15Integration, "_newton", record_bdf15)
    else:
        original = RmsProblemDae.update_with_current_parameters

        def record_be(self: RmsProblemDae, t: float, x: np.ndarray) -> None:
            solved.append((float(t), float(self._variable_parameters_values[parameter_index])))
            original(self, t, x)

        monkeypatch.setattr(RmsProblemDae, "update_with_current_parameters", record_be)
    return solved


@pytest.mark.parametrize("integrator_cls", RMS_INTEGRATORS, ids=("backward_euler", "bdf12", "bdf15"))
@pytest.mark.parametrize("event_time,force_step_alignment", ((0.1005, True), (0.1, False), (0.1005, False)),
                         ids=("aligned_off_grid", "on_grid", "not_aligned_off_grid"))
def test_rms_mode_event_governs_from_the_event_instant(
        monkeypatch: pytest.MonkeyPatch, integrator_cls: type, event_time: float, force_step_alignment: bool) -> None:
    """
    A scheduled mode event acts from the accepted point at or after its instant.

    Every evaluation up to and at t_e (the Newton solve of the step that ends at
    t_e) keeps the pre-event value; an evaluation whose accepted start is at or
    after t_e uses the new one. A non-aligned event inside a step latches at the
    first accepted point after it (sampled, S4).

    :param monkeypatch: Records each parameter update.
    :param integrator_cls: RMS integrator under test.
    :param event_time: Event instant.
    :param force_step_alignment: Whether the solvers must land on the event.
    :return: None.
    """
    problem, parameter_index = _build_mode_event_case(event_time, force_step_alignment)
    baseline: float = float(problem._variable_parameters_values[parameter_index])
    assert baseline != pytest.approx(-0.12, abs=1e-3)
    evaluated = _record_parameter_updates(monkeypatch, parameter_index)
    solved = _record_newton_parameter(monkeypatch, integrator_cls, problem, parameter_index)
    solver = integrator_cls(problem=problem, t0=0.0, t_end=0.103, h=0.001, max_iter=25)

    assert solver.simulate()[3]
    tolerance: float = 1e-12
    assert any(step_end <= event_time + tolerance for step_end, _ in solved)
    assert all(value == pytest.approx(baseline, abs=1e-12) for step_end, value in solved
               if step_end <= event_time + tolerance)
    assert all(value == pytest.approx(-0.12, abs=1e-12) for _, accepted, value in evaluated
               if accepted >= event_time - tolerance)
    assert any(accepted >= event_time - tolerance for _, accepted, _ in evaluated)


@pytest.mark.parametrize("integrator_cls", RMS_INTEGRATORS, ids=("backward_euler", "bdf12", "bdf15"))
def test_rms_mode_event_at_the_end_time_is_never_visible(monkeypatch: pytest.MonkeyPatch, integrator_cls: type) -> None:
    """
    A mode event at t_end is applied at the end and its value never governs a step (S6).

    :param monkeypatch: Records each parameter update.
    :param integrator_cls: RMS integrator under test.
    :return: None.
    """
    problem, parameter_index = _build_mode_event_case(0.103, True)
    baseline: float = float(problem._variable_parameters_values[parameter_index])
    solved = _record_newton_parameter(monkeypatch, integrator_cls, problem, parameter_index)
    solver = integrator_cls(problem=problem, t0=0.0, t_end=0.103, h=0.001, max_iter=25)

    assert solver.simulate()[3]
    assert len(solved) > 0
    assert all(value == pytest.approx(baseline, abs=1e-12) for _, value in solved)


@pytest.mark.parametrize("integrator_cls", (AdaptiveBdf12Integration, AdaptiveBdf15Integration), ids=("bdf12", "bdf15"))
def test_rms_rejected_trial_does_not_consume_a_mode_event(monkeypatch: pytest.MonkeyPatch, integrator_cls: type) -> None:
    """
    A trial rejected after a mode event latched keeps the event for the retry.

    The event is not aligned, so it latches inside the first trial whose accepted
    start is past it; that trial is rejected once.

    :param monkeypatch: Forces one rejection and records each parameter update.
    :param integrator_cls: Adaptive RMS integrator under test.
    :return: None.
    """
    problem, parameter_index = _build_mode_event_case(0.1005, False)
    evaluated = _record_parameter_updates(monkeypatch, parameter_index)
    rejected: list[bool] = [False]
    if integrator_cls is AdaptiveBdf12Integration:
        candidate = AdaptiveBdf12Integration._candidate

        def reject_once(self, current, previous, previous_h, step, now, evaluation_time):
            if not rejected[0] and now >= 0.1005 - 1e-12:
                rejected[0] = True
                return None, float("inf"), 1
            else:
                return candidate(self, current, previous, previous_h, step, now, evaluation_time)

        monkeypatch.setattr(AdaptiveBdf12Integration, "_candidate", reject_once)
    else:
        newton = AdaptiveBdf15Integration._newton

        def reject_once(self, evaluation_time, prediction, derivative):
            if not rejected[0] and self._time >= 0.1005 - 1e-12:
                rejected[0] = True
                return None
            else:
                return newton(self, evaluation_time, prediction, derivative)

        monkeypatch.setattr(AdaptiveBdf15Integration, "_newton", reject_once)
    solver = integrator_cls(problem=problem, t0=0.0, t_end=0.103, h=0.001, max_iter=25)

    assert solver.simulate()[3]
    assert rejected[0]
    assert float(problem._variable_parameters_values[parameter_index]) == pytest.approx(-0.12, abs=1e-12)
    assert all(value == pytest.approx(-0.12, abs=1e-12) for _, accepted, value in evaluated if accepted >= 0.1005 - 1e-12)


MULTI_EVENT_TIMES: tuple[float, ...] = (0.0, 0.1, 0.125, 0.15, 0.175, 0.2, 0.225, 0.25, 0.3)


def _ramp(t: float, start: float, end: float, start_value: float, final_value: float) -> float:
    """
    Linear ramp with the RMS strictly-after convention.

    :param t: Time.
    :param start: Ramp start.
    :param end: Ramp end.
    :param start_value: Value at the start.
    :param final_value: Value from the end on.
    :return: Ramp value.
    """
    if t <= start:
        return start_value
    elif t >= end:
        return final_value
    else:
        return start_value + (t - start) / (end - start) * (final_value - start_value)


@pytest.mark.parametrize("problem_cls", RMS_DAE_PROBLEMS, ids=("dae", "full_vectorized", "dae_numba"))
@pytest.mark.parametrize("history", ("sequential", "overlapping", "simultaneous"))
def test_rms_multi_event_parameter_follows_one_rule(problem_cls: type, history: str) -> None:
    """
    Several user events on one continuous parameter give the same values in every RMS problem.

    A ramp is linear from the value the earlier events give just after its start
    (a step at the same instant counts), whether or not it overlaps a ramp.

    :param problem_cls: RMS DAE problem implementation under test.
    :param history: Event combination.
    :return: None.
    """
    if history == "overlapping":
        specs = ((DynamicEventTransitionType.Ramp, 0.1, 0.2, -0.16), (DynamicEventTransitionType.Ramp, 0.15, 0.25, -0.04))
    elif history == "simultaneous":
        # The step carries an unused end time later than the ramp end: order must not depend on it.
        specs = ((DynamicEventTransitionType.Step, 0.1, 0.3, -0.08), (DynamicEventTransitionType.Ramp, 0.1, 0.2, -0.16))
    else:
        specs = ((DynamicEventTransitionType.Step, 0.1, 0.1, -0.16), (DynamicEventTransitionType.Ramp, 0.15, 0.2, -0.04))
    problem, runtime_parameter, _ = _build_real_load_ramp_problem(problem_cls=problem_cls, event_specs=specs)
    base: float = _runtime_value(problem, runtime_parameter, 0.0)

    sample: float
    for sample in MULTI_EVENT_TIMES:
        if history == "overlapping":
            second_start: float = _ramp(0.15, 0.1, 0.2, base, -0.16)
            expected: float = (_ramp(sample, 0.1, 0.2, base, -0.16) if sample <= 0.15
                               else _ramp(sample, 0.15, 0.25, second_start, -0.04))
        elif history == "simultaneous":
            expected = base if sample <= 0.1 else _ramp(sample, 0.1, 0.2, -0.08, -0.16)
        else:
            first: float = base if sample <= 0.1 else -0.16
            expected = first if sample <= 0.15 else _ramp(sample, 0.15, 0.2, -0.16, -0.04)
        assert _runtime_value(problem, runtime_parameter, sample) == pytest.approx(expected, abs=1e-12), sample


def test_rms_replay_cost_is_polynomial_in_the_number_of_ramps(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Replaying many ramps on one parameter makes one pass per event plus one.

    :param monkeypatch: Counts the replay passes.
    :return: None.
    """
    events: list[RmsEvent] = [RmsEvent(parameter=None, time=0.01 * k, end_time=0.01 * k + 0.05, value=-0.01 * k,
                                       transition_type=DynamicEventTransitionType.Ramp) for k in range(1, 21)]
    calls: list[int] = [0]
    replay = rms_problem_template._replay_rms_event_value

    def count(*args, **kwargs) -> float:
        calls[0] += 1
        return replay(*args, **kwargs)

    monkeypatch.setattr(rms_problem_template, "_replay_rms_event_value", count)
    value: float = rms_problem_template.evaluate_rms_runtime_parameter_value_from_events(-0.1, events, 0.123)

    assert calls[0] == len(events) + 1
    assert value == pytest.approx(rms_problem_template.evaluate_rms_runtime_parameter_value_from_events(
        -0.1, events, 0.123), abs=0.0)


@pytest.mark.parametrize("integrator_cls", RMS_INTEGRATORS, ids=("backward_euler", "bdf12", "bdf15"))
def test_rms_accepted_point_assignment_fires_in_every_integrator(
        monkeypatch: pytest.MonkeyPatch, integrator_cls: type) -> None:
    """
    A model assignment committed at accepted points fires in every RMS integrator.

    A user event raises a trigger mode at 0.05; it acts from the step that
    starts at 0.05, and a rising-edge reset that commits only at accepted
    points, as imported DSL events do, writes Pl0 at the next accepted point.

    :param monkeypatch: Records the accepted points where Pl0 is written.
    :param integrator_cls: RMS integrator under test.
    :return: None.
    """
    grid, pf_results = build_supported_vectorized_ac_load_case()
    load: Load = grid.loads[0]
    parameter_pl0: Var | None = _find_name_in_block(name="Pl0", block=load.rms_model)
    assert parameter_pl0 is not None
    owner: Block = next(block for block in load.rms_model.get_all_blocks() if parameter_pl0 in block.event_dict)
    owner.mode_dict[parameter_pl0] = owner.event_dict.pop(parameter_pl0)
    trigger: Var = grid.var_factory.add_var("trigger")
    owner.mode_dict[trigger] = Const(0.0)
    owner.procedural_logic.append(ResetOnRisingEdgeLogic(
        target_var_name=parameter_pl0.name, target_var_uid=parameter_pl0.uid, reset_expr=trigger > Const(0.5),
        value_expr=Const(-0.12), accepted_boundary_only=True, name="model event"))
    event_group: RmsEventsGroup = RmsEventsGroup(name="chain")
    grid.add_rms_events_group(event_group)
    grid.add_rms_event(RmsEvent(device=load, parameter=trigger, time=0.05, value=1.0, group=event_group,
                                force_step_alignment=True, transition_type=DynamicEventTransitionType.Step))
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=RmsOptions(), pf_results=pf_results)
    problem.set_events_group(event_group)
    parameter_index: int = problem.uid2idx_event_params[parameter_pl0.uid]
    baseline: float = float(problem._variable_parameters_values[parameter_index])
    assert baseline != pytest.approx(-0.12, abs=1e-3)
    committed: list[tuple[float, float]] = list()
    commit = RmsProblemDae.resolve_manufacturer_native_boundary

    def record(self: RmsProblemDae, t: float, x: np.ndarray) -> None:
        commit(self, t, x)
        committed.append((float(t), float(self._variable_parameters_values[parameter_index])))

    monkeypatch.setattr(RmsProblemDae, "resolve_manufacturer_native_boundary", record)
    solver = integrator_cls(problem=problem, t0=0.0, t_end=0.1, h=0.001, max_iter=25)

    assert solver.simulate()[3]
    first_write: float = min(t for t, value in committed if value == pytest.approx(-0.12, abs=1e-12))
    assert 0.05 + 1e-12 < first_write <= 0.051 + 1e-12
    assert all(value == pytest.approx(baseline, abs=1e-12) for t, value in committed if t <= 0.05 + 1e-12)
