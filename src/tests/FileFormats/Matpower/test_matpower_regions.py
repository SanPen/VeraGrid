"""Preserve MATPOWER bus area and zone labels through import and native saving."""

from pathlib import Path

import pytest

import VeraGridEngine.api as vg
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.matpower.devices.matpower_circuit import MatpowerCircuit
from VeraGridEngine.IO.matpower.matpower_to_veragrid import matpower_to_veragrid
from VeraGridEngine.IO.matpower.legacy.matpower_parser import parse_matpower_file
from VeraGridEngine.basic_structures import Logger


@pytest.mark.parametrize("use_legacy_parser", (False, True))
@pytest.mark.parametrize("include_area_table", (False, True))
def test_matpower_bus_regions_roundtrip(tmp_path: Path, use_legacy_parser: bool,
                                       include_area_table: bool) -> None:
    """Import sparse group labels and preserve shared object references on disk.

    :param tmp_path: Isolated case and native model directory.
    :param use_legacy_parser: Exercise the legacy or current importer.
    :param include_area_table: Include or omit MATPOWER's optional area table.
    :return: None.
    """
    source: Path = tmp_path / "regions.m"
    text: str = """function mpc = regions
mpc.version = '2';
mpc.baseMVA = 100;
mpc.bus = [
10 3 0 0 0 0 7 1 0 110 2 1.1 0.9;
30 1 10 0 0 0 7 1 0 110 9 1.1 0.9;
20 1 15 0 0 0 19 1 0 110 2 1.1 0.9;
40 1 5 0 0 0 19 1 0 110 0 1.1 0.9;
];
mpc.gen = [10 30 0 100 -100 1 100 1 100 0];
mpc.branch = [
10 30 0.01 0.1 0 100 100 100 0 0 1 -30 30;
30 20 0.01 0.1 0 100 100 100 0 0 1 -30 30;
20 40 0.01 0.1 0 100 100 100 0 0 1 -30 30;
];
mpc.gencost = [2 0 0 2 10 0];
"""
    if include_area_table:
        text += "mpc.areas = [\n7 10;\n];\n"
    else:
        pass
    source.write_text(text, encoding="utf-8")
    grid: MultiCircuit
    logger: Logger
    if use_legacy_parser:
        grid, logger = parse_matpower_file(str(source))
    else:
        parsed: MatpowerCircuit = MatpowerCircuit()
        parsed.read_file(str(source))
        grid = matpower_to_veragrid(parsed, Logger())
    # One zone crosses areas; no invented containment or renumbering is required.
    expected_areas: tuple[str, ...] = ("7", "7", "19", "19")
    expected_zones: tuple[str, ...] = ("2", "9", "2", "0")
    native_path: Path = tmp_path / "regions.veragrid"
    vg.save_file(grid, str(native_path))
    restored: MultiCircuit = vg.open_file(str(native_path))
    for circuit in (grid, restored):
        assert set(area.code for area in circuit.areas) == set(("7", "19"))
        assert set(zone.code for zone in circuit.zones) == set(("0", "2", "9"))
        assert tuple(bus.area.code for bus in circuit.buses) == expected_areas
        assert tuple(bus.zone.code for bus in circuit.buses) == expected_zones
        assert circuit.buses[0].area is circuit.buses[1].area
        assert circuit.buses[0].zone is circuit.buses[2].zone
        assert circuit.buses[0].is_slack
        assert not circuit.buses[2].is_slack
        assert sum(load.P for load in circuit.loads) == 30.0
