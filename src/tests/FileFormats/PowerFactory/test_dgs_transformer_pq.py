"""Compare imported native P/Q transformer taps with PowerFactory data."""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Events.rms_events_group import RmsEventsGroup
from VeraGridEngine.enumerations import DynamicSimulationMode, RmsInitializationMethod, VarPowerFlowReferenceType
from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.Simulations.Rms.numerical.back_euler_fx import BackEulerImplicitIntegration
from VeraGridEngine.Simulations.Rms.problems.rms_problem_dae import RmsProblemDae
from VeraGridEngine.Simulations.Rms.rms_options import RmsOptions


def test_native_reactive_tap_load_flow() -> None:
    """Match native Q tap position and solved HV branch power.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmtr2_pq_pf2024_20261120'
    logger: Logger = Logger()
    grid: Any = dgs_to_circuit(str(directory / 'tap_q.dgs'), logger_=logger)
    assert not logger.has_errors(), logger.to_df().to_string()
    host: Any = next(device for device in grid.transformers2w if device.name == 'T1')
    assert host.tap_changer.tap_position == 4
    result: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100,
                                                                    use_stored_guess=False))
    assert result.converged
    index: int = next(index for index, name in enumerate(result.branch_names) if name == 'T1')
    native: np.ndarray = np.genfromtxt(directory / 'tap_q_baseline.csv', delimiter=',', names=True)
    assert result.Sf[index].real == pytest.approx(native['p_mw_bushv'][0], abs=1e-3)
    assert result.Sf[index].imag == pytest.approx(native['q_mvar_bushv'][0], abs=1e-3)
    bus_index: int = grid.buses.index(host.bus_from)
    assert abs(result.voltage[bus_index]) == pytest.approx(native['voltage_pu_bushv'][0], abs=2e-5)


def test_native_phase_shifter_manual_tap_load_flow() -> None:
    """Compare native and VeraGrid active power at two phase tap positions.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmtr2_pq_pf2024_20261120'
    logger: Logger = Logger()
    grid: Any = dgs_to_circuit(str(directory / 'tap_p_manual.dgs'), logger_=logger)
    assert not logger.has_errors(), logger.to_df().to_string()
    host: Any = next(device for device in grid.transformers2w if device.name == 'P phase shifter')
    reference: dict[str, Any] = json.loads((directory / 'phase_manual_reference.json').read_text())
    record: dict[str, Any]
    for record in reference['manual_sweep']:
        # The physical branch properties must follow the selected native tap index.
        host.tap_changer.tap_position = int(record['position']) + 3
        host.tap_phase = host.tap_changer.get_tap_phase()
        host.tap_module = host.tap_changer.get_tap_module()
        result: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100,
                                                                        use_stored_guess=False))
        assert result.converged
        index: int = next(index for index, name in enumerate(result.branch_names) if name == host.name)
        assert result.Sf[index].real == pytest.approx(float(record['measured']), abs=.03)


