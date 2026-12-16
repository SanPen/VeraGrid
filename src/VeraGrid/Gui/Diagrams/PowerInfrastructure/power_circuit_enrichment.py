# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Apply the project's line catalogue and infer missing station connections."""

import json
import math
from typing import Any
from collections import Counter
import networkx as nx
from scipy.spatial import cKDTree

from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_to_circuit import earth_unit_point
from VeraGridEngine.Devices.Branches.dc_line import DcLine
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.Substation.voltage_level import VoltageLevel
from VeraGridEngine.Utils.GeographicalMethods.haversine_distance import haversine_distance

from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Branches.sequence_line_type import SequenceLineType
from VeraGridEngine.Devices.Branches.underground_line_type import UndergroundLineType
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


def apply_power_line_catalogue(imported: MultiCircuit, catalogue: MultiCircuit, logger: Logger) -> None:
    """Match AC lines to catalogue entries with the same voltage and circuit count.

    :param imported: Circuit assembled from OSM features.
    :param catalogue: Current project, which owns the catalogue and base values.
    :param logger: Import log receiving unmatched and ambiguous cases.
    :return: None.
    """
    templates: list[OverheadLineType | UndergroundLineType | SequenceLineType] = list()
    for group in (catalogue.overhead_line_types, catalogue.underground_cable_types, catalogue.sequence_line_types):
        for template in group:
            templates.append(template)
    for line in imported.get_lines():
        properties: dict[str, Any] = json.loads(line.comment)
        count_value: Any = properties.get('circuits', None)
        count: int = 0
        if isinstance(count_value, (str, int, float)) and not isinstance(count_value, bool):
            try:
                number: float = float(count_value)
                if math.isfinite(number) and number >= 1 and number.is_integer():
                    count = int(number)
                else:
                    pass
            except ValueError:
                pass
        else:
            pass
        voltage: float = line.bus_from.Vnom
        matches: list[OverheadLineType | UndergroundLineType | SequenceLineType] = list()
        for template in templates:
            if (count > 0 and voltage > 0 and template.n_circuits == count
                    and math.isclose(template.Vnom, voltage, rel_tol=0.001, abs_tol=0.001)
                    and not (isinstance(template, OverheadLineType)
                             and (properties.get('power', None) == 'cable' or properties.get('type', None) == 'cable'
                                  or properties.get('location', None) in ('underground', 'underwater')))):
                matches.append(template)
            else:
                pass
        if len(matches) == 1:
            template = matches[0]
            if isinstance(template, OverheadLineType) and not math.isclose(template.frequency, catalogue.fBase):
                logger.add_warning('Matching tower frequency differs from project frequency', device=line.name, value=template.name)
            elif isinstance(template, UndergroundLineType) and template.has_physical_data() and not template.is_computed():
                logger.add_warning('Matching underground template has no computed data', device=line.name, value=template.name)
            else:
                if isinstance(template, OverheadLineType) and not template.is_computed():
                    template.compute()
                else:
                    pass
                if isinstance(template, OverheadLineType) and not template.is_computed():
                    logger.add_warning('Matching overhead template has no computed data', device=line.name, value=template.name)
                else:
                    line.apply_template(template, Sbase=catalogue.Sbase, freq=catalogue.fBase, logger=logger)
                    line.design_rate = line.rate
                    logger.add_info('Matched line catalogue template', device=line.name, value=template.name)
                    if count > 1:
                        logger.add_warning('Only the first circuit is represented; parallel circuits require review', device=line.name)
                    else:
                        pass
        elif len(matches) > 1:
            logger.add_warning('Multiple line templates match; no template assigned', device=line.name, value=len(matches))
        else:
            logger.add_warning('No line template matches the known voltage and circuit count', device=line.name)


def infer_power_transformers(imported: MultiCircuit, logger: Logger) -> None:
    """Connect otherwise disconnected known AC voltage levels at each line site.

    The inferred rating is the maximum available incident line rating. The
    resulting transformer remains inactive and has unknown impedance.

    :param imported: Imported circuit with line templates already applied.
    :param logger: Import log.
    :return: None.
    """
    site_buses: dict[str, list[Bus]] = dict()
    site_lines: dict[str, list[Line]] = dict()
    connections: list[tuple[Bus, Bus]] = list()
    for bus in imported.buses:
        if bus.substation is not None and not bus.is_dc and not bus.internal and bus.Vnom > 0.0:
            site_buses.setdefault(bus.substation.idtag, list()).append(bus)
        else:
            pass
    for line in imported.get_lines():
        if line.bus_from.substation is not None:
            site_lines.setdefault(line.bus_from.substation.idtag, list()).append(line)
        else:
            pass
        if line.bus_to.substation is not None and line.bus_to.substation is not line.bus_from.substation:
            site_lines.setdefault(line.bus_to.substation.idtag, list()).append(line)
        else:
            pass
    for transformer in imported.get_transformers2w():
        if transformer.bus_from is not None and transformer.bus_to is not None:
            connections.append((transformer.bus_from, transformer.bus_to))
        else:
            pass
    for transformer in imported.get_transformers3w():
        if transformer.bus1 is not None and transformer.bus2 is not None and transformer.bus3 is not None:
            connections.append((transformer.bus1, transformer.bus2))
            connections.append((transformer.bus2, transformer.bus3))
        else:
            pass
    site_connections: dict[str, list[tuple[Bus, Bus]]] = dict()
    for first, second in connections:
        if first.substation is not None and first.substation is second.substation:
            site_connections.setdefault(first.substation.idtag, list()).append((first, second))
        else:
            pass
    for site in imported.substations:
        buses: list[Bus] = sorted(site_buses.get(site.idtag, list()), key=bus_voltage, reverse=True)
        incident: list[Line] = site_lines.get(site.idtag, list())
        if len(buses) > 1 and incident:
            groups: dict[str, str] = {bus.idtag: bus.idtag for bus in buses}
            for first, second in site_connections.get(site.idtag, list()):
                join_power_buses(groups, first, second)
            for index in range(len(buses) - 1):
                high: Bus = buses[index]
                low: Bus = buses[index + 1]
                if high.Vnom != low.Vnom and groups[high.idtag] != groups[low.idtag]:
                    rating: float = max((line.rate for line in incident if line.bus_from in (high, low)
                                         or line.bus_to in (high, low)), default=0.0)
                    transformer = Transformer2W(name=f'Inferred {site.name} {high.Vnom:g}/{low.Vnom:g} kV',
                                                bus_from=high, bus_to=low, HV=high.Vnom, LV=low.Vnom,
                                                nominal_power=rating, rate=rating, design_rate=rating,
                                                r=0.0, x=0.0, g=0.0, b=0.0, active=False)
                    transformer.comment = 'Inferred from line voltage levels; transformer presence and parameters require review.'
                    imported.add_transformer2w(transformer)
                    join_power_buses(groups, high, low)
                    logger.add_warning('Inferred transformer between voltage levels', device=transformer.name, value=rating)
                else:
                    pass
        else:
            pass


