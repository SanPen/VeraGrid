# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise island connection and automatic snapshot repair."""

import numpy as np

from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_circuit_enrichment import (BusPosition, active_topology,
                                                                                connect_circuit_islands,
                                                                                find_island_connections, add_island_connections, repair_snapshot)
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.Substation.voltage_level import VoltageLevel
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.underground_line_type import UndergroundLineType
from VeraGridEngine.Devices.Branches.transformer_type import TransformerType
from VeraGridEngine.Devices.Branches.hvdc_line import HvdcLine
from VeraGridEngine.Devices.Injections.generator import Generator


def add_site(circuit: MultiCircuit, name: str, voltage: float, longitude: float) -> Bus:
    """Add one station and voltage-level bus for a test network.

    :param circuit: Circuit to populate.
    :param name: Station and bus name.
    :param voltage: Nominal voltage in kV.
    :param longitude: Station longitude.
    :return: Created bus.
    """
    site: Substation = Substation(name=name, latitude=40.0, longitude=longitude)
    circuit.add_substation(site)
    level: VoltageLevel = VoltageLevel(name=name, Vnom=voltage, substation=site)
    circuit.add_voltage_level(level)
    return circuit.add_bus(Bus(name=name, Vnom=voltage, substation=site, voltage_level=level))


def test_nearest_islands_create_transformer_and_generator_sized_line() -> None:
    """Connect nearby mismatched AC voltages without inventing active equipment.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    high: Bus = add_site(circuit, 'High', 220.0, -3.0)
    low: Bus = add_site(circuit, 'Low', 110.0, -2.99)
    far: Bus = add_site(circuit, 'Far', 220.0, -2.0)
    generator: Generator = Generator(name='Plant', Snom=80.0, Pmax=70.0, Pmin=0.0, P=0.0)
    circuit.add_generator(bus=low, api_obj=generator)
    positions: list[BusPosition] = [BusPosition(high, 40.0, -3.0), BusPosition(low, 40.0, -2.99),
                                    BusPosition(far, 40.0, -2.0)]
    logger: Logger = Logger()
    proposals = find_island_connections(circuit, positions, 2.0, True, logger)
    assert len(proposals) == 1 and proposals[0].first.bus is high and proposals[0].second.bus is low
    added = add_island_connections(circuit, proposals, None, logger)
    assert len(added) == 1 and len(circuit.transformers2w) == 1
    line: Line = added[0]
    transformer = circuit.transformers2w[0]
    assert not line.active and not transformer.active
    assert line.bus_from.Vnom == line.bus_to.Vnom == 220.0
    assert transformer.bus_from is line.bus_to and transformer.bus_to is low
    assert line.rate == 80.0 and transformer.rate == 80.0 and transformer.Sn == 80.0
    assert line.length > 0.0 and len(line.locations.data) == 2
    topology = active_topology(circuit, include_inactive=True)
    assert topology[high.idtag] == topology[low.idtag] != topology[far.idtag]


def test_active_and_physical_island_modes_are_distinct() -> None:
    """Treat an inactive existing line according to the chosen topology mode.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    first: Bus = add_site(circuit, 'First', 220.0, -3.0)
    second: Bus = add_site(circuit, 'Second', 220.0, -2.99)
    circuit.add_line(Line(bus_from=first, bus_to=second, active=False))
    positions: list[BusPosition] = [BusPosition(first, 40.0, -3.0), BusPosition(second, 40.0, -2.99)]
    assert not find_island_connections(circuit, positions, 2.0, True, Logger())
    assert not find_island_connections(circuit, positions, 2.0, False, Logger())
    physical = active_topology(circuit, include_inactive=True)
    electrical = active_topology(circuit, include_inactive=False)
    assert physical[first.idtag] == physical[second.idtag]
    assert electrical[first.idtag] != electrical[second.idtag]


