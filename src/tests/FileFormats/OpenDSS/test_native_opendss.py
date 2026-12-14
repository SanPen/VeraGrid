"""Exercise the native OpenDSS master-file import workflow."""

import csv
import math
import shutil
from pathlib import Path

import pytest

import VeraGridEngine.api as vg

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.opendss import native_opendss_to_veragrid, parse_opendss



def assert_load_export(loads: list, model: object, path: Path) -> None:
    """Compare imported ZIP values with OpenDSS nominal load exports.

    :param loads: Imported loads.
    :param model: Parsed OpenDSS model.
    :param path: OpenDSS load export.
    """
    lookup = {load.name.upper(): load for load in loads}
    with path.open(newline='') as stream:
        for row in csv.DictReader(stream):
            name: str = row['Load'].strip().upper()
            load = lookup[name]
            properties: dict[str, str] = dict(model.objects['load.' + name.lower()].properties)
            phases: int = int(properties.get('phases', '3'))
            voltage: float = float(properties.get('kv', str(load.bus.Vnom)))
            if phases == 1 and properties.get('conn', 'wye').lower() not in ('delta', 'd', 'll'):
                voltage *= math.sqrt(3)
            else:
                pass
            scale: float = load.bus.Vnom / voltage
            p: float = load.P + load.G / scale ** 2 + load.Ir / scale
            q: float = load.Q - load.B / scale ** 2 - load.Ii / scale
            assert p * 1000 == pytest.approx(float(row[' kW']), abs=0.01)
            assert q * 1000 == pytest.approx(float(row[' kvar']), abs=0.01)

def test_master_file_import(tmp_path: Path) -> None:
    """Follow referenced files, apply edits and convert a simple feeder.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('Clear\nNew Circuit.Feeder basekv=12.47 bus1=source\nRedirect "network.dss"\n')
    (tmp_path / 'network.dss').write_text(
        'New Line.L1 bus1=source bus2=load r1=0.1 x1=0.2 length=2\n'
        'New Load.L1 bus1=load kw=100 kvar=20\n'
        '~ kw=150 ! continuation\n'
        'New Load.L2 like=L1 bus1=load kw=25\n'
        'Edit Load.L1 kvar=30\n'
    )
    logger: Logger = Logger()
    model = parse_opendss(str(master), logger)
    assert str(master) in str(logger)
    assert str(tmp_path / 'network.dss') in str(logger)
    assert str(logger).index(str(master)) < str(logger).index(str(tmp_path / 'network.dss'))
    assert model.objects['load.l1'].properties[-1] == ('kvar', '30')
    grid = native_opendss_to_veragrid(str(master), logger)
    assert len(grid.buses) == 3
    assert len(grid.lines) == 2
    assert next(line for line in grid.lines if line.name == 'l1').R == pytest.approx(0.2 * grid.Sbase / 12.47 ** 2)
    assert len(grid.loads) == 2
    assert grid.loads[0].P == pytest.approx(0.15)
    assert grid.loads[0].Q == pytest.approx(0.03)
    assert grid.loads[1].P == pytest.approx(0.025)
    assert grid.loads[1].Q == pytest.approx(0.02)


def test_recursive_redirect_reported(tmp_path: Path) -> None:
    """A cyclic file reference terminates and reports an error.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('Redirect master.dss\n')
    logger: Logger = Logger()
    parse_opendss(str(master), logger)
    assert logger.error_count() == 1


def test_bracketed_compile_and_case_insensitive_paths(tmp_path: Path) -> None:
    """Follow Windows-style bracketed paths and default extensions through a master script.

    :param tmp_path: Temporary feeder directory.
    """
    subdirectory: Path = tmp_path / 'Feeder Files'
    subdirectory.mkdir()
    (subdirectory / 'Master.DSS').write_text('New Circuit.C basekv=10\nRedirect [NETWORK]\n')
    (subdirectory / 'Network.DSS').write_text('New Load.L1 bus1=sourcebus kv=10 kw=50 kvar=10\n')
    entry: Path = tmp_path / 'run.dss'
    entry.write_text('Compile [feeder files\\master]\n')
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(entry), logger)
    assert grid is not None
    assert logger.error_count() == 0
    assert grid.loads[0].P == pytest.approx(0.05)
    assert [entry.value for entry in logger.entries if entry.msg == 'Read OpenDSS file'] == [
        str(entry.resolve()), str((subdirectory / 'Master.DSS').resolve()),
        str((subdirectory / 'Network.DSS').resolve())]