def bus_voltage(bus: Bus) -> float:
    """Return nominal voltage for ordering station buses.

    :param bus: Station bus.
    :return: Nominal voltage in kV.
    """
    return bus.Vnom


def join_power_buses(groups: dict[str, str], first: Bus, second: Bus) -> None:
    """Join known station-bus components using an existing transformer.

    :param groups: Bus IDs mapped to their current component.
    :param first: First transformer bus.
    :param second: Second transformer bus.
    :return: None.
    """
    first_group: str | None = groups.get(first.idtag, None)
    second_group: str | None = groups.get(second.idtag, None)
    if first_group is not None and second_group is not None and first_group != second_group:
        for key in groups:
            if groups[key] == second_group:
                groups[key] = first_group
            else:
                pass
    else:
        pass


class BusPosition:
    """A bus and its mapped geographic position."""

    __slots__ = ('bus', 'latitude', 'longitude')

    def __init__(self, bus: Bus, latitude: float, longitude: float) -> None:
        """Store the mapped point used to measure candidate distances.

        :param bus: Circuit bus.
        :param latitude: Latitude in degrees.
        :param longitude: Longitude in degrees.
        :return: None.
        """
        self.bus: Bus = bus
        self.latitude: float = latitude
        self.longitude: float = longitude


class IslandConnection:
    """A proposed connection between buses in distinct components."""

    __slots__ = ('first', 'second', 'distance_km')

    def __init__(self, first: BusPosition, second: BusPosition, distance_km: float) -> None:
        """Keep endpoints and their geographic separation.

        :param first: First mapped bus.
        :param second: Second mapped bus.
        :param distance_km: Great-circle distance in kilometres.
        :return: None.
        """
        self.first: BusPosition = first
        self.second: BusPosition = second
        self.distance_km: float = distance_km


def active_topology(circuit: MultiCircuit, include_inactive: bool,
                    include_controllable_links: bool = True) -> nx.utils.UnionFind:
    """Build structural components from existing branch endpoints.

    :param circuit: Circuit to inspect.
    :param include_inactive: Include inactive buses and branches.
    :param include_controllable_links: Include HVDC and VSC links as connections.
    :return: Union-find keyed by eligible bus IDs.
    """
    components: nx.utils.UnionFind = nx.utils.UnionFind()
    eligible: set[str] = set()
    for bus in circuit.buses:
        if include_inactive or bus.active:
            eligible.add(bus.idtag)
            components[bus.idtag]
        else:
            pass
    for group in circuit.get_branch_lists(add_vsc=include_controllable_links,
                                          add_hvdc=include_controllable_links, add_switch=True):
        for branch in group:
            if (branch.bus_from is not None and branch.bus_to is not None
                    and branch.bus_from.idtag in eligible and branch.bus_to.idtag in eligible
                    and (include_inactive or branch.active)):
                components.union(branch.bus_from.idtag, branch.bus_to.idtag)
            else:
                pass
    return components


def connection_distance(candidate: IslandConnection) -> float:
    """Return a proposed connection's length for ordering.

    :param candidate: Proposed connection.
    :return: Distance in kilometres.
    """
    return candidate.distance_km


