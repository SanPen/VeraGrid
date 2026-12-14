# SPDX-License-Identifier: MPL-2.0
"""Check contingency exchange serialization and device resolution."""

from pathlib import Path
import pytest
from VeraGridEngine.Devices import Bus, Line, Contingency, ContingencyGroup
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.veragrid.contingency_parser import export_contingencies_json_file, import_contingencies_from_json


def test_contingency_exchange_round_trip(tmp_path: Path) -> None:
    """Preserve a contingency and reconnect it to its original device.

    :param tmp_path: Temporary directory for the exchange file.
    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    first: Bus = Bus(name="A")
    second: Bus = Bus(name="B")
    circuit.add_bus(first)
    circuit.add_bus(second)
    line: Line = Line(bus_from=first, bus_to=second, name="Line", code="line-1")
    circuit.add_line(line)
    group: ContingencyGroup = ContingencyGroup(name="Outage")
    circuit.add_contingency_group(group)
    circuit.add_contingency(Contingency(device=line, name="Line outage", group=group))
    path: Path = tmp_path / "contingencies.json"
    export_contingencies_json_file(circuit, str(path))
    circuit.contingencies.clear()
    circuit.contingency_groups.clear()
    logger = circuit.set_contingencies(import_contingencies_from_json(str(path)))
    assert len(logger) == 0
    assert len(circuit.contingencies) == 1
    assert circuit.contingencies[0].device is line


def test_invalid_contingency_exchange_is_not_treated_as_empty(tmp_path: Path) -> None:
    """Reject an unrelated JSON file instead of reporting an empty import.

    :param tmp_path: Temporary directory for the exchange file.
    :return: None.
    """
    path: Path = tmp_path / "unrelated.json"
    path.write_text('{"file_type": "other", "version": "0.0", "contingencies": {}}')
    with pytest.raises(ValueError):
        import_contingencies_from_json(str(path))