def test_linecode_and_nested_redirect(tmp_path: Path) -> None:
    """Apply a line code at its assignment position in a nested script.

    :param tmp_path: Temporary feeder directory.
    """
    subdirectory: Path = tmp_path / 'sub'
    subdirectory.mkdir()
    (tmp_path / 'master.dss').write_text('New Circuit.C basekv=10\nRedirect sub/network\n')
    (subdirectory / 'network.dss').write_text(
        '/* block comment\nnot a command\n*/\n'
        'New LineCode.C r1=0.1 x1=0.2 c1=0 units=km\n'
        'New Line.L bus1=sourcebus bus2=b r1=9 linecode=C x1=0.3 units=km length=2\n'
    )
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(tmp_path / 'master.dss'), logger)
    line = next(branch for branch in grid.lines if branch.name == 'l')
    assert line.R == pytest.approx(0.1 * 2 * grid.Sbase / 100)
    assert line.X == pytest.approx(0.3 * 2 * grid.Sbase / 100)
    assert logger.error_count() == 0


def test_ieee123_against_opendss() -> None:
    """Compare a real master and referenced files with OpenDSS-C exports."""
    data: Path = Path(__file__).parent / 'data' / 'ieee123'
    logger: Logger = Logger()
    model = parse_opendss(str(data / 'IEEE123Master.dss'), logger)
    grid = native_opendss_to_veragrid(str(data / 'IEEE123Master.dss'), logger)
    assert len(model.objects) == 1 + 29 + 126 + 91 + 8 + 7 + 4
    assert len(grid.buses) == 133
    assert len(grid.lines) == 127
    assert len(grid.loads) == 91
    assert len(grid.transformers2w) == 8
    assert len(grid.shunts) == 4
    assert logger.error_count() == 0
    assert any(entry.msg == 'Read OpenDSS file' and entry.value.endswith('IEEE123Master.dss') for entry in logger.entries)
    assert any(entry.msg == 'Unsupported OpenDSS command' and entry.value.lower() == 'calcvoltagebases'
               and 'IEEE123Master.dss:' in entry.device for entry in logger.entries)
    assert any(entry.msg == 'Balanced power flow uses an equivalent for this line' and entry.device == 'l1'
               and entry.value == '1' for entry in logger.entries)
    assert any(entry.msg == 'OpenDSS voltage-limit fallback is not modeled' and entry.device == 's1a'
               for entry in logger.entries)
    assert not any(entry.msg == 'Capacitor switching controls are not preserved' for entry in logger.entries)
    line = next(branch for branch in grid.lines if branch.name == 'l115')
    zbase: float = 4.16 ** 2 / grid.Sbase
    assert line.ys.values[1, 1] / zbase == pytest.approx(complex(6.422970611, -13.31824468), rel=1e-7)
    assert_load_export(grid.loads, model, data / 'ieee123_EXP_LOADS.csv')