def find_island_connections(circuit: MultiCircuit, positions: list[BusPosition], max_distance_km: float,
                            include_inactive: bool, logger: Logger,
                            template: OverheadLineType | SequenceLineType | UndergroundLineType | None = None,
                            include_controllable_links: bool = True,
                            keep_compact_islands_independent: bool = False,
                            min_island_buses: int = 10,
                            ) -> list[IslandConnection]:
    """Find a minimum-distance forest of compatible mapped bus connections.

    AC voltage differences are permitted and require a transformer. DC buses
    must have the same voltage, and AC/DC conversion is not inferred.

    :param circuit: Circuit to inspect.
    :param positions: Mapped bus positions, one per eligible bus.
    :param max_distance_km: Largest permitted great-circle separation.
    :param include_inactive: Include inactive equipment in island detection.
    :param logger: Receives counts and unsupported cases.
    :param template: Optional line or cable template used to filter candidates.
    :param include_controllable_links: Include HVDC and VSC links as connections.
    :param keep_compact_islands_independent: Do not merge two components that both have at least ``min_island_buses`` buses.
    :param min_island_buses: Bus-count threshold defining a compact independent power system.
    :return: Distance-ordered connections without redundant cycles.
    :raises ValueError: If the distance is invalid.
    """
    if not math.isfinite(max_distance_km) or max_distance_km <= 0.0 or max_distance_km > 20015.0:
        raise ValueError('Maximum connection distance must be between 0 and 20015 km')
    else:
        pass
    components: nx.utils.UnionFind = active_topology(circuit, include_inactive, include_controllable_links)
    physical_components: nx.utils.UnionFind = (components if include_inactive
                                                 else active_topology(circuit, True, include_controllable_links))
    component_bus_counts: dict[str, int] = dict()
    for bus in circuit.buses:
        if include_inactive or bus.active:
            root: str = components[bus.idtag]
            component_bus_counts[root] = component_bus_counts.get(root, 0) + 1
        else:
            pass
    eligible: list[BusPosition] = [position for position in positions
                                   if not position.bus.internal and (include_inactive or position.bus.active)
                                   and math.isfinite(position.bus.Vnom) and position.bus.Vnom > 0.0
                                   and math.isfinite(position.latitude) and math.isfinite(position.longitude)
                                   and -90.0 <= position.latitude <= 90.0 and -180.0 <= position.longitude <= 180.0]
    before: int = len({components[bus.idtag] for bus in circuit.buses if include_inactive or bus.active})
    candidates: list[IslandConnection] = list()
    ac_dc_pairs: int = 0
    dc_voltage_pairs: int = 0
    if len(eligible) > 1:
        coords: list[tuple[float, float, float]] = [earth_unit_point(item.longitude, item.latitude) for item in eligible]
        tree: cKDTree = cKDTree(coords)
        radius: float = 2.0 * math.sin(max_distance_km / 12742.0)
        pair_count: int = (int(tree.count_neighbors(tree, radius)) - len(eligible)) // 2
        if pair_count <= 500000:
            raw_pairs = tree.query_pairs(radius, output_type='ndarray')
        else:
            # For dense/wide searches, use bounded k-NN per bus so memory stays O(N).
            k_neighbors: int = min(32, len(eligible))
            _, neighbor_indices = tree.query(coords, k=k_neighbors, distance_upper_bound=radius)
            seen_pairs: set[tuple[int, int]] = set()
            pair_list: list[tuple[int, int]] = list()
            for row_idx in range(len(eligible)):
                for col_val in neighbor_indices[row_idx]:
                    col_idx: int = int(col_val)
                    if col_idx < len(eligible) and col_idx != row_idx:
                        pair_key: tuple[int, int] = (row_idx, col_idx) if row_idx < col_idx else (col_idx, row_idx)
                        if pair_key not in seen_pairs:
                            seen_pairs.add(pair_key)
                            pair_list.append(pair_key)
                        else:
                            pass
                    else:
                        pass
            raw_pairs = pair_list
        for first_idx, second_idx in raw_pairs:
            first: BusPosition = eligible[int(first_idx)]
            second: BusPosition = eligible[int(second_idx)]
            root_first: str = components[first.bus.idtag]
            root_second: str = components[second.bus.idtag]
            if root_first != root_second:
                if (keep_compact_islands_independent
                        and component_bus_counts.get(root_first, 0) >= min_island_buses
                        and component_bus_counts.get(root_second, 0) >= min_island_buses):
                    continue_pair: bool = False
                else:
                    continue_pair = True
                if not continue_pair:
                    pass
                elif first.bus.is_dc != second.bus.is_dc:
                    ac_dc_pairs += 1
                elif first.bus.is_dc and not math.isclose(first.bus.Vnom, second.bus.Vnom, rel_tol=1e-6):
                    dc_voltage_pairs += 1
                else:
                    pass
            else:
                continue_pair = False
            same_station_transformer: bool = (not first.bus.is_dc and not second.bus.is_dc
                                              and first.bus.substation is not None
                                              and first.bus.substation is second.bus.substation
                                              and not math.isclose(first.bus.Vnom, second.bus.Vnom, rel_tol=1e-6))
            template_ok: bool = (template is None or same_station_transformer or
                                 (math.isclose(template.Vnom, max(first.bus.Vnom, second.bus.Vnom),
                                               rel_tol=0.001, abs_tol=0.001)
                                  and (not first.bus.is_dc or isinstance(template, UndergroundLineType))))
            if (continue_pair
                    and (include_inactive or physical_components[first.bus.idtag] != physical_components[second.bus.idtag])
                    and first.bus.is_dc == second.bus.is_dc
                    and template_ok
                    and (not first.bus.is_dc or math.isclose(first.bus.Vnom, second.bus.Vnom, rel_tol=1e-6))):
                distance: float = haversine_distance(first.latitude, first.longitude, second.latitude, second.longitude)
                if distance <= max_distance_km:
                    candidates.append(IslandConnection(first, second, distance))
                else:
                    pass
            else:
                pass
    else:
        pass
    chosen: list[IslandConnection] = list()
    for candidate in sorted(candidates, key=connection_distance):
        first_id: str = candidate.first.bus.idtag
        second_id: str = candidate.second.bus.idtag
        root1: str = components[first_id]
        root2: str = components[second_id]
        if root1 != root2:
            if (keep_compact_islands_independent
                    and component_bus_counts.get(root1, 0) >= min_island_buses
                    and component_bus_counts.get(root2, 0) >= min_island_buses):
                pass
            else:
                total_size: int = component_bus_counts.get(root1, 0) + component_bus_counts.get(root2, 0)
                components.union(first_id, second_id)
                new_root: str = components[first_id]
                component_bus_counts[new_root] = total_size
                chosen.append(candidate)
        else:
            pass
    after: int = len({components[bus.idtag] for bus in circuit.buses if include_inactive or bus.active})
    logger.add_info('Island connection search', value=f'{before} components; {len(chosen)} connections; {after} remaining')
    if include_controllable_links:
        logger.add_info('HVDC and VSC links are included in the connectivity calculation')
    else:
        logger.add_info('HVDC and VSC links do not merge the reported electrical islands')
    if not include_inactive:
        logger.add_info('Existing inactive physical connections are not duplicated')
    else:
        pass
    if ac_dc_pairs:
        logger.add_warning('Nearby AC/DC island pairs need converter stations', value=ac_dc_pairs)
    else:
        pass
    if dc_voltage_pairs:
        logger.add_warning('Nearby DC islands with different voltages need DC converters', value=dc_voltage_pairs)
    else:
        pass
    if after > 1:
        logger.add_warning('Some islands have no eligible mapped connection within the distance limit', value=after)
    else:
        pass
    return chosen


