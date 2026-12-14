"""Native ElmSind reactor impedance and disturbed RMS trajectory parity."""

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


@pytest.mark.parametrize('label', ('reactive_5', 'lossy_5', 'lossy_10'))
def test_native_elmsind_reactor_fault_trajectory(label: str) -> None:
    """Match native reactor settings and the complete loaded fault response.

    :param label: Native short-circuit voltage and copper-loss selection.
    :return: None.
    """
    directory: Path = (Path(__file__).resolve().parents[2]
                       / 'data/grids/DGS/native_elmsind_pf2024_20261120')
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
    assert len(source.elmsinds) == 1
    assert source.elmsinds[0].uk == pytest.approx(record['uk_percent'])
    assert source.elmsinds[0].Pcu == pytest.approx(record['Pcu_kw'])
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
                                       dynamic_simulation_mode=DynamicSimulationMode.RMS)
    assert len(grid.series_reactances) == 1 and grid.series_reactances[0].active
    assert len(grid.lines) == 1 and not grid.lines[0].active
    device_base_resistance: float = record['Pcu_kw'] / 1000.0 / record['Sn_mva']
    device_base_impedance: float = record['uk_percent'] / 100.0
    expected_scale: float = (grid.Sbase / record['Sn_mva']) * (record['ucn_kv'] / 110.0) ** 2
    assert grid.series_reactances[0].R == pytest.approx(device_base_resistance * expected_scale)
    assert grid.series_reactances[0].X == pytest.approx(
        math.sqrt(device_base_impedance ** 2 - device_base_resistance ** 2) * expected_scale)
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
    for channel, tolerance in (('load_p_mw', 5e-7), ('load_q_mvar', 2e-7),
                               ('voltage_pu', 1e-7)):
        assert np.isfinite(trace[channel]).all()
        reference: np.ndarray = np.interp(trace['time_s'][selected],
                                          native['time_s'], native[channel])
        assert np.max(np.abs(trace[channel][selected] - reference)) < tolerance


def test_native_elmsind_reactor_save_reload(tmp_path: Path) -> None:
    """Retain the lossy reactor impedance and operating point after saving.

    :param tmp_path: Isolated saved-grid directory.
    :return: None.
    """
    source: Path = (Path(__file__).resolve().parents[2]
                    / 'data/grids/DGS/native_elmsind_pf2024_20261120/lossy_5.dgs')
    grid: MultiCircuit = dgs_to_circuit(str(source))
    before: gce.PowerFlowResults = gce.power_flow(grid)
    assert before.converged
    filename: Path = tmp_path / 'native_elmsind.veragrid'
    gce.save_file(grid, str(filename))
    loaded: MultiCircuit = gce.open_file(str(filename))
    assert len(loaded.series_reactances) == 1
    assert loaded.series_reactances[0].R == pytest.approx(grid.series_reactances[0].R)
    assert loaded.series_reactances[0].X == pytest.approx(grid.series_reactances[0].X)
    after: gce.PowerFlowResults = gce.power_flow(loaded)
    assert after.converged
    np.testing.assert_allclose(after.voltage, before.voltage, atol=1e-9)


@pytest.mark.parametrize('label', ('rated_voltage_120', 'rated_power_50',
                                   'out_of_service', 'switch_open'))
def test_native_elmsind_rating_and_service_options(label: str) -> None:
    """Match native AC rating changes and both ways of disconnecting a reactor.

    :param label: Exported rating or service-state selection.
    :return: None.
    """
    directory: Path = (Path(__file__).resolve().parents[2]
                       / 'data/grids/DGS/native_elmsind_pf2024_20261120/options_ac')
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
    assert len(source.elmsinds) == 1
    assert source.elmsinds[0].ucn == pytest.approx(record['ucn_kv'])
    assert source.elmsinds[0].Sn == pytest.approx(record['Sn_mva'])
    assert source.elmsinds[0].outserv == record['outserv']
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
                                       dynamic_simulation_mode=DynamicSimulationMode.RMS)
    assert len(grid.series_reactances) == 1 and len(grid.lines) == 1
    expected_active: bool = record['outserv'] == 0 and record['switch_on'] == 1
    assert grid.series_reactances[0].active == expected_active
    assert grid.lines[0].active == (record['line_outserv'] == 0)
    device_base_resistance: float = record['Pcu_kw'] / 1000.0 / record['Sn_mva']
    device_base_impedance: float = record['uk_percent'] / 100.0
    expected_scale: float = (grid.Sbase / record['Sn_mva']) * (record['ucn_kv'] / 110.0) ** 2
    assert grid.series_reactances[0].R == pytest.approx(device_base_resistance * expected_scale)
    assert grid.series_reactances[0].X == pytest.approx(
        math.sqrt(device_base_impedance ** 2 - device_base_resistance ** 2) * expected_scale)
    trace: dict[str, np.ndarray]
    evidence: dict[str, Any]
    trace, evidence = run(path, 0.001)
    assert evidence['initialized'] and evidence['converged']
    assert trace['time_s'][-1] == pytest.approx(0.4)
    native: np.ndarray = read_trace(reference_path)
    selected: np.ndarray = ((trace['time_s'] > 0.003)
                            & (np.abs(trace['time_s'] - 0.1) > 0.005)
                            & (np.abs(trace['time_s'] - 0.2) > 0.005))
    channel: str
    tolerance: float
    for channel, tolerance in (('load_p_mw', 5e-7), ('load_q_mvar', 2e-7),
                               ('voltage_pu', 1e-7)):
        assert np.isfinite(trace[channel]).all()
        reference: np.ndarray = np.interp(trace['time_s'][selected],
                                          native['time_s'], native[channel])
        assert np.max(np.abs(trace[channel][selected] - reference)) < tolerance