def test_repair_propagates_voltage_and_prioritises_generator_rating_without_changing_profiles() -> None:
    """Infer a missing voltage and update only snapshot ratings and setpoints.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    known: Bus = add_site(circuit, 'Known', 220.0, -3.0)
    unknown: Bus = add_site(circuit, 'Unknown', 0.0, -2.99)
    line: Line = Line(bus_from=known, bus_to=known, r=0.1, x=0.2, rate=1.0, design_rate=1.0)
    circuit.add_line(line)
    line.bus_to = unknown
    generator: Generator = Generator(name='Plant', Snom=80.0, Pmax=70.0, Pmin=0.0, P=90.0)
    circuit.add_generator(bus=known, api_obj=generator)
    circuit.create_profiles(steps=2, step_length=1, step_unit='h')
    line.rate_prof.set(np.array([1.0, 2.0]))
    generator.P_prof.set(np.array([90.0, 60.0]))
    logger: Logger = Logger()
    repair_snapshot(circuit, include_inactive=True, logger=logger)
    assert unknown.Vnom == 220.0 and unknown.voltage_level.Vnom == 220.0
    assert line.rate == 80.0 and line.design_rate == 80.0
    assert generator.P == 70.0
    np.testing.assert_array_equal(line.rate_prof.toarray(), [1.0, 2.0])
    np.testing.assert_array_equal(generator.P_prof.toarray(), [90.0, 60.0])
    assert any('Propagated nominal voltage' in entry.msg for entry in logger.entries)
    assert any('Raised line rating' in entry.msg for entry in logger.entries)


def test_repair_mismatched_line_inserts_transformer_without_changing_bus_voltages() -> None:
    """Split an inconsistent AC connection using a new bus and transformer.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    high: Bus = add_site(circuit, 'High', 220.0, -3.0)
    low: Bus = add_site(circuit, 'Low', 220.0, -2.99)
    line: Line = Line(bus_from=high, bus_to=low, rate=90.0)
    circuit.add_line(line)
    low.Vnom = 110.0
    low.voltage_level.Vnom = 110.0
    logger: Logger = Logger()
    repair_snapshot(circuit, include_inactive=True, logger=logger)
    assert high.Vnom == 220.0 and low.Vnom == 110.0
    assert line.bus_to is not low and line.bus_to.Vnom == 220.0
    assert len(circuit.transformers2w) == 1
    assert circuit.transformers2w[0].bus_to is low and not circuit.transformers2w[0].active
    assert circuit.transformers2w[0].rate == 90.0
    assert any('Inserted transformer' in entry.msg for entry in logger.entries)


def test_voltage_levels_at_one_station_use_transformer_without_self_loop() -> None:
    """Link two voltage levels at one station with a transformer alone.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    high: Bus = add_site(circuit, 'Station', 220.0, -3.0)
    level: VoltageLevel = VoltageLevel(name='Low', Vnom=110.0, substation=high.substation)
    circuit.add_voltage_level(level)
    low: Bus = circuit.add_bus(Bus(name='Low', Vnom=110.0, substation=high.substation, voltage_level=level))
    circuit.add_generator(bus=low, api_obj=Generator(name='Plant', Snom=50.0, Pmax=40.0))
    logger: Logger = Logger()
    proposals = find_island_connections(circuit, [BusPosition(high, 40.0, -3.0),
                                                  BusPosition(low, 40.0, -3.0)], 1.0, True, logger)
    added = add_island_connections(circuit, proposals, None, logger)
    assert not added and not circuit.lines
    assert len(circuit.transformers2w) == 1
    assert circuit.transformers2w[0].bus_from is high and circuit.transformers2w[0].bus_to is low
    assert circuit.transformers2w[0].rate == 50.0


def test_conflicting_neighbour_voltages_do_not_get_guessed() -> None:
    """Leave an unknown voltage untouched when local neighbour votes disagree.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    first: Bus = add_site(circuit, 'First', 220.0, -3.0)
    middle: Bus = add_site(circuit, 'Middle', 0.0, -2.99)
    last: Bus = add_site(circuit, 'Last', 110.0, -2.98)
    branch1: Line = Line(bus_from=first, bus_to=first)
    branch2: Line = Line(bus_from=last, bus_to=last)
    circuit.add_line(branch1)
    circuit.add_line(branch2)
    branch1.bus_to = middle
    branch2.bus_to = middle
    logger: Logger = Logger()
    repair_snapshot(circuit, include_inactive=True, logger=logger)
    assert middle.Vnom == 0.0
    assert any('neighbour votes conflict' in entry.msg for entry in logger.entries)