def repair_snapshot(circuit: MultiCircuit, include_inactive: bool, logger: Logger) -> None:
    """Repair unambiguous voltages and raise line ratings to generator capacity.

    Snapshot values are used; time-series profiles are never changed. Known
    generator nameplate power takes precedence over a lower line rating.

    :param circuit: Circuit to repair.
    :param include_inactive: Include inactive branches in voltage propagation.
    :param logger: Receives every repair and unresolved issue.
    :return: None.
    """
    logger.add_info('Repair uses snapshot data; existing time-series profiles are unchanged')
    # Reconcile missing bus and voltage-level values without guessing conflicts.
    buses_by_level: dict[str, list[Bus]] = dict()
    for bus in circuit.buses:
        if bus.voltage_level is not None:
            buses_by_level.setdefault(bus.voltage_level.idtag, list()).append(bus)
        else:
            pass
    for level in list(circuit.voltage_levels):
        buses: list[Bus] = buses_by_level.get(level.idtag, list())
        known: set[float] = {bus.Vnom for bus in buses if math.isfinite(bus.Vnom) and bus.Vnom > 0.0}
        if (not math.isfinite(level.Vnom) or level.Vnom <= 0.0) and len(known) == 1:
            level.Vnom = next(iter(known))
            logger.add_info('Filled voltage level from its buses', device=level.name, value=level.Vnom)
        else:
            pass
        for bus in buses:
            if bus.substation is None and level.substation is not None:
                bus.substation = level.substation
                logger.add_info('Assigned bus to its voltage-level substation', device=bus.name, value=level.substation.name)
            elif bus.substation is not None and level.substation is not None and bus.substation is not level.substation:
                logger.add_error('Bus and voltage level belong to different substations', device=bus.name)
            else:
                pass
            if (not math.isfinite(bus.Vnom) or bus.Vnom <= 0.0) and math.isfinite(level.Vnom) and level.Vnom > 0.0:
                bus.Vnom = level.Vnom
                logger.add_info('Filled bus voltage from its voltage level', device=bus.name, value=bus.Vnom)
            elif (math.isfinite(bus.Vnom) and bus.Vnom > 0.0 and math.isfinite(level.Vnom) and level.Vnom > 0.0
                  and not math.isclose(bus.Vnom, level.Vnom, rel_tol=1e-6)):
                site: Substation | None = bus.substation if bus.substation is not None else level.substation
                if site is not None:
                    matches: list[VoltageLevel] = [item for item in circuit.voltage_levels
                                                   if item.substation is site and math.isclose(item.Vnom, bus.Vnom, rel_tol=1e-6)]
                    if len(matches) == 1:
                        bus.voltage_level = matches[0]
                        logger.add_warning('Moved bus to an existing matching voltage level', device=bus.name, value=bus.Vnom)
                    elif not matches:
                        new_level: VoltageLevel = VoltageLevel(name=f'{site.name} {bus.Vnom:g} kV',
                                                               Vnom=bus.Vnom, substation=site)
                        circuit.add_voltage_level(new_level)
                        bus.voltage_level = new_level
                        logger.add_warning('Created matching voltage level for bus', device=bus.name, value=bus.Vnom)
                    else:
                        logger.add_error('Multiple matching voltage levels; bus not moved', device=bus.name, value=bus.Vnom)
                else:
                    logger.add_error('Bus and voltage-level voltages disagree without a substation', device=bus.name)
            else:
                pass
    # Propagate local consensus iteratively without crossing transformers.
    neighbours: dict[str, list[Bus]] = dict()
    for group in (circuit.get_lines(), circuit.get_dc_lines(), circuit.get_switches()):
        for branch in group:
            if (branch.bus_from is not None and branch.bus_to is not None
                    and branch.bus_from.is_dc == branch.bus_to.is_dc and (include_inactive or branch.active)):
                neighbours.setdefault(branch.bus_from.idtag, list()).append(branch.bus_to)
                neighbours.setdefault(branch.bus_to.idtag, list()).append(branch.bus_from)
            else:
                pass
    for iteration in range(10):
        updates: list[tuple[Bus, float]] = list()
        for bus in circuit.buses:
            if not math.isfinite(bus.Vnom) or bus.Vnom <= 0.0:
                votes: list[float] = [other.Vnom for other in neighbours.get(bus.idtag, list())
                                      if math.isfinite(other.Vnom) and other.Vnom > 0.0]
                counts: Counter[float] = Counter(votes)
                if counts:
                    voltage, count = counts.most_common(1)[0]
                    if count == len(votes) or (len(votes) >= 3 and count * 3 >= len(votes) * 2):
                        updates.append((bus, voltage))
                    else:
                        pass
                else:
                    pass
            else:
                pass
        if not updates:
            break
        else:
            for bus, voltage in updates:
                bus.Vnom = voltage
                logger.add_info('Propagated nominal voltage from neighbouring buses', device=bus.name, value=voltage)
    for bus in circuit.buses:
        if not math.isfinite(bus.Vnom) or bus.Vnom <= 0.0:
            logger.add_warning('Voltage remains unknown or neighbour votes conflict', device=bus.name)
        else:
            pass
    buses_by_level.clear()
    for bus in circuit.buses:
        if bus.voltage_level is not None:
            buses_by_level.setdefault(bus.voltage_level.idtag, list()).append(bus)
        else:
            pass
    for level in circuit.voltage_levels:
        if not math.isfinite(level.Vnom) or level.Vnom <= 0.0:
            known = {bus.Vnom for bus in buses_by_level.get(level.idtag, list())
                     if math.isfinite(bus.Vnom) and bus.Vnom > 0.0}
            if len(known) == 1:
                level.Vnom = next(iter(known))
                logger.add_info('Filled voltage level after propagation', device=level.name, value=level.Vnom)
            else:
                pass
        else:
            pass
    # A line joining different known AC voltages needs a transformer, not a changed bus rating.
    for line in circuit.get_lines():
        if (line.bus_from is not None and line.bus_to is not None and (include_inactive or line.active)
                and (line.bus_from.is_dc or line.bus_to.is_dc)
                and math.isclose(line.bus_from.Vnom, line.bus_to.Vnom, rel_tol=1e-6)):
            logger.add_error('AC line is connected to a DC bus', device=line.name)
        else:
            pass
        if (line.bus_from is not None and line.bus_to is not None and (include_inactive or line.active)
                and math.isfinite(line.bus_from.Vnom) and math.isfinite(line.bus_to.Vnom)
                and line.bus_from.Vnom > 0.0 and line.bus_to.Vnom > 0.0
                and not math.isclose(line.bus_from.Vnom, line.bus_to.Vnom, rel_tol=1e-6)):
            if line.bus_from.is_dc or line.bus_to.is_dc:
                logger.add_error('Cannot automatically repair an AC line connected to a DC bus', device=line.name)
            else:
                low: Bus = line.bus_from if line.bus_from.Vnom < line.bus_to.Vnom else line.bus_to
                high: Bus = line.bus_to if low is line.bus_from else line.bus_from
                if low.substation is None:
                    logger.add_error('Cannot insert transformer without a mapped lower-voltage substation', device=line.name)
                else:
                    high_bus: Bus | None = matching_site_bus(circuit, low.substation, high.Vnom, logger)
                    if high_bus is not None:
                        if high_bus is high:
                            high_bus = Bus(name=f'{low.substation.name} {high.Vnom:g} kV line terminal',
                                           Vnom=high.Vnom, substation=low.substation,
                                           voltage_level=high.voltage_level,
                                           latitude=low.substation.latitude, longitude=low.substation.longitude)
                            circuit.add_bus(high_bus)
                            logger.add_info('Created a distinct high-voltage line terminal', device=line.name)
                        else:
                            pass
                        rating: float = max(0.0, line.rate) if math.isfinite(line.rate) else 0.0
                        add_inferred_transformer(circuit, high_bus, low, rating, logger)
                        if line.bus_from is low:
                            line.bus_from = high_bus
                        else:
                            line.bus_to = high_bus
                        logger.add_warning('Inserted transformer at mismatched line endpoint', device=line.name,
                                           value=f'{high.Vnom:g}/{low.Vnom:g} kV')
                    else:
                        pass
        else:
            pass
    for line in circuit.get_dc_lines():
        if (line.bus_from is not None and line.bus_to is not None and (include_inactive or line.active)
                and (not line.bus_from.is_dc or not line.bus_to.is_dc)):
            logger.add_error('DC line is connected to an AC bus', device=line.name)
        else:
            pass
        if (line.bus_from is not None and line.bus_to is not None and (include_inactive or line.active)
                and math.isfinite(line.bus_from.Vnom) and math.isfinite(line.bus_to.Vnom)
                and line.bus_from.Vnom > 0.0 and line.bus_to.Vnom > 0.0
                and not math.isclose(line.bus_from.Vnom, line.bus_to.Vnom, rel_tol=1e-6)):
            logger.add_error('DC voltage mismatch requires a DC converter; no AC transformer was inserted', device=line.name)
        else:
            pass
    repair_generator_ratings(circuit, logger)


