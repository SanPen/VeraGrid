import numpy as np

from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.line_locations import LineLocation
from VeraGridEngine.Devices.Branches.overhead_line_type import WireInTower
from VeraGridEngine.Devices.Branches.wire import Wire
from VeraGridEngine.Devices.Profiles.profile_device import ProfileDevice
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.enumerations import ActionType, DeviceType
from VeraGridEngine.basic_structures import Logger


def test_bus_index_survives_edits_and_distinguishes_objects() -> None:
    """Keep bus indexes valid across edits and distinguish separate objects with the same ID.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    first: Bus = Bus(name="First", idtag="a" * 32)
    second: Bus = Bus(name="Second", idtag=first.idtag)
    grid.add_bus(first)
    grid.add_bus(second)

    # Object-keyed indexes must remain usable while editable properties change.
    bus_indices: dict[Bus, int] = grid.get_bus_index_dict()
    first.name = "Renamed"
    first.action = ActionType.Modify
    first.idtag = "b" * 32

    assert bus_indices[first] == 0
    assert bus_indices[second] == 1
    assert first != second

    # Equal identifiers do not make different in-memory devices interchangeable.
    first.idtag = second.idtag
    assert first != second
    assert len(bus_indices) == 2
    assert bus_indices[first] == 0
    assert bus_indices[second] == 1


def test_copied_device_references_in_profiles_compare_by_id() -> None:
    """Compare profile references by ID while retaining distinct in-memory devices.

    :return: None.
    """
    first: Bus = Bus(name="First", idtag="a" * 32)
    copied: Bus = Bus(name="Copied", idtag=first.idtag)
    first_profile: ProfileDevice = ProfileDevice(default_value=first, device_type=DeviceType.BusOrBranch,
                                                  arr=np.array([first], dtype=object))
    copied_profile: ProfileDevice = ProfileDevice(default_value=copied, device_type=DeviceType.BusOrBranch,
                                                   arr=np.array([copied], dtype=object))

    assert first is not copied
    assert first_profile == copied_profile
    copied.idtag = "b" * 32
    assert first_profile != copied_profile


def test_copied_circuit_compares_profile_references_by_id() -> None:
    """Compare copied VSC control references and detect an actual profile change.

    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    ac_bus: Bus = Bus(name="AC")
    dc_bus: Bus = Bus(name="DC", is_dc=True)
    grid.add_bus(ac_bus)
    grid.add_bus(dc_bus)
    converter: VSC = VSC(bus_from=dc_bus, bus_to=ac_bus, control1_dev=ac_bus)
    grid.add_vsc(converter)
    grid.create_profiles(steps=2, step_length=1, step_unit="h")
    converter.control1_dev_prof.set(np.array([ac_bus, ac_bus], dtype=object))

    copied: MultiCircuit = grid.copy()
    equal: bool
    equal, _ = grid.compare_circuits(copied, detailed_profile_comparison=False, skip_internals=True)
    assert equal

    copied.vsc_devices[0].control1_dev_prof[1] = copied.buses[1]
    equal, _ = grid.compare_circuits(copied, detailed_profile_comparison=False, skip_internals=True)
    assert not equal


def test_device_profile_equality_checks_all_scenarios() -> None:
    """Compare sparse device profiles across all scenario columns.

    :return: None.
    """
    first: Bus = Bus(name="First", idtag="a" * 32)
    copied: Bus = Bus(name="Copied", idtag=first.idtag)
    other: Bus = Bus(name="Other", idtag="b" * 32)
    first_profile: ProfileDevice = ProfileDevice(default_value=first, device_type=DeviceType.BusOrBranch)
    copied_profile: ProfileDevice = ProfileDevice(default_value=copied, device_type=DeviceType.BusOrBranch)
    first_profile.set_n_cols(2)
    copied_profile.set_n_cols(2)
    first_profile.create_sparse(size=2, default_value=first)
    copied_profile.create_sparse(size=2, default_value=copied)

    assert first_profile == copied_profile
    copied_profile.set_at(1, 1, other)
    assert first_profile != copied_profile


def test_device_comparison_checks_line_location_contents() -> None:
    """Detect changed location data even when copied locations have the same ID.

    :return: None.
    """
    first: Line = Line(name="Line")
    first.locations.data.append(LineLocation(lat=1.0, lon=2.0, z=0.0, seq=0))
    copied: Line = first.copy()
    copied.locations.data[0].lat = 3.0

    action: ActionType
    action, _ = first.compare(other=copied, logger=Logger())
    assert action == ActionType.Modify


def test_tower_wire_relationships_compare_references_by_id() -> None:
    """Compare copied tower wires by ID while detecting changes in wire and placement.

    :return: None.
    """
    wire: Wire = Wire(name="Wire", idtag="a" * 32)
    copied: Wire = Wire(name="Wire", idtag=wire.idtag)
    first: WireInTower = WireInTower(wire=wire, xpos=1.0, ypos=2.0, phase=1)
    second: WireInTower = WireInTower(wire=copied, xpos=1.0, ypos=2.0, phase=1)

    assert wire is not copied
    assert first == second
    second.xpos = 3.0
    assert first != second
    second.xpos = first.xpos
    copied.idtag = "b" * 32
    assert first != second
