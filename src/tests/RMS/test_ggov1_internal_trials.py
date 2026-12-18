# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Adaptive integration checks for trial-dependent governor samples."""
import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.Simulations.Rms.numerical.adaptive_bdf12 import AdaptiveBdf12Integration
from VeraGridEngine.Simulations.Rms.numerical.adaptive_bdf15 import AdaptiveBdf15Integration
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_template import RmsProblemTemplate
from VeraGridEngine.Simulations.Rms.rms_problem_factory import build_rms_problem
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Templates.Rms.buses.bus_rms_template import initialize_bus_rms
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Templates.Rms.common.voltage_source_template import build_thevenin_voltage_source
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.Symbolic.templates_common_functions import set_rms_model
from VeraGridEngine.Utils.procedural_logic import BlockProceduralLogicUpdater, ProceduralExpressionMode, sampled_value
from VeraGridEngine.enumerations import RmsInitializationMethod, RmsProblemTypes
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case, fuel_governor_record
from tests.RMS.test_native_tracked_fuel_governor import TrialRuntimeProblem


class InternalTrialProblem(RmsProblemTemplate):
    """Minimal solver problem retaining the real procedural boundary updater."""

    def __init__(self) -> None:
        """Create a sampled command and trial interval.

        :return: None.
        """
        vf: VarFactory = VarFactory()
        control: ControlRealization = ControlRealization(vf, 'trial')
        selected: Var = vf.add_var('Selected')
        control.block.state_vars.append(selected)
        previous: Var = vf.add_var('Previous')
        interval: Var = vf.add_var('Interval')
        control.block.mode_dict[previous] = Const(0.)
        control.block.mode_dict[interval] = Const(0.)
        target: Var = vf.add_var('glob_time')
        accepted: Var = vf.add_var('time')
        control.block.procedural_logic.append(sampled_value(previous, selected, trial_dependent=True))
        control.block.procedural_logic.append(sampled_value(interval, target - accepted, trial_dependent=True))
        runtime: TrialRuntimeProblem = TrialRuntimeProblem(control.block, target)
        self._variable_parameters_values: np.ndarray = np.zeros(2)
        self._procedural_logic_updater: BlockProceduralLogicUpdater = BlockProceduralLogicUpdater(
            runtime, control.block.procedural_logic, expression_mode=ProceduralExpressionMode.Compiled)

    def update_variable_params(self, t: float, x_snapshot: np.ndarray | None = None,
                               scheduled_t: float | None = None) -> None:
        """Leave unrelated scheduled parameters unchanged.

        :param t: Target time.
        :param x_snapshot: Previous continuous state.
        :param scheduled_t: Scheduled-event clock.
        :return: None.
        """
        pass

    def update(self, t: float, x: np.ndarray, params: np.ndarray) -> None:
        """Update trial samples using the actual boundary dispatcher.

        :param t: Trial target.
        :param x: Previous state.
        :param params: Mutable runtime parameters.
        :return: None.
        """
        self._procedural_logic_updater.update(t, x, params)


class RecordingBdf12(AdaptiveBdf12Integration):
    """Replace numerical solves with deterministic values while recording trial inputs."""

    def __init__(self, problem: InternalTrialProblem) -> None:
        """Initialize the portions of the integrator used by the candidate routine.

        :param problem: Problem carrying the sampled command.
        :return: None.
        """
        self.problem: InternalTrialProblem = problem
        self._history_work: np.ndarray = np.zeros(1)
        self.samples: list[np.ndarray] = list()
        self.trial_times: list[float] = list()

    def _solve(self, alpha: float, beta: np.ndarray, predictor: np.ndarray,
               target_time: float = 0.) -> np.ndarray:
        """Record one first-order trial and return a changed state.

        :param alpha: Derivative coefficient.
        :param beta: History contribution.
        :param predictor: Trial starting state.
        :param target_time: Trial target time.
        :return: Deterministic trial state.
        """
        self.samples.append(self.problem.variable_parameters_values.copy())
        self.trial_times.append(target_time)
        return predictor + .1

    def _bdf2_step(self, current: np.ndarray, previous: np.ndarray,
                   previous_h: float, step: float, target_time: float = 0.) -> np.ndarray:
        """Record one second-order trial and return a changed state.

        :param current: Current state.
        :param previous: Previous state.
        :param previous_h: Previous interval.
        :param step: Trial interval.
        :param target_time: Trial target time.
        :return: Deterministic trial state.
        """
        self.samples.append(self.problem.variable_parameters_values.copy())
        self.trial_times.append(target_time)
        return current + .1

    def _error_norm(self, a: np.ndarray, b: np.ndarray) -> float:
        """Accept the deterministic comparison.

        :param a: First result.
        :param b: Second result.
        :return: Zero error.
        """
        return 0.