def matching_site_bus(circuit: MultiCircuit, site: Substation, voltage: float, logger: Logger) -> Bus | None:
    """Find or create one AC bus at the specified station and voltage.

    :param circuit: Current circuit.
    :param site: Station receiving the additional voltage level.
    :param voltage: Required voltage in kV.
    :param logger: Repair log.
    :return: Unique compatible bus, or None for an ambiguous match.
    """
    matches: list[Bus] = [bus for bus in circuit.buses if bus.substation is site and not bus.is_dc
                          and not bus.internal and math.isclose(bus.Vnom, voltage, rel_tol=1e-6)]
    if len(matches) == 1:
        return matches[0]
    elif len(matches) > 1:
        logger.add_error('Multiple buses match the required transformer voltage', device=site.name, value=voltage)
        return None
    else:
        levels: list[VoltageLevel] = [level for level in circuit.voltage_levels
                                      if level.substation is site and math.isclose(level.Vnom, voltage, rel_tol=1e-6)]
        if len(levels) > 1:
            logger.add_error('Multiple voltage levels match the required transformer voltage', device=site.name, value=voltage)
            return None
        elif levels:
            level: VoltageLevel = levels[0]
        else:
            level = VoltageLevel(name=f'{site.name} {voltage:g} kV', Vnom=voltage, substation=site)
            circuit.add_voltage_level(level)
            logger.add_info('Created voltage level for transformer', device=site.name, value=voltage)
        bus: Bus = Bus(name=f'{site.name} {voltage:g} kV', Vnom=voltage, substation=site,
                       voltage_level=level, latitude=site.latitude, longitude=site.longitude)
        circuit.add_bus(bus)
        logger.add_info('Created bus for transformer', device=bus.name, value=voltage)
        return bus


def add_inferred_transformer(circuit: MultiCircuit, high: Bus, low: Bus, rating: float, logger: Logger) -> None:
    """Add an inactive transformer unless these buses already have one.

    :param circuit: Current circuit.
    :param high: Higher-voltage bus.
    :param low: Lower-voltage bus.
    :param rating: Suggested nominal rating in MVA, or zero if unknown.
    :param logger: Repair log.
    :return: None.
    """
    exists: bool = False
    for transformer in circuit.get_transformers2w():
        if ((transformer.bus_from is high and transformer.bus_to is low)
                or (transformer.bus_from is low and transformer.bus_to is high)):
            exists = True
        else:
            pass
    for transformer in circuit.get_transformers3w():
        if high in (transformer.bus1, transformer.bus2, transformer.bus3) and low in (transformer.bus1, transformer.bus2, transformer.bus3):
            exists = True
        else:
            pass
    if not exists:
        transformer = Transformer2W(name=f'Inferred {high.Vnom:g}/{low.Vnom:g} kV transformer',
                                    bus_from=high, bus_to=low, HV=high.Vnom, LV=low.Vnom,
                                    nominal_power=rating, rate=rating, design_rate=rating,
                                    r=0.0, x=0.0, g=0.0, b=0.0, active=False)
        transformer.comment = 'Inferred island/voltage repair; electrical parameters require review.'
        candidates = [item for item in circuit.transformer_types
                      if math.isclose(item.HV, high.Vnom, rel_tol=0.001, abs_tol=0.001)
                      and math.isclose(item.LV, low.Vnom, rel_tol=0.001, abs_tol=0.001)
                      and math.isfinite(item.Sn) and item.Sn > 0.0 and math.isfinite(item.Vsc) and item.Vsc > 0.0]
        if len(candidates) == 1:
            try:
                transformer.apply_template(candidates[0], Sbase=circuit.Sbase, logger=logger)
                transformer.design_rate = transformer.rate
                logger.add_info('Applied matching transformer catalogue template', device=transformer.name,
                                value=candidates[0].name)
            except Exception as error:
                transformer = Transformer2W(name=f'Inferred {high.Vnom:g}/{low.Vnom:g} kV transformer',
                                            bus_from=high, bus_to=low, HV=high.Vnom, LV=low.Vnom,
                                            nominal_power=rating, rate=rating, design_rate=rating,
                                            r=0.0, x=0.0, g=0.0, b=0.0, active=False)
                transformer.comment = 'Inferred island/voltage repair; electrical parameters require review.'
                logger.add_warning('Transformer template could not be applied', value=str(error))
        elif len(candidates) > 1:
            logger.add_warning('Multiple transformer templates match; parameters remain unspecified',
                               device=transformer.name, value=len(candidates))
        else:
            logger.add_warning('No transformer catalogue template matches; parameters remain unspecified',
                               device=transformer.name)
        circuit.add_transformer2w(transformer)
        logger.add_warning('Created inactive transformer; electrical parameters require review', device=transformer.name, value=rating)
    else:
        pass


