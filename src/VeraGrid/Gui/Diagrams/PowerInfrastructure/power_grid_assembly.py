# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Assemble an approximate transmission network from extracted OSM features."""

import json
import math
from typing import Any

from VeraGrid.templates import get_sequence_lines_catalogue, get_transformer_catalogue, get_wires_catalogue, get_cables_catalogue
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_infrastructure import PowerFeature, PowerLayer
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_to_circuit import (power_features_to_circuit, ConnectionAggressiveness,
                                                                      feature_number, feature_position, feature_code, osm_import_id)
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_circuit_enrichment import (active_topology, connect_circuit_islands,
                                                                                infer_power_transformers, prune_small_islands)
from VeraGridEngine.Devices.Branches.sequence_line_type import SequenceLineType
from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Branches.underground_line_type import UndergroundLineType
from VeraGridEngine.Devices.Branches.wire import Wire
from VeraGridEngine.Devices.Branches.transformer_type import TransformerType
from VeraGridEngine.Templates.Infrastructure.estimated_equipment import estimated_distribution_tower, estimated_transformer_type
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGridEngine.Utils.GeographicalMethods.haversine_distance import haversine_distance
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import Logger


def assemble_osm_transmission(features: list[PowerFeature], minimum_voltage: float, maximum_gap_km: float,
                              frequency: float, endpoint_snap_m: float = 50.0,
                              waypoint_skip_percent: float = 0.0) -> tuple[MultiCircuit, Logger]:
    """Filter, connect and parameterize a geographically inferred transmission grid.

    :param features: Extracted and area-filtered power features.
    :param minimum_voltage: Minimum known line voltage in kV.
    :param maximum_gap_km: Maximum distance for inferred connections.
    :param frequency: Circuit frequency in Hz.
    :param endpoint_snap_m: Maximum endpoint snapping distance in metres.
    :param waypoint_skip_percent: Percentage of intermediate waypoints to omit.
    :return: Approximate circuit and a log of assumptions and exclusions.
    """
    if (not math.isfinite(minimum_voltage) or minimum_voltage <= 0.0
            or not math.isfinite(maximum_gap_km) or maximum_gap_km < 0.0
            or not math.isfinite(frequency) or frequency <= 0.0):
        raise ValueError('Voltage threshold must be positive and connection distance nonnegative')
    else:
        pass
    selected: list[PowerFeature] = list()
    for feature in features:
        if (feature.layer == PowerLayer.Line and feature_number(feature, 'voltage') >= minimum_voltage
                and not feature.properties.get('construction', False) and not feature.properties.get('disused', False)):
            selected.append(feature)
        elif feature.layer in (PowerLayer.SubstationPoint, PowerLayer.Substation, PowerLayer.Tower):
            selected.append(feature)
        else:
            pass
    circuit: MultiCircuit
    logger: Logger
    circuit, logger = power_features_to_circuit(selected, name='OSM transmission estimate',
                                                waypoint_skip_percent=waypoint_skip_percent,
                                                endpoint_snap_m=endpoint_snap_m,
                                                connection_aggressiveness=ConnectionAggressiveness.Nearest)
    circuit.fBase = frequency
    # Station tags can contain distribution voltages even after line filtering.
    line_buses: set[Bus] = {bus for line in circuit.lines for bus in (line.bus_from, line.bus_to)}
    excluded_buses: list[Bus] = [bus for bus in circuit.buses if bus.Vnom < minimum_voltage and bus not in line_buses]
    excluded_levels = {bus.voltage_level for bus in excluded_buses if bus.voltage_level is not None}
    if excluded_buses:
        for bus in excluded_buses:
            circuit.diagrams[0].delete_device(bus)
        circuit.delete_buses(excluded_buses, delete_associated=True)
        for level in excluded_levels:
            if not any(bus.voltage_level is level for bus in circuit.buses):
                circuit.diagrams[0].delete_device(level)
                circuit.delete_voltage_level(level)
            else:
                pass
        logger.add_info('Excluded station buses below the transmission threshold', value=len(excluded_buses))
    else:
        pass
    infer_power_transformers(circuit, logger)
    inferred = connect_circuit_islands(circuit, circuit.diagrams[0], maximum_gap_km, True, True, None, logger)
    for line in inferred:
        endpoints: list[tuple[float, float]] = sorted((round(point.long, 7), round(point.lat, 7))
                                                       for point in line.locations.data)
        line.idtag = osm_import_id('inferred-line', f'{endpoints!r}:{line.bus_from.Vnom:g}:{line.bus_to.Vnom:g}')
    original_buses: list[Bus] = list(circuit.buses)
    original_sites = list(circuit.substations)
    original_levels = list(circuit.voltage_levels)
    removed: int = prune_small_islands(circuit, len(circuit.buses) + 1, True, True, logger)
    for bus in original_buses:
        if bus not in circuit.buses:
            circuit.diagrams[0].delete_device(bus)
        else:
            pass
    for level in original_levels:
        if level not in circuit.voltage_levels:
            circuit.diagrams[0].delete_device(level)
        else:
            pass
    for site in original_sites:
        if site not in circuit.substations:
            circuit.diagrams[0].delete_device(site)
        elif not any(bus.substation is site for bus in circuit.buses):
            circuit.diagrams[0].delete_device(site)
            circuit.delete_substation(site)
        else:
            pass
    logger.add_warning('Kept largest connected component; disconnected buses were excluded', value=removed)
    plant_ids: set[str] = set()
    for feature in features:
        if (feature.layer == PowerLayer.PlantPoint and feature_number(feature, 'output') > 0.0
                and not feature.properties.get('construction', False) and not feature.properties.get('disused', False)):
            code: str = feature_code(feature)
            position: tuple[float, float] | None = feature_position(feature)
            nearest: Bus | None = None
            distance: float = math.inf
            if position is not None and (not code or code not in plant_ids):
                for bus in circuit.buses:
                    if bus.substation is not None:
                        candidate_distance: float = haversine_distance(position[1], position[0],
                                                                         bus.substation.latitude, bus.substation.longitude)
                        if candidate_distance < distance:
                            nearest = bus
                            distance = candidate_distance
                        else:
                            pass
                    else:
                        pass
                if nearest is not None and distance <= maximum_gap_km:
                    output: float = feature_number(feature, 'output')
                    source_name: Any = feature.properties.get('name', None)
                    name: str = source_name if isinstance(source_name, str) and source_name else f'OSM plant {code}'
                    generator: Generator = Generator(name=name, code=code, active=False, P=0.0, Pmin=0.0,
                                                     Pmax=output, Snom=output)
                    if code:
                        generator.idtag = osm_import_id('generator-plant', code)
                        plant_ids.add(code)
                    else:
                        pass
                    generator.comment = json.dumps(feature.properties, ensure_ascii=False)
                    circuit.add_generator(bus=nearest, api_obj=generator)
                    circuit.diagrams[0].set_point(generator, MapLocation(longitude=position[0], latitude=position[1],
                                                                         api_object=generator))
                    logger.add_warning('Plant attached to nearest transmission bus; connection and dispatch require review',
                                       device=name, value=f'{distance:.3f} km')
                else:
                    logger.add_warning('Mapped plant could not be attached within connection distance', device=code)
            else:
                pass
        else:
            pass
    line_types: list[SequenceLineType] = get_sequence_lines_catalogue()
    transformer_types: list[TransformerType] = get_transformer_catalogue()
    wires: list[Wire] = get_wires_catalogue()
    cables: list[UndergroundLineType] = get_cables_catalogue()
    representative_wire: Wire | None = None
    for wire in wires:
        if wire.material == 'ACSR' and wire.R > 0.0 and wire.max_current > 0.0:
            if representative_wire is None or abs(wire.R - 0.35) < abs(representative_wire.R - 0.35):
                representative_wire = wire
            else:
                pass
        else:
            pass
    estimated_towers: dict[tuple[float, int], OverheadLineType] = dict()
    for line in circuit.lines:
        properties: dict[str, Any] = dict()
        if line.comment.startswith('{'):
            properties = json.loads(line.comment)
        else:
            pass
        count: Any = properties.get('circuits', None)
        circuits: int = 2 if str(count) in ('2', '2.0') else 1
        cable: bool = properties.get('type', None) == 'cable' or properties.get('location', None) in ('underground', 'underwater')
        kind: str = 'cable' if cable else 'line'
        name: str = f'{kind}-{circuits}circuit {line.bus_from.Vnom:g} ree-pl'
        matches: list[SequenceLineType] = [item for item in line_types if item.name == name]
        template: SequenceLineType | OverheadLineType | UndergroundLineType | None = None
        if len(matches) == 1:
            template = matches[0]
        elif cable:
            cable_matches: list[UndergroundLineType] = [item for item in cables
                                                       if math.isclose(item.Vnom, line.bus_from.Vnom, abs_tol=0.01)
                                                       and math.isclose(item.freq, frequency, abs_tol=0.01)
                                                       and item.R > 0.0 and item.X > 0.0]
            if cable_matches:
                template = cable_matches[0]
            else:
                pass
        elif line.bus_from.Vnom <= 35.0 and representative_wire is not None:
            tower_key: tuple[float, int] = (line.bus_from.Vnom, circuits)
            tower: OverheadLineType | None = estimated_towers.get(tower_key, None)
            if tower is None:
                tower = estimated_distribution_tower(line.bus_from.Vnom, circuits, frequency, representative_wire)
                estimated_towers[tower_key] = tower
            else:
                pass
            if tower.is_computed():
                template = tower
            else:
                pass
        else:
            pass
        if template is not None:
            if isinstance(template, SequenceLineType) and template not in circuit.sequence_line_types:
                circuit.add_sequence_line(template)
            elif isinstance(template, UndergroundLineType) and template not in circuit.underground_cable_types:
                circuit.add_underground_line(template)
            elif isinstance(template, OverheadLineType) and template not in circuit.overhead_line_types:
                circuit.add_overhead_line(template)
                if representative_wire not in circuit.wire_types and representative_wire is not None:
                    circuit.add_wire(representative_wire)
                else:
                    pass
            else:
                pass
            line.apply_template(template, circuit.Sbase, frequency, logger)
            if line.comment.startswith('{'):
                properties['parameter_estimate'] = template.name
                line.comment = json.dumps(properties, ensure_ascii=False)
            else:
                line.comment += f' Electrical parameters estimated from {template.name}.'
            # The bundled table uses 99999 kA as an unknown rating sentinel.
            if isinstance(template, SequenceLineType) and template.Imax >= 99999.0:
                line.rate = 0.0
                line.design_rate = 0.0
            else:
                pass
            line.active = line.R > 0.0 and line.X > 0.0
            logger.add_warning('Estimated line parameters from catalogue; circuit count and rating require review',
                               device=line.name, value=template.name)
        else:
            logger.add_warning('No matching line parameters; line remains inactive', device=line.name, value=name)
    for transformer in circuit.transformers2w:
        high: float = max(transformer.bus_from.Vnom, transformer.bus_to.Vnom)
        low: float = min(transformer.bus_from.Vnom, transformer.bus_to.Vnom)
        if transformer.comment.startswith('Inferred') and transformer.bus_from.substation is transformer.bus_to.substation:
            site = transformer.bus_from.substation
            if site is not None:
                transformer.idtag = osm_import_id('inferred-transformer', f'{site.idtag}:{high:g}:{low:g}')
            else:
                pass
        else:
            pass
        matches_tr: list[TransformerType] = [item for item in transformer_types
                                             if math.isclose(item.HV, high, abs_tol=0.01)
                                             and math.isclose(item.LV, low, abs_tol=0.01)]
        if matches_tr:
            transformer_template: TransformerType = matches_tr[0]
        else:
            transformer_template = estimated_transformer_type(high, low)
            transformer_types.append(transformer_template)
        if transformer_template.Sn > 0.0:
            transformer.apply_template(transformer_template, circuit.Sbase, logger)
            transformer.comment += f' Electrical parameters estimated from {transformer_template.name}.'
            transformer.active = transformer.X > 0.0
            if transformer_template not in circuit.transformer_types:
                circuit.add_transformer_type(transformer_template)
            else:
                pass
            logger.add_warning('Estimated transformer from catalogue; selection requires review',
                               device=transformer.name, value=transformer_template.name)
        else:
            logger.add_warning('No matching transformer parameters; transformer remains inactive', device=transformer.name)
    if circuit.buses:
        slack: Bus = circuit.buses[0]
        for bus in circuit.buses:
            if bus.Vnom > slack.Vnom:
                slack = bus
            else:
                pass
        slack.is_slack = True
        logger.add_warning('Selected reference bus by voltage; plant dispatch and load are not inferred', device=slack.name)
    else:
        pass
    topology = active_topology(circuit, False, False)
    components: int = len({topology[bus.idtag] for bus in circuit.buses if bus.active})
    logger.add_info('Active electrical components after assembly', value=components)
    if components != 1 or not circuit.lines:
        inactive: list[str] = [line.name for line in circuit.lines if not line.active]
        for transformer in circuit.transformers2w:
            if not transformer.active:
                inactive.append(transformer.name)
            else:
                pass
        raise ValueError(f'Could not assemble one active electrical island: {components} components; '
                         f'{len(inactive)} branches lack electrical parameters ({", ".join(inactive[:3])}); '
                         'check voltage threshold, connection distance and available equipment types')
    else:
        pass
    return circuit, logger
