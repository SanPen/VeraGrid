from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus


def test_idtag_integrity_repairs_duplicates_and_preserves_references() -> None:
    """Repair duplicate IDs across types while preserving the actual device references.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    first: Bus = Bus(name="First", idtag="shared-id")
    second: Bus = Bus(name="Second", idtag="shared-id")
    load: Load = Load(name="Load", idtag="shared-id")
    grid.add_bus(first)
    grid.add_bus(second)
    grid.add_load(bus=second, api_obj=load)

    logger: Logger = grid.check_idtag_integrity()
    all_ids: list[str] = [elm.idtag for elm in grid.items()]

    assert first.idtag == "shared-id"
    assert len(all_ids) == len(set(all_ids))
    assert load.bus is second
    assert len(logger.entries) == 2
    assert all(entry.value == "shared-id" for entry in logger.entries)
    assert {entry.expected_value for entry in logger.entries} == {second.idtag, load.idtag}
    assert not logger.has_errors()
    assert not grid.check_idtag_integrity().has_logs()


def test_idtag_integrity_repairs_invalid_ids() -> None:
    """Repair an invalid ID while accepting a non-UUID ID.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    valid: Bus = Bus(name="Valid", idtag="external-id")
    invalid: Bus = Bus(name="Invalid")
    invalid._idtag = "  "
    grid.add_bus(valid)
    grid.add_bus(invalid)

    logger: Logger = grid.check_idtag_integrity()

    assert valid.idtag == "external-id"
    assert len(invalid.idtag) == 32
    assert logger.entries[0].value == "  "
    assert logger.entries[0].expected_value == invalid.idtag
    assert not logger.has_errors()


def test_idtag_integrity_reports_the_same_object_twice() -> None:
    """Report repeated object instances, which cannot have separate IDs.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name="Bus")
    load: Load = Load(name="Repeated")
    grid.add_bus(bus)
    grid.add_load(bus=bus, api_obj=load)
    grid.add_load(bus=bus, api_obj=load)

    logger: Logger = grid.check_idtag_integrity()

    assert logger.has_errors()
    assert logger.entries[0].device == load.name
from pathlib import Path

from VeraGridEngine.api import open_file, save_file


def test_repaired_idtags_survive_save_and_load(tmp_path: Path) -> None:
    """Preserve repaired IDs and device references through a model roundtrip.

    :param tmp_path: Temporary directory for the model.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    first: Bus = Bus(name="First", idtag="shared-id")
    second: Bus = Bus(name="Second", idtag="shared-id")
    grid.add_bus(first)
    grid.add_bus(second)
    grid.add_load(bus=second, api_obj=Load(name="Load", idtag="shared-id"))
    logger: Logger = grid.check_idtag_integrity()
    file_name: Path = tmp_path / "repaired.veragrid"
    save_file(grid=grid, filename=str(file_name))
    restored: MultiCircuit = open_file(filename=str(file_name))

    assert len(logger.entries) == 2
    assert [bus.idtag for bus in restored.buses] == [first.idtag, second.idtag]
    assert restored.loads[0].bus is restored.buses[1]
    assert not restored.check_idtag_integrity().has_logs()