def repair_generator_ratings(circuit: MultiCircuit, logger: Logger) -> None:
    """Give generator nameplate capacity precedence over direct feeder ratings.

    Lines are sized at least to the sum of known generator nameplates at each
    terminal, including generators connected through station transformers.
    Snapshot setpoints outside explicit bounds are corrected; profiles remain.

    :param circuit: Circuit to repair.
    :param logger: Repair log.
    :return: None.
    """
    station_components: nx.utils.UnionFind = nx.utils.UnionFind()
    for bus in circuit.buses:
        station_components[bus.idtag]
    for transformer in circuit.get_transformers2w():
        first: Bus | None = transformer.bus_from
        second: Bus | None = transformer.bus_to
        if first is not None and second is not None and first.substation is not None and first.substation is second.substation:
            station_components.union(first.idtag, second.idtag)
        else:
            pass
    for transformer in circuit.get_transformers3w():
        for first, second in ((transformer.bus1, transformer.bus2), (transformer.bus2, transformer.bus3)):
            if first is not None and second is not None and first.substation is not None and first.substation is second.substation:
                station_components.union(first.idtag, second.idtag)
            else:
                pass
    capacity: dict[str, float] = dict()
    for generator in circuit.get_generators():
        if generator.bus is not None:
            # VeraGrid uses 9999 as the unspecified generator-rating default.
            known_snom: bool = math.isfinite(generator.Snom) and generator.Snom > 0.0 and generator.Snom != 9999.0
            known_pmax: bool = math.isfinite(generator.Pmax) and generator.Pmax > 0.0 and generator.Pmax != 9999.0
            if known_snom:
                nominal: float = generator.Snom
                if known_pmax and generator.Pmax > nominal:
                    if math.isfinite(generator.Pmin) and generator.Pmin <= nominal:
                        previous_max: float = generator.Pmax
                        generator.Pmax = nominal
                        logger.add_warning('Reduced generator Pmax to its nameplate power', device=generator.name,
                                           value=f'{previous_max:g} → {nominal:g} MW')
                    else:
                        logger.add_error('Generator Pmin exceeds its nameplate power; limits were not changed',
                                         device=generator.name)
                else:
                    pass
            elif known_pmax:
                nominal = generator.Pmax
                logger.add_warning('Generator Pmax used as a minimum MVA rating because Snom is unknown', device=generator.name)
            else:
                nominal = 0.0
                logger.add_warning('Generator nominal power is unknown', device=generator.name)
            key: str = station_components[generator.bus.idtag]
            capacity[key] = capacity.get(key, 0.0) + nominal
            upper_limit: float | None = generator.Pmax if known_pmax else nominal if known_snom else None
            if (math.isfinite(generator.Pmin) and upper_limit is not None
                    and generator.Pmin <= upper_limit):
                previous: float = generator.P
                initial: float = previous if math.isfinite(previous) else 0.0
                corrected: float = max(generator.Pmin, min(initial, upper_limit))
                if not math.isfinite(previous) or corrected != previous:
                    generator.P = corrected
                    logger.add_warning('Clamped generator snapshot power to its available limits', device=generator.name,
                                       value=f'{previous:g} → {generator.P:g} MW')
                else:
                    pass
            else:
                logger.add_warning('Generator setpoint limits are missing or inconsistent', device=generator.name)
        else:
            logger.add_warning('Generator has no bus', device=generator.name)
    for group in (circuit.get_lines(), circuit.get_dc_lines(), circuit.get_hvdc()):
        for line in group:
            required: float = max(capacity.get(station_components[line.bus_from.idtag], 0.0) if line.bus_from is not None else 0.0,
                                  capacity.get(station_components[line.bus_to.idtag], 0.0) if line.bus_to is not None else 0.0)
            if required > 0.0:
                if not math.isfinite(line.rate) or line.rate < required:
                    previous = line.rate
                    line.rate = required
                    logger.add_warning('Raised line rating to generator nameplate capacity', device=line.name,
                                       value=f'{previous:g} → {required:g} MVA')
                else:
                    pass
                if not math.isfinite(line.design_rate) or line.design_rate < required:
                    previous_design: float = line.design_rate
                    line.design_rate = required
                    logger.add_info('Raised line design rating', device=line.name,
                                    value=f'{previous_design:g} → {required:g} MVA')
                else:
                    pass
            else:
                pass
    # Size inferred transformers from the larger aggregate line throughput at
    # either terminal, following the open-data network construction method.
    line_throughput: dict[str, float] = dict()
    for group in (circuit.get_lines(), circuit.get_dc_lines()):
        for line in group:
            if math.isfinite(line.rate) and line.rate > 0.0:
                for bus in (line.bus_from, line.bus_to):
                    if bus is not None:
                        line_throughput[bus.idtag] = line_throughput.get(bus.idtag, 0.0) + line.rate
                    else:
                        pass
            else:
                pass
    for transformer in circuit.get_transformers2w():
        if (transformer.bus_from is not None and transformer.bus_to is not None
                and (transformer.comment.startswith('Inferred ') or transformer.rate <= 0.0)):
            required = max(line_throughput.get(transformer.bus_from.idtag, 0.0),
                           line_throughput.get(transformer.bus_to.idtag, 0.0),
                           capacity.get(station_components[transformer.bus_from.idtag], 0.0),
                           capacity.get(station_components[transformer.bus_to.idtag], 0.0))
            if required > 0.0:
                if not math.isfinite(transformer.rate) or transformer.rate < required:
                    previous = transformer.rate
                    transformer.rate = required
                    logger.add_warning('Sized inferred transformer from connected line ratings', device=transformer.name,
                                       value=f'{previous:g} → {required:g} MVA')
                else:
                    pass
                if not math.isfinite(transformer.design_rate) or transformer.design_rate < required:
                    previous_design = transformer.design_rate
                    transformer.design_rate = required
                    logger.add_info('Updated transformer design rating', device=transformer.name,
                                    value=f'{previous_design:g} → {transformer.design_rate:g} MVA')
                else:
                    pass
                if not math.isfinite(transformer.Sn) or transformer.Sn < required:
                    previous_nominal: float = transformer.Sn
                    transformer.Sn = required
                    logger.add_info('Updated transformer nominal power', device=transformer.name,
                                    value=f'{previous_nominal:g} → {transformer.Sn:g} MVA')
                else:
                    pass
            else:
                pass
        else:
            pass


