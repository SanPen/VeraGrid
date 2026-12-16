# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Turn extracted OpenInfraMap features into a reviewable map circuit."""

import json
import math
import uuid
from enum import Enum
from typing import Any
from scipy.spatial import cKDTree

from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_infrastructure import PowerFeature, PowerLayer
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Branches.hvdc_line import HvdcLine
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Branches.transformer import Transformer2W
from VeraGridEngine.Devices.Branches.transformer3w import Transformer3W
from VeraGridEngine.Devices.Associations.technology import Technology
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Devices.Injections.controllable_shunt import ControllableShunt
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.Substation.voltage_level import VoltageLevel
from VeraGridEngine.Utils.GeographicalMethods.haversine_distance import haversine_distance
from VeraGridEngine.enumerations import SwitchGraphicType


class ConnectionAggressiveness(Enum):
    """Policies for inferring connections between imported line endpoints."""

    SameOsmLine = 1
    Conservative = 2
    Nearest = 3


def osm_import_id(kind: str, identity: str) -> str:
    """Create a stable VeraGrid ID for an identifiable OSM-derived object.

    :param kind: Imported object category.
    :param identity: Source identity within that category.
    :return: Deterministic UUID without dashes.
    """
    return uuid.uuid5(uuid.NAMESPACE_URL, f'veragrid:openinframap:{kind}:{identity}').hex


def feature_code(feature: PowerFeature) -> str:
    """Return the source OSM ID when the vector tile provides one.

    :param feature: Extracted power feature.
    :return: OSM ID as a string, or an empty string if unavailable.
    """
    osm_id: Any = feature.properties.get('osm_id', None)
    if isinstance(osm_id, (int, str)) and not isinstance(osm_id, bool):
        return str(osm_id)
    else:
        return ''


def feature_number(feature: PowerFeature, field: str) -> float:
    """Read a nonnegative numeric OpenInfraMap attribute without guessing units.

    :param feature: Extracted feature.
    :param field: Vector-tile attribute name.
    :return: Finite positive value, or zero when unavailable.
    """
    value: Any = feature.properties.get(field, None)
    if isinstance(value, (int, float, str)) and not isinstance(value, bool):
        try:
            number: float = float(value)
            if math.isfinite(number) and number > 0.0:
                return number
            else:
                return 0.0
        except ValueError:
            return 0.0
    else:
        return 0.0


def feature_position(feature: PowerFeature) -> tuple[float, float] | None:
    """Find a representative point for a point or polygon feature.

    :param feature: Extracted plant, generator or substation.
    :return: Longitude and latitude, or None for unsupported geometry.
    """
    coordinates: list[Any] = feature.coordinates
    if feature.geometry_type == 'Point' and len(coordinates) == 2:
        return float(coordinates[0]), float(coordinates[1])
    elif feature.geometry_type == 'Polygon' and len(coordinates) > 0 and len(coordinates[0]) > 0:
        ring: list[list[float]] = coordinates[0]
        return (sum(point[0] for point in ring) / len(ring), sum(point[1] for point in ring) / len(ring))
    elif feature.geometry_type == 'MultiPolygon' and len(coordinates) > 0 and len(coordinates[0]) > 0 and len(coordinates[0][0]) > 0:
        ring = coordinates[0][0]
        return (sum(point[0] for point in ring) / len(ring), sum(point[1] for point in ring) / len(ring))
    else:
        return None


def ring_contains(point: tuple[float, float], ring: list[list[float]]) -> bool:
    """Test whether a longitude/latitude point lies in a polygon ring.

    :param point: Longitude and latitude.
    :param ring: Closed or unclosed polygon ring.
    :return: Whether the point lies inside the ring.
    """
    inside: bool = False
    previous: int = len(ring) - 1
    for index in range(len(ring)):
        x1: float = ring[previous][0]
        y1: float = ring[previous][1]
        x2: float = ring[index][0]
        y2: float = ring[index][1]
        if (y1 > point[1]) != (y2 > point[1]) and point[0] < (x2 - x1) * (point[1] - y1) / (y2 - y1) + x1:
            inside = not inside
        else:
            pass
        previous = index
    return inside


def feature_contains(feature: PowerFeature, point: tuple[float, float]) -> bool:
    """Test a point against a substation polygon, including its holes.

    :param feature: Substation polygon feature.
    :param point: Longitude and latitude.
    :return: Whether the point is inside the feature.
    """
    polygons: list[Any]
    if feature.geometry_type == 'Polygon':
        polygons = list((feature.coordinates,))
    elif feature.geometry_type == 'MultiPolygon':
        polygons = feature.coordinates
    else:
        polygons = list()
    for polygon in polygons:
        if len(polygon) > 0 and ring_contains(point, polygon[0]):
            in_hole: bool = False
            for ring in polygon[1:]:
                if ring_contains(point, ring):
                    in_hole = True
                else:
                    pass
            if not in_hole:
                return True
            else:
                pass
        else:
            pass
    return False


