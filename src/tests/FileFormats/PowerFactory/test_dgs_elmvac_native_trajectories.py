"""Native ElmVac source impedance and disturbed RMS trajectory parity."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.Devices.multi_circuit import MultiCircuit

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit
from VeraGridEngine.enumerations import DynamicSimulationMode
from tests.FileFormats.PowerFactory.dgs_load_fault_run import run
from tests.FileFormats.PowerFactory.dgs_synchronous_parity import read_trace


@pytest.mark.parametrize('label', ('ideal', 'reactive', 'resistive_reactive'))
def test_native_elmvac_source_fault_trajectory(label: str) -> None:
    """Match native source settings and complete loaded fault trajectories.

    :param label: Native source impedance selection.
    :return: None.
    """
    directory: Path = (Path(__file__).resolve().parents[2]
                       / 'data/grids/DGS/native_elmvac_pf2024_20261120')
    manifest: dict[str, Any] = json.loads((directory / 'manifest.json').read_text())
    record: dict[str, Any] = next(case for case in manifest['cases'] if case['label'] == label)
    path: Path = directory / (label + '.dgs')
    reference_path: Path = directory / (label + '_powerfactory.csv')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
    assert hashlib.sha256(reference_path.read_bytes()).hexdigest() == record['trace_sha256']
    assert record['load_flow_code'] == 0 and record['initialization_code'] == 0
    assert record['export_code'] == 0 and record['simulation_code'] == 0
    source: DgsCircuit = DgsCircuit()
    source.parse_dgs(str(path))
    assert len(source.elmvacs) == 1
    assert source.elmvacs[0].R1 == pytest.approx(record['R1_ohm'])
    assert source.elmvacs[0].X1 == pytest.approx(record['X1_ohm'])
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
                                       dynamic_simulation_mode=DynamicSimulationMode.RMS)
    assert len(grid.external_grids) == 1 and grid.external_grids[0].active
    assert len(grid.series_reactances) == (0 if label == 'ideal' else 1)
    if label == 'ideal':
        pass
    else:
        assert grid.series_reactances[0].R == pytest.approx(record['R1_ohm'] / 121.0)
        assert grid.series_reactances[0].X == pytest.approx(record['X1_ohm'] / 121.0)
    trace: dict[str, np.ndarray]
    evidence: dict[str, Any]
    trace, evidence = run(path, 0.001)
    assert evidence['initialized'] and evidence['converged']
    assert trace['time_s'][-1] == pytest.approx(0.4)
    native: np.ndarray = read_trace(reference_path)
    assert np.ptp(native['voltage_pu']) > 0.1
    selected: np.ndarray = ((trace['time_s'] > 0.003)
                            & (np.abs(trace['time_s'] - 0.1) > 0.005)
                            & (np.abs(trace['time_s'] - 0.2) > 0.005))
    channel: str
    tolerance: float
    for channel, tolerance in (('load_p_mw', 3e-6), ('load_q_mvar', 1e-6),
                               ('voltage_pu', 1e-7)):
        assert np.isfinite(trace[channel]).all()
        reference: np.ndarray = np.interp(trace['time_s'][selected],
                                          native['time_s'], native[channel])
        assert np.max(np.abs(trace[channel][selected] - reference)) < tolerance


def test_native_elmvac_impedance_save_reload(tmp_path: Path) -> None:
    """Retain the finite source impedance and solved voltage after persistence.

    :param tmp_path: Isolated saved-grid directory.
    :return: None.
    """
    source: Path = (Path(__file__).resolve().parents[2]
                    / 'data/grids/DGS/native_elmvac_pf2024_20261120/resistive_reactive.dgs')
    grid: MultiCircuit = dgs_to_circuit(str(source))
    before: gce.PowerFlowResults = gce.power_flow(grid)
    assert before.converged
    filename: Path = tmp_path / 'native_elmvac.veragrid'
    gce.save_file(grid, str(filename))
    loaded: MultiCircuit = gce.open_file(str(filename))
    assert len(loaded.external_grids) == 1 and len(loaded.series_reactances) == 1
    assert loaded.series_reactances[0].R == pytest.approx(1.0 / 121.0)
    assert loaded.series_reactances[0].X == pytest.approx(9.0 / 121.0)
    after: gce.PowerFlowResults = gce.power_flow(loaded)
    assert after.converged
    np.testing.assert_allclose(after.voltage, before.voltage, atol=1e-9)


@pytest.mark.parametrize('label', ('voltage_102', 'phase_10', 'nominal_120', 'sequence'))
def test_native_elmvac_source_options_fault_trajectory(label: str) -> None:
    """Match native voltage, angle, rating, and sequence source options.

    :param label: Native source setting selection.
    :return: None.
    """
    directory: Path = (Path(__file__).resolve().parents[2]
                       / 'data/grids/DGS/native_elmvac_pf2024_20261120/options')
    manifest: dict[str, Any] = json.loads((directory / 'manifest.json').read_text())
    record: dict[str, Any] = next(case for case in manifest['cases'] if case['label'] == label)
    path: Path = directory / (label + '.dgs')
    reference_path: Path = directory / (label + '_powerfactory.csv')
    assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']
    assert hashlib.sha256(reference_path.read_bytes()).hexdigest() == record['trace_sha256']
    assert record['load_flow_code'] == 0 and record['initialization_code'] == 0
    assert record['export_code'] == 0 and record['simulation_code'] == 0
    source: DgsCircuit = DgsCircuit()
    source.parse_dgs(str(path))
    assert len(source.elmvacs) == 1
    native_source: Any = source.elmvacs[0]
    assert native_source.Unom == pytest.approx(record['Unom_kv'])
    assert native_source.usetp == pytest.approx(record['usetp_pu'])
    assert native_source.phisetp == pytest.approx(record['phisetp_deg'])
    assert native_source.R1 == pytest.approx(record['R1_ohm'])
    assert native_source.X1 == pytest.approx(record['X1_ohm'])
    assert native_source.R0 == pytest.approx(record['R0_ohm'])
    assert native_source.X0 == pytest.approx(record['X0_ohm'])
    assert native_source.R2 == pytest.approx(record['R2_ohm'])
    assert native_source.X2 == pytest.approx(record['X2_ohm'])
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
                                       dynamic_simulation_mode=DynamicSimulationMode.RMS)
    boundary: Any = grid.external_grids[0]
    impedance: Any = grid.series_reactances[0]
    assert boundary.Vm == pytest.approx(record['usetp_pu'] * record['Unom_kv'] / 110.0)
    assert boundary.Va == pytest.approx(math.radians(record['phisetp_deg']))
    assert impedance.R == pytest.approx(record['R1_ohm'] / 121.0)
    assert impedance.X == pytest.approx(record['X1_ohm'] / 121.0)
    assert impedance.R0 == pytest.approx(record['R0_ohm'] / 121.0)
    assert impedance.X0 == pytest.approx(record['X0_ohm'] / 121.0)
    assert impedance.R2 == pytest.approx(record['R2_ohm'] / 121.0)
    assert impedance.X2 == pytest.approx(record['X2_ohm'] / 121.0)
    native: np.ndarray = read_trace(reference_path)
    # The imported internal source bus carries the native phase in Va0.
    # Request stored bus guesses because the default compiler seed is 1∠0.
    result: gce.PowerFlowResults = gce.power_flow(grid, options=gce.PowerFlowOptions(
        tolerance=1e-9, max_iter=100, use_stored_guess=True))
    assert result.converged
    terminal_index: int = next(index for index, bus in enumerate(grid.buses)
                               if bus.name == 'Generator bus')
    assert math.degrees(np.angle(result.voltage[terminal_index])) == pytest.approx(
        native['voltage_angle_deg'][0], abs=1e-6)
    trace: dict[str, np.ndarray]
    evidence: dict[str, Any]
    trace, evidence = run(path, 0.001)
    assert evidence['initialized'] and evidence['converged']
    assert trace['time_s'][-1] == pytest.approx(0.4)
    selected: np.ndarray = ((trace['time_s'] > 0.003)
                            & (np.abs(trace['time_s'] - 0.1) > 0.005)
                            & (np.abs(trace['time_s'] - 0.2) > 0.005))
    channel: str
    tolerance: float
    for channel, tolerance in (('load_p_mw', 3e-6), ('load_q_mvar', 1e-6),
                               ('voltage_pu', 1e-7)):
        reference: np.ndarray = np.interp(trace['time_s'][selected],
                                          native['time_s'], native[channel])
        assert np.isfinite(trace[channel]).all()
        assert np.max(np.abs(trace[channel][selected] - reference)) < tolerance