@pytest.mark.parametrize('second_order', (False, True))
def test_internal_half_trial_uses_its_own_previous_sample(second_order: bool) -> None:
    """Half-step estimation samples the midpoint and restores full-step modes when needed.

    :param second_order: Use BDF2 rather than the BDF1 startup step.
    :return: None.
    """
    problem: InternalTrialProblem = InternalTrialProblem()
    solver: RecordingBdf12 = RecordingBdf12(problem)
    current: np.ndarray = np.asarray([.6])
    problem._procedural_logic_updater.get_next_forced_event_time(1., 1.1)
    problem.update(1.1, current, problem.variable_parameters_values)
    previous: np.ndarray | None = np.asarray([.5]) if second_order else None
    previous_h: float | None = .1 if second_order else None
    result: np.ndarray | None
    error: float
    order: int
    result, error, order = solver._candidate(current, previous, previous_h, .1, 1., 1.1)
    assert result is not None
    np.testing.assert_allclose(solver.trial_times, [1.1, 1.05, 1.1])
    np.testing.assert_allclose(solver.samples[0], [.6, .1])
    np.testing.assert_allclose(solver.samples[1], [.6, .05])
    np.testing.assert_allclose(solver.samples[2], [.7, .05])
    np.testing.assert_allclose(problem.variable_parameters_values, [.6, .1] if second_order else [.7, .05])


@pytest.mark.parametrize('enabled', (False, True))
@pytest.mark.parametrize('solver_type', (BackEulerImplicitIntegration, AdaptiveBdf12Integration, AdaptiveBdf15Integration))
@pytest.mark.parametrize('problem_type', (RmsProblemTypes.PowerBalance, RmsProblemTypes.PowerBalanceVectorized,
                                         RmsProblemTypes.PowerBalanceFullVectorized))
def test_imported_acceleration_governor_runs_connected_rms(enabled: bool, solver_type: type,
                                                            problem_type: RmsProblemTypes) -> None:
    """Import a machine and run its enabled acceleration limiter on a solved network.

    :param enabled: Enable the acceleration limiter.
    :param solver_type: RMS integration method.
    :param problem_type: RMS power-balance formulation.
    :return: None.
    """
    source: PsseCircuit = make_raw_case()
    tokens: list[str] = fuel_governor_record('GGOV1').split()
    tokens[3 + 27] = '10' if enabled else '0'
    tokens[3 + 28] = '.1'
    tokens[3 + 26] = '.00001'
    assert source.add_auxiliary(parse_dyr(
        "1 'GENROU' '01' 8 .03 .4 .05 4 2 1.8 1.7 .3 .55 .25 .2 0 0 /\n" + ' '.join(tokens), version=35))
    grid: gce.MultiCircuit = psse_to_veragrid(source, logger=Logger())
    assert grid.generators[0].rms_template is not None
    grid.add_load(grid.buses[1], gce.Load(P=20., Q=5.))
    reference: gce.Generator = gce.Generator(name='Reference', P=0., r1=.01, x1=.1)
    grid.add_generator(grid.buses[0], reference)
    bus: gce.Bus
    for bus in grid.buses:
        if bus.rms_model.empty():
            initialize_bus_rms(bus, vf=grid.var_factory)
        else:
            pass
    set_rms_model(reference, build_thevenin_voltage_source(grid.var_factory, .01, .1).block, grid.var_factory)
    set_rms_model(grid.lines[0], get_line_rms_template(grid.var_factory).block, grid.var_factory)
    set_rms_model(grid.loads[0], get_load_rms_template(grid.var_factory).block, grid.var_factory)
    group: RmsEventsGroup = RmsEventsGroup(name='base')
    grid.add_rms_events_group(group)
    load_power: Var = next(variable for block in grid.loads[0].rms_model.get_all_blocks()
                           for variable in block.event_dict if variable.name == 'Pl0')
    grid.add_rms_event(RmsEvent(device=grid.loads[0], parameter=load_power, time=.03, value=0., group=group,
                                force_step_alignment=True))
    power_flow: gce.PowerFlowResults = gce.power_flow(grid)
    assert power_flow.converged
    options: RmsOptions = RmsOptions(time_step=.01, simulation_time=.2, tolerance=1e-6,
                                    initialization_method=RmsInitializationMethod.Explicit, max_iter=100,
                                    problem_type=problem_type)
    problem: RmsProblemTemplate = build_rms_problem(grid=grid, options=options, pf_results=power_flow, logger=Logger())
    problem.set_events_group(group)
    problem.reset_boundary_update_state(0.)
    solver: BackEulerImplicitIntegration | AdaptiveBdf12Integration | AdaptiveBdf15Integration = solver_type(
        problem=problem, t0=0., t_end=.2, h=.01, max_iter=100, tolerance=1e-6)
    if isinstance(solver, AdaptiveBdf15Integration):
        assert solver.trial_dependent_samples == enabled
    else:
        pass
    times: np.ndarray
    states: np.ndarray
    initialized: bool
    converged: bool
    times, states, initialized, converged = solver.simulate()
    assert initialized and converged, str(problem.logger) + ' time=' + str(times[-1])
    assert len(times) == 21
    assert np.isfinite(states).all()
    if enabled:
        measured: Var = next(variable for variable in problem._algebraic_vars if variable.name.startswith('MeasuredAcceleration_'))
        selected: Var = next(variable for variable in problem._algebraic_vars if variable.name.startswith('LowValueSelectPu_'))
        demand: Var = next(variable for variable in problem._algebraic_vars if variable.name.startswith('GovernorDemandPu_'))
        load_limit: Var = next(variable for variable in problem._algebraic_vars if variable.name.startswith('LimitedLoadDemandPu_'))
        assert np.max(states[:, problem.uid2idx_vars[measured.uid]]) > 1e-4
        ceiling: np.ndarray = np.minimum(states[:, problem.uid2idx_vars[demand.uid]],
                                         states[:, problem.uid2idx_vars[load_limit.uid]])
        assert np.any(states[:, problem.uid2idx_vars[selected.uid]] < ceiling - 1e-7)
    else:
        pass