def add_island_connection(circuit: MultiCircuit, connection: IslandConnection,
                          template: OverheadLineType | SequenceLineType | UndergroundLineType | None,
                          logger: Logger) -> Line | DcLine | None:
    """Add one inactive connection, including a transformer when required.

    :param circuit: Circuit to update.
    :param connection: Geographic connection to create.
    :param template: Optional line or cable template.
    :param logger: Receives created devices and skipped cases.
    :return: Added line, or None if the candidate could not be created.
    """
    first: Bus = connection.first.bus
    second: Bus = connection.second.bus
    voltage: float = max(first.Vnom, second.Vnom)
    different: bool = not math.isclose(first.Vnom, second.Vnom, rel_tol=1e-6)
    if (different and not first.is_dc and not second.is_dc and first.substation is not None
            and first.substation is second.substation):
        high: Bus = first if first.Vnom > second.Vnom else second
        low: Bus = second if high is first else first
        add_inferred_transformer(circuit, high, low, 0.0, logger)
        logger.add_info('Connected voltage levels within the same substation', device=first.substation.name)
        return None
    elif template is not None and not math.isclose(template.Vnom, voltage, rel_tol=0.001, abs_tol=0.001):
        logger.add_error('Selected line template does not match the connection voltage',
                         device=f'{first.name} — {second.name}', value=voltage, expected_value=template.Vnom)
        return None
    elif isinstance(template, OverheadLineType) and not template.is_computed():
        logger.add_error('Selected overhead line template has no computed data', device=template.name)
        return None
    elif isinstance(template, UndergroundLineType) and template.has_physical_data() and not template.is_computed():
        logger.add_error('Selected cable template has no computed data', device=template.name)
        return None
    elif first.is_dc != second.is_dc:
        logger.add_error('An AC/DC connection requires a converter', device=f'{first.name} — {second.name}')
        return None
    elif first.is_dc and template is not None and not isinstance(template, UndergroundLineType):
        logger.add_error('A DC connection requires an underground cable template', device=f'{first.name} — {second.name}')
        return None
    elif different and (first.is_dc or second.is_dc):
        logger.add_error('DC voltage conversion requires a DC converter', device=f'{first.name} — {second.name}')
        return None
    elif different and (first.substation is None or second.substation is None):
        logger.add_error('A voltage-changing connection requires substations at both ends', device=f'{first.name} — {second.name}')
        return None
    else:
        pass
    # Use a temporary high-voltage terminal to validate the template before
    # creating any bus or transformer in the live circuit.
    low: Bus | None = first if different and first.Vnom < second.Vnom else second if different else None
    temporary: Bus | None = Bus(Vnom=voltage) if low is not None else None
    bus_from: Bus = temporary if low is first else first
    bus_to: Bus = temporary if low is second else second
    if first.is_dc:
        line: Line | DcLine = DcLine(bus_from=bus_from, bus_to=bus_to,
                                     name=f'Inferred connection {first.name} — {second.name}',
                                     r=0.0, rate=0.0, design_rate=0.0,
                                     length=connection.distance_km, active=False)
    else:
        line = Line(bus_from=bus_from, bus_to=bus_to,
                    name=f'Inferred connection {first.name} — {second.name}',
                    r=0.0, x=0.0, b=0.0, rate=0.0, design_rate=0.0,
                    length=connection.distance_km, active=False)
    line.comment = 'Inferred geographic island connection; electrical parameters and route require review.'
    if template is not None:
        previous_errors: int = logger.error_count()
        if isinstance(line, DcLine) and isinstance(template, UndergroundLineType):
            line.apply_template(template, Sbase=circuit.Sbase, logger=logger)
        elif isinstance(line, Line):
            line.apply_template(template, Sbase=circuit.Sbase, freq=circuit.fBase, logger=logger)
        else:
            pass
        if logger.error_count() > previous_errors or line.template is not template:
            logger.add_error('Could not apply selected template; connection skipped', device=line.name)
            return None
        else:
            line.design_rate = line.rate
    else:
        logger.add_warning('Connection has no electrical template', device=line.name)
    if low is not None:
        high_bus: Bus | None = matching_site_bus(circuit, low.substation, voltage, logger)
        if high_bus is None:
            return None
        elif low is first:
            line.bus_from = high_bus
        else:
            line.bus_to = high_bus
        add_inferred_transformer(circuit, high_bus, low, line.rate, logger)
    else:
        pass
    for point in (connection.first, connection.second):
        line.locations.add_location(lat=point.latitude, long=point.longitude)
    if isinstance(line, DcLine):
        circuit.add_dc_line(line)
    else:
        circuit.add_line(line, logger=logger)
    logger.add_warning('Added inactive inferred island connection', device=line.name,
                       value=f'{connection.distance_km:.3f} km')
    return line


def add_island_connections(circuit: MultiCircuit, connections: list[IslandConnection],
                           template: OverheadLineType | SequenceLineType | UndergroundLineType | None,
                           logger: Logger) -> list[Line | DcLine]:
    """Create the proposed lines and necessary inactive transformers.

    :param circuit: Circuit to update.
    :param connections: Distance-ordered island connections.
    :param template: Optional selected line or cable catalogue entry.
    :param logger: Receives created devices and skipped cases.
    :return: Newly added AC and DC lines.
    """
    added: list[Line | DcLine] = list()
    for connection in connections:
        try:
            line: Line | DcLine | None = add_island_connection(circuit, connection, template, logger)
        except Exception as error:
            line = None
            logger.add_error('Could not create island connection',
                             device=f'{connection.first.bus.name} — {connection.second.bus.name}', value=str(error))
        if line is not None:
            added.append(line)
        else:
            pass
    try:
        repair_generator_ratings(circuit, logger)
    except Exception as error:
        logger.add_error('Could not finish generator and line rating repairs', value=str(error))
    return added