def test_catalogue_cable_filters_candidates_and_is_applied() -> None:
    """Use a compatible cable template instead of the geographically nearest wrong voltage.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    low: Bus = add_site(circuit, 'Low', 110.0, -3.0)
    high1: Bus = add_site(circuit, 'High 1', 220.0, -2.999)
    high2: Bus = add_site(circuit, 'High 2', 220.0, -2.98)
    cable: UndergroundLineType = UndergroundLineType(name='Cable', Vnom=110.0, Imax=1.0, R=0.1, X=0.2)
    positions: list[BusPosition] = [BusPosition(low, 40.0, -3.0), BusPosition(high1, 40.0, -2.999),
                                    BusPosition(high2, 40.0, -2.98)]
    logger: Logger = Logger()
    proposals = find_island_connections(circuit, positions, 3.0, True, logger, template=cable)
    assert not proposals
    high1.Vnom = 110.0
    proposals = find_island_connections(circuit, positions, 3.0, True, logger, template=cable)
    assert len(proposals) == 1
    added = add_island_connections(circuit, proposals, cable, logger)
    assert len(added) == 1 and added[0].template is cable and not added[0].active


def test_nearest_connections_form_a_minimum_forest_and_repeat_is_idempotent() -> None:
    """Connect closest components without cycles or duplicate connections.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [add_site(circuit, name, 220.0, longitude)
                        for name, longitude in (('A', -3.0), ('B', -2.99), ('C', -2.97))]
    positions: list[BusPosition] = [BusPosition(bus, 40.0, bus.substation.longitude) for bus in buses]
    logger: Logger = Logger()
    proposals = find_island_connections(circuit, positions, 10.0, True, logger)
    assert len(proposals) == 2
    assert proposals[0].first.bus is buses[0] and proposals[0].second.bus is buses[1]
    assert proposals[1].first.bus is buses[1] and proposals[1].second.bus is buses[2]
    assert len(add_island_connections(circuit, proposals, None, logger)) == 2
    assert not find_island_connections(circuit, positions, 10.0, True, Logger())
    assert not find_island_connections(circuit, positions, 10.0, False, Logger())


def test_voltage_consensus_uses_two_thirds_and_repairs_disagreement() -> None:
    """Propagate a local supermajority and transform the remaining mismatch.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    middle: Bus = add_site(circuit, 'Unknown', 0.0, -3.0)
    neighbours: list[Bus] = [add_site(circuit, str(index), voltage, -2.99 + index * 0.01)
                             for index, voltage in enumerate((110.0, 110.0, 220.0))]
    for bus in neighbours:
        line: Line = Line(bus_from=bus, bus_to=bus, rate=30.0)
        circuit.add_line(line)
        line.bus_to = middle
    logger: Logger = Logger()
    repair_snapshot(circuit, include_inactive=True, logger=logger)
    assert middle.Vnom == 110.0 and middle.voltage_level.Vnom == 110.0
    assert len(circuit.transformers2w) == 1
    assert any('Propagated nominal voltage' in entry.msg for entry in logger.entries)
    assert any('Inserted transformer' in entry.msg for entry in logger.entries)


def test_ac_dc_islands_are_reported_without_inventing_converters() -> None:
    """Report unsupported AC/DC conversion rather than adding an AC line.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    ac: Bus = add_site(circuit, 'AC', 220.0, -3.0)
    dc: Bus = add_site(circuit, 'DC', 220.0, -2.99)
    dc.is_dc = True
    logger: Logger = Logger()
    proposals = find_island_connections(circuit, [BusPosition(ac, 40.0, -3.0),
                                                   BusPosition(dc, 40.0, -2.99)], 2.0, True, logger)
    assert not proposals
    assert any('converter stations' in entry.msg for entry in logger.entries)