def test_capacitor_control_import(tmp_path: Path) -> None:
    """Import voltage-controlled and fixed capacitors, retaining unsupported control warnings.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.test basekv=12.47 bus1=source\n'
                      'New Line.feeder bus1=source bus2=load r1=0.1 x1=0.2\n'
                      'New Capacitor.switched bus1=load kv=12.47 kvar=1200 states=[0]\n'
                      'New CapControl.voltage capacitor=switched element=line.feeder terminal=2 '
                      'type=voltage ptratio=60 onsetting=118 offsetting=121\n'
                      'New Capacitor.fixed bus1=load kv=12.47 kvar=100\n'
                      'New Capacitor.current bus1=load kv=12.47 kvar=100\n'
                      'New CapControl.current capacitor=current element=line.feeder type=current\n')
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    assert grid is not None
    assert len(grid.controllable_shunts) == 1
    shunt = grid.controllable_shunts[0]
    assert shunt.name == 'switched'
    assert shunt.step == 0
    assert shunt.b_steps[0] == pytest.approx(1.2)
    assert shunt.Vmin == pytest.approx(118 * 60 * math.sqrt(3) / 12470)
    assert shunt.Vmax == pytest.approx(121 * 60 * math.sqrt(3) / 12470)
    assert shunt.control_bus is shunt.bus
    assert {item.name for item in grid.shunts} == {'fixed', 'current'}
    assert any(entry.msg == 'Capacitor switching controls are not preserved' and entry.device == 'current'
               for entry in logger.entries)
    assert not any(entry.msg == 'Capacitor switching controls are not preserved' and entry.device == 'fixed'
                   for entry in logger.entries)


def test_spectrum_and_fuse_import(tmp_path: Path) -> None:
    """Retain harmonic spectra and fuse curve settings on an imported feeder.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.test basekv=12.47 bus1=source\n'
                      'New Line.feeder bus1=source bus2=load r1=0.1 x1=0.2\n'
                      'New Spectrum.third numharm=2 harmonic=[1 3] %mag=[100 8] angle=[0 30]\n'
                      'New Load.test bus1=load kv=12.47 kw=50 spectrum=third\n'
                      'New TCC_Curve.klink npts=2 c_array=[2 3] t_array=[300 4]\n'
                      'New Fuse.f1 monitoredobj=Line.feeder fusecurve=klink ratedcurrent=40 enabled=no\n'
                      'New Recloser.r1 monitoredobj=Line.feeder phasefast=klink phasedelayed=klink '
                      'phasetrip=200 shots=3 recloseintervals=[2 5] numfast=1\n'
                      'New Relay.current monitoredobj=Line.feeder type=current phasecurve=klink phasetrip=150 shots=1\n')
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    assert grid is not None
    spectrum = grid.loads[0].harmonic_spectrum
    assert spectrum in grid.harmonic_spectra
    orders, values = spectrum.get_values()
    assert orders.tolist() == [3.0]
    assert values[0] == pytest.approx(0.08 * complex(math.cos(math.pi / 6), math.sin(math.pi / 6)))
    fuses = grid.get_elements_by_type(vg.DeviceType.FuseDevice)
    assert len(fuses) == 1
    assert fuses[0].device.name == 'feeder'
    assert fuses[0].rated_current == 40
    assert not fuses[0].active
    assert fuses[0].curve.to_list() == [[2.0, 300.0], [3.0, 4.0]]
    reclosers = grid.get_elements_by_type(vg.DeviceType.RecloserDevice)
    assert len(reclosers) == 1
    assert reclosers[0].device.name == 'feeder'
    assert reclosers[0].phase_pickup == 200
    assert reclosers[0].reclose_count == 2
    assert reclosers[0].interval_2 == 5
    assert reclosers[0].phase_curve.to_list() == [[2.0, 300.0], [3.0, 4.0]]
    relays = grid.get_elements_by_type(vg.DeviceType.OvercurrentRelayDevice)
    assert len(relays) == 1 and relays[0].device.name == 'feeder'
    assert relays[0].phase_pickup == 150
    assert relays[0].phase_curve.to_list() == [[2.0, 300.0], [3.0, 4.0]]


def test_spectrum_files_and_defaults(tmp_path: Path) -> None:
    """Resolve spectrum data beside its DSS file and normalize fundamental phase.

    :param tmp_path: Temporary feeder directory.
    """
    (tmp_path / 'spectrum.csv').write_text('1,100,10\n3,8,50\n')
    (tmp_path / 'orders.txt').write_text('1\n5\n')
    (tmp_path / 'spectra.dss').write_text('New Spectrum.csvcase numharm=2 csvfile=spectrum.csv\n'
                                          'New Spectrum.filecase numharm=2 harmonic=(file=orders.txt) %mag=[100 20]\n')
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.test basekv=12.47 bus1=source\nRedirect spectra.dss\n'
                      'New Load.a bus1=source spectrum=csvcase\n'
                      'New Load.b bus1=source spectrum=filecase\n'
                      'New Load.c bus1=source\n')
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    assert grid is not None
    csv_spectrum = grid.loads[0].harmonic_spectrum
    orders, multipliers = csv_spectrum.get_values()
    assert orders.tolist() == [3]
    assert multipliers[0] == pytest.approx(0.08 * complex(math.cos(math.radians(20)), math.sin(math.radians(20))))
    assert grid.loads[1].harmonic_spectrum.get_values()[0].tolist() == [5]
    assert grid.loads[2].harmonic_spectrum.name == 'defaultload'
    assert any(entry.msg == 'Read OpenDSS data file' and entry.value.endswith('spectrum.csv') for entry in logger.entries)