def prune_small_islands(
    circuit: MultiCircuit,
    min_island_buses: int,
    include_inactive: bool,
    include_controllable_links: bool,
    logger: Logger,
) -> int:
    """Remove remaining small disconnected islands while preserving compact systems.

    Always preserves the largest connected component so small standalone circuits are never emptied.

    :param circuit: Circuit to clean.
    :param min_island_buses: Minimum number of eligible buses required to keep a component.
    :param include_inactive: Include inactive equipment in topology.
    :param include_controllable_links: Include HVDC and VSC links as connections.
    :param logger: Receives removal summary.
    :return: Number of removed buses.
    """
    if min_island_buses <= 1 or len(circuit.buses) == 0:
        return 0
    else:
        pass

    components: nx.utils.UnionFind = active_topology(circuit, include_inactive, include_controllable_links)
    grouped: dict[str, list[Bus]] = dict()
    for bus in circuit.buses:
        if include_inactive or bus.active:
            root: str = components[bus.idtag]
            if root not in grouped:
                grouped[root] = list()
            else:
                pass
            grouped[root].append(bus)
        else:
            pass

    if len(grouped) <= 1:
        return 0
    else:
        pass

    largest_root: str = ""
    largest_size: int = -1
    for root, comp_buses in grouped.items():
        if len(comp_buses) > largest_size:
            largest_size = len(comp_buses)
            largest_root = root
        else:
            pass

    buses_to_remove: list[Bus] = list()
    removed_islands: int = 0
    for root, comp_buses in grouped.items():
        if root != largest_root and len(comp_buses) < min_island_buses:
            buses_to_remove.extend(comp_buses)
            removed_islands += 1
        else:
            pass

    if not buses_to_remove:
        return 0
    else:
        pass

    candidate_levels: set[VoltageLevel] = {bus.voltage_level for bus in buses_to_remove if bus.voltage_level is not None}
    candidate_substations: set[Substation] = {bus.substation for bus in buses_to_remove if bus.substation is not None}
    circuit.delete_buses(buses_to_remove, delete_associated=True)

    used_levels: set[VoltageLevel] = {bus.voltage_level for bus in circuit.buses if bus.voltage_level is not None}
    removed_levels: int = 0
    for level in candidate_levels:
        if level not in used_levels:
            if level.substation is not None:
                candidate_substations.add(level.substation)
            else:
                pass
            circuit.delete_voltage_level(level)
            removed_levels += 1
        else:
            pass

    used_substations: set[Substation] = (
        {bus.substation for bus in circuit.buses if bus.substation is not None}
        | {level.substation for level in circuit.voltage_levels if level.substation is not None}
    )
    removed_substations: int = 0
    for substation in candidate_substations:
        if substation not in used_substations:
            circuit.delete_substation(substation)
            removed_substations += 1
        else:
            pass

    logger.add_info(
        'Removed small disconnected islands',
        value=f'{removed_islands} islands; {len(buses_to_remove)} buses; {removed_levels} voltage levels; {removed_substations} substations',
    )
    return len(buses_to_remove)


def connect_circuit_islands(
    circuit: MultiCircuit,
    diagram: MapDiagram | None,
    maximum: float,
    include_inactive: bool,
    include_links: bool,
    template: OverheadLineType | SequenceLineType | UndergroundLineType | None,
    logger: Logger,
    remove_small_islands: bool = False,
    min_island_buses: int = 10,
    keep_compact_islands_independent: bool = False,
) -> list[Line | DcLine]:
    """Repair snapshot data and connect nearby geographic islands in a circuit.

    :param circuit: Target circuit.
    :param diagram: Optional map diagram providing substation coordinates.
    :param maximum: Maximum connection distance in kilometres.
    :param include_inactive: Include inactive equipment in topology.
    :param include_links: Treat controllable links as connections.
    :param template: Optional line catalogue entry.
    :param logger: Receives repairs and warnings.
    :param remove_small_islands: Remove remaining small disconnected islands after merging.
    :param min_island_buses: Minimum number of buses required to keep a disconnected island.
    :param keep_compact_islands_independent: Do not merge two components that both have at least ``min_island_buses`` buses.
    :return: Newly added AC and DC lines.
    """
    added: list[Line | DcLine] = list()
    repair_snapshot(circuit, include_inactive, logger)
    positions: list[BusPosition] = list()
    for bus in circuit.buses:
        if not bus.internal:
            location: MapLocation | None = None
            if diagram is not None:
                if bus.substation is not None:
                    location = diagram.query_point(bus.substation)
                else:
                    location = diagram.query_point(bus)
            else:
                pass
            if isinstance(location, MapLocation) and (location.latitude != 0.0 or location.longitude != 0.0):
                positions.append(BusPosition(bus, location.latitude, location.longitude))
            elif (bus.substation is not None
                  and math.isfinite(bus.substation.latitude) and math.isfinite(bus.substation.longitude)
                  and (bus.substation.latitude != 0.0 or bus.substation.longitude != 0.0)):
                positions.append(BusPosition(bus, bus.substation.latitude, bus.substation.longitude))
            elif (math.isfinite(bus.latitude) and math.isfinite(bus.longitude)
                  and (bus.latitude != 0.0 or bus.longitude != 0.0)):
                positions.append(BusPosition(bus, bus.latitude, bus.longitude))
            else:
                logger.add_warning('Bus has no mapped geographic position', device=bus.name)
        else:
            pass
    connections: list[IslandConnection] = find_island_connections(
        circuit,
        positions,
        maximum,
        include_inactive,
        logger,
        template,
        include_controllable_links=include_links,
        keep_compact_islands_independent=keep_compact_islands_independent,
        min_island_buses=min_island_buses,
    )
    added = add_island_connections(circuit, connections, template, logger)
    if remove_small_islands:
        prune_small_islands(circuit, min_island_buses, include_inactive, include_links, logger)
    else:
        pass
    actual: dict[str, str] = active_topology(circuit, include_inactive, include_links)
    remaining: int = len({actual[bus.idtag] for bus in circuit.buses if include_inactive or bus.active})
    logger.add_info('Components after creating connections', value=remaining)
    logger.add_warning('New lines and transformers are inactive and need electrical review')
    return added
