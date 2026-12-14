"""Compare complete imported load trajectories with effective native fault references."""
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Simulations.PowerFlow.power_flow_results import PowerFlowResults
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import (
    DynamicEventTransitionType, DynamicSimulationMode, ParamPowerFlowReferenceType,
    RmsInitializationMethod, VarPowerFlowReferenceType as Ref,
)
from tests.FileFormats.PowerFactory.dgs_load_fault_run import run


class NativeLoadCase(Enum):
    """Native operating contracts exercised by an identical terminal fault."""

    Typeless = 'typeless'
    StaticTyped = 'static_typed'
    ConstantPower = 'constant_power'
    ConstantCurrent = 'constant_current'
    ConstantImpedance = 'constant_impedance'
    MixedZip = 'mixed_zip'
    SplitPQ = 'split_pq'
    MixedStaticDynamic = 'mixed_static_dynamic'
    Linear = 'linear'
    LinearDelay = 'linear_delay'
    LinearLeadLag = 'linear_lead_lag'
    DelayedNonlinear = 'nonlinear_delay'
    NonlinearLeadLag = 'nonlinear_lead_lag'
    NonlinearFrequency = 'nonlinear_frequency'
    Regulated = 'regulated'
    LowVoltage = 'low_voltage'
    HighVoltage = 'high_voltage'


@pytest.mark.parametrize('case', tuple(NativeLoadCase), ids=list(case.value for case in NativeLoadCase))
def test_native_load_fault_trajectory(case: NativeLoadCase) -> None:
    """Require finite completion and bounded physical channel errors.

    :param case: Independently exported native load contract.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_elmlod_trajectories_pf2024_20261113'
    native: np.ndarray = np.genfromtxt(directory / ('load_' + case.value + '.csv'), delimiter=',', names=True)
    trace: dict[str, np.ndarray]
    evidence: dict[str, Any]
    # Production parsing, load flow, initialization, event execution and integration
    # are all repeated; the test does not simply trust archived pass flags.
    trace, evidence = run(directory / ('load_' + case.value + '.dgs'), .001)
    assert evidence['initialized'] and evidence['converged']
    assert trace['time_s'][-1] >= .4 - 1e-9
    assert np.ptp(native['voltage_pu']) > .1
    times: np.ndarray = trace['time_s']
    # Compare away from discontinuities, where the two solvers can retain
    # different pre-event/post-event samples at the same timestamp.
    selected: np.ndarray = (times > .003) & (np.abs(times - .1) > .005) & (np.abs(times - .2) > .005)
    dynamic_cases: tuple[NativeLoadCase, ...] = (
        NativeLoadCase.LinearDelay, NativeLoadCase.LinearLeadLag,
        NativeLoadCase.DelayedNonlinear, NativeLoadCase.NonlinearLeadLag,
        NativeLoadCase.NonlinearFrequency, NativeLoadCase.Regulated)
    dynamic: bool = case in dynamic_cases
    channel: str
    tolerance: float
    for channel, tolerance in (('load_p_mw', .012 if dynamic else 1e-5),
            ('load_q_mvar', .008 if dynamic else 1e-5),
            ('voltage_pu', 1e-5 if dynamic else 1e-6)):
        reference: np.ndarray = np.interp(times[selected], native['time_s'], native[channel])
        assert np.isfinite(trace[channel]).all()
        error: float = float(np.max(np.abs(trace[channel][selected] - reference)))
        assert error < tolerance


def test_native_impedance_load_step_only_changes_target_reference() -> None:
    """Verify isolation of an ElmLod active reference and its impedance response.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[4] / 'src/tests/data/grids/DGS/native_elmlod_trajectories_pf2024_20261113'
    logger: Logger = Logger()
    grid: MultiCircuit = dgs_to_circuit(str(directory / 'load_typeless.dgs'), use_dynamic_information=True,
                                       dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    target: Load
    target, = grid.loads
    assert target.bus is not None and target.active and target.rms_template is not None

    # Put an independent control load on the same terminal: both see the same voltage excursion.
    control: Load = Load(name='Untargeted impedance load', P=5.0, Q=2.0)
    grid.add_load(target.bus, control)
    control.rms_template = target.rms_template
    assert target.rms_model is not None and control.rms_model is not None
    target_port: Var = target.rms_model.api_obj_mapping[ParamPowerFlowReferenceType.Pl0]
    control_port: Var = control.rms_model.api_obj_mapping[ParamPowerFlowReferenceType.Pl0]
    assert target_port.uid != control_port.uid

    pf: PowerFlowResults = gce.power_flow(
        grid, options=gce.PowerFlowOptions(tolerance=1e-9, max_iter=100, use_stored_guess=False))
    assert pf.converged
    initial_voltage: bytes = pf.voltage.tobytes()
    initial_p: float = -target.P / grid.Sbase
    stepped_p: float = 1.1 * initial_p
    step_time: float = 0.020
    dt: float = 0.001
    end_time: float = 0.060
    group: RmsEventsGroup = RmsEventsGroup(name='Native impedance load step')
    grid.add_rms_events_group(group)
    grid.add_rms_event(RmsEvent(device=target, parameter=target_port, time=step_time, value=stepped_p,
                                group=group, force_step_alignment=True, transition_type=DynamicEventTransitionType.Step))
    options: RmsOptions = RmsOptions(time_step=dt, simulation_time=end_time, max_iter=100,
                                    tolerance=1e-8, initialization_method=RmsInitializationMethod.Explicit)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    problem.set_events_group(group)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(
        problem=problem, t0=0.0, t_end=end_time, h=dt, max_iter=options.max_iter, tolerance=options.tolerance)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged and logger.error_count() == 0
    assert np.isfinite(values).all() and pf.voltage.tobytes() == initial_voltage
    np.testing.assert_allclose(times, dt * np.arange(61), rtol=0.0, atol=1e-12)

    # Strip the individual voltage factor to observe the effective held references in the trajectory.
    # Use samples on either side of the discontinuity, not the solver's exact event row.
    before: np.ndarray = times < step_time - dt / 2.0
    after: np.ndarray = times > step_time + dt / 2.0
    load: Load
    expected_after: float
    for load, expected_after in ((target, stepped_p), (control, -control.P / grid.Sbase)):
        model: Block | None = load.rms_model
        assert model is not None
        vm: np.ndarray = values[:, problem.get_var_idx(model.external_mapping[Ref.Vm])]
        active: np.ndarray = values[:, problem.get_var_idx(model.external_mapping[Ref.P])]
        reactive: np.ndarray = values[:, problem.get_var_idx(model.external_mapping[Ref.Q])]
        assert np.all(vm > 0) and np.ptp(vm) > 1e-6
        factor: np.ndarray = (vm / vm[0]) ** 2
        np.testing.assert_allclose(active[before] / factor[before], -load.P / grid.Sbase, rtol=0.0, atol=1e-7)
        np.testing.assert_allclose(active[after] / factor[after], expected_after, rtol=0.0, atol=1e-7,
                                   err_msg=f'{load.name}: unexpected post-step active reference')
        np.testing.assert_allclose(reactive / factor, -load.Q / grid.Sbase, rtol=0.0, atol=1e-7)