def test_real_dg_protection_geometry_and_devices() -> None:
    """Import the real DG feeder and resolve protection devices to its geometry-based lines."""
    root: Path = Path(__file__).resolve().parents[4]
    master: Path = root / 'benchmarks/opendss_comparison/data/ieee/IEEETestCases/DG_Protection/DG_Prot_Fdr.dss'
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    assert grid is not None
    assert logger.error_count() == 0
    lines = {line.name: line for line in grid.lines}
    assert {'l1', 'l2', 'l3', 'l4', 'l5', 'la', 'lb'} <= set(lines)
    fuses = grid.get_elements_by_type(vg.DeviceType.FuseDevice)
    reclosers = grid.get_elements_by_type(vg.DeviceType.RecloserDevice)
    relays = grid.get_elements_by_type(vg.DeviceType.OvercurrentRelayDevice)
    assert {fuse.device.name for fuse in fuses} == {'la', 'lb'}
    assert {recloser.device.name for recloser in reclosers} == {'l1', 'l4', 'l5'}
    assert len(relays) == 1 and relays[0].device.name == 'tg'
    assert all(fuse.breaker is fuse.device for fuse in fuses)
    assert all(recloser.breaker is recloser.device for recloser in reclosers)
    assert relays[0].breaker is relays[0].device
    assert relays[0].undervoltage_curve.to_list() == [[0.5, 0.166], [0.9, 2.0]]
    assert relays[0].overvoltage_curve.to_list() == [[1.1, 1.0], [1.2, 0.166]]


def test_harmonic_earth_return_roundtrip(tmp_path: Path) -> None:
    """Preserve line-code earth-return settings through a native project round trip.

    :param tmp_path: Temporary feeder and project directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.test basekv=10 bus1=source\n'
                      'New LineCode.c nphases=3 r1=0.1 x1=0.2 r0=0.3 x0=0.4 units=km rg=0.02 xg=0.1 rho=50\n'
                      'New Line.l bus1=source bus2=load linecode=c length=2 units=km\n')
    grid = native_opendss_to_veragrid(str(master))
    assert grid is not None
    line = next(item for item in grid.lines if item.name == 'l')
    zbase: float = 10.0 ** 2 / grid.Sbase
    assert line.earth_return_r == pytest.approx(0.04 / zbase)
    assert line.earth_return_x == pytest.approx(0.2 / zbase)
    assert line.earth_resistivity == 50
    path: Path = tmp_path / 'grid.veragrid'
    assert not vg.FileSave(grid, str(path)).save().has_errors()
    restored = vg.FileOpen(str(path)).open()
    loaded_line = next(item for item in restored.lines if item.name == 'l')
    assert loaded_line.earth_return_r == pytest.approx(line.earth_return_r)
    assert loaded_line.earth_return_x == pytest.approx(line.earth_return_x)
    assert loaded_line.earth_resistivity == 50


def test_linecode_unit_conversion(tmp_path: Path) -> None:
    """Convert line length into the units of its referenced line code.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\n'
                      'New LineCode.C r1=1 x1=2 units=km\n'
                      'New Line.L bus1=sourcebus bus2=b linecode=C units=m length=500\n')
    grid = native_opendss_to_veragrid(str(master), Logger())
    line = next(branch for branch in grid.lines if branch.name == 'l')
    assert line.R == pytest.approx(0.5)
    assert line.X == pytest.approx(1.0)