def test_same_station_mismatched_line_does_not_become_a_self_loop() -> None:
    """Keep both line terminals distinct when adding an intra-station transformer.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    high: Bus = add_site(circuit, 'Station', 220.0, -3.0)
    low_level: VoltageLevel = VoltageLevel(name='Low', Vnom=110.0, substation=high.substation)
    circuit.add_voltage_level(low_level)
    low: Bus = circuit.add_bus(Bus(name='Low', Vnom=110.0, substation=high.substation, voltage_level=low_level))
    line: Line = Line(bus_from=high, bus_to=high, rate=30.0)
    circuit.add_line(line)
    line.bus_to = low
    logger: Logger = Logger()
    repair_snapshot(circuit, include_inactive=True, logger=logger)
    assert line.bus_from is high and line.bus_to is not high and line.bus_to is not low
    assert line.bus_to.Vnom == 220.0
    assert len(circuit.transformers2w) == 1
    assert circuit.transformers2w[0].bus_from is line.bus_to and circuit.transformers2w[0].bus_to is low


def test_inferred_transformer_uses_unique_matching_catalogue_template() -> None:
    """Apply known transformer parameters while keeping inferred equipment inactive.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    high: Bus = add_site(circuit, 'High', 220.0, -3.0)
    low: Bus = add_site(circuit, 'Low', 110.0, -2.99)
    template: TransformerType = TransformerType(name='220/110 transformer', hv_nominal_voltage=220.0,
                                                 lv_nominal_voltage=110.0, nominal_power=100.0,
                                                 copper_losses=100.0, short_circuit_voltage=10.0)
    circuit.add_transformer_type(template)
    logger: Logger = Logger()
    proposals = find_island_connections(circuit, [BusPosition(high, 40.0, -3.0),
                                                  BusPosition(low, 40.0, -2.99)], 2.0, True, logger)
    add_island_connections(circuit, proposals, None, logger)
    transformer = circuit.transformers2w[0]
    assert transformer.template is template and transformer.X > 0.0 and not transformer.active
    assert any('Applied matching transformer' in entry.msg for entry in logger.entries)


def test_hvdc_connectivity_can_be_excluded_for_synchronous_islands() -> None:
    """Let HVDC link terminals remain distinct when analysing AC islands.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    first: Bus = add_site(circuit, 'First', 220.0, -3.0)
    second: Bus = add_site(circuit, 'Second', 220.0, -2.99)
    circuit.add_hvdc(HvdcLine(bus_from=first, bus_to=second, active=True))
    positions: list[BusPosition] = [BusPosition(first, 40.0, -3.0), BusPosition(second, 40.0, -2.99)]
    assert not find_island_connections(circuit, positions, 2.0, True, Logger(), include_controllable_links=True)
    assert len(find_island_connections(circuit, positions, 2.0, True, Logger(), include_controllable_links=False)) == 1


def test_default_generator_sentinel_does_not_inflate_line_ratings() -> None:
    """Treat VeraGrid's 9999 default as unknown and use known generator Pmax.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    first: Bus = add_site(circuit, 'First', 220.0, -3.0)
    second: Bus = add_site(circuit, 'Second', 220.0, -2.99)
    line: Line = Line(bus_from=first, bus_to=second, rate=0.0, design_rate=0.0)
    circuit.add_line(line)
    generator: Generator = Generator(name='Plant', Pmax=20.0, P=10.0)
    circuit.add_generator(bus=first, api_obj=generator)
    logger: Logger = Logger()
    repair_snapshot(circuit, include_inactive=True, logger=logger)
    assert generator.Snom == 9999.0 and line.rate == 20.0
    assert any('Pmax used' in entry.msg for entry in logger.entries)


