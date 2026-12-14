"""Exercise native LCC conversion of PSS/E two-terminal DC records."""

from pathlib import Path
import json
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_to_veragrid import map_two_terminal_lcc, psse_to_veragrid
from VeraGridEngine.IO.raw.raw_parser_writer import read_raw, write_raw
from VeraGridEngine.IO.raw.rawx_parser_writer import parse_rawx, write_rawx
from VeraGridEngine.IO.file_save import FileSavingOptions, save_psse_raw, save_psse_rawx, save_psse_batch_zip
from VeraGridEngine.IO.raw.versioned.v35.bus import RawBusV35
from VeraGridEngine.IO.raw.versioned.v35.two_terminal_dc_line import RawTwoTerminalDCLineV35
from VeraGridEngine.enumerations import FileType, LccControlType, SolverType


@pytest.mark.parametrize("mode,order", [(1, 200.0), (2, 400.0)])
@pytest.mark.parametrize("file_type", [FileType.PSSE_raw, FileType.PSSE_rawx])
@pytest.mark.parametrize("export_version", [33, 35, 36])
def test_two_terminal_psse_lcc_power_flow(mode: int, order: float, file_type: FileType,
                                         export_version: int, tmp_path: Path) -> None:
    """Import and solve a two-terminal line with power or current ordering.

    :param mode: PSS/E control mode.
    :param order: Rectifier order in MW or amperes.
    :param file_type: PSS/E file format.
    :param export_version: Target PSS/E version.
    :param tmp_path: Temporary directory for the RAW round trip.
    :return: None.
    """
    source: PsseCircuit = PsseCircuit()
    source.SBASE = 200.0
    source.BASFRQ = 60.0
    for number in (101, 102):
        bus: RawBusV35 = RawBusV35()
        bus.I = number
        bus.NAME = str(number)
        bus.BASKV = 200.0
        bus.IDE = 3
        source.buses.append(bus)
    line: RawTwoTerminalDCLineV35 = RawTwoTerminalDCLineV35()
    line.NAME = "LCC LINK"
    line.IPR, line.IPI = 101, 102
    line.MDC, line.SETVL, line.VSCHD, line.RDC = mode, order, 500.0, 2.0
    line.VCMOD = 450.0 if mode == 1 else 0.0
    line.NBR, line.NBI = 2, 2
    line.XCR, line.XCI = 12.0, 12.0
    line.EBASR, line.EBASI = 200.0, 200.0
    line.TAPR, line.TAPI = 1.0, 1.0
    line.ANMNR, line.ANMNI = 5.0, 5.0
    line.ANMXR, line.ANMXI = 30.0, 30.0
    line.DELTI = 0.2
    source.two_terminal_dc_lines.append(line)
    if file_type == FileType.PSSE_raw:
        path: Path = tmp_path / "two-terminal.raw"
        assert write_raw(str(path), source, version=35).error_count() == 0
        source = read_raw(path, logger=Logger())
    else:
        path = tmp_path / "two-terminal.rawx"
        assert write_rawx(str(path), source, logger=Logger()).error_count() == 0
        source = parse_rawx(str(path), logger=Logger())
    logger: Logger = Logger()
    grid: gce.MultiCircuit = psse_to_veragrid(source, logger)
    assert len(grid.lcc_devices) == 2 and len(grid.dc_lines) == 1 and not grid.hvdc_lines
    assert grid.dc_lines[0].R == pytest.approx(2.0 * source.SBASE / 500.0 ** 2)
    assert grid.lcc_devices[0].lcc_control == (LccControlType.DcPower if mode == 1 else LccControlType.DcCurrent)
    assert grid.lcc_devices[0].dc_margin == 0.2
    result = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                      retry_with_other_methods=False, max_iter=100))
    assert result.converged
    rectifier_voltage: float = result.voltage[grid.buses.index(grid.lcc_devices[0].bus_from)].real * 500.0
    if mode == 1:
        assert -result.Pfp_vsc[0] == pytest.approx(200.0, abs=1e-4)
    else:
        assert -result.Pfp_vsc[0] / rectifier_voltage == pytest.approx(0.4, abs=1e-6)
    assert -sum(result.Pfp_vsc) == pytest.approx(
        line.RDC * (result.Pfp_vsc[1] / 500.0) ** 2, abs=1e-4)
    options: FileSavingOptions = FileSavingOptions(file_type=file_type, raw_version=str(export_version), scn_idx=0)
    output: Path = tmp_path / ("export.raw" if file_type == FileType.PSSE_raw else "export.rawx")
    if file_type == FileType.PSSE_raw:
        export_log: Logger = save_psse_raw(grid, str(output), options)
        assert export_log.error_count() == 0, str(export_log)
        exported: PsseCircuit = read_raw(output, logger=Logger())
    else:
        export_log = save_psse_rawx(grid, str(output), options)
        assert export_log.error_count() == 0, str(export_log)
        exported = parse_rawx(str(output), logger=Logger())
    assert exported.SBASE == pytest.approx(200.0)
    assert exported.BASFRQ == pytest.approx(60.0)
    assert exported.REV == export_version
    assert len(exported.buses) == 2 and len(exported.branches) == 0
    assert len(exported.two_terminal_dc_lines) == 1
    restored: RawTwoTerminalDCLineV35 = exported.two_terminal_dc_lines[0]
    assert restored.MDC == mode and restored.SETVL == pytest.approx(order)
    assert restored.RDC == pytest.approx(2.0) and restored.VSCHD == pytest.approx(500.0)
    assert restored.VCMOD == pytest.approx(450.0 if mode == 1 else 0.0)
    assert restored.NBR == 2 and restored.NBI == 2 and restored.DELTI == pytest.approx(0.2)
    reloaded: gce.MultiCircuit = psse_to_veragrid(exported, Logger())
    assert len(reloaded.lcc_devices) == 2 and len(reloaded.dc_lines) == 1
    reloaded_result = gce.power_flow(reloaded, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                                   retry_with_other_methods=False, max_iter=100))
    assert reloaded_result.converged
    assert reloaded_result.Pfp_vsc[0] == pytest.approx(result.Pfp_vsc[0], abs=1e-4)
    original: bytes = output.read_bytes()
    grid.lcc_devices[0].bus_to.active = False
    if file_type == FileType.PSSE_raw:
        export_log = save_psse_raw(grid, str(output), options)
    else:
        export_log = save_psse_rawx(grid, str(output), options)
    assert export_log.error_count() > 0
    assert output.read_bytes() == original
    grid.lcc_devices[0].bus_to.active = True
    grid.add_load(grid.lcc_devices[0].bus_from, gce.Load(P=1.0))
    if file_type == FileType.PSSE_raw:
        export_log = save_psse_raw(grid, str(output), options)
    else:
        export_log = save_psse_rawx(grid, str(output), options)
    assert export_log.error_count() > 0
    assert output.read_bytes() == original