def test_ieee13_against_opendss() -> None:
    """Compare a second real feeder with OpenDSS-C exports."""
    data: Path = Path(__file__).parent / 'data' / 'ieee13'
    logger: Logger = Logger()
    model = parse_opendss(str(data / 'IEEE13Nodeckt.dss'), logger)
    grid = native_opendss_to_veragrid(str(data / 'IEEE13Nodeckt.dss'), logger)
    assert len(model.objects) == 1 + 36 + 12 + 15 + 5 + 3 + 2
    assert len(grid.buses) == 17
    assert len(grid.lines) == 12
    assert len(grid.switch_devices) == 1
    assert len(grid.loads) == 15
    assert len(grid.transformers2w) == 5
    assert len(grid.shunts) == 2
    assert logger.error_count() == 0
    line = next(branch for branch in grid.lines if branch.name == '650632')
    zbase: float = line.bus_from.Vnom ** 2 / grid.Sbase
    assert line.ys.values[1, 1] / zbase == pytest.approx(complex(1.145122052, -3.300600731), rel=1e-7)
    assert (line.ysh.values[1, 1] / 1e6 / zbase / 2).imag == pytest.approx(2e-7, rel=0.01)
    assert_load_export(grid.loads, model, data / 'IEEE13Nodeckt_EXP_LOADS.csv')


def test_executive_edits(tmp_path: Path) -> None:
    """Apply OpenDSS duplicate-new, implicit edit and enable commands in order.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\n'
                      'New Load.L bus1=sourcebus kw=10 kvar=2\n'
                      'New Load.L kw=20\n'
                      'Load.L.kvar=5\n'
                      'Disable Load.L\n')
    grid = native_opendss_to_veragrid(str(master), Logger())
    assert grid.loads[0].P == pytest.approx(0.02)
    assert grid.loads[0].Q == pytest.approx(0.005)
    assert not grid.loads[0].active


def test_linecode_is_copied_when_assigned(tmp_path: Path) -> None:
    """Keep the line-code values that existed when each line was defined.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\n'
                      'New LineCode.C r1=1 x1=2 units=km\n'
                      'New Line.First bus1=sourcebus bus2=a linecode=C\n'
                      'Edit LineCode.C r1=3\n'
                      'New Line.Second bus1=a bus2=b linecode=C\n')
    grid = native_opendss_to_veragrid(str(master), Logger())
    assert next(line for line in grid.lines if line.name == 'first').R == pytest.approx(1.0)
    assert next(line for line in grid.lines if line.name == 'second').R == pytest.approx(3.0)


@pytest.mark.parametrize('fault_type,phases,reference_ka', [
    (vg.FaultType.LLL, vg.PhasesShortCircuit.abc, 10.7325),
    (vg.FaultType.LG, vg.PhasesShortCircuit.a, 6.46648),
    (vg.FaultType.LL, vg.PhasesShortCircuit.bc, 9.294),
])
def test_imported_feeder_power_flow_and_fault_against_opendss(fault_type: vg.FaultType,
                                                               phases: vg.PhasesShortCircuit,
                                                               reference_ka: float) -> None:
    """Compare power flow and faults on an imported OpenDSS circuit.

    :param fault_type: Sequence fault type.
    :param phases: Faulted phase selection.
    :param reference_ka: OpenDSS current magnitude.
    """
    path: Path = Path(__file__).parent / 'data' / 'balanced' / 'master.dss'
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(path), logger)
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(control_q=False)
    result = vg.power_flow(grid, options)
    assert result.converged
    source_index: int = next(i for i, bus in enumerate(grid.buses) if bus.name == 'source')
    load_index: int = next(i for i, bus in enumerate(grid.buses) if bus.name == 'load')
    assert abs(result.voltage[source_index]) == pytest.approx(0.99871, abs=1e-5)
    assert abs(result.voltage[load_index]) == pytest.approx(0.99612, abs=1e-5)
    grid.add_short_circuit_event(vg.ShortCircuitEvent(device=grid.buses[load_index],
        fault_type=fault_type, method=vg.MethodShortCircuit.sequences,
        phases=phases, r_fault=0.0, x_fault=0.0))
    study: vg.ShortCircuitDriver = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), options, result, None)
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.results.fault_solved[0] == 1
    assert abs(study.results.ICurrent[load_index, 0]) == pytest.approx(reference_ka, rel=0.01)


