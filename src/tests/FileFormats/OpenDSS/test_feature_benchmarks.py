"""Exercise the OpenDSS harmonic and protection benchmark workflows."""

import csv
import runpy
import shutil
from pathlib import Path

import numpy as np
import pytest

from VeraGridEngine.IO.opendss import native_opendss_to_veragrid
from VeraGridEngine.Simulations.Harmonics3phase.harmonic_driver import Harmonics3phaseDriver


def test_feature_benchmarks_against_opendss(tmp_path: Path) -> None:
    """Compare fresh VeraGrid results against saved OpenDSS exports.

    :param tmp_path: Isolated benchmark output directory.
    :return: None.
    """
    root: Path = Path(__file__).resolve().parents[4]
    benchmark: Path = root / 'benchmarks/opendss_comparison'
    reference: Path = Path(__file__).parent / 'data/feature_reference'
    namespace = runpy.run_path(str(benchmark / 'feature_benchmarks.py'))
    for name in ('harmonic_load', 'protection_sequence', 'recloser_sequence', 'rms_generator'):
        case: Path = tmp_path / name
        case.mkdir()
        shutil.copyfile(benchmark / 'data/feature_benchmarks' / name / 'master.dss', case / 'master.dss')
        namespace['run_case'](case, None, reference / name)
    with (tmp_path / 'harmonic_load/harmonics.csv').open(newline='') as stream:
        harmonics = list(csv.DictReader(stream))
    fifth = [row for row in harmonics if row['order'] == '5.0' and row['quantity'] == 'voltage_V']
    assert len(fifth) == 3
    assert max(abs(float(row['magnitude_difference'])) for row in fifth) < 0.001
    third = [row for row in harmonics if row['order'] == '3.0' and row['quantity'] == 'voltage_V']
    assert len(third) == 3
    assert max(abs(float(row['magnitude_difference'])) for row in third) < 0.001
    assert max(abs(float(row['angle_difference_deg'])) for row in third) < 0.01
    assert {row['order'] for row in harmonics} == {'3.0', '5.0', '7.0'}
    with (tmp_path / 'protection_sequence/coordination.csv').open(newline='') as stream:
        coordination = list(csv.DictReader(stream))
    assert float(coordination[-1]['opendss_seconds']) == pytest.approx(0.4)
    assert float(coordination[-1]['veragrid_seconds']) == pytest.approx(0.4)
    with (tmp_path / 'recloser_sequence/sequence.csv').open(newline='') as stream:
        operations = list(csv.DictReader(stream))
    assert [row['opendss_action'] for row in operations] == ['open', 'close', 'open', 'lockout']
    assert [row['veragrid_action'] for row in operations] == ['open', 'close', 'open', 'lockout']
    assert max(abs(float(row['difference_seconds'])) for row in operations) <= 0.011
    with (tmp_path / 'rms_generator/rms_comparison.csv').open(newline='') as stream:
        rms = list(csv.DictReader(stream))
    assert len(rms) == 200
    assert max(abs(float(row['voltage_difference_pu'])) for row in rms) < 0.001
    assert max(abs(float(row['power_difference_mw'])) for row in rms) < 0.23
    assert max(abs(float(row['frequency_difference_hz'])) for row in rms) < 0.04
    assert max(abs(float(row['angle_difference_deg'])) for row in rms) < 0.7


def test_generator_classical_model_import(tmp_path: Path) -> None:
    """Preserve generator ratings and create the RMS machine on system base.

    :param tmp_path: Isolated input directory.
    :return: None.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('new circuit.test bus1=source basekv=12.47\n'
                      'new generator.g bus1=source phases=3 kv=12.47 kw=2000 kvar=200 kva=5000 '
                      'model=1 h=3 d=1 xdp=0.2 xdpp=0.15 xrdp=20\n')
    grid = native_opendss_to_veragrid(str(master))
    assert grid is not None
    generator = next(item for item in grid.generators if item.name == 'g')
    assert generator.P == pytest.approx(2.0)
    assert generator.Q == pytest.approx(0.2)
    assert generator.Snom == pytest.approx(5.0)
    assert generator.X1 == pytest.approx(4.0)
    assert generator.X2 == pytest.approx(3.0)
    machine = generator.rms_model.children[0]
    values: dict[str, float] = {variable.name: expression.value for variable, expression in machine.event_dict.items()
                                if variable.name in ('M', 'D', 'Xd_prime')}
    assert values['M'] == pytest.approx(0.3)
    assert values['D'] == pytest.approx(0.05)
    assert values['Xd_prime'] == pytest.approx(4.0)


def test_harmonic_line_length_and_power_base(tmp_path: Path) -> None:
    """Keep the physical harmonic result after length editing and system rebasing.

    :param tmp_path: Isolated benchmark output directory.
    :return: None.
    """
    root: Path = Path(__file__).resolve().parents[4]
    benchmark: Path = root / 'benchmarks/opendss_comparison'
    case: Path = tmp_path / 'harmonic_load'
    case.mkdir()
    source: str = (benchmark / 'data/feature_benchmarks/harmonic_load/master.dss').read_text()
    master: Path = case / 'master.dss'
    master.write_text(source)
    grid = native_opendss_to_veragrid(str(master))
    assert grid is not None
    line = next(item for item in grid.lines if item.name == 'feeder')
    before_r: float = line.earth_return_r
    before_x: float = line.earth_return_x
    line.length = 2.0
    assert line.earth_return_r == pytest.approx(2.0 * before_r)
    assert line.earth_return_x == pytest.approx(2.0 * before_x)
    with (Path(__file__).parent / 'data/feature_reference/harmonic_load/length_2km_comparison.csv').open(newline='') as stream:
        results = list(csv.DictReader(stream))
    reference = next(row for row in results if row['order'] == '3.0' and row['phase'] == '1'
                     and row['quantity'] == 'voltage_V')
    orders: np.ndarray = np.array([3.0])
    study: Harmonics3phaseDriver = Harmonics3phaseDriver(grid, selected_orders=orders)
    study.run()
    bus_index: int = list(grid.get_bus_names()).index('load')
    voltage: complex = study.results.voltage[0, 4 * bus_index + 1]
    assert abs(voltage) * 20000.0 / np.sqrt(3.0) == pytest.approx(float(reference['opendss_magnitude']), rel=1e-4)
    grid.change_base(200.0)
    assert line.earth_return_r == pytest.approx(4.0 * before_r)
    assert line.earth_return_x == pytest.approx(4.0 * before_x)
    rebased: Harmonics3phaseDriver = Harmonics3phaseDriver(grid, selected_orders=orders)
    rebased.run()
    assert rebased.results.voltage[0, 4 * bus_index + 1] == pytest.approx(voltage, rel=1e-6)