@pytest.mark.parametrize("mode,compounding,order,capacitor,fixed_angle", [
    (0, 0.0, 100.0, 0.0, False), (1, 2.0, 100.0, 0.0, False),
    (1, 0.0, -100.0, 0.0, False), (1, 0.0, 100.0, 1.0, False),
    (1, 0.0, 100.0, 0.0, True),
])
def test_two_terminal_unsupported_or_blocked_uses_legacy(mode: int, compounding: float,
                                                         order: float, capacitor: float, fixed_angle: bool) -> None:
    """Preserve blocked and unsupported controls in the legacy representation.

    :param mode: PSS/E control mode.
    :param compounding: Voltage compounding resistance.
    :param order: PSS/E rectifier or inverter power order.
    :param capacitor: Series commutation capacitor reactance.
    :param fixed_angle: Whether the inverter uses fixed-angle control.
    :return: None.
    """
    source: PsseCircuit = PsseCircuit()
    for number in (101, 102):
        bus: RawBusV35 = RawBusV35()
        bus.I, bus.BASKV, bus.IDE = number, 200.0, 3
        source.buses.append(bus)
    line: RawTwoTerminalDCLineV35 = RawTwoTerminalDCLineV35()
    line.NAME, line.IPR, line.IPI = "LEGACY", 101, 102
    line.MDC, line.SETVL, line.VSCHD, line.RDC, line.RCOMP = mode, order, 500.0, 2.0, compounding
    line.NBR, line.NBI = 2, 2
    line.XCR, line.XCI, line.XCAPR = 12.0, 12.0, capacitor
    line.EBASR, line.EBASI = 200.0, 200.0
    line.TAPR, line.TAPI = 1.0, 1.0
    line.ANMNR, line.ANMNI = 5.0, 5.0
    line.ANMXR, line.ANMXI = 30.0, 30.0
    if fixed_angle:
        line.ANMXI = line.ANMNI
    else:
        pass
    source.two_terminal_dc_lines.append(line)
    logger: Logger = Logger()
    grid: gce.MultiCircuit = psse_to_veragrid(source, logger)
    assert not grid.lcc_devices and len(grid.hvdc_lines) == 1
    assert grid.hvdc_lines[0].active == (mode != 0)
    if mode != 0:
        assert "using HVDC equivalent" in str(logger)
    else:
        pass


