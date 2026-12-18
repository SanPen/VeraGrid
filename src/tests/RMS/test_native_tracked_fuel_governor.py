# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
# SPDX-License-Identifier: MPL-2.0
"""Independent loop responses, fuel conversion, controller tracking and servo-limit evidence."""
from __future__ import annotations

import numpy as np
import pytest
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.ggov1 import (
    GovernorDroopFeedback, FuelFlowCharacteristic, TrackedGovernorParameters, build_ggov1_template,
    bind_ggov1_acceleration_samples)
from VeraGridEngine.Templates.Rms.governors.ggov1d import build_ggov1d_template
from VeraGridEngine.Templates.Rms.common.control_realization import ControlRealization
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.jit_compiler import ProceduralExpressionCompiler
from VeraGridEngine.Utils.Symbolic.explicit_initialization_symbolic import build_explicit_init_graph
from VeraGridEngine.Utils.Symbolic.symbolic import Const, Var
from VeraGridEngine.Utils.procedural_logic import (
    BlockProceduralLogicUpdater, ProceduralExpressionMode, SampledValueLogic, TimeDelayLogic,
    build_boundary_updater_from_block, sampled_value)
from tests.DynamicCatalog._catalog_functional_support import FunctionalRuntimeProblem
from tests.RMS.test_native_turbine_governors import initialized_values, evaluate_controller, linearized_response