@pytest.mark.parametrize('offtarget,reopen', [(False, False), (True, False), (True, True)])
def test_native_reactive_transformer_controller(tmp_path: Path, offtarget: bool, reopen: bool) -> None:
    """Compare P, Q, and terminal voltage at every native time sample.

    :param tmp_path: Directory for the VeraGrid comparison trace.
    :param offtarget: Whether the native controller starts outside its Q band.
    :param reopen: Whether to save and reopen the imported circuit before RMS.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / 'data/grids/DGS/native_elmtr2_pq_pf2024_20261120'
    logger: Logger = Logger()
    if offtarget:
        dgs_name: str = 'tap_q_offtarget.dgs'
        trace_name: str = 'tap_q_offtarget.csv'
        initial_position: int = 3
    else:
        dgs_name = 'tap_q.dgs'
        trace_name = 'tap_q_baseline.csv'
        initial_position = 4
    grid: Any = dgs_to_circuit(str(directory / dgs_name), use_dynamic_information=True,
                               dynamic_simulation_mode=DynamicSimulationMode.RMS, logger_=logger)
    assert not logger.has_errors(), logger.to_df().to_string()
    if reopen:
        saved_path: Path = tmp_path / 'native_q_controller.veragrid'
        gce.save_file(grid, str(saved_path))
        grid = gce.open_file(str(saved_path))
        assert grid is not None
    else:
        pass
    host: Any = next(device for device in grid.transformers2w if device.name == 'T1')
    # The DGS is exported before RMS and contains the exact starting tap.
    assert host.tap_changer.tap_position == initial_position
    pf: Any = gce.power_flow(grid, options=gce.PowerFlowOptions(tolerance=1e-10, max_iter=100,
                                                                use_stored_guess=False))
    assert pf.converged
    options: RmsOptions = RmsOptions(time_step=.001, simulation_time=1.2, max_iter=50,
                                     tolerance=1e-9, initialization_method=RmsInitializationMethod.Explicit,
                                     verbose=0, block_string_cache_path=str(tmp_path / 'block_cache.sqlite'))
    problem: RmsProblemDae = RmsProblemDae(grid=grid, options=options, pf_results=pf, logger=logger)
    # Connected terminal inputs must retain their own power-flow bus seeds.
    from_voltage: Any = host.bus_from.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    to_voltage: Any = host.bus_to.rms_model.external_mapping[VarPowerFlowReferenceType.Vm]
    assert problem.get_x0()[problem.uid2idx_vars[from_voltage.uid]] == pytest.approx(
        abs(pf.voltage[grid.buses.index(host.bus_from)]))
    assert problem.get_x0()[problem.uid2idx_vars[to_voltage.uid]] == pytest.approx(
        abs(pf.voltage[grid.buses.index(host.bus_to)]))
    events: RmsEventsGroup = RmsEventsGroup(name='Native Q control comparison')
    grid.add_rms_events_group(events)
    problem.set_events_group(events)
    problem.reset_boundary_update_state(0.0)
    solver: BackEulerImplicitIntegration = BackEulerImplicitIntegration(problem=problem, t0=0., t_end=1.2,
                                                                         h=.001, max_iter=50, tolerance=1e-9)
    times: np.ndarray
    values: np.ndarray
    initialized: bool
    converged: bool
    times, values, initialized, converged = solver.simulate()
    assert initialized and converged and np.isfinite(values).all()
    voltage_var: Any = host.rms_model.external_mapping[VarPowerFlowReferenceType.Vmf]
    active_var: Any = host.rms_model.external_mapping[VarPowerFlowReferenceType.Pf]
    reactive_var: Any = host.rms_model.external_mapping[VarPowerFlowReferenceType.Qf]
    voltage: np.ndarray = values[:, problem.uid2idx_vars[voltage_var.uid]]
    active: np.ndarray = values[:, problem.uid2idx_vars[active_var.uid]] * grid.Sbase
    reactive: np.ndarray = values[:, problem.uid2idx_vars[reactive_var.uid]] * grid.Sbase
    trace: np.ndarray = np.column_stack((times, active, reactive, voltage))
    np.savetxt(tmp_path / 'tap_q_veragrid.csv', trace, delimiter=',',
               header='time_s,p_mw_bushv,q_mvar_bushv,voltage_pu_bushv', comments='')
    native: np.ndarray = np.genfromtxt(directory / trace_name, delimiter=',', names=True)
    # Compare physical waveforms, including any tap steps, rather than just solver status.
    native_voltage: np.ndarray = np.interp(times, native['time_s'], native['voltage_pu_bushv'])
    native_active: np.ndarray = np.interp(times, native['time_s'], native['p_mw_bushv'])
    native_reactive: np.ndarray = np.interp(times, native['time_s'], native['q_mvar_bushv'])
    if offtarget:
        # A delayed tap step is discontinuous; compare its direction/time separately
        # from the smooth trajectory between events.
        native_steps: np.ndarray = np.flatnonzero(np.abs(np.diff(native['q_mvar_bushv'])) > 1.0)
        local_steps: np.ndarray = np.flatnonzero(np.abs(np.diff(reactive)) > 1.0)
        assert len(native_steps) == len(local_steps) == 6
        assert np.array_equal(np.sign(np.diff(native['q_mvar_bushv'])[native_steps]),
                              np.sign(np.diff(reactive)[local_steps]))
        assert np.max(np.abs(native['time_s'][native_steps + 1] - times[local_steps + 1])) < .0012
        smooth: np.ndarray = np.ones(len(times), dtype=bool)
        index: int
        for index in native_steps:
            smooth &= np.abs(times - native['time_s'][index + 1]) > .006
        for index in local_steps:
            smooth &= np.abs(times - times[index + 1]) > .006
        assert np.max(np.abs(voltage[smooth] - native_voltage[smooth])) < 3e-5
        assert np.max(np.abs(active[smooth] - native_active[smooth])) < .03
        assert np.max(np.abs(reactive[smooth] - native_reactive[smooth])) < .03
    else:
        assert np.max(np.abs(voltage - native_voltage)) < 2e-5
        assert np.max(np.abs(active - native_active)) < 1e-3
        assert np.max(np.abs(reactive - native_reactive)) < 1e-3