@pytest.mark.parametrize("file_type", [FileType.PSSE_raw, FileType.PSSE_rawx])
def test_psse_export_preserves_existing_file_with_lcc(file_type: FileType, tmp_path: Path) -> None:
    """Reject an incomplete LCC export before overwriting RAW, RAWX or ZIP files.

    :param file_type: Requested PSS/E format.
    :param tmp_path: Temporary output directory.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    ac: gce.Bus = grid.add_bus(gce.Bus(name="AC", Vnom=200.0))
    dc: gce.Bus = grid.add_bus(gce.Bus(name="DC", Vnom=500.0, is_dc=True))
    grid.add_lcc(gce.LCC(bus_from=dc, bus_to=ac))
    options: FileSavingOptions = FileSavingOptions(file_type=file_type, scn_idx=0)
    output: Path = tmp_path / ("grid.raw" if file_type == FileType.PSSE_raw else "grid.rawx")
    output.write_text("original", encoding="utf-8")
    if file_type == FileType.PSSE_raw:
        logger: Logger = save_psse_raw(grid, str(output), options)
    else:
        logger = save_psse_rawx(grid, str(output), options)
    assert logger.error_count() > 0
    assert output.read_text(encoding="utf-8") == "original"
    archive: Path = tmp_path / "grid.zip"
    archive.write_text("original", encoding="utf-8")
    logger = save_psse_batch_zip(grid, str(archive), options)
    assert logger.error_count() > 0
    assert archive.read_text(encoding="utf-8") == "original"


def test_two_independent_lcc_links_export_separately(tmp_path: Path) -> None:
    """Keep parallel imported DC links as distinct PSS/E records.

    :param tmp_path: Temporary output directory.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit()
    rectifier_bus: gce.Bus = grid.add_bus(gce.Bus(name="Rectifier", code="101", Vnom=200.0))
    inverter_bus: gce.Bus = grid.add_bus(gce.Bus(name="Inverter", code="102", Vnom=200.0))
    for name, order in (("LINK1", 100.0), ("LINK2", 150.0)):
        line: RawTwoTerminalDCLineV35 = RawTwoTerminalDCLineV35()
        line.version = 30 if name == "LINK1" else 35
        line.NAME, line.IPR, line.IPI = name, 101, 102
        line.MDC, line.SETVL, line.VSCHD, line.RDC = 1, order, 500.0, 2.0
        line.NBR, line.NBI = 2, 2
        line.XCR, line.XCI = 12.0, 12.0
        line.EBASR, line.EBASI = 200.0, 200.0
        line.TAPR, line.TAPI = 1.0, 1.0
        line.ANMNR, line.ANMNI, line.ANMXR, line.ANMXI = 5.0, 5.0, 30.0, 30.0
        assert map_two_terminal_lcc(line, rectifier_bus, inverter_bus, grid)
    path: Path = tmp_path / "parallel.raw"
    logger: Logger = save_psse_raw(grid, str(path), FileSavingOptions(file_type=FileType.PSSE_raw,
                                                                      raw_version="35", scn_idx=0))
    assert logger.error_count() == 0, str(logger)
    restored: PsseCircuit = read_raw(path, logger=Logger())
    assert len(restored.buses) == 2 and len(restored.branches) == 0
    assert [(line.NAME, line.SETVL) for line in restored.two_terminal_dc_lines] == [("LINK1", 100.0), ("LINK2", 150.0)]
    reloaded: gce.MultiCircuit = psse_to_veragrid(restored, Logger())
    assert len(reloaded.lcc_devices) == 4 and len(reloaded.dc_lines) == 2 and not reloaded.hvdc_lines


