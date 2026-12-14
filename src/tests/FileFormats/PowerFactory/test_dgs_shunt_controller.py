"""Imported native shunt timers must reproduce baseline and fault step trajectories."""
import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.rms_event import RmsEvent
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod, VarPowerFlowReferenceType
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Templates.Rms.buses.shunt_template import get_shunt_template


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    """Collect each native controller setting and its baseline/fault runs.

    :param metafunc: Pytest collection request.
    :return: None.
    """
    if 'native_case' in metafunc.fixturenames:
        directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmshnt_pf2024_20261113/controller_reference'
        manifest: dict[str, Any] = json.loads((directory / 'manifest.json').read_text())
        records: list[tuple[dict[str, Any], bool, bool, float]] = list()
        identifiers: list[str] = list()
        for record in manifest['files']:
            for disturbed in (False, True):
                records.append((record, disturbed, False, .001))
                identifiers.append(record['label'] + ('_fault' if disturbed else '_baseline'))
                if record['label'] in ('voltage_discrete', 'voltage_remote') and disturbed:
                    records.append((record, disturbed, True, .001))
                    identifiers.append(record['label'] + '_reopened_fault')
                else:
                    pass
                if record['label'] == 'voltage_discrete' and disturbed:
                    for step in (.0005, .00025):
                        records.append((record, disturbed, False, step))
                        identifiers.append(record['label'] + '_fault_h' + str(step))
                else:
                    pass
        metafunc.parametrize('native_case,disturbed,reopen,step', records, ids=identifiers)
    else:
        pass


def test_native_shunt_controller(native_case: dict[str, Any], disturbed: bool, reopen: bool, step: float, tmp_path: Path) -> None:
    """Compare actual network voltage, reactive power and step transitions to PowerFactory.

    :param native_case: Exact native source and settings.
    :param disturbed: Whether the native run includes the 200-ohm fault.
    :param reopen: Exercise saved-grid persistence before simulation.
    :param step: Local integration step for temporal-resolution checks.
    :param tmp_path: Directory for local diagnostic traces.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmshnt_pf2024_20261113/controller_reference'
    logger: Logger = Logger()
    grid: Any = dgs_to_circuit(str(directory / (native_case['label'] + '.dgs')),
        use_dynamic_information=True, dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    assert not logger.has_errors(), logger.to_df().to_string()
    if reopen:
        filename: Path = tmp_path / 'native_shunt.veragrid'
        gce.save_file(grid, str(filename))
        grid = gce.open_file(str(filename))
        assert grid is not None
    else:
        pass
    host: Any = next(device for device in grid.get_injection_devices_iter() if device.name == 'Controlled shunt')
    events: RmsEventsGroup = RmsEventsGroup(name='Native shunt control comparison')
    grid.add_rms_events_group(events)
    if disturbed:
        fault: Any = gce.Shunt(name='Native comparison fault', G=0., B=0.)
        grid.add_shunt(host.bus, fault)
        fault.rms_template = get_shunt_template(grid.var_factory, name='Native comparison fault', phasor=False)
        parameter: Any = next(variable for block in fault.rms_model.get_all_blocks() for variable in block.event_dict if variable.name == 'b')
        for instant, code in native_case.get('fault_events', ((.1, 0), (.5, 4))):
            value: float = -host.bus.Vnom ** 2 / grid.Sbase / 200. if code == 0 else 0.
            grid.add_rms_event(RmsEvent(device=fault, parameter=parameter, time=instant, value=value,
                group=events, force_step_alignment=True))
    else:
        pass
    pf: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100, use_stored_guess=False))
    assert pf.converged
    options: RmsOptions = RmsOptions(time_step=step, simulation_time=1.2, max_iter=50,
        tolerance=1e-9, initialization_method=RmsInitializationMethod.Explicit, verbose=0)
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    problem.set_events_group(events)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(problem=problem, t0=0., t_end=1.2,
        h=step, max_iter=50, tolerance=1e-9)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged and np.isfinite(values).all()
    assert times[-1] == pytest.approx(1.2)
    voltage_var: Any = host.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    reactive_var: Any = host.rms_model.external_mapping[VarPowerFlowReferenceType.Q]
    voltage: np.ndarray = values[:, problem.uid2idx_vars[voltage_var.uid]]
    reactive: np.ndarray = -values[:, problem.uid2idx_vars[reactive_var.uid]] * grid.Sbase
    orientation: float = 1.0 if native_case.get('reactor', False) else -1.0
    steps: np.ndarray = orientation * reactive / voltage ** 2
    trace: np.ndarray = np.column_stack((times, voltage, reactive, steps))
    np.savetxt(tmp_path / 'veragrid.csv', trace, delimiter=',', header='time_s,voltage_pu,q_mvar_consumed,steps', comments='')
    native: Any = np.genfromtxt(directory / (native_case['label'] + ('_fault' if disturbed else '_baseline') + '.csv'), delimiter=',', names=True)
    native_steps: np.ndarray = orientation * native['q_mvar_consumed'] / native['voltage_pu'] ** 2
    native_jumps: np.ndarray = np.flatnonzero(np.abs(np.diff(native_steps)) > .5) + 1
    local_jumps: np.ndarray = np.flatnonzero(np.abs(np.diff(steps)) > .5) + 1
    assert len(local_jumps) == len(native_jumps)
    assert steps[0] == pytest.approx(native_steps[0], abs=1e-5)
    assert steps[-1] == pytest.approx(native_steps[-1], abs=1e-5)
    if len(local_jumps) > 0:
        np.testing.assert_allclose(times[local_jumps], native['time_s'][native_jumps], atol=max(.001, 2.0 * step), rtol=0.)
    else:
        pass
    valid: np.ndarray = np.ones(len(times), dtype=bool)
    for instant in np.concatenate((np.array(tuple(event[0] for event in native_case.get('fault_events', ((.1, 0), (.5, 4))))), native['time_s'][native_jumps])):
        valid &= np.abs(times - instant) > .003
    reference_voltage: np.ndarray = np.interp(times, native['time_s'], native['voltage_pu'])
    reference_reactive: np.ndarray = np.interp(times, native['time_s'], native['q_mvar_consumed'])
    voltage_error: float = float(np.max(np.abs(voltage[valid] - reference_voltage[valid])))
    reactive_error: float = float(np.max(np.abs(reactive[valid] - reference_reactive[valid])))
    timing_error: float = float(np.max(np.abs(times[local_jumps] - native['time_s'][native_jumps]))) if len(local_jumps) > 0 else 0.0
    evidence: dict[str, Any] = dict(case=native_case['label'], disturbed=disturbed, reopened=reopen, step_s=step,
        max_voltage_error_pu=voltage_error, max_q_error_mvar=reactive_error,
        max_switch_time_error_s=timing_error, local_switch_times=times[local_jumps].tolist(),
        native_switch_times=native['time_s'][native_jumps].tolist(), final_step=float(steps[-1]))
    (tmp_path / 'metrics.json').write_text(json.dumps(evidence, indent=2) + '\n')
    assert voltage_error < 2e-6
    assert reactive_error < 1e-4