def test_generator_nameplate_precedes_inconsistent_pmax_and_line_rating() -> None:
    """Respect a known generator nameplate before sizing the connected line.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    first: Bus = add_site(circuit, 'First', 220.0, -3.0)
    second: Bus = add_site(circuit, 'Second', 220.0, -2.99)
    line: Line = Line(bus_from=first, bus_to=second, rate=1.0, design_rate=1.0)
    circuit.add_line(line)
    generator: Generator = Generator(name='Plant', Snom=50.0, Pmax=80.0, Pmin=0.0, P=70.0)
    circuit.add_generator(bus=first, api_obj=generator)
    logger: Logger = Logger()
    repair_snapshot(circuit, include_inactive=True, logger=logger)
    assert generator.Snom == 50.0 and generator.Pmax == 50.0 and generator.P == 50.0
    assert line.rate == 50.0
    assert any('Reduced generator Pmax' in entry.msg for entry in logger.entries)


def test_connect_circuit_islands_merges_nearby_preserves_compact_and_prunes_garbage() -> None:
    """Merge nearby fragments, keep compact independent island systems, and prune unmerged garbage.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    # Main system (3 connected buses around lon=-3.0, lat=40.0)
    main_a: Bus = add_site(circuit, 'MainA', 220.0, -3.00)
    main_b: Bus = add_site(circuit, 'MainB', 220.0, -2.98)
    main_c: Bus = add_site(circuit, 'MainC', 220.0, -2.96)
    circuit.add_line(Line(bus_from=main_a, bus_to=main_b, rate=100.0))
    circuit.add_line(Line(bus_from=main_b, bus_to=main_c, rate=100.0))

    # Nearby fragment (~1 km from MainC) -> should be merged into the main system
    near_frag: Bus = add_site(circuit, 'NearFrag', 220.0, -2.95)

    # Compact independent island system (~45 km away, 3 buses) -> should remain independent
    isl_a: Bus = add_site(circuit, 'IslA', 220.0, -2.45)
    isl_b: Bus = add_site(circuit, 'IslB', 220.0, -2.43)
    isl_c: Bus = add_site(circuit, 'IslC', 220.0, -2.41)
    circuit.add_line(Line(bus_from=isl_a, bus_to=isl_b, rate=100.0))
    circuit.add_line(Line(bus_from=isl_b, bus_to=isl_c, rate=100.0))

    # Distant garbage fragment (~90 km away, 1 bus) -> cannot merge within 5 km, should be pruned
    garbage: Bus = add_site(circuit, 'Garbage', 220.0, -1.90)

    logger: Logger = Logger()
    connect_circuit_islands(
        circuit=circuit,
        diagram=None,
        maximum=5.0,
        include_inactive=True,
        include_links=True,
        template=None,
        logger=logger,
        remove_small_islands=True,
        min_island_buses=3,
    )

    remaining_names: set[str] = {bus.name for bus in circuit.buses}
    assert 'NearFrag' in remaining_names
    assert 'IslA' in remaining_names and 'IslB' in remaining_names and 'IslC' in remaining_names
    assert 'Garbage' not in remaining_names
    components = active_topology(circuit, include_inactive=True, include_controllable_links=True)
    roots: set[str] = {components[bus.idtag] for bus in circuit.buses}
    assert len(roots) == 2
    assert components[near_frag.idtag] == components[main_a.idtag]
    assert components[isl_a.idtag] != components[main_a.idtag]
    assert any('Removed small disconnected islands' in entry.msg for entry in logger.entries)


def test_keep_compact_islands_independent_even_within_distance() -> None:
    """Two compact systems within max_distance_km remain independent while smaller fragments merge or prune.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    # Compact system A (3 buses)
    a1: Bus = add_site(circuit, 'A1', 220.0, -3.00)
    a2: Bus = add_site(circuit, 'A2', 220.0, -2.99)
    a3: Bus = add_site(circuit, 'A3', 220.0, -2.98)
    circuit.add_line(Line(bus_from=a1, bus_to=a2, rate=100.0))
    circuit.add_line(Line(bus_from=a2, bus_to=a3, rate=100.0))

    # Compact system B (3 buses, ~8 km from A3, well within maximum=25 km)
    b1: Bus = add_site(circuit, 'B1', 220.0, -2.88)
    b2: Bus = add_site(circuit, 'B2', 220.0, -2.87)
    b3: Bus = add_site(circuit, 'B3', 220.0, -2.86)
    circuit.add_line(Line(bus_from=b1, bus_to=b2, rate=100.0))
    circuit.add_line(Line(bus_from=b2, bus_to=b3, rate=100.0))

    # Small fragment (1 bus, ~1 km from A1) -> merges into A
    frag: Bus = add_site(circuit, 'Frag', 220.0, -3.01)

    logger: Logger = Logger()
    connect_circuit_islands(
        circuit=circuit,
        diagram=None,
        maximum=25.0,
        include_inactive=True,
        include_links=True,
        template=None,
        logger=logger,
        remove_small_islands=True,
        min_island_buses=3,
        keep_compact_islands_independent=True,
    )

    components = active_topology(circuit, include_inactive=True, include_controllable_links=True)
    assert components[frag.idtag] == components[a1.idtag]
    assert components[a1.idtag] != components[b1.idtag]
    assert len({components[bus.idtag] for bus in circuit.buses}) == 2