def test_native_elmsind_open_switch_save_reload(tmp_path: Path) -> None:
    """Persist the disconnected reactor alongside the active fallback line.

    :param tmp_path: Isolated saved-grid directory.
    :return: None.
    """
    source: Path = (Path(__file__).resolve().parents[2]
                    / 'data/grids/DGS/native_elmsind_pf2024_20261120/options_ac/switch_open.dgs')
    grid: MultiCircuit = dgs_to_circuit(str(source))
    assert not grid.series_reactances[0].active and grid.lines[0].active
    before: gce.PowerFlowResults = gce.power_flow(grid)
    assert before.converged
    filename: Path = tmp_path / 'native_elmsind_open.veragrid'
    gce.save_file(grid, str(filename))
    loaded: MultiCircuit = gce.open_file(str(filename))
    assert not loaded.series_reactances[0].active and loaded.lines[0].active
    after: gce.PowerFlowResults = gce.power_flow(loaded)
    assert after.converged
    np.testing.assert_allclose(after.voltage, before.voltage, atol=1e-9)


def test_native_dc_chopper_resistance_import() -> None:
    """Retain initialized DC ElmSind resistance from an unchanged native DGS.

    :return: None.
    """
    path: Path = (Path(__file__).resolve().parents[2]
                  / 'data/grids/DGS/hvdc_vsc_v3_complete_static_dynamic.dgs')
    source: DgsCircuit = DgsCircuit()
    source.parse_dgs(str(path))
    native_reactors: list[Any] = list(device for device in source.elmsinds
                                      if device.loc_name.startswith('DC Chopper'))
    assert len(native_reactors) == 2
    grid: MultiCircuit = dgs_to_circuit(str(path))
    imported: list[Any] = list(device for device in grid.series_reactances
                               if device.name.startswith('DC Chopper'))
    assert len(imported) == 2
    reactor: Any
    for reactor in imported:
        assert reactor.active
        assert reactor.bus_from.is_dc and reactor.bus_to.is_dc
        assert reactor.R == pytest.approx(99999.0 * grid.Sbase / 525.0 ** 2)
        assert reactor.X == pytest.approx(0.0)
    assert all(device.Rin == pytest.approx(99999.0)
               and device.initial_resistance_column_declared for device in native_reactors)


@pytest.mark.parametrize('label', ('explicit_rx', 'inductance_resistance',
                                   'absolute_impedance', 'uk_real_part'))
def test_native_elmsind_impedance_entry_forms(label: str) -> None:
    """Retain native equivalent impedance fields and their RMS fault response.

    :param label: Native impedance entry selection.
    :return: None.
    """
    directory: Path = (Path(__file__).resolve().parents[2]
                       / 'data/grids/DGS/native_elmsind_pf2024_20261120/options_impedance')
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
    assert len(source.elmsinds) == 1
    reactor: Any = source.elmsinds[0]
    field_values: tuple[tuple[str, float | None], ...] = (
        ('uk', reactor.uk), ('ukr', reactor.ukr), ('Pcu', reactor.Pcu),
        ('Zd', reactor.Zd), ('rrea', reactor.rrea), ('xrea', reactor.xrea),
        ('lrea', reactor.lrea))
    field: str
    value: float | None
    for field, value in field_values:
        assert value is not None
        exported: float = float(value)
        assert exported == pytest.approx(record['readback'][field], rel=1e-5, abs=1e-5)
    grid: MultiCircuit = dgs_to_circuit(str(path), use_dynamic_information=True,
                                       dynamic_simulation_mode=DynamicSimulationMode.RMS)
    assert len(grid.series_reactances) == 1 and grid.series_reactances[0].active
    assert reactor.rrea is not None and reactor.xrea is not None
    assert grid.series_reactances[0].R == pytest.approx(reactor.rrea / 121.0, rel=1e-5)
    assert grid.series_reactances[0].X == pytest.approx(reactor.xrea / 121.0, rel=1e-5)
    trace: dict[str, np.ndarray]
    evidence: dict[str, Any]
    trace, evidence = run(path, 0.001)
    assert evidence['initialized'] and evidence['converged']
    assert trace['time_s'][-1] == pytest.approx(0.4)
    native: np.ndarray = read_trace(reference_path)
    selected: np.ndarray = ((trace['time_s'] > 0.003)
                            & (np.abs(trace['time_s'] - 0.1) > 0.005)
                            & (np.abs(trace['time_s'] - 0.2) > 0.005))
    channel: str
    tolerance: float
    for channel, tolerance in (('load_p_mw', 5e-7), ('load_q_mvar', 2e-7),
                               ('voltage_pu', 1e-7)):
        assert np.isfinite(trace[channel]).all()
        reference: np.ndarray = np.interp(trace['time_s'][selected],
                                          native['time_s'], native[channel])
        assert np.max(np.abs(trace[channel][selected] - reference)) < tolerance