def test_phase_data_from_ieee13() -> None:
    """Preserve single-phase loads and phase-specific line conductor matrices."""
    path: Path = Path(__file__).parent / 'data' / 'ieee13' / 'IEEE13Nodeckt.dss'
    grid = native_opendss_to_veragrid(str(path), Logger())
    load = next(item for item in grid.loads if item.name == '634b')
    assert (load.Pa, load.Pb, load.Pc) == pytest.approx((0.0, 0.12, 0.0))
    assert (load.Qa, load.Qb, load.Qc) == pytest.approx((0.0, 0.09, 0.0))
    line = next(item for item in grid.lines if item.name == '684611')
    assert not line.ys.phA and not line.ys.phB and line.ys.phC
    assert abs(line.ys.values[3, 3]) > 0.0


def test_ieee13_three_phase_fixed_taps_against_opendss() -> None:
    """Compare every reported node voltage with the fixed-tap OpenDSS case."""
    data: Path = Path(__file__).parent / 'data' / 'ieee13'
    grid = native_opendss_to_veragrid(str(data / 'IEEE13Nodeckt.dss'), Logger())
    result = vg.power_flow3ph(grid=grid, options=vg.PowerFlowOptions(retry_with_other_methods=False), scn_idx=0)
    assert result.converged
    indices = {bus.name.upper(): index for index, bus in enumerate(grid.buses)}
    voltages = (result.voltage_A, result.voltage_B, result.voltage_C)
    with (data / 'fixed_taps_voltages.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            index: int = indices[row['Bus'].strip(' "').upper()]
            for position in range(1, 4):
                phase: int = int(row[f' Node{position}'])
                if phase in (1, 2, 3):
                    assert abs(voltages[phase - 1][index]) == pytest.approx(float(row[f' pu{position}']), abs=0.01)
                else:
                    pass


def test_source_positional_values_and_load_abbreviations(tmp_path: Path) -> None:
    """Interpret common positional source and abbreviated load properties.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\n~ mvasc3=200000 210000\n'
                      'New Load.L phases=1 bus=sourcebus.2 kv=5.7735 kw=20 kvar=10 mode=2\n')
    logger: Logger = Logger()
    model = parse_opendss(str(master), logger)
    source: dict[str, str] = dict(model.objects['circuit.c'].properties)
    assert source['mvasc3'] == '200000'
    assert source['mvasc1'] == '210000'
    grid = native_opendss_to_veragrid(str(master), logger)
    assert len(grid.loads) == 1
    assert grid.loads[0].G2 == pytest.approx(0.02, rel=1e-5)
    assert grid.loads[0].B2 == pytest.approx(-0.01, rel=1e-5)


def test_full_matrix_linecode_after_phase_assignment(tmp_path: Path) -> None:
    """Follow OpenDSS line-code phase count and read full symmetric matrices.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\n'
                      'New LineCode.C nphases=2 rmatrix=[1 .1 | .1 2] xmatrix=[2 .2 | .2 4]\n'
                      'New Line.L bus1=sourcebus.1.2 bus2=b.1.2 linecode=C phases=1\n')
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    line = next(branch for branch in grid.lines if branch.name == 'l')
    assert line.ys.phA and line.ys.phB and not line.ys.phC
    assert logger.error_count() == 0


def test_file_open_uses_native_opendss(tmp_path: Path) -> None:
    """Open a DSS master through the normal VeraGrid file interface.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\nRedirect loads.dss\n')
    (tmp_path / 'loads.dss').write_text('New Load.L bus1=sourcebus kw=10 kvar=5\n')
    loader: vg.FileOpen = vg.FileOpen(str(master))
    grid = loader.open()
    assert grid is not None
    assert len(grid.loads) == 1
    assert grid.loads[0].P == pytest.approx(0.01)
    assert str(master) in str(loader.logger)
    assert str(tmp_path / 'loads.dss') in str(loader.logger)


def test_transformer_inline_rpn(tmp_path: Path) -> None:
    """Evaluate OpenDSS arithmetic while converting transformer impedance.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\n'
                      'New Transformer.T buses=[sourcebus b] kvs=[10 1] kvas=[1000 1000] '
                      'xhl=(2 sqr) %loadloss=(0.5 2 *)\n')
    grid = native_opendss_to_veragrid(str(master), Logger())
    assert grid.transformers2w[0].X == pytest.approx(4.0)
    assert grid.transformers2w[0].R == pytest.approx(1.0)


