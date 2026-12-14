"""Validate native PowerFactory ElmDcibi exports and terminal-current mapping."""

from VeraGridEngine.IO.dgs.devices.dgs_circuit import DgsCircuit

import VeraGridEngine.IO.dgs.devices as dgs_dev

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

import VeraGridEngine.api as gce
from VeraGridEngine.basic_structures import Logger

from VeraGridEngine.IO.dgs.dgs_to_veragrid import dgs_to_circuit


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    """Collect the unchanged native zero-current and 10 A exports.

    :param metafunc: Pytest collection request.
    :return: None.
    """
    if "native_case" in metafunc.fixturenames:
        directory: Path = Path(__file__).resolve().parents[2] / "data/grids/DGS/native_elmdcibi_pf2024_20261120"
        manifest: dict[str, Any] = json.loads((directory / "manifest.json").read_text())
        cases: list[dict[str, Any]] = manifest["cases"]
        metafunc.parametrize("native_case", cases, ids=list(case["label"] for case in cases))
    else:
        pass


def test_native_dc_current_source_import_and_roundtrip(native_case: dict[str, Any], tmp_path: Path) -> None:
    """Preserve source current and opposite terminal injections through DGS and save/load.

    :param native_case: PowerFactory export record and calculation codes.
    :param tmp_path: Directory for a saved VeraGrid circuit.
    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / "data/grids/DGS/native_elmdcibi_pf2024_20261120"
    path: Path = directory / (native_case["label"] + ".dgs")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == native_case["sha256"]
    assert native_case["load_flow_code"] == 0
    assert native_case["initialization_code"] == 0
    assert native_case["export_code"] == 0

    # Read the actual native row before checking the production conversion.
    source: DgsCircuit = DgsCircuit()
    source.parse_dgs(str(path))
    assert len(source.elmdcibis) == 1
    native: Any = source.elmdcibis[0]
    assert native.Inom == pytest.approx(native_case["Inom_A"])
    assert native.isetp == pytest.approx(native_case["isetp_pu"])
    assert native.Gi == pytest.approx(native_case["Gi_S"])
    assert native.Ci == pytest.approx(native_case["Ci_uF"])
    assert native.outserv == native_case["outserv"]
    assert native.iBlock == native_case["iBlock"]
    assert native.c_pmod is None or native.c_pmod == ""

    logger: Logger = Logger()
    grid: gce.MultiCircuit = dgs_to_circuit(str(path), logger_=logger)
    if native.Gi != 0.0 or native.Ci != 0.0:
        # Reject the unsupported source while preserving its surrounding network.
        assert not grid.current_injections
        bus_names: set[str] = set(bus.name for bus in grid.buses)
        assert set(("T_DC_Onshore_pos", "T_DC_Onshore_neg")).issubset(bus_names)
        assert any(entry.device_class == "ElmDcibi"
                   and entry.value == native.ID
                   and "Gi = Ci = 0" in entry.msg for entry in logger.entries)
        return
    else:
        pass

    assert len(grid.current_injections) == 2
    positive: Any = next(item for item in grid.current_injections
                         if item.name == "Native DC current source / terminal 1")
    negative: Any = next(item for item in grid.current_injections
                         if item.name == "Native DC current source / terminal 2")
    assert positive.bus.name == "T_DC_Onshore_pos"
    assert negative.bus.name == "T_DC_Onshore_neg"
    assert positive.active == (native_case["outserv"] == 0)
    assert negative.active == (native_case["outserv"] == 0)
    expected_ka: float = float(native_case["Inom_A"]) * float(native_case["isetp_pu"]) / 1000.0
    assert positive.Ir / positive.bus.Vnom == pytest.approx(expected_ka)
    assert negative.Ir / negative.bus.Vnom == pytest.approx(-expected_ka)

    # The source must survive the ordinary VeraGrid project-file workflow.
    filename: Path = tmp_path / "native_dc_current_source.veragrid"
    gce.save_file(grid, str(filename))
    loaded: gce.MultiCircuit = gce.open_file(str(filename))
    assert len(loaded.current_injections) == 2
    imported_current: dict[str, float] = dict()
    for item in loaded.current_injections:
        imported_current[item.name] = item.Ir / item.bus.Vnom
    assert imported_current[positive.name] == pytest.approx(expected_ka)
    assert imported_current[negative.name] == pytest.approx(-expected_ka)


def test_native_dc_current_direction_changes_terminal_voltages() -> None:
    """Check native current, service and capacitance effects at load flow.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / "data/grids/DGS/native_elmdcibi_pf2024_20261120"
    manifest: dict[str, Any] = json.loads((directory / "manifest.json").read_text())
    cases: dict[str, dict[str, Any]] = dict()
    for record in manifest["cases"]:
        cases[record["label"]] = record
    assert cases["ten_ampere"]["positive_m_u"] > cases["zero"]["positive_m_u"]
    assert cases["ten_ampere"]["negative_m_u"] > cases["zero"]["negative_m_u"]
    assert cases["out_of_service"]["positive_m_u"] == pytest.approx(cases["zero"]["positive_m_u"], abs=1e-10)
    assert cases["out_of_service"]["negative_m_u"] == pytest.approx(cases["zero"]["negative_m_u"], abs=1e-10)
    # The parallel capacitor enters the native time-domain equation, so its
    # presence alone cannot change a stationary load-flow operating point.
    assert cases["capacitance"]["positive_m_u"] == pytest.approx(cases["ten_ampere"]["positive_m_u"], abs=1e-10)
    assert cases["capacitance"]["negative_m_u"] == pytest.approx(cases["ten_ampere"]["negative_m_u"], abs=1e-10)
    assert abs(cases["conductance"]["positive_m_u"] - cases["ten_ampere"]["positive_m_u"]) > 1e-5


def test_native_ideal_dc_source_pole_to_pole_voltage_parity() -> None:
    """Solve the full imported HVDC network and compare native DC voltage.

    :return: None.
    """
    directory: Path = Path(__file__).resolve().parents[2] / "data/grids/DGS/native_elmdcibi_pf2024_20261120"
    manifest: dict[str, Any] = json.loads((directory / "manifest.json").read_text())
    native_case: dict[str, Any]
    for native_case in manifest["cases"]:
        if native_case["Gi_S"] == 0.0 and native_case["Ci_uF"] == 0.0:
            # The full native converter rows are needed to constrain the DC
            # voltage; the fixed-current source alone cannot set its level.
            grid: gce.MultiCircuit = dgs_to_circuit(str(directory / (native_case["label"] + ".dgs")))
            assert len(grid.vsc_devices) == 2
            pq_machine: Any = next(generator for generator in grid.generators
                                   if generator.name == "WTG_1")
            assert pq_machine.is_static_generator
            assert pq_machine.P == pytest.approx(5.0)
            assert pq_machine.Q == pytest.approx(0.0)
            result: Any = gce.power_flow(grid)
            assert result.converged
            positive_index: int = next(index for index, bus in enumerate(grid.buses)
                                       if bus.name == "T_DC_Onshore_pos")
            negative_index: int = next(index for index, bus in enumerate(grid.buses)
                                       if bus.name == "T_DC_Onshore_neg")
            native_difference: float = native_case["positive_m_u"] - native_case["negative_m_u"]
            imported_difference: float = float((result.voltage[positive_index]
                                                - result.voltage[negative_index]).real)
            assert imported_difference == pytest.approx(native_difference, abs=1e-6)
        else:
            # The current-only import deliberately rejects the parallel Gi/Ci
            # elements, so those cases have no VeraGrid voltage result.
            pass