class TrialRuntimeProblem(FunctionalRuntimeProblem):
    """Provide the normal procedural compiler to the functional runtime fixture."""

    __slots__ = ('compiler',)

    def __init__(self, block: Block, global_time: Var) -> None:
        """Bind the fixture's variables to a problem-local expression compiler.

        :param block: Controller block.
        :param global_time: Global target-time variable.
        :return: None.
        """
        super().__init__(block, global_time)
        self.compiler: ProceduralExpressionCompiler = ProceduralExpressionCompiler(
            state_map=self.uid2idx_vars, runtime_map=self.uid2idx_event_params,
            constant_map=self.uid2idx_params, constant_values=self.get_parameters_values(),
            global_time_uid=global_time.uid)

    def get_procedural_expression_compiler(self) -> ProceduralExpressionCompiler:
        """Return the compiler bound to this fixture's variable indices.

        :return: Problem-local procedural compiler.
        """
        return self.compiler


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
@pytest.mark.parametrize('dispatcher', (False, True))
def test_trial_interval_sampling_recomputes_after_retry(mode: ProceduralExpressionMode, dispatcher: bool) -> None:
    """The trial interval must be recomputed against the accepted boundary on retry.

    :param mode: Runtime expression evaluator.
    :param dispatcher: Exercise the boundary updater, including its fused compiled path.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    control: ControlRealization = ControlRealization(vf, 'trial')
    interval: Var = vf.add_var('TrialInterval_trial')
    control.block.mode_dict[interval] = Const(0.)
    previous_fuel: Var = vf.add_var('PreviousFuel_trial')
    control.block.mode_dict[previous_fuel] = Const(.6)
    selected: Var = control.algebraic('SelectedFuel', Const(.6), Const(.6))
    global_time: Var = vf.add_var('glob_time')
    accepted_time: Var = vf.add_var('time')
    logic: SampledValueLogic = sampled_value(interval, global_time - accepted_time, name='TrialInterval')
    fuel_logic: SampledValueLogic = sampled_value(previous_fuel, selected, name='PreviousFuel')
    control.block.procedural_logic.append(logic)
    control.block.procedural_logic.append(fuel_logic)
    problem: TrialRuntimeProblem = TrialRuntimeProblem(control.block, global_time)
    values: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    values[problem.uid2idx_vars[selected.uid]] = .6
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    if dispatcher:
        updater: BlockProceduralLogicUpdater = BlockProceduralLogicUpdater(problem, [logic, fuel_logic], expression_mode=mode)
        updater.get_next_forced_event_time(1., 1.1)
        updater.update(1.1, values, parameters)
    else:
        logic.bind(problem, expression_mode=mode)
        fuel_logic.bind(problem, expression_mode=mode)
        logic.get_next_forced_event_time(1., 1.1)
        logic.update(1.1, values, parameters)
        fuel_logic.update(1.1, values, parameters)
    assert parameters[logic.output_idx] == pytest.approx(.1)
    assert parameters[fuel_logic.output_idx] == pytest.approx(.6)
    if dispatcher:
        updater.get_next_forced_event_time(1., 1.04)
        updater.update(1.04, values, parameters)
    else:
        logic.get_next_forced_event_time(1., 1.04)
        logic.update(1.04, values, parameters)
        fuel_logic.update(1.04, values, parameters)
    assert parameters[logic.output_idx] == pytest.approx(.04)
    assert parameters[fuel_logic.output_idx] == pytest.approx(.6)


def test_acceleration_override_uses_previous_command_and_trial_interval() -> None:
    """The acceleration ceiling follows the previous command and filtered speed.

    :return: None.
    """
    block: Block = build_ggov1_template(VarFactory(), 'acceleration', TrackedGovernorParameters(
        acceleration=(10., .1, .01), load_gains=(0., 0.))).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    values[block.in_vars[2].uid] = 1.
    values[block.in_vars[4].uid] = .6
    values[block.in_vars[5].uid] = .01
    block.out_vars[0] = block.out_vars[2]
    assert evaluate_controller(block, values, states, 1.02)[1] == pytest.approx(.581)
    assert evaluate_controller(block, values, states, 1.)[1] == pytest.approx(.601)


@pytest.mark.parametrize('filter_time', (0., .1))
def test_zero_acceleration_setpoint_disables_limiter(filter_time: float) -> None:
    """A zero setpoint bypasses the acceleration selector even with nonzero gain.

    :param filter_time: Disabled limiter filter time, including the zero-time case.
    :return: None.
    """
    block: Block = build_ggov1_template(VarFactory(), 'zero_setpoint', TrackedGovernorParameters(
        acceleration=(10., filter_time, 0.), load_gains=(0., 0.))).block
    assert len(block.in_vars) == 4
    assert not any(variable.name.startswith('MeasuredAcceleration_') for variable in block.state_vars)


@pytest.mark.parametrize('fuel', tuple(FuelFlowCharacteristic))
@pytest.mark.parametrize('damping', (-2., .2))
@pytest.mark.parametrize('speed, adjusted_speed', ((1.005, 1.), (1.015, 1.005), (.98, .99)))
def test_ggov1d_deadband_applies_to_turbine_and_acceleration(
        fuel: FuelFlowCharacteristic, damping: float, speed: float, adjusted_speed: float) -> None:
    """GGOV1D uses deadband-adjusted speed in its speed-dependent paths.

    :param fuel: Independent or speed-dependent fuel characteristic.
    :param damping: Positive mechanical damping or negative load-capability exponent.
    :param speed: Raw absolute shaft speed.
    :param adjusted_speed: Absolute speed after the deadband.
    :return: None.
    """
    settings: TrackedGovernorParameters = TrackedGovernorParameters(
        speed_deadband=(-.01, .01), fuel_characteristic=fuel, damping=damping,
        turbine_times=(0., 0.), load_gains=(0., 0.), acceleration=(10., .1, .01))
    block: Block = build_ggov1d_template(VarFactory(), 'deadband', settings).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    values[block.in_vars[2].uid] = 1.
    values[block.in_vars[4].uid] = .6
    values[block.in_vars[5].uid] = .01
    derivative: np.ndarray
    power: float
    derivative, power = evaluate_controller(block, values, states, speed)
    reference_settings: TrackedGovernorParameters = TrackedGovernorParameters(
        fuel_characteristic=fuel, damping=damping, turbine_times=(0., 0.),
        load_gains=(0., 0.), acceleration=(10., .1, .01))
    reference: Block = build_ggov1_template(VarFactory(), 'reference', reference_settings).block
    reference_values: dict[int, float] = initialized_values(reference)
    reference_states: np.ndarray = np.asarray([reference_values[variable.uid] for variable in reference.state_vars])
    reference_values[reference.in_vars[2].uid] = 1.
    reference_values[reference.in_vars[4].uid] = .6
    reference_values[reference.in_vars[5].uid] = .01
    reference_derivative: np.ndarray
    reference_power: float
    reference_derivative, reference_power = evaluate_controller(reference, reference_values, reference_states, adjusted_speed)
    np.testing.assert_allclose(derivative, reference_derivative, atol=1e-12)
    assert power == pytest.approx(reference_power)


def test_acceleration_sample_bindings_initialize_without_clock_dependencies() -> None:
    """The selected fuel and both trial inputs initialize on the same operating point.

    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_ggov1_template(vf, 'acceleration', TrackedGovernorParameters(
        acceleration=(10., .1, .01), load_gains=(0., 0.))).block
    bind_ggov1_acceleration_samples(block, vf)
    init_vars, dependencies, topological_order, init_events = build_explicit_init_graph(mdl=block)
    interval: Var = next(variable for variable in block.mode_dict if variable.name.startswith('TrialIntervalSeconds_'))
    previous: Var = next(variable for variable in block.mode_dict if variable.name.startswith('PreviousSelectedFuelPu_'))
    assert isinstance(init_vars[interval], Const)
    assert init_vars[interval].value == 0.
    assert dependencies[previous] == [block.out_vars[2]]
    assert topological_order.index(block.out_vars[2]) < topological_order.index(previous)


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
def test_acceleration_samples_survive_reconstruction_and_retry(mode: ProceduralExpressionMode) -> None:
    """Reconstructed runtime logic samples only the supplied accepted command.

    :param mode: Runtime expression evaluator.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_ggov1_template(vf, 'acceleration', TrackedGovernorParameters(
        acceleration=(10., .1, .01), load_gains=(0., 0.))).block
    bind_ggov1_acceleration_samples(block, vf)
    problem: TrialRuntimeProblem = TrialRuntimeProblem(block, vf.add_var('glob_time'))
    updater: BlockProceduralLogicUpdater | None = build_boundary_updater_from_block(problem, expression_mode=mode)
    assert updater is not None
    values: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    previous: Var = next(variable for variable in block.mode_dict if variable.name.startswith('PreviousSelectedFuelPu_'))
    interval: Var = next(variable for variable in block.mode_dict if variable.name.startswith('TrialIntervalSeconds_'))
    values[problem.uid2idx_vars[block.out_vars[2].uid]] = .42
    updater.get_next_forced_event_time(2., 2.02)
    updater.update(2.02, values, parameters)
    assert parameters[problem.uid2idx_event_params[previous.uid]] == pytest.approx(.42)
    assert parameters[problem.uid2idx_event_params[interval.uid]] == pytest.approx(.02)
    updater.get_next_forced_event_time(2., 2.005)
    updater.update(2.005, values, parameters)
    assert parameters[problem.uid2idx_event_params[previous.uid]] == pytest.approx(.42)
    assert parameters[problem.uid2idx_event_params[interval.uid]] == pytest.approx(.005)
    values[problem.uid2idx_vars[block.out_vars[2].uid]] = .39
    updater.prepare_internal_trial(2.005, 2.01, values, parameters)
    assert parameters[problem.uid2idx_event_params[previous.uid]] == pytest.approx(.39)
    assert parameters[problem.uid2idx_event_params[interval.uid]] == pytest.approx(.005)


@pytest.mark.parametrize('mode', tuple(ProceduralExpressionMode))
def test_fuel_transport_delay_preserves_accepted_history(mode: ProceduralExpressionMode) -> None:
    """Apply fuel changes to turbine power only after the configured delay.

    :param mode: Runtime expression evaluator.
    :return: None.
    """
    vf: VarFactory = VarFactory()
    block: Block = build_ggov1_template(vf, 'delayed', TrackedGovernorParameters(transport_delay=.025)).block
    values: dict[int, float] = initialized_values(block)
    problem: FunctionalRuntimeProblem = FunctionalRuntimeProblem(block, vf.add_var('time'))
    state: np.ndarray = np.zeros(len(problem.uid2idx_vars))
    parameters: np.ndarray = np.zeros(len(problem.uid2idx_event_params))
    for uid, index in problem.uid2idx_vars.items():
        state[index] = values.get(uid, 0.)
    for uid, index in problem.uid2idx_event_params.items():
        parameters[index] = values[uid]
    logic: TimeDelayLogic = block.procedural_logic[0]
    assert isinstance(logic, TimeDelayLogic)
    logic.bind(problem, expression_mode=mode)
    logic.update(0., state, parameters)
    assert parameters[logic.output_idx] == pytest.approx(.5)
    torque: Var = next(variable for variable in block.algebraic_vars if variable.name.startswith('UndelayedTorquePu_'))
    state[problem.uid2idx_vars[torque.uid]] = .7
    logic.update(.1, state, parameters)
    assert parameters[logic.output_idx] == pytest.approx(.5)
    logic.update(.13, state, parameters)
    assert parameters[logic.output_idx] == pytest.approx(.7)


@pytest.mark.parametrize('feedback', tuple(GovernorDroopFeedback))
@pytest.mark.parametrize('fuel', tuple(FuelFlowCharacteristic))
@pytest.mark.parametrize('frequency', (.03, .3, 2.))
@pytest.mark.parametrize('integral_gain', (0., 1.))
def test_fuel_governor_independent_response(feedback: GovernorDroopFeedback,
        fuel: FuelFlowCharacteristic, frequency: float, integral_gain: float) -> None:
    """Selected droop closes the intended loop and shaft-driven fuel adds its direct speed dependence.

    :param feedback: Electrical, valve, requested-stroke or isochronous feedback.
    :param fuel: Independent or shaft-driven fuel source.
    :param frequency: Perturbation frequency in hertz.
    :param integral_gain: Zero selects proportional/derivative-only regulation.
    """
    p: TrackedGovernorParameters = TrackedGovernorParameters(feedback=feedback, fuel_characteristic=fuel,
        droop=.03, governor_gains=(4., integral_gain, .15), error_limits=(-1.,1.),
        turbine_gain=1.2, no_load_fuel=.1, turbine_times=(.02,.4), damping=.2,
        load_gains=(0.,0.))
    block: Block = build_ggov1_template(VarFactory(), 'fuel', p).block
    values: dict[int,float] = initialized_values(block)
    s: complex = 2j*np.pi*frequency
    regulator: complex = (4.+.15*s/(1.+.1*s))*(1.+integral_gain/(4.*s))
    actuator: complex = 1./(1.+.2*s)
    feedback_path: complex = actuator if feedback == GovernorDroopFeedback.VALVE_STROKE else (
        1. if feedback == GovernorDroopFeedback.REQUESTED_STROKE else 0.)
    valve: complex = -regulator*actuator/(1.+.03*regulator*feedback_path)
    flow: complex = valve+(.5/1.2+.1 if fuel == FuelFlowCharacteristic.SHAFT_DRIVEN else 0.)
    expected: complex = 1.2*(1.+.02*s)/(1.+.4*s)*flow-.2
    assert linearized_response(block, values, 1., frequency) == pytest.approx(expected, rel=2e-6, abs=2e-8)


@pytest.mark.parametrize('feedback', tuple(GovernorDroopFeedback))
@pytest.mark.parametrize('zero_times', (False, True))
@pytest.mark.parametrize('load_enabled', (False, True))
def test_fuel_governor_equilibrium_and_structure(feedback: GovernorDroopFeedback,
        zero_times: bool, load_enabled: bool) -> None:
    """Tracked memories initialize without free-running inactive PI loops and zero-time stages disappear.

    :param feedback: Structural droop-measurement choice.
    :param zero_times: Exact measurement and turbine bypasses.
    :param load_enabled: Enable the continuous tracked fuel-load regulator.
    """
    block: Block = build_ggov1_template(VarFactory(), 'fuel', TrackedGovernorParameters(
        feedback=feedback, power_time=0 if zero_times else .1,
        turbine_times=(0.,0.) if zero_times else (0.,.5), load_time=3. if load_enabled or not zero_times else 0.,
        temperature_times=(0.,0.) if zero_times else (0.,1.),
        load_gains=(1.,1.) if load_enabled else (0.,0.))).block
    values: dict[int,float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs],0,atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs],0,atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(.5)
    expected_states: int = (5 if load_enabled else 3) if zero_times else (8 if load_enabled else 7)
    assert len(block.state_vars) == expected_states
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)


@pytest.mark.parametrize('upper', (False,True))
def test_fuel_valve_rate_stop_and_recovery(upper: bool) -> None:
    """Servo travel has separate velocity limits and directional position stops.

    :param upper: Upper rather than lower position stop.
    """
    block: Block = build_ggov1_template(VarFactory(), 'fuel', TrackedGovernorParameters(
        load_gains=(0.,0.), valve_rates=(-.03,.04))).block
    values: dict[int,float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    valve_index: int = block.state_vars.index(block.out_vars[1])
    states[valve_index] = 1. if upper else 0.
    values[block.in_vars[2].uid] = 2. if upper else -2.
    derivative, output = evaluate_controller(block,values,states,1.)
    assert derivative[valve_index] == pytest.approx(0.)
    values[block.in_vars[2].uid] = -2. if upper else 2.
    derivative, output = evaluate_controller(block,values,states,1.)
    assert derivative[valve_index] == pytest.approx(-.03 if upper else .04)


def test_inactive_governor_memory_tracks_load_takeover() -> None:
    """A limiting load controller pulls the inactive speed-regulator memory toward the selected command."""
    block: Block = build_ggov1_template(VarFactory(), 'fuel', TrackedGovernorParameters(
        governor_gains=(4.,2.,0.), load_reference=.5, load_gains=(2.,1.))).block
    values: dict[int,float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    memory_index: int = next(index for index,var in enumerate(block.state_vars)
        if var.name.startswith('GovernorIntegralPu_'))
    load_index: int = next(index for index,var in enumerate(block.state_vars) if var.name.startswith('LoadDemandPu_'))
    states[load_index] = 0.
    values[block.in_vars[2].uid] = 1.
    derivative, output = evaluate_controller(block,values,states,1.)
    # Load demand is clipped to zero, so tracking gives (Ki/Kp)*(0-.6).
    assert derivative[memory_index] == pytest.approx(-.3)


@pytest.mark.parametrize('feedback', tuple(GovernorDroopFeedback))
def test_supervisory_reset_uses_electrical_power(feedback: GovernorDroopFeedback) -> None:
    """The slow reset loop senses electrical output even when permanent droop uses another signal.

    :param feedback: Independent permanent-droop choice.
    """
    block: Block = build_ggov1_template(VarFactory(), 'fuel', TrackedGovernorParameters(
        feedback=feedback, reset_gain=.01, load_gains=(0.,0.))).block
    values: dict[int,float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    values[block.in_vars[3].uid] = .7
    derivative, output = evaluate_controller(block,values,states,1.)
    reset_index: int = next(index for index,var in enumerate(block.state_vars) if var.name.startswith('MwIntegralPu_'))
    assert derivative[reset_index] == pytest.approx(.002)


@pytest.mark.parametrize('setting', (
    TrackedGovernorParameters(governor_gains=(0.,1.,0.)),
    TrackedGovernorParameters(governor_gains=(1.,1.,1.),derivative_time=0),
    TrackedGovernorParameters(valve_limits=(0.,1.1)),
    TrackedGovernorParameters(turbine_times=(.1,0.)),
    TrackedGovernorParameters(temperature_times=(.1,0.)),
))
def test_unreviewed_or_invalid_fuel_settings_are_rejected(setting: TrackedGovernorParameters) -> None:
    """Invalid physical coefficients cannot silently select a nearby realization.

    :param setting: Nonphysical or explicitly unreviewed structural settings.
    """
    with pytest.raises(ValueError):
        build_ggov1_template(VarFactory(), 'fuel', setting)


@pytest.mark.parametrize('opening', (False,True))
@pytest.mark.parametrize('load_gains', ((1.,1.), (1.,0.)))
def test_load_output_slew_limits(opening: bool, load_gains: tuple[float, float]) -> None:
    """The total PI demand, including proportional measurement response, obeys independent slew bounds.

    :param opening: Increasing rather than decreasing fuel demand.
    """
    block: Block = build_ggov1_template(VarFactory(), 'fuel', TrackedGovernorParameters(
        load_time=.2, load_gains=load_gains, load_rates=(-.03,.04))).block
    values: dict[int,float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    measurement_index: int = next(index for index,var in enumerate(block.state_vars) if var.name.startswith('LoadMeasuredPu_'))
    demand_index: int = next(index for index,var in enumerate(block.state_vars) if var.name.startswith('LoadDemandPu_'))
    states[measurement_index] = 10. if opening else -10.
    derivative, output = evaluate_controller(block,values,states,1.)
    assert derivative[demand_index] == pytest.approx(.04 if opening else -.03)


@pytest.mark.parametrize('damping', (-1.5,-.3,.2))
@pytest.mark.parametrize('fuel', tuple(FuelFlowCharacteristic))
@pytest.mark.parametrize('frequency', (.03,.3,2.))
def test_active_fuel_load_controller_response(damping: float, fuel: FuelFlowCharacteristic,
                                             frequency: float) -> None:
    """Load takeover follows an independently closed PI/temperature/fuel loop with the correct speed sensitivity.

    :param damping: Negative fuel-capability exponent or positive output damping.
    :param fuel: Fuel source's shaft-speed dependence.
    :param frequency: Perturbation frequency in hertz.
    """
    block: Block = build_ggov1_template(VarFactory(), 'fuel', TrackedGovernorParameters(
        fuel_characteristic=fuel, damping=damping, load_gains=(2.,.7), load_reference=.5,
        load_time=.4, temperature_times=(.02,.2), turbine_gain=1.2,
        turbine_times=(.03,.5))).block
    values: dict[int,float] = initialized_values(block)
    # Move the speed regulator above the active load gate without changing the
    # selected fuel or its tracking equilibrium.
    values[block.in_vars[2].uid] += .1
    s: complex = 2j*np.pi*frequency
    regulator: complex = (2.+.7/s)*(1.+.02*s)/((1.+.2*s)*(1.+.4*s))
    servo: complex = 1./(1.+.2*s)
    fuel0: float = .5/1.2+.1
    shaft_gain: float = 1. if fuel == FuelFlowCharacteristic.SHAFT_DRIVEN else 0.
    measurement_gain: float = shaft_gain+(damping if damping < 0 else 0.)
    valve: complex = -servo*regulator*fuel0*measurement_gain/(1.+servo*regulator)
    expected: complex = 1.2*(1.+.03*s)/(1.+.5*s)*(valve+fuel0*shaft_gain)-(damping if damping > 0 else 0.)
    assert linearized_response(block,values,1.,frequency) == pytest.approx(expected,rel=2e-6,abs=2e-8)


@pytest.mark.parametrize('speed,expected', ((1.001,0.),(.998,0.),(1.0025,0.),(.9965,0.),
    (1.004,-.005),(.995,.005)))
def test_asymmetric_speed_and_combined_error_deadbands(speed: float, expected: float) -> None:
    """Asymmetric shaft deadband precedes the separate symmetric regulation-error deadband.

    :param speed: Absolute per-unit shaft speed.
    :param expected: Independent expected actuator velocity before rate clipping.
    """
    block: Block = build_ggov1_template(VarFactory(), 'fuel', TrackedGovernorParameters(
        feedback=GovernorDroopFeedback.ISOCHRONOUS, governor_gains=(1.,1.,0.),
        actuator_time=.2, speed_deadband=(-.002,.001), deadband=.002,
        load_gains=(0.,0.))).block
    values: dict[int,float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    derivative, output = evaluate_controller(block,values,states,speed)
    valve_index: int = block.state_vars.index(block.out_vars[1])
    assert derivative[valve_index] == pytest.approx(expected,abs=1e-12)