@pytest.mark.parametrize("case", [{"fields": ["sbase"], "data": []},
                                   {"fields": ["sbase"], "data": [0.0]},
                                   {"fields": ["sbase", "ic"], "data": [200.0, "invalid"]},
                                   {"fields": [[]], "data": [1]}])
def test_invalid_rawx_caseid_reports_error(case: dict, tmp_path: Path) -> None:
    """Reject malformed case metadata without partially applying its values.

    :param case: Invalid RAWX case identification parameter set.
    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / "invalid.rawx"
    path.write_text(json.dumps({"network": {"caseid": case,
                                             "bus": {"fields": ["ibus"], "data": [[1]]}}}), encoding="utf-8")
    logger: Logger = Logger()
    circuit: PsseCircuit = parse_rawx(str(path), logger)
    assert logger.error_count() > 0
    assert circuit.SBASE == 100.0
    assert not circuit.buses


def test_invalid_rawx_base_does_not_overwrite(tmp_path: Path) -> None:
    """Reject invalid base metadata before opening the destination.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / "case.rawx"
    path.write_text("original", encoding="utf-8")
    circuit: PsseCircuit = PsseCircuit()
    circuit.SBASE = 0.0
    logger: Logger = write_rawx(str(path), circuit, Logger())
    assert logger.error_count() > 0
    assert path.read_text(encoding="utf-8") == "original"


def test_unsupported_raw_version_does_not_overwrite(tmp_path: Path) -> None:
    """Reject an unsupported RAW writer version before opening the destination.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / "case.raw"
    path.write_text("original", encoding="utf-8")
    circuit: PsseCircuit = PsseCircuit()
    logger: Logger = write_raw(str(path), circuit, version=30)
    assert logger.error_count() > 0
    assert path.read_text(encoding="utf-8") == "original"
    assert not circuit.owners


@pytest.mark.parametrize("file_type", [FileType.PSSE_raw, FileType.PSSE_rawx])
@pytest.mark.parametrize("sbase,frequency", [(0.0, 50.0), (100.0, 0.0)])
def test_invalid_grid_base_does_not_overwrite(file_type: FileType, sbase: float, frequency: float,
                                               tmp_path: Path) -> None:
    """Reject invalid grid base values before writing either PSS/E format.

    :param file_type: Target PSS/E file format.
    :param sbase: System MVA base.
    :param frequency: System frequency.
    :param tmp_path: Temporary directory.
    :return: None.
    """
    grid: gce.MultiCircuit = gce.MultiCircuit(Sbase=sbase, fbase=frequency)
    path: Path = tmp_path / "case.out"
    path.write_text("original", encoding="utf-8")
    options: FileSavingOptions = FileSavingOptions(file_type=file_type, scn_idx=0)
    if file_type == FileType.PSSE_raw:
        logger: Logger = save_psse_raw(grid, str(path), options)
    else:
        logger = save_psse_rawx(grid, str(path), options)
    assert logger.error_count() > 0
    assert path.read_text(encoding="utf-8") == "original"
    archive: Path = tmp_path / "case.zip"
    archive.write_text("original", encoding="utf-8")
    logger = save_psse_batch_zip(grid, str(archive), options)
    assert logger.error_count() > 0
    assert archive.read_text(encoding="utf-8") == "original"