def select_line_points(points: list[list[float]], skip_percent: float) -> list[list[float]]:
    """Keep line endpoints and evenly sample intermediate geographic points.

    :param points: Original longitude/latitude line coordinates.
    :param skip_percent: Percentage of intermediate points to omit, from 0 to 100.
    :return: Ordered coordinates including both original endpoints.
    """
    intermediate_count: int = len(points) - 2
    keep_count: int = int(round(intermediate_count * (1.0 - skip_percent / 100.0)))
    selected: list[list[float]] = list((points[0],))
    for index in range(keep_count):
        selected.append(points[(index + 1) * (intermediate_count + 1) // (keep_count + 1)])
    selected.append(points[-1])
    return selected


def earth_unit_point(longitude: float, latitude: float) -> tuple[float, float, float]:
    """Convert longitude and latitude to a point on a unit sphere.

    :param longitude: Longitude in degrees.
    :param latitude: Latitude in degrees.
    :return: Unit-sphere Cartesian coordinates.
    """
    lon: float = math.radians(longitude)
    lat: float = math.radians(latitude)
    return math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)


def connection_distance(candidate: tuple[float, Substation]) -> float:
    """Return a candidate's geographic distance for ordering.

    :param candidate: Distance in metres and candidate site.
    :return: Distance in metres.
    """
    return candidate[0]


class PowerCircuitBuilder:
    """Construct a new circuit and map without altering an existing project."""

    __slots__ = ('circuit', 'diagram', 'logger', 'sites', 'site_features', 'plant_features', 'station_points', 'buses', 'endpoints',
                 'site_keys', 'line_keys', 'line_sources', 'transformer_keys', 'equipment_keys', 'technologies',
                 'waypoint_skip_percent', 'endpoint_snap_m', 'station_tree', 'station_tree_sites',
                 'site_voltages', 'source_endpoints', 'connection_aggressiveness', 'endpoint_cells')

    def __init__(self, name: str, waypoint_skip_percent: float, endpoint_snap_m: float,
                 connection_aggressiveness: ConnectionAggressiveness) -> None:
        """Initialize the empty circuit, geographic diagram and import state.

        :param name: Imported circuit name.
        :param waypoint_skip_percent: Percentage of intermediate line points to omit.
        :param endpoint_snap_m: Maximum distance for conservative endpoint matching in metres.
        :param connection_aggressiveness: Policy for inferred connections.
        :return: None.
        """
        self.circuit: MultiCircuit = MultiCircuit(name=name)
        self.diagram: MapDiagram = MapDiagram(name='OpenInfraMap', tile_source='OpenFreeMap Colour',
                                              min_branch_width=0.01, max_branch_width=0.02,
                                              min_bus_width=0.1, max_bus_width=0.2, arrow_size=0.015)
        self.circuit.add_diagram(self.diagram)
        self.logger: Logger = Logger()
        self.sites: list[Substation] = list()
        self.site_features: list[tuple[PowerFeature, Substation]] = list()
        self.plant_features: list[tuple[PowerFeature, Substation]] = list()
        self.station_points: dict[tuple[float, float], list[Substation]] = dict()
        self.buses: dict[tuple[str, float, bool], Bus] = dict()
        self.endpoints: dict[tuple[float, float], Substation] = dict()
        self.site_keys: dict[tuple[str, str], Substation] = dict()
        self.line_keys: set[tuple[str, tuple[tuple[float, float], ...]]] = set()
        self.line_sources: set[str] = set()
        self.transformer_keys: set[str] = set()
        self.equipment_keys: set[tuple[PowerLayer, str]] = set()
        self.technologies: dict[str, Technology] = dict()
        self.waypoint_skip_percent: float = waypoint_skip_percent
        self.endpoint_snap_m: float = endpoint_snap_m
        self.connection_aggressiveness: ConnectionAggressiveness = connection_aggressiveness
        self.station_tree: cKDTree | None = None
        self.station_tree_sites: list[Substation] = list()
        self.site_voltages: dict[str, set[float]] = dict()
        self.source_endpoints: dict[tuple[str, float, bool], list[tuple[tuple[float, float], Substation]]] = dict()
        self.endpoint_cells: dict[tuple[int, int, int], list[tuple[tuple[float, float], Substation, float, bool]]] = dict()

    def endpoint_cell(self, point: tuple[float, float]) -> tuple[int, int, int]:
        """Locate an endpoint in a unit-sphere spatial grid.

        :param point: Longitude and latitude.
        :return: Three-dimensional grid cell.
        """
        width: float = 2.0 * math.sin(self.endpoint_snap_m / 12742000.0)
        x, y, z = earth_unit_point(point[0], point[1])
        return math.floor(x / width), math.floor(y / width), math.floor(z / width)

    def record_line_endpoint(self, point: tuple[float, float], site: Substation,
                             code: str, voltage: float, is_dc: bool) -> None:
        """Index a resolved endpoint for subsequent line fragments.

        :param point: Original endpoint longitude and latitude.
        :param site: Resolved endpoint site.
        :param code: OSM line ID, if known.
        :param voltage: Source voltage in kV.
        :param is_dc: Whether the source line is DC.
        :return: None.
        """
        if voltage > 0.0 and self.endpoint_snap_m > 0.0:
            if code:
                self.source_endpoints.setdefault((code, voltage, is_dc), list()).append((point, site))
            else:
                pass
            if self.connection_aggressiveness == ConnectionAggressiveness.Nearest:
                self.endpoint_cells.setdefault(self.endpoint_cell(point), list()).append((point, site, voltage, is_dc))
            else:
                pass
        else:
            pass

    def add_site(self, feature: PowerFeature, category: str) -> Substation | None:
        """Create one site, preferring point representations and reusing OSM IDs.

        :param feature: Extracted site feature.
        :param category: Source category, separating plants and substations.
        :return: Site, or None if the feature has no usable geometry.
        """
        code: str = feature_code(feature)
        key: tuple[str, str] = (category, code)
        site: Substation | None = self.site_keys.get(key, None) if code else None
        position: tuple[float, float] | None = feature_position(feature)
        if site is None and position is not None:
            source_name: Any = feature.properties.get('name', None)
            name: str = source_name if isinstance(source_name, str) and source_name else f'OSM {category} {code}'
            site = Substation(name=name, code=code, longitude=position[0], latitude=position[1])
            if code:
                site.idtag = osm_import_id('site-' + category, code)
            else:
                pass
            site.comment = json.dumps(feature.properties, ensure_ascii=False)
            self.circuit.add_substation(site)
            self.diagram.set_point(site, MapLocation(longitude=position[0], latitude=position[1], api_object=site))
            self.sites.append(site)
            if code:
                self.site_keys[key] = site
            else:
                self.logger.add_warning('Site has no OSM ID; duplicate features cannot be identified', device=name)
        elif site is None:
            self.logger.add_warning('Skipped site with unsupported or empty geometry', device=code,
                                    value=feature.geometry_type)
        else:
            pass
        if site is not None and feature.layer == PowerLayer.Substation:
            self.site_features.append((feature, site))
        elif site is not None and feature.layer == PowerLayer.Plant:
            self.plant_features.append((feature, site))
        elif site is not None and feature.layer == PowerLayer.SubstationPoint and position is not None:
            position_key: tuple[float, float] = (round(position[0], 7), round(position[1], 7))
            matching_sites: list[Substation] | None = self.station_points.get(position_key, None)
            if matching_sites is None:
                self.station_points[position_key] = list((site,))
            elif site not in matching_sites:
                matching_sites.append(site)
            else:
                pass
        else:
            pass
        return site

    def get_bus(self, site: Substation, voltage: float, is_dc: bool) -> Bus:
        """Create or reuse a bus at a site for one voltage and current type.

        :param site: Geographic site.
        :param voltage: Voltage in kV, or zero when unknown.
        :param is_dc: Whether the line is explicitly tagged as DC.
        :return: Bus suitable for the imported equipment.
        """
        key: tuple[str, float, bool] = (site.idtag, voltage, is_dc)
        bus: Bus | None = self.buses.get(key, None)
        if bus is None:
            level: VoltageLevel = VoltageLevel(name=f'{site.name} {voltage:g} kV', Vnom=voltage, substation=site)
            level.idtag = osm_import_id('voltage-level', f'{site.idtag}:{voltage!r}:{is_dc}')
            self.circuit.add_voltage_level(level)
            self.diagram.set_point(level, MapLocation(api_object=level))
            bus = Bus(name=level.name, Vnom=voltage, substation=site, voltage_level=level,
                      longitude=site.longitude, latitude=site.latitude, is_dc=is_dc)
            bus.idtag = osm_import_id('bus', level.idtag)
            self.circuit.add_bus(bus)
            self.buses[key] = bus
            if voltage > 0.0 and not is_dc:
                self.site_voltages.setdefault(site.idtag, set()).add(voltage)
            else:
                pass
        else:
            pass
        return bus

    def build_station_index(self) -> None:
        """Index mapped substation points for bounded geographic searches.

        :return: None.
        """
        coordinates: list[tuple[float, float, float]] = list()
        for sites in self.station_points.values():
            for site in sites:
                self.station_tree_sites.append(site)
                coordinates.append(earth_unit_point(site.longitude, site.latitude))
        if coordinates:
            self.station_tree = cKDTree(coordinates)
        else:
            pass

    def endpoint_site(self, point: tuple[float, float], line_code: str = '',
                      voltage: float = 0.0, is_dc: bool = False, avoid: Substation | None = None) -> Substation:
        """Resolve a line endpoint to a unique footprint, point or synthetic site.

        :param point: Longitude and latitude of the line endpoint.
        :param line_code: OSM line ID, if this is a line endpoint.
        :param voltage: Known line voltage in kV.
        :param is_dc: Whether the source line is DC.
        :param avoid: Site already used at the other end, excluded from inferred matches.
        :return: Matching substation, or a synthetic endpoint site.
        """
        key: tuple[float, float] = (round(point[0], 7), round(point[1], 7))
        matches: list[Substation] = list()
        for feature, site in self.site_features:
            if feature_contains(feature, point) and site not in matches:
                matches.append(site)
            else:
                pass
        if not matches:
            matching_points: list[Substation] | None = self.station_points.get(key, None)
            if matching_points is not None:
                matches = matching_points
            else:
                pass
        else:
            pass
        if not matches and voltage > 0.0 and self.endpoint_snap_m > 0.0:
            distances: dict[str, tuple[float, Substation]] = dict()
            # Proximity alone is not enough when two stations could own this end.
            if (self.station_tree is not None and not is_dc
                    and self.connection_aggressiveness != ConnectionAggressiveness.SameOsmLine):
                radius: float = 2.0 * math.sin(self.endpoint_snap_m / 12742000.0)
                indices: list[int] = self.station_tree.query_ball_point(earth_unit_point(point[0], point[1]), radius)
                for index in indices:
                    candidate: Substation = self.station_tree_sites[index]
                    known: set[float] = self.site_voltages.get(candidate.idtag, set())
                    if (not known or voltage in known) and candidate not in matches and candidate is not avoid:
                        matches.append(candidate)
                        distance: float = haversine_distance(point[1], point[0], candidate.latitude,
                                                              candidate.longitude) * 1000.0
                        distances[candidate.idtag] = (distance, candidate)
                    else:
                        pass
            else:
                pass
            if self.connection_aggressiveness == ConnectionAggressiveness.Nearest:
                cell_x, cell_y, cell_z = self.endpoint_cell(point)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for dz in (-1, 0, 1):
                            for previous_point, candidate, candidate_voltage, candidate_dc in self.endpoint_cells.get(
                                    (cell_x + dx, cell_y + dy, cell_z + dz), list()):
                                if candidate_voltage == voltage and candidate_dc == is_dc and candidate is not avoid:
                                    distance = haversine_distance(point[1], point[0], previous_point[1], previous_point[0]) * 1000.0
                                    previous = distances.get(candidate.idtag, None)
                                    if distance <= self.endpoint_snap_m and (previous is None or distance < previous[0]):
                                        distances[candidate.idtag] = (distance, candidate)
                                    else:
                                        pass
                                else:
                                    pass
                ordered: list[tuple[float, Substation]] = sorted(distances.values(), key=connection_distance)
                if ordered and (len(ordered) == 1 or not math.isclose(ordered[0][0], ordered[1][0], abs_tol=0.01)):
                    matches = list((ordered[0][1],))
                    self.logger.add_warning('Connected nearest compatible line endpoint; review inferred connection',
                                            device=line_code, value=ordered[0][0])
                elif ordered:
                    matches = [item[1] for item in ordered]
                    self.logger.add_warning('Line endpoint has equally close candidates; left unassociated', device=line_code)
                else:
                    matches = list()
            elif len(matches) == 1:
                self.logger.add_warning('Connected nearby line endpoint to substation; review inferred connection',
                                        device=line_code, value=matches[0].name)
            elif len(matches) > 1:
                self.logger.add_warning('Line endpoint is near multiple substations; left unassociated', device=line_code)
            elif line_code:
                source_key: tuple[str, float, bool] = (line_code, voltage, is_dc)
                for previous_point, candidate in self.source_endpoints.get(source_key, list()):
                    if (haversine_distance(point[1], point[0], previous_point[1], previous_point[0]) * 1000.0
                            <= self.endpoint_snap_m and candidate not in matches and candidate is not avoid):
                        matches.append(candidate)
                    else:
                        pass
                if len(matches) == 1:
                    self.logger.add_warning('Connected nearby fragments of the same OSM line; review inferred connection',
                                            device=line_code)
                else:
                    pass
            else:
                pass
        else:
            pass
        if len(matches) == 1:
            return matches[0]
        else:
            site: Substation | None = self.endpoints.get(key, None)
            if site is None:
                site = Substation(name='OSM line endpoint', longitude=point[0], latitude=point[1])
                site.idtag = osm_import_id('endpoint', f'{key[0]:.7f}:{key[1]:.7f}')
                site.comment = 'Synthetic geographic endpoint; electrical connectivity requires verification.'
                self.circuit.add_substation(site)
                self.diagram.set_point(site, MapLocation(longitude=point[0], latitude=point[1], api_object=site))
                self.sites.append(site)
                self.endpoints[key] = site
                if len(matches) > 1:
                    self.logger.add_warning('Endpoint lies inside multiple substations; left unassociated', device=site.idtag)
                else:
                    pass
            else:
                pass
            return site

    def add_line(self, feature: PowerFeature, points: list[list[float]]) -> None:
        """Create one line fragment and retain its ordered geographic points.

        :param feature: Source line feature.
        :param points: Longitude/latitude coordinates of one line fragment.
        :return: None.
        """
        if len(points) < 2:
            self.logger.add_warning('Skipped line with fewer than two points', device=feature_code(feature))
            return
        else:
            pass
        code: str = feature_code(feature)
        signature: tuple[tuple[float, float], ...] = tuple((round(point[0], 7), round(point[1], 7)) for point in points)
        reverse_signature: tuple[tuple[float, float], ...] = tuple(reversed(signature))
        if code and ((code, signature) in self.line_keys or (code, reverse_signature) in self.line_keys):
            return
        else:
            pass
        if code:
            self.line_keys.add((code, signature))
            if code in self.line_sources:
                self.logger.add_warning('Line has multiple tile fragments; overlaps and connections need review', device=code)
            else:
                self.line_sources.add(code)
        else:
            self.logger.add_warning('Line has no OSM ID; duplicates cannot be identified')
        voltage: float = feature_number(feature, 'voltage')
        frequency: Any = feature.properties.get('frequency', None)
        is_dc: bool = False
        if isinstance(frequency, (int, float, str)) and not isinstance(frequency, bool):
            try:
                is_dc = float(frequency) == 0.0
            except ValueError:
                pass
        else:
            pass
        first_point: tuple[float, float] = (points[0][0], points[0][1])
        last_point: tuple[float, float] = (points[-1][0], points[-1][1])
        first: Substation = self.endpoint_site(first_point, code, voltage, is_dc)
        last: Substation = self.endpoint_site(last_point, code, voltage, is_dc, avoid=first)
        self.record_line_endpoint(first_point, first, code, voltage, is_dc)
        self.record_line_endpoint(last_point, last, code, voltage, is_dc)
        # HvdcLine represents the converter-to-converter link; its AC terminal voltages are not in the tile.
        bus_voltage: float = 0.0 if is_dc else voltage
        bus_from: Bus = self.get_bus(first, bus_voltage, False)
        bus_to: Bus = self.get_bus(last, bus_voltage, False)
        source_name: Any = feature.properties.get('name', None)
        name: str = source_name if isinstance(source_name, str) and source_name else f'OSM line {code}'
        length: float = 0.0
        for index in range(1, len(points)):
            length += haversine_distance(points[index - 1][1], points[index - 1][0], points[index][1], points[index][0])
        line: Line | HvdcLine
        if is_dc:
            line = HvdcLine(bus_from=bus_from, bus_to=bus_to, name=name, code=code, r=0.0,
                            rate=0.0, design_rate=0.0, length=length, active=False, dc_link_voltage=voltage)
        else:
            line = Line(bus_from=bus_from, bus_to=bus_to, name=name, code=code, r=0.0, x=0.0, b=0.0,
                        rate=0.0, design_rate=0.0, length=length, active=False)
        if code:
            canonical = min(signature, reverse_signature)
            line.idtag = osm_import_id('hvdc-line' if is_dc else 'ac-line', f'{code}:{canonical!r}')
        else:
            pass
        if isinstance(line, HvdcLine):
            self.circuit.add_hvdc(line)
        else:
            self.circuit.add_line(line, logger=self.logger)
        line.comment = json.dumps(feature.properties, ensure_ascii=False)
        for point in select_line_points(points, self.waypoint_skip_percent):
            line.locations.add_location(lat=point[1], long=point[0])
        self.diagram.set_point(line, MapLocation(api_object=line))
        for location in line.locations.data:
            self.diagram.set_point(location, MapLocation(latitude=location.lat, longitude=location.long,
                                                         altitude=location.alt, api_object=location))
        if voltage == 0.0:
            self.logger.add_warning('Line voltage is unknown', device=code)
        else:
            pass

    def add_generator(self, feature: PowerFeature, site: Substation) -> None:
        """Create an inactive generation record at an imported power site.

        :param feature: Plant or generator point/area feature.
        :param site: Geographic site for the feature.
        :return: None.
        """
        # OpenInfraMap publishes output in MW, not the original OSM text units.
        output: float = feature_number(feature, 'output')
        voltage: float = feature_number(feature, 'voltage')
        bus: Bus = self.get_bus(site, voltage, False)
        feature_name: Any = feature.properties.get('name', None)
        name: str = feature_name if isinstance(feature_name, str) and feature_name else site.name
        generator: Generator = Generator(name=name, code=feature_code(feature), active=False,
                                         P=0.0, Pmin=0.0, Pmax=output, Snom=0.0, Qmin=0.0, Qmax=0.0)
        if generator.code:
            category: str = 'plant' if feature.layer in (PowerLayer.PlantPoint, PowerLayer.Plant) else 'generator'
            generator.idtag = osm_import_id('generator-' + category, generator.code)
        else:
            pass
        generator.comment = json.dumps(feature.properties, ensure_ascii=False)
        self.circuit.add_generator(bus=bus, api_obj=generator)
        # Preserve the mapped energy source separately from the machine type.
        source: Any = feature.properties.get('source', None)
        if isinstance(source, str) and source.strip():
            source_name: str = source.strip()
            technology: Technology | None = self.technologies.get(source_name, None)
            if technology is None:
                technology = Technology(name=source_name, code=source_name)
                self.circuit.add_technology(technology)
                self.technologies[source_name] = technology
            else:
                pass
            generator.associate_technology(technology)
        else:
            pass
        position: tuple[float, float] | None = feature_position(feature)
        if position is None:
            position = (site.longitude, site.latitude)
        else:
            pass
        self.diagram.set_point(generator, MapLocation(longitude=position[0], latitude=position[1],
                                                       api_object=generator))
        if output == 0.0:
            self.logger.add_warning('Generation capacity is unknown', device=generator.code)
        else:
            pass

    def generator_site(self, feature: PowerFeature) -> Substation | None:
        """Associate a point generator with a unique containing plant footprint.

        :param feature: Generator feature with geographic coordinates.
        :return: Containing plant site, or None when no unique match exists.
        """
        position: tuple[float, float] | None = feature_position(feature)
        matches: list[Substation] = list()
        if position is not None:
            for plant_feature, site in self.plant_features:
                if feature_contains(plant_feature, position) and site not in matches:
                    matches.append(site)
                else:
                    pass
        else:
            pass
        if len(matches) == 1:
            return matches[0]
        elif len(matches) > 1:
            self.logger.add_warning('Generator lies inside multiple plants; kept as a separate site',
                                    device=feature_code(feature))
            return None
        else:
            return None

    def add_transformer(self, feature: PowerFeature) -> None:
        """Add an inactive transformer with known winding voltages.

        :param feature: OpenInfraMap transformer point.
        :return: None.
        """
        code: str = feature_code(feature)
        if code and code in self.transformer_keys:
            return
        else:
            pass
        primary: float = feature_number(feature, 'voltage_primary')
        secondary: float = feature_number(feature, 'voltage_secondary')
        tertiary: float = feature_number(feature, 'voltage_tertiary')
        position: tuple[float, float] | None = feature_position(feature)
        if position is None or primary == 0.0 or secondary == 0.0 or primary == secondary:
            self.logger.add_warning('Skipped transformer with missing or equal winding voltages', device=code)
        elif tertiary > 0.0 and (tertiary == primary or tertiary == secondary):
            self.logger.add_warning('Skipped transformer with equal winding voltages', device=code)
        else:
            # A footprint match identifies the geographic site, not the actual switchyard topology.
            site: Substation = self.endpoint_site(position)
            bus_from: Bus = self.get_bus(site, primary, False)
            bus_to: Bus = self.get_bus(site, secondary, False)
            source_name: Any = feature.properties.get('name', None)
            name: str = source_name if isinstance(source_name, str) and source_name else f'OSM transformer {code}'
            transformer: Transformer2W | Transformer3W
            if tertiary > 0.0:
                bus_third: Bus = self.get_bus(site, tertiary, False)
                transformer = Transformer3W(name=name, code=code, bus1=bus_from, bus2=bus_to, bus3=bus_third,
                                            V1=primary, V2=secondary, V3=tertiary, active=False)
                # Winding states are independent of the parent transformer state.
                transformer.winding1.active = False
                transformer.winding2.active = False
                transformer.winding3.active = False
            else:
                transformer = Transformer2W(
                    bus_from=bus_from, bus_to=bus_to, name=name, code=code,
                    HV=max(primary, secondary), LV=min(primary, secondary), nominal_power=0.0,
                    r=0.0, x=0.0, g=0.0, b=0.0, rate=0.0, design_rate=0.0, active=False)
            transformer.comment = json.dumps(feature.properties, ensure_ascii=False)
            if code:
                transformer.idtag = osm_import_id('transformer', code)
            else:
                pass
            if isinstance(transformer, Transformer3W):
                self.circuit.add_transformer3w(transformer)
            else:
                self.circuit.add_transformer2w(transformer)
            if code:
                self.transformer_keys.add(code)
            else:
                self.logger.add_warning('Transformer has no OSM ID; duplicates cannot be identified')

    def add_switch(self, feature: PowerFeature) -> None:
        """Keep a mapped switch without inventing its electrical terminals.

        :param feature: OpenInfraMap switch point.
        :return: None.
        """
        code: str = feature_code(feature)
        key: tuple[PowerLayer, str] = (feature.layer, code)
        switch_type: Any = feature.properties.get('type', None)
        position: tuple[float, float] | None = feature_position(feature)
        if code and key in self.equipment_keys:
            pass
        elif position is None or switch_type not in ('disconnector', 'circuit_breaker'):
            self.logger.add_warning('Skipped switch with unknown type or location', device=code)
        else:
            source_name: Any = feature.properties.get('name', None)
            name: str = source_name if isinstance(source_name, str) and source_name else f'OSM switch {code}'
            graphic_type: SwitchGraphicType = (SwitchGraphicType.Disconnector if switch_type == 'disconnector'
                                               else SwitchGraphicType.CircuitBreaker)
            switch: Switch = Switch(name=name, code=code, active=False, r=0.0, x=0.0,
                                    rate=0.0, design_rate=0.0, graphic_type=graphic_type)
            if code:
                switch.idtag = osm_import_id('switch', code)
            else:
                pass
            switch.comment = json.dumps(feature.properties, ensure_ascii=False)
            self.circuit.add_switch(switch)
            self.diagram.set_point(switch, MapLocation(longitude=position[0], latitude=position[1], api_object=switch))
            if code:
                self.equipment_keys.add(key)
            else:
                self.logger.add_warning('Switch has no OSM ID; duplicates cannot be identified')
            self.logger.add_warning('Switch terminals and open/closed state are unknown', device=code)

    def add_compensator(self, feature: PowerFeature) -> None:
        """Import explicitly shunt-connected compensators as inactive devices.

        :param feature: OpenInfraMap compensator point.
        :return: None.
        """
        code: str = feature_code(feature)
        key: tuple[PowerLayer, str] = (feature.layer, code)
        compensator_type: Any = feature.properties.get('type', None)
        position: tuple[float, float] | None = feature_position(feature)
        if code and key in self.equipment_keys:
            pass
        elif position is None or compensator_type not in ('shunt_reactor', 'shunt_capacitor', 'static_var', 'statcom'):
            self.logger.add_warning('Skipped compensator with unsupported type or location', device=code,
                                    value=str(compensator_type))
        else:
            site: Substation = self.endpoint_site(position)
            voltage: float = feature_number(feature, 'voltage')
            bus: Bus = self.get_bus(site, voltage, False)
            source_name: Any = feature.properties.get('name', None)
            name: str = source_name if isinstance(source_name, str) and source_name else f'OSM compensator {code}'
            shunt: Shunt | ControllableShunt
            if compensator_type in ('static_var', 'statcom'):
                shunt = ControllableShunt(name=name, code=code, active=False, G=0.0, B=0.0,
                                          Gmin=0.0, Gmax=0.0, Bmin=0.0, Bmax=0.0)
            else:
                shunt = Shunt(name=name, code=code, active=False, G=0.0, B=0.0)
            shunt.comment = json.dumps(feature.properties, ensure_ascii=False)
            if code:
                shunt.idtag = osm_import_id('compensator', code)
            else:
                pass
            if isinstance(shunt, ControllableShunt):
                self.circuit.add_controllable_shunt(bus=bus, api_obj=shunt)
            else:
                self.circuit.add_shunt(bus=bus, api_obj=shunt)
            self.diagram.set_point(shunt, MapLocation(longitude=position[0], latitude=position[1], api_object=shunt))
            if code:
                self.equipment_keys.add(key)
            else:
                self.logger.add_warning('Compensator has no OSM ID; duplicates cannot be identified')
            self.logger.add_warning('Compensator parameters and connection require review', device=code)


def power_features_to_circuit(features: list[PowerFeature], name: str = 'OpenInfraMap import',
                              waypoint_skip_percent: float = 0.0,
                              endpoint_snap_m: float = 50.0,
                              connection_aggressiveness: ConnectionAggressiveness = ConnectionAggressiveness.Conservative
                              ) -> tuple[MultiCircuit, Logger]:
    """Create a circuit and map from extracted OSM power features.

    Imported electrical equipment is inactive because impedances, ratings, dispatch
    and connections are not established by the tiles. Point and polygon
    representations with the same OSM ID are deduplicated. Line fragments
    retain their geometry; overlapping fragments are reported, not merged.

    :param features: Power features returned by the extraction module.
    :param name: Name for the new circuit.
    :param waypoint_skip_percent: Percentage of intermediate line points to omit.
    :param endpoint_snap_m: Maximum inferred endpoint connection distance in metres; zero disables it.
    :param connection_aggressiveness: Policy for inferred endpoint connections.
    :return: New circuit containing a map diagram, and an import log.
    :raises ValueError: If the waypoint percentage is outside 0 to 100.
    """
    if not math.isfinite(waypoint_skip_percent) or not 0.0 <= waypoint_skip_percent <= 100.0:
        raise ValueError('Waypoint skip percentage must be between 0 and 100')
    else:
        pass
    if not math.isfinite(endpoint_snap_m) or endpoint_snap_m < 0.0:
        raise ValueError('Endpoint connection distance must be nonnegative and finite')
    else:
        pass
    builder: PowerCircuitBuilder = PowerCircuitBuilder(name, waypoint_skip_percent, endpoint_snap_m,
                                                        connection_aggressiveness)
    builder.logger.add_warning('Imported electrical equipment is inactive; electrical parameters and topology require review')
    builder.logger.add_warning('Tile fragments can overlap; plant output and generator output may represent the same capacity')
    builder.logger.add_warning('Generator machine type defaults to synchronous and must be reviewed')
    builder.logger.add_warning('Lines without explicit zero frequency are represented as AC; parallel circuits and additional voltages are not expanded')
    # Point layers provide stable positions; polygon layers add footprint geometry.
    for layer in (PowerLayer.SubstationPoint, PowerLayer.Substation):
        for feature in features:
            if feature.layer == layer:
                substation: Substation | None = builder.add_site(feature, 'substation')
                if substation is not None:
                    # OpenInfraMap voltage fields are already expressed in kV.
                    for field in ('voltage', 'voltage_2', 'voltage_3', 'voltage_4'):
                        voltage: float = feature_number(feature, field)
                        if voltage > 0.0:
                            builder.get_bus(substation, voltage, False)
                        else:
                            pass
                else:
                    pass
            else:
                pass
    # Deduplicate each power site's point and polygon representation by OSM ID.
    for layer in (PowerLayer.PlantPoint, PowerLayer.Plant, PowerLayer.Generator, PowerLayer.GeneratorArea):
        for feature in features:
            if feature.layer == layer:
                category: str = 'plant' if layer in (PowerLayer.PlantPoint, PowerLayer.Plant) else 'generator'
                code: str = feature_code(feature)
                already_imported: bool = bool(code) and (category, code) in builder.site_keys
                site: Substation | None = None
                if category == 'generator' and not already_imported:
                    site = builder.generator_site(feature)
                    if site is not None and code:
                        builder.site_keys[(category, code)] = site
                    else:
                        pass
                else:
                    pass
                if site is None:
                    site = builder.add_site(feature, category)
                else:
                    pass
                if site is not None and not already_imported:
                    builder.add_generator(feature, site)
                else:
                    pass
            else:
                pass
    builder.build_station_index()
    for feature in features:
        if feature.layer == PowerLayer.Transformer:
            builder.add_transformer(feature)
        elif feature.layer == PowerLayer.Switch:
            builder.add_switch(feature)
        elif feature.layer == PowerLayer.Compensator:
            builder.add_compensator(feature)
        else:
            pass
    support_count: int = sum(1 for feature in features if feature.layer in (PowerLayer.Tower, PowerLayer.PortalWay))
    if support_count:
        builder.logger.add_warning('Tower and portal features are not attached as equipment; inferred tower junctions require review',
                                   value=support_count)
    else:
        pass
    # Display tiles do not carry OSM node identities, so coordinate matches are candidates only.
    towers: set[tuple[float, float]] = set()
    for feature in features:
        if feature.layer == PowerLayer.Tower and feature.geometry_type == 'Point' and len(feature.coordinates) >= 2:
            towers.add((round(feature.coordinates[0], 7), round(feature.coordinates[1], 7)))
        else:
            pass
    parts: list[tuple[PowerFeature, list[list[float]]]] = list()
    tower_lines: dict[tuple[tuple[float, float], float], set[str]] = dict()
    tower_endpoints: set[tuple[tuple[float, float], float]] = set()
    for feature in features:
        if feature.layer == PowerLayer.Line and feature.geometry_type in ('LineString', 'MultiLineString'):
            geometries: list[list[list[float]]] = ([feature.coordinates] if feature.geometry_type == 'LineString'
                                                   else feature.coordinates)
            for part in geometries:
                parts.append((feature, part))
                voltage: float = feature_number(feature, 'voltage')
                code: str = feature_code(feature)
                frequency: Any = feature.properties.get('frequency', None)
                if code and voltage > 0.0 and (frequency is None or feature_number(feature, 'frequency') > 0.0):
                    for point in part:
                        key: tuple[float, float] = (round(point[0], 7), round(point[1], 7))
                        if key in towers:
                            tower_lines.setdefault((key, voltage), set()).add(code)
                            if point is part[0] or point is part[-1]:
                                tower_endpoints.add((key, voltage))
                            else:
                                pass
                        else:
                            pass
                else:
                    pass
        elif feature.layer == PowerLayer.Line:
            builder.logger.add_warning('Skipped line with unsupported geometry', device=feature_code(feature),
                                       value=feature.geometry_type)
        else:
            pass
    for feature, part in parts:
        start: int = 0
        voltage = feature_number(feature, 'voltage')
        frequency = feature.properties.get('frequency', None)
        for index in range(1, len(part) - 1):
            key = (round(part[index][0], 7), round(part[index][1], 7))
            if (feature_code(feature) and voltage > 0.0
                    and (frequency is None or feature_number(feature, 'frequency') > 0.0)
                    and (key, voltage) in tower_endpoints
                    and len(tower_lines.get((key, voltage), set())) > 1):
                builder.add_line(feature, part[start:index + 1])
                start = index
                builder.logger.add_warning('Split line at shared tower; inferred connection requires review',
                                           device=feature_code(feature))
            else:
                pass
        builder.add_line(feature, part[start:])
    # Preserve otherwise isolated substations in the circuit and map.
    sites_with_buses: set[str] = set(key[0] for key in builder.buses)
    for site in builder.sites:
        if site.idtag not in sites_with_buses:
            builder.get_bus(site, 0.0, False)
        else:
            pass
    if builder.sites:
        builder.diagram.longitude = sum(site.longitude for site in builder.sites) / len(builder.sites)
        builder.diagram.latitude = sum(site.latitude for site in builder.sites) / len(builder.sites)
    else:
        pass
    return builder.circuit, builder.logger