def test_component_file_does_not_open_as_a_circuit(tmp_path: Path) -> None:
    """Reject a component DSS file and explain that an entry script is needed.

    :param tmp_path: Temporary feeder directory.
    """
    component: Path = tmp_path / 'lines.DSS'
    component.write_text('New Line.L bus1=a bus2=b r1=1 x1=2\n')
    loader: vg.FileOpen = vg.FileOpen(str(component))
    assert loader.open() is None
    assert loader.logger.has_errors()
    assert 'component file' in str(loader.logger)


def test_missing_redirect_does_not_open_partial_circuit(tmp_path: Path) -> None:
    """Do not replace an existing project with a broken partial DSS import.

    :param tmp_path: Temporary feeder directory.
    """
    master: Path = tmp_path / 'master.dss'
    master.write_text('New Circuit.C basekv=10\nRedirect missing.dss\n')
    loader: vg.FileOpen = vg.FileOpen(str(master))
    assert loader.open() is None
    assert 'file not found' in str(loader.logger).lower()


def test_ieee_four_bus_overhead_geometry_against_opendss() -> None:
    """Import reduced overhead geometry and compare node voltages with OpenDSS."""
    root: Path = Path(__file__).resolve().parents[4]
    path: Path = root / 'benchmarks/opendss_comparison/data/ieee/IEEETestCases/4Bus-YY-Bal/4Bus-YY-Bal.DSS'
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(path), logger)
    assert grid is not None
    assert len(grid.lines) == 3
    assert len(grid.wire_types) == 2
    result = vg.power_flow3ph(grid=grid, options=vg.PowerFlowOptions(retry_with_other_methods=False), scn_idx=0)
    assert result.converged
    index: int = next(i for i, bus in enumerate(grid.buses) if bus.name == 'n4')
    assert abs(result.voltage_A[index]) == pytest.approx(0.79848, abs=0.0002)
    assert abs(result.voltage_B[index]) == pytest.approx(0.85811, abs=0.0002)
    assert abs(result.voltage_C[index]) == pytest.approx(0.82474, abs=0.0002)


def test_three_phase_fault_uses_imported_three_phase_power_flow() -> None:
    """Compare a phase-domain line-to-ground fault with OpenDSS-C."""
    path: Path = Path(__file__).parent / 'data' / 'balanced' / 'master.dss'
    grid = native_opendss_to_veragrid(str(path), Logger())
    assert grid is not None
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(retry_with_other_methods=False)
    power_flow = vg.power_flow3ph(grid=grid, options=options, scn_idx=0)
    assert power_flow.converged
    index: int = next(i for i, bus in enumerate(grid.buses) if bus.name == 'load')
    resistance: float = 0.0001 / (grid.buses[index].Vnom ** 2 / grid.Sbase)
    event: vg.ShortCircuitEvent = vg.ShortCircuitEvent(device=grid.buses[index],
        fault_type=vg.FaultType.LG, method=vg.MethodShortCircuit.phases,
        phases=vg.PhasesShortCircuit.a, r_fault=resistance, x_fault=0.0)
    grid.add_short_circuit_event(event)
    study: vg.ShortCircuitDriver = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), options, None, power_flow)
    study.run()
    assert not study.logger.has_errors(), str(study.logger)
    assert study.results.fault_solved[0] == 1
    ibase: float = grid.Sbase / (math.sqrt(3.0) * grid.buses[index].Vnom)
    current: float = float(abs(study.results.voltageA[index, 0])) * ibase / resistance
    assert current == pytest.approx(6.469, rel=0.001)


