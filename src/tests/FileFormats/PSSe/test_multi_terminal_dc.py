"""Exercise the shared PSS/E multi-terminal DC records."""

from pathlib import Path
import pytest
import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.raw.multi_terminal_dc_to_veragrid import map_multi_terminal_networks
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.raw_parser_writer import parse_multi_terminal_dc_group, read_raw, write_raw
from VeraGridEngine.IO.raw.rawx_parser_writer import parse_rawx, write_rawx
from VeraGridEngine.IO.raw.versioned.base.multi_terminal_dc import RawMultiTerminalDC
from VeraGridEngine.enumerations import LccPole, SolverType


def test_group_rejects_incomplete_records() -> None:
    """A truncated converter must not leave a partial network behind.

    :return: None.
    """
    circuit: PsseCircuit = PsseCircuit()
    logger: Logger = Logger()
    parse_multi_terminal_dc_group([["dc", 1, 0, 0, 1, 100, 1.0], [100]], circuit, logger)
    assert logger.error_count() == 1
    assert len(circuit.multi_terminal_dc_networks) == 0


def test_raw_writer_preserves_file_on_incomplete_group(tmp_path: Path) -> None:
    """Reject a count mismatch before opening an existing RAW file.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    circuit: PsseCircuit = PsseCircuit()
    network: RawMultiTerminalDC = RawMultiTerminalDC()
    network.NAME = "dc"
    network.NCONV = 1
    circuit.multi_terminal_dc_networks.append(network)
    target: Path = tmp_path / "network.raw"
    target.write_text("original", encoding="utf-8")
    logger: Logger = write_raw(str(target), circuit, version=35)
    assert logger.error_count() > 0
    assert target.read_text(encoding="utf-8") == "original"


@pytest.mark.parametrize("switch_voltage,stored_low", [(0.0, False), (501.0, False), (450.0, True)])
def test_bipolar_network_with_grounded_return(switch_voltage: float, stored_low: bool) -> None:
    """Import and solve both PSS/E poles with a shared grounded return bus.

    :param switch_voltage: DC undervoltage switching threshold in kV.
    :param stored_low: Start from a stored low inverter voltage.
    :return: None.
    """
    source: PsseCircuit = PsseCircuit()
    source.SBASE = 100.0
    rows = [
        ["BIP", 4, 5, 2, 1, 102, switch_voltage, 104],
        [101, 2, 30.0, 5.0, 0.0, 12.0, 200.0, 1.0, 1.0, 1.1, 0.9, 0.01, 200.0, 1.5, 0.2, 1],
        [102, 2, 30.0, 5.0, 0.0, 12.0, 200.0, 1.0, 1.0, 1.1, 0.9, 0.01, 500.0, 1.0, 0.0, 1],
        [103, 2, 30.0, 5.0, 0.0, 12.0, 200.0, 1.0, 1.0, 1.1, 0.9, 0.01, 200.0, 1.0, 0.0, -1],
        [104, 2, 30.0, 5.0, 0.0, 12.0, 200.0, 1.0, 1.0, 1.1, 0.9, 0.01, -500.0, 1.0, 0.0, -1],
        [1, 101, 1, 1, "P1", 5, 0.0, 1], [2, 102, 1, 1, "P2", 5, 0.0, 1],
        [3, 103, 1, 1, "N1", 5, 0.0, 1], [4, 104, 1, 1, "N2", 5, 0.0, 1],
        [5, 0, 1, 1, "RETURN", 0, 0.0, 1], [1, 2, "1", 1, 45.0, 0.0], [3, 4, "1", 1, 45.0, 0.0],
    ]
    logger: Logger = Logger()
    parse_multi_terminal_dc_group(rows, source, logger)
    grid: MultiCircuit = MultiCircuit(Sbase=100.0)
    buses: dict[str, Bus] = dict()
    for number in (101, 102, 103, 104):
        bus: Bus = grid.add_bus(Bus(name=str(number), Vnom=200.0, is_slack=True))
        buses[str(number)] = bus
    map_multi_terminal_networks(source, grid, buses, dict(), logger)
    assert len(grid.lcc_devices) == 4 and len(grid.dc_lines) == 2
    assert [station.pole for station in grid.lcc_devices] == [LccPole.Positive, LccPole.Positive,
                                                              LccPole.Negative, LccPole.Negative]
    assert all(station.bus_dc_n.is_grounded for station in grid.lcc_devices)
    assert all(station.dc_mode_switch_voltage == switch_voltage for station in grid.lcc_devices)
    assert all(station.dc_scheduled_voltage == 500.0 for station in grid.lcc_devices)
    assert grid.lcc_devices[0].dc_participation == 1.5 and grid.lcc_devices[0].dc_margin == 0.2
    if stored_low:
        grid.lcc_devices[1].bus_from.Vm0 = 0.8
    else:
        pass
    result = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                      retry_with_other_methods=False, max_iter=60,
                                                      use_stored_guess=stored_low))
    assert result.converged
    assert result.voltage[grid.buses.index(grid.lcc_devices[1].bus_from)].real == pytest.approx(1.0, abs=1e-6)
    assert result.voltage[grid.buses.index(grid.lcc_devices[3].bus_from)].real == pytest.approx(-1.0, abs=1e-6)
    if switch_voltage > 500.0 or stored_low:
        for index in (0, 2):
            actual_voltage: float = abs(result.voltage[grid.buses.index(grid.lcc_devices[index].bus_from)].real) * 500.0
            assert abs(result.Pfp_vsc[index] / actual_voltage) == pytest.approx(0.4, abs=1e-6)
    else:
        assert abs(result.Pfp_vsc[0]) == pytest.approx(200.0, abs=1e-4)


@pytest.mark.parametrize("mode,order", [(1, 200.0), (2, 400.0)])
def test_rectifier_margin_exchange(mode: int, order: float) -> None:
    """Import a PSS/E pair and solve its exhausted power or current margin.

    :param mode: PSS/E power or current control mode.
    :param order: Rectifier power or current order.
    :return: None.
    """
    source: PsseCircuit = PsseCircuit()
    rows = [["MARGIN", 2, 2, 1, mode, 102, 0.0, 0],
            [101, 2, 30.0, 5.0, 0.0, 12.0, 200.0, 1.0, 1.0, 1.0, 1.0, 0.01, order, 0.0, 0.2, 1],
            [102, 2, 30.0, 5.0, 0.0, 12.0, 200.0, 1.0, 1.0, 1.1, 0.9, 0.01, 500.0, 1.0, 0.0, 1],
            [1, 101, 1, 1, "RECT", 0, 0.0, 1], [2, 102, 1, 1, "INV", 0, 0.0, 1],
            [1, 2, "1", 1, 2.0, 0.0]]
    logger: Logger = Logger()
    parse_multi_terminal_dc_group(rows, source, logger)
    grid: MultiCircuit = MultiCircuit()
    rect: Bus = grid.add_bus(Bus(name="101", Vnom=200.0, Vm0=0.938, is_slack=True))
    inv: Bus = grid.add_bus(Bus(name="102", Vnom=200.0, is_slack=True))
    map_multi_terminal_networks(source, grid, {"101": rect, "102": inv}, dict(), logger)
    assert len(grid.lcc_devices) == 2
    result = gce.power_flow(grid, gce.PowerFlowOptions(solver_type=SolverType.NR, control_q=False,
                                                      retry_with_other_methods=False, max_iter=100,
                                                      use_stored_guess=True))
    assert result.converged
    dc: Bus = grid.lcc_devices[0].bus_from
    voltage: float = result.voltage[grid.buses.index(dc)].real * dc.Vnom
    assert voltage < 500.0
    if mode == 1:
        assert -result.Pfp_vsc[0] == pytest.approx(160.0, abs=1e-3)
    else:
        assert -result.Pfp_vsc[0] / voltage == pytest.approx(0.32, abs=1e-6)


def test_psse_sample_roundtrip_and_conversion(tmp_path: Path) -> None:
    """Round-trip the supplied PSS/E network through RAW and RAWX.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    source: Path = Path.home() / "Descargas/sav_hack/PSSE35/35.5/EXAMPLE/sample.raw"
    if not source.is_file():
        pytest.skip("PSS/E reference example is not available")
    else:
        circuit: PsseCircuit = read_raw(source, logger=Logger())
    assert (len(circuit.multi_terminal_dc_networks), len(circuit.multi_terminal_dc_converters),
            len(circuit.multi_terminal_dc_buses), len(circuit.multi_terminal_dc_links)) == (1, 4, 5, 4)
    circuit.multi_terminal_dc_converters[0].CNVCOD = 0
    raw_path: Path = tmp_path / "network.raw"
    rawx_path: Path = tmp_path / "network.rawx"
    assert write_raw(str(raw_path), circuit, version=35).error_count() == 0
    assert write_rawx(str(rawx_path), circuit, logger=Logger()).error_count() == 0
    for restored in (read_raw(raw_path, logger=Logger()), parse_rawx(str(rawx_path), logger=Logger())):
        assert (len(restored.multi_terminal_dc_networks), len(restored.multi_terminal_dc_converters),
                len(restored.multi_terminal_dc_buses), len(restored.multi_terminal_dc_links)) == (1, 4, 5, 4)
        assert restored.multi_terminal_dc_converters[0].CNVCOD == 0
        grid: MultiCircuit = MultiCircuit(Sbase=restored.SBASE)
        buses: dict[str, Bus] = {str(bus.I): Bus(name=bus.NAME, Vnom=bus.BASKV) for bus in restored.buses}
        map_multi_terminal_networks(restored, grid, buses, dict(), Logger())
        assert len(grid.lcc_devices) == 4
        assert all(converter.active for converter in grid.lcc_devices)