def test_ieee37_fixed_taps_three_phase_against_opendss(tmp_path: Path) -> None:
    """Compare IEEE 37-bus phase voltages with both regulator taps fixed.

    :param tmp_path: Temporary feeder directory.
    """
    root: Path = Path(__file__).resolve().parents[4]
    source: Path = root / 'benchmarks/opendss_comparison/data/ieee/IEEETestCases/37Bus'
    master: Path = tmp_path / 'ieee37.dss'
    contents: str = (source / 'ieee37.dss').read_text()
    master.write_text(contents.replace('set maxiterations=100\nsolve',
                                       'set maxiterations=100\nset controlmode=off\nsolve'))
    shutil.copyfile(source / 'IEEELineCodes.DSS', tmp_path / 'IEEELineCodes.DSS')
    logger: Logger = Logger()
    grid = native_opendss_to_veragrid(str(master), logger)
    assert grid is not None
    jumper = next(line for line in grid.lines if line.name == 'jumper')
    assert not jumper.ys.phA and jumper.ys.phB and not jumper.ys.phC
    result = vg.power_flow3ph(grid=grid, options=vg.PowerFlowOptions(retry_with_other_methods=False), scn_idx=0)
    assert result.converged
    indices = {bus.name.upper(): index for index, bus in enumerate(grid.buses)}
    voltages = (result.voltage_A, result.voltage_B, result.voltage_C)
    with (Path(__file__).parent / 'data/ieee37/fixed_voltages.csv').open(newline='') as stream:
        for row in csv.DictReader(stream, skipinitialspace=True):
            index: int = indices[row['Bus'].strip().upper()]
            for position in range(1, 4):
                phase: int = int(row[f'Node{position}'])
                if phase in (1, 2, 3):
                    assert abs(voltages[phase - 1][index]) == pytest.approx(float(row[f'pu{position}']), abs=0.016)
                else:
                    pass


def test_ieee37_delta_ground_fault_against_opendss() -> None:
    """Keep delta loads ungrounded in a phase-domain ground-fault study."""
    root: Path = Path(__file__).resolve().parents[4]
    path: Path = root / 'benchmarks/opendss_comparison/data/ieee/IEEETestCases/37Bus/ieee37_fixed_taps.dss'
    grid = native_opendss_to_veragrid(str(path), Logger())
    assert grid is not None
    options: vg.PowerFlowOptions = vg.PowerFlowOptions(retry_with_other_methods=False)
    power_flow = vg.power_flow3ph(grid=grid, options=options, scn_idx=0)
    assert power_flow.converged
    index: int = next(i for i, bus in enumerate(grid.buses) if bus.name == '724')
    resistance: float = 0.0001 / (grid.buses[index].Vnom ** 2 / grid.Sbase)
    ibase: float = grid.Sbase / (math.sqrt(3.0) * grid.buses[index].Vnom)
    currents: list[float] = list()
    for phase in (vg.PhasesShortCircuit.a, vg.PhasesShortCircuit.b, vg.PhasesShortCircuit.c):
        event: vg.ShortCircuitEvent = vg.ShortCircuitEvent(device=grid.buses[index],
            fault_type=vg.FaultType.LG, method=vg.MethodShortCircuit.phases,
            phases=phase, r_fault=resistance, x_fault=0.0)
        grid.add_short_circuit_event(event)
        study: vg.ShortCircuitDriver = vg.ShortCircuitDriver(grid, vg.ShortCircuitOptions(), options, None, power_flow)
        study.run()
        assert not study.logger.has_errors(), str(study.logger)
        voltages: tuple[complex, complex, complex] = (study.results.voltageA[index, 0],
                                                       study.results.voltageB[index, 0],
                                                       study.results.voltageC[index, 0])
        phase_index: int = (vg.PhasesShortCircuit.a, vg.PhasesShortCircuit.b, vg.PhasesShortCircuit.c).index(phase)
        currents.append(float(abs(voltages[phase_index])) * ibase / resistance)
        grid.delete_short_circuit_event(event)
    # The OpenDSS fault-study CSV rounds the reference to the nearest ampere.
    assert max(currents) == pytest.approx(0.002, abs=0.0005)
