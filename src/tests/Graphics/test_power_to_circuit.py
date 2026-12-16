# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise conversion of OSM power features into a saveable map circuit."""

from pathlib import Path
from typing import Any
import uuid

import pytest
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_infrastructure import PowerFeature, PowerLayer
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_to_circuit import power_features_to_circuit, ConnectionAggressiveness
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_circuit_enrichment import apply_power_line_catalogue, infer_power_transformers
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_area import filter_power_area
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_import_reconcile import reconcile_power_import
from VeraGridEngine.Devices.Branches.sequence_line_type import SequenceLineType
from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Branches.wire import Wire
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import SwitchGraphicType


def make_power_feature(layer: PowerLayer, geometry_type: str, coordinates: list[Any],
                       properties: dict[str, Any]) -> PowerFeature:
    """Create an extracted source feature with stable test tile metadata.

    :param layer: OpenInfraMap source layer.
    :param geometry_type: GeoJSON geometry type.
    :param coordinates: Longitude/latitude coordinates.
    :param properties: Source tile attributes.
    :return: Extracted feature.
    """
    return PowerFeature(layer, 1, geometry_type, coordinates, properties, 12, 2000, 1500)


def test_shared_tower_tap_survives_save(tmp_path: Path) -> None:
    """Split a mapped through-line at a shared tower and preserve the tap.

    :param tmp_path: Temporary directory for the exported circuit.
    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.Tower, 'Point', [1.0, 1.0], dict(osm_id=1)),
        make_power_feature(PowerLayer.Line, 'LineString', [[0.0, 1.0], [1.0, 1.0], [2.0, 1.0]],
                           dict(osm_id=2, voltage=110.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 1.0], [1.0, 2.0]],
                           dict(osm_id=3, voltage=110.0)),
    ]
    circuit: MultiCircuit
    logger: Logger
    circuit, logger = power_features_to_circuit(features, waypoint_skip_percent=100.0, endpoint_snap_m=0.0)
    assert len(circuit.lines) == 3
    tap: Bus = circuit.lines[0].bus_to
    assert circuit.lines[1].bus_from is tap and circuit.lines[2].bus_from is tap
    assert any('Split line at shared tower' in entry.msg for entry in logger.entries)
    path: Path = tmp_path / 'tap.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert len(restored.lines) == 3
    assert restored.lines[0].bus_to is restored.lines[1].bus_from is restored.lines[2].bus_from
    features.pop(0)
    without_tower, _ = power_features_to_circuit(features, endpoint_snap_m=0.0)
    assert len(without_tower.lines) == 2
    crossing: list[PowerFeature] = [
        make_power_feature(PowerLayer.Tower, 'Point', [1.0, 1.0], dict(osm_id=1)),
        features[0],
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 0.0], [1.0, 1.0], [1.0, 2.0]],
                           dict(osm_id=3, voltage=110.0)),
    ]
    without_endpoint, _ = power_features_to_circuit(crossing, endpoint_snap_m=0.0)
    assert len(without_endpoint.lines) == 2


def test_saved_tower_catalogue_enriches_osm_line(tmp_path: Path) -> None:
    """Recompute a saved tower and use it to parameterize an imported line.

    :param tmp_path: Temporary directory for the catalogue.
    :return: None.
    """
    catalogue: MultiCircuit = MultiCircuit(fbase=60.0)
    wire: Wire = Wire(name='conductor', diameter=22.9, gmr=10.0, r=0.09, max_current=0.679)
    catalogue.add_wire(wire)
    tower: OverheadLineType = OverheadLineType(name='230 kV', Vnom=230.0, frequency=60.0)
    for phase in range(3):
        tower.add_wire_relationship(wire, float(phase * 4), 20.0, phase + 1)
    catalogue.add_overhead_line(tower)
    path: Path = tmp_path / 'catalogue.veragrid'
    assert not FileSave(catalogue, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    feature: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[0.0, 0.0], [0.1, 0.0]],
                                               dict(osm_id=11, voltage=230.0, circuits=1))
    imported, logger = power_features_to_circuit([feature])
    apply_power_line_catalogue(imported, restored, logger)
    assert imported.lines[0].R > 0.0 and imported.lines[0].X > 0.0 and imported.lines[0].rate > 0.0
    assert not imported.lines[0].active
    cable: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[0.0, 0.0], [0.1, 0.0]],
                                             dict(osm_id=12, voltage=230.0, circuits=1, type='cable'))
    cable_import, cable_log = power_features_to_circuit([cable])
    apply_power_line_catalogue(cable_import, restored, cable_log)
    assert cable_import.lines[0].template is None and cable_import.lines[0].R == 0.0
    restored.fBase = 50.0
    mismatch, logger = power_features_to_circuit([feature])
    apply_power_line_catalogue(mismatch, restored, logger)
    assert mismatch.lines[0].R == 0.0
    assert any('frequency differs' in entry.msg for entry in logger.entries)


@pytest.mark.parametrize('skip_percent,expected_points', ((0.0, 5), (50.0, 4), (100.0, 2)))
def test_imported_power_map_preserves_selected_waypoints(
        tmp_path: Path, skip_percent: float, expected_points: int) -> None:
    """Import, save and reload a power map with its equipment and line points.

    :param tmp_path: Temporary directory for the exported circuit.
    :param skip_percent: Percentage of intermediate waypoints to skip.
    :param expected_points: Expected number of preserved source points.
    :return: None.
    """
    points: list[list[float]] = [[-3.0, 40.0], [-2.99, 40.01], [-2.98, 40.02],
                                 [-2.97, 40.01], [-2.96, 40.0]]
    footprint: list[Any] = [[[-3.01, 39.99], [-2.995, 39.99], [-2.995, 40.005],
                             [-3.01, 40.005], [-3.01, 39.99]]]
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.SubstationPoint, 'Point', [-3.002, 40.0],
                           dict(osm_id=10, name='West station', voltage=220.0)),
        make_power_feature(PowerLayer.Substation, 'Polygon', footprint, dict(osm_id=10, name='West station')),
        make_power_feature(PowerLayer.PlantPoint, 'Point', [-2.9, 40.1],
                           dict(osm_id=20, name='Power plant', output='120.0')),
        make_power_feature(PowerLayer.Plant, 'Polygon', footprint, dict(osm_id=20, output=120.0)),
        make_power_feature(PowerLayer.Line, 'LineString', points,
                           dict(osm_id=30, name='West line', voltage=220.0, circuits=2)),
        make_power_feature(PowerLayer.Line, 'LineString', list(reversed(points)),
                           dict(osm_id=30, voltage=220.0)),
        make_power_feature(PowerLayer.Transformer, 'Point', [-3.002, 40.0],
                           dict(osm_id=40, voltage_primary=220.0, voltage_secondary=110.0)),
    ]
    circuit: MultiCircuit
    logger: Logger
    circuit, logger = power_features_to_circuit(features, waypoint_skip_percent=skip_percent)
    assert len(circuit.lines) == 1
    assert len(circuit.generators) == 1
    assert len(circuit.substations) == 3
    line = circuit.lines[0]
    assert not line.active and line.bus_from.substation.code == '10'
    assert line.bus_from.Vnom == 220.0 and line.bus_to.Vnom == 220.0
    assert circuit.transformers2w[0].bus_from is line.bus_from
    assert line.code == '30' and 'circuits' in line.comment
    assert len(line.locations.data) == expected_points
    assert (line.locations.data[0].long, line.locations.data[0].lat) == tuple(points[0])
    assert (line.locations.data[-1].long, line.locations.data[-1].lat) == tuple(points[-1])
    assert not circuit.generators[0].active and circuit.generators[0].Pmax == 120.0
    diagram: MapDiagram = circuit.diagrams[0]
    assert diagram.query_point(line) is not None
    assert all(diagram.query_point(location) is not None for location in line.locations.data)
    assert len(logger.entries) >= 2
    path: Path = tmp_path / 'imported.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert len(restored.lines) == 1
    assert len(restored.lines[0].locations.data) == expected_points
    assert restored.diagrams[0].query_point(restored.lines[0].locations.data[0]) is not None


@pytest.mark.parametrize('skip_percent', (-1.0, 101.0, float('nan')))
def test_invalid_waypoint_reduction_is_rejected(skip_percent: float) -> None:
    """Reject percentages that would make waypoint selection ambiguous.

    :param skip_percent: Invalid skip percentage.
    :return: None.
    """
    with pytest.raises(ValueError, match='Waypoint skip percentage'):
        power_features_to_circuit(list(), waypoint_skip_percent=skip_percent)


def test_dc_line_preserves_geographic_endpoints(tmp_path: Path) -> None:
    """Import and reload a zero-frequency line as an inactive HVDC link.

    :param tmp_path: Temporary directory for the exported circuit.
    :return: None.
    """
    feature: PowerFeature = make_power_feature(
        PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.1]],
        dict(osm_id=42, frequency=0.0, voltage=320.0))
    circuit: MultiCircuit
    logger: Logger
    circuit, logger = power_features_to_circuit([feature], waypoint_skip_percent=100.0)
    assert len(circuit.get_hvdc()) == 1 and len(circuit.dc_lines) == 0 and len(circuit.lines) == 0
    line = circuit.get_hvdc()[0]
    assert not line.active and line.dc_link_voltage == 320.0
    assert not line.bus_from.is_dc and not line.bus_to.is_dc
    assert line.bus_from.Vnom == 0.0 and line.bus_to.Vnom == 0.0
    assert len(line.locations.data) == 2
    assert all(circuit.diagrams[0].query_point(location) is not None for location in line.locations.data)
    path: Path = tmp_path / 'hvdc.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert len(restored.get_hvdc()) == 1
    assert restored.get_hvdc()[0].dc_link_voltage == 320.0
    assert len(restored.get_hvdc()[0].locations.data) == 2
    assert logger.entries


def test_substation_voltage_levels_and_transformer_survive_save(tmp_path: Path) -> None:
    """Build distinct mapped voltage levels and an inactive transformer between them.

    :param tmp_path: Temporary directory for the exported circuit.
    :return: None.
    """
    footprint: list[Any] = [[[1.0, 2.0], [1.02, 2.0], [1.02, 2.02], [1.0, 2.02], [1.0, 2.0]]]
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.01, 2.01],
                           dict(osm_id=10, name='Station', voltage=220.0, voltage_2=110.0)),
        make_power_feature(PowerLayer.Substation, 'Polygon', footprint,
                           dict(osm_id=10, voltage=220.0, voltage_2=110.0)),
        make_power_feature(PowerLayer.Transformer, 'Point', [1.01, 2.01],
                           dict(osm_id=20, voltage_primary=220.0, voltage_secondary=110.0)),
        make_power_feature(PowerLayer.Transformer, 'Point', [1.01, 2.01],
                           dict(osm_id=20, voltage_primary=220.0, voltage_secondary=110.0)),
        make_power_feature(PowerLayer.Transformer, 'Point', [1.01, 2.01],
                           dict(osm_id=21, voltage_primary=220.0)),
        make_power_feature(PowerLayer.Transformer, 'Point', [1.01, 2.01],
                           dict(osm_id=22, voltage_primary=220.0, voltage_secondary=110.0, voltage_tertiary=20.0)),
    ]
    circuit: MultiCircuit
    logger: Logger
    circuit, logger = power_features_to_circuit(features)
    assert len(circuit.substations) == 1
    assert len(circuit.voltage_levels) == 3 and len(circuit.buses) == 4
    assert {level.Vnom for level in circuit.voltage_levels} == {20.0, 110.0, 220.0}
    assert all(level.substation is circuit.substations[0] for level in circuit.voltage_levels)
    assert all(bus.voltage_level.substation is circuit.substations[0] for bus in circuit.buses if not bus.internal)
    assert all(circuit.diagrams[0].query_point(level) is not None for level in circuit.voltage_levels)
    assert len(circuit.transformers2w) == 1
    transformer = circuit.transformers2w[0]
    assert not transformer.active and transformer.code == '20'
    assert {transformer.bus_from.Vnom, transformer.bus_to.Vnom} == {110.0, 220.0}
    assert len(circuit.transformers3w) == 1
    transformer3 = circuit.transformers3w[0]
    assert not transformer3.active
    assert {transformer3.bus1.Vnom, transformer3.bus2.Vnom, transformer3.bus3.Vnom} == {20.0, 110.0, 220.0}
    assert not transformer3.winding1.active and not transformer3.winding2.active and not transformer3.winding3.active
    assert any('Skipped transformer' in entry.msg for entry in logger.entries)
    path: Path = tmp_path / 'substation.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert len(restored.voltage_levels) == 3 and len(restored.transformers2w) == 1
    assert len(restored.transformers3w) == 1 and not restored.transformers3w[0].winding1.active
    assert restored.transformers2w[0].bus_from.voltage_level is not None
    assert restored.diagrams[0].query_point(restored.voltage_levels[0]) is not None


def test_generation_sources_and_locations_survive_save(tmp_path: Path) -> None:
    """Keep plant capacity, generator locations and energy-source associations.

    :param tmp_path: Temporary directory for the exported circuit.
    :return: None.
    """
    footprint: list[Any] = [[[1.0, 2.0], [1.02, 2.0], [1.02, 2.02], [1.0, 2.02], [1.0, 2.0]]]
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.PlantPoint, 'Point', [1.01, 2.01],
                           dict(osm_id=10, name='Solar park', source='solar', output=25.0)),
        make_power_feature(PowerLayer.Plant, 'Polygon', footprint,
                           dict(osm_id=10, name='Solar park', source='solar', output=25.0)),
        make_power_feature(PowerLayer.Generator, 'Point', [1.005, 2.005],
                           dict(osm_id=20, name='Unit A', source='solar', output=10.0)),
        make_power_feature(PowerLayer.Generator, 'Point', [1.015, 2.015],
                           dict(osm_id=21, name='Unit B', source='solar', output=15.0)),
    ]
    circuit: MultiCircuit
    logger: Logger
    circuit, logger = power_features_to_circuit(features)
    assert len(circuit.substations) == 1 and len(circuit.generators) == 3
    assert len(circuit.technologies) == 1
    assert all(generator.bus.substation is circuit.substations[0] for generator in circuit.generators)
    assert all(generator.get_first_technology().name == 'solar' for generator in circuit.generators)
    unit = next(generator for generator in circuit.generators if generator.code == '20')
    location = circuit.diagrams[0].query_point(unit)
    assert location.longitude == 1.005 and location.latitude == 2.005
    assert unit.Pmax == 10.0 and unit.P == 0.0 and not unit.active
    assert any('same capacity' in entry.msg for entry in logger.entries)
    path: Path = tmp_path / 'generation.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert len(restored.generators) == 3 and len(restored.technologies) == 1
    assert all(generator.get_first_technology().name == 'solar' for generator in restored.generators)


def test_switch_and_compensator_import_preserves_unknowns(tmp_path: Path) -> None:
    """Import supported equipment without inventing terminals or susceptance.

    :param tmp_path: Temporary directory for the exported circuit.
    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0], dict(osm_id=10, voltage=110.0)),
        make_power_feature(PowerLayer.Switch, 'Point', [1.0, 2.0], dict(osm_id=20, type='disconnector')),
        make_power_feature(PowerLayer.Switch, 'Point', [1.0, 2.0], dict(osm_id=20, type='disconnector')),
        make_power_feature(PowerLayer.Compensator, 'Point', [1.0, 2.0],
                           dict(osm_id=30, type='shunt_reactor', voltage=110.0, rating='100 MVAr')),
        make_power_feature(PowerLayer.Compensator, 'Point', [1.0, 2.0],
                           dict(osm_id=31, type='statcom', voltage=110.0)),
        make_power_feature(PowerLayer.Compensator, 'Point', [1.0, 2.0],
                           dict(osm_id=32, type='series_reactor', voltage=110.0)),
        make_power_feature(PowerLayer.Tower, 'Point', [1.1, 2.1], dict(osm_id=40, type='tower')),
    ]
    circuit: MultiCircuit
    logger: Logger
    circuit, logger = power_features_to_circuit(features)
    assert len(circuit.get_switches()) == 1
    switch = circuit.get_switches()[0]
    assert not switch.active and switch.bus_from is None and switch.bus_to is None
    assert switch.graphic_type == SwitchGraphicType.Disconnector
    assert circuit.diagrams[0].query_point(switch).longitude == 1.0
    assert len(circuit.get_shunts()) == 1 and len(circuit.get_controllable_shunts()) == 1
    shunt = circuit.get_shunts()[0]
    controlled = circuit.get_controllable_shunts()[0]
    assert not shunt.active and shunt.G == 0.0 and shunt.B == 0.0
    assert not controlled.active and controlled.Bmin == 0.0 and controlled.Bmax == 0.0
    assert shunt.bus is controlled.bus and shunt.bus.Vnom == 110.0
    assert any('unsupported type' in entry.msg for entry in logger.entries)
    assert any('not attached as equipment' in entry.msg for entry in logger.entries)
    path: Path = tmp_path / 'equipment.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert len(restored.get_switches()) == 1 and len(restored.get_shunts()) == 1
    assert len(restored.get_controllable_shunts()) == 1
    assert restored.get_switches()[0].bus_from is None and not restored.get_switches()[0].active
    assert restored.diagrams[0].query_point(restored.get_switches()[0]) is not None


def test_catalogue_matching_and_inferred_station_transformer(tmp_path: Path) -> None:
    """Match known circuit counts and connect station voltages once.

    :param tmp_path: Temporary directory for the exported circuit.
    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0],
                           dict(osm_id=10, voltage=220.0, voltage_2=110.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.1]],
                           dict(osm_id=20, voltage=220.0, circuits=2)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [0.9, 2.1]],
                           dict(osm_id=21, voltage=110.0, circuits=1)),
    ]
    imported, logger = power_features_to_circuit(features)
    catalogue: MultiCircuit = MultiCircuit(Sbase=50.0)
    first: SequenceLineType = SequenceLineType(name='220 kV double', Vnom=220, n_circuits=2,
                                               Imax=1.0, R=0.1, X=0.2)
    second: SequenceLineType = SequenceLineType(name='110 kV single', Vnom=110, n_circuits=1,
                                                Imax=0.5, R=0.2, X=0.3)
    catalogue.add_sequence_line(first)
    catalogue.add_sequence_line(second)
    apply_power_line_catalogue(imported, catalogue, logger)
    assert imported.lines[0].template is first and imported.lines[0].rate > 0
    assert imported.lines[1].template is second and imported.lines[1].rate > 0
    infer_power_transformers(imported, logger)
    assert len(imported.transformers2w) == 1
    imported.add_sequence_line(first)
    imported.add_sequence_line(second)
    path: Path = tmp_path / 'catalogue_import.veragrid'
    assert not FileSave(imported, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert restored.lines[0].template is restored.sequence_line_types[0]
    assert len(restored.transformers2w) == 1 and not restored.transformers2w[0].active
    transformer = imported.transformers2w[0]
    assert not transformer.active
    assert transformer.rate == max(line.rate for line in imported.lines)
    assert transformer.bus_from.Vnom == 220 and transformer.bus_to.Vnom == 110
    infer_power_transformers(imported, logger)
    assert len(imported.transformers2w) == 1


def test_ambiguous_line_template_is_not_guessed() -> None:
    """Leave a line without a template when multiple entries match.

    :return: None.
    """
    feature: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.1]],
                                               dict(osm_id=20, voltage=220.0, circuits=1))
    imported, logger = power_features_to_circuit([feature])
    catalogue: MultiCircuit = MultiCircuit()
    catalogue.add_sequence_line(SequenceLineType(name='first', Vnom=220, n_circuits=1))
    catalogue.add_sequence_line(SequenceLineType(name='second', Vnom=220, n_circuits=1))
    apply_power_line_catalogue(imported, catalogue, logger)
    assert imported.lines[0].template is None
    assert any('Multiple line templates' in entry.msg for entry in logger.entries)


def test_selected_area_clips_lines_and_keeps_intersecting_sites() -> None:
    """Exclude outside features and clip line fragments at the selected bounds.

    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.Line, 'LineString', [[-1.0, 0.5], [0.5, 0.5], [2.0, 0.5]], dict(osm_id=1)),
        make_power_feature(PowerLayer.Generator, 'Point', [2.0, 2.0], dict(osm_id=2)),
        make_power_feature(PowerLayer.Substation, 'Polygon', [[[-1.0, -1.0], [2.0, -1.0],
                                                              [2.0, 2.0], [-1.0, 2.0], [-1.0, -1.0]]], dict(osm_id=3)),
        make_power_feature(PowerLayer.Substation, 'Polygon', [[[3.0, 3.0], [4.0, 3.0],
                                                              [4.0, 4.0], [3.0, 3.0]]], dict(osm_id=4)),
    ]
    selected: list[PowerFeature] = filter_power_area(features, 0.0, 0.0, 1.0, 1.0)
    assert len(selected) == 2
    assert selected[0].coordinates == [[0.0, 0.5], [0.5, 0.5], [1.0, 0.5]]
    assert selected[1].properties['osm_id'] == 3


def test_existing_transformer_does_not_get_inferred_again() -> None:
    """Respect explicit transformer connections between imported voltages.

    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0],
                           dict(osm_id=10, voltage=220.0, voltage_2=110.0)),
        make_power_feature(PowerLayer.Transformer, 'Point', [1.0, 2.0],
                           dict(osm_id=11, voltage_primary=220.0, voltage_secondary=110.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.1]],
                           dict(osm_id=20, voltage=220.0, circuits=1)),
    ]
    imported, logger = power_features_to_circuit(features)
    infer_power_transformers(imported, logger)
    assert len(imported.transformers2w) == 1
    assert imported.transformers2w[0].code == '11'


def test_nearby_station_and_line_fragments_reduce_disconnections(tmp_path: Path) -> None:
    """Join a nearby compatible station and adjacent same-source fragments.

    :param tmp_path: Temporary directory for a saved circuit.
    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0], dict(osm_id=10, voltage=220.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0002, 2.0], [1.01, 2.0]],
                           dict(osm_id=20, voltage=220.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0102, 2.0], [1.02, 2.0]],
                           dict(osm_id=20, voltage=220.0)),
    ]
    circuit, logger = power_features_to_circuit(features, endpoint_snap_m=50.0)
    station = next(site for site in circuit.substations if site.code == '10')
    assert circuit.lines[0].bus_from.substation is station
    assert circuit.lines[0].bus_to is circuit.lines[1].bus_from
    assert any('nearby line endpoint' in entry.msg for entry in logger.entries)
    assert any('nearby fragments' in entry.msg for entry in logger.entries)
    assert not circuit.lines[0].active and not circuit.lines[1].active
    unsnapped, _ = power_features_to_circuit(features, endpoint_snap_m=0.0)
    assert unsnapped.lines[0].bus_from.substation.code != '10'
    assert unsnapped.lines[0].bus_to is not unsnapped.lines[1].bus_from
    assert imported_island_count(circuit) == 1
    assert imported_island_count(unsnapped) == 3
    path: Path = tmp_path / 'snapped_osm.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(path)).open()
    assert restored.lines[0].bus_to is restored.lines[1].bus_from
    assert imported_island_count(restored) == 1


def imported_island_count(circuit: MultiCircuit) -> int:
    """Count structural components, treating imported inactive lines as present.

    :param circuit: Circuit whose line connectivity is being reviewed.
    :return: Number of structural components.
    """
    indices: dict[str, int] = {bus.idtag: index for index, bus in enumerate(circuit.buses)}
    rows: list[int] = list()
    columns: list[int] = list()
    for line in circuit.lines:
        rows.append(indices[line.bus_from.idtag])
        columns.append(indices[line.bus_to.idtag])
    adjacency = coo_matrix(([1] * len(rows), (rows, columns)), shape=(len(indices), len(indices))).tocsr()
    count: int
    count, _ = connected_components(adjacency, directed=False)
    return count


def test_endpoint_matching_rejects_ambiguous_or_incompatible_stations() -> None:
    """Keep nearby line ends separate when station identity or voltage is unclear.

    :return: None.
    """
    line: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.01, 2.0]],
                                            dict(osm_id=20, voltage=220.0))
    first: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0001, 2.0],
                                             dict(osm_id=10, voltage=220.0))
    second: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [0.9999, 2.0],
                                              dict(osm_id=11, voltage=220.0))
    ambiguous, logger = power_features_to_circuit([first, second, line], endpoint_snap_m=50.0)
    assert ambiguous.lines[0].bus_from.substation.code == ''
    assert any('multiple substations' in entry.msg for entry in logger.entries)
    second.properties['voltage'] = 110.0
    compatible, _ = power_features_to_circuit([first, second, line], endpoint_snap_m=50.0)
    assert compatible.lines[0].bus_from.substation.code == '10'
    first.properties['voltage'] = 330.0
    incompatible, _ = power_features_to_circuit([first, second, line], endpoint_snap_m=50.0)
    assert incompatible.lines[0].bus_from.substation.code == ''


def test_nearby_different_lines_do_not_get_connected() -> None:
    """Avoid joining nearby fragments that have different source IDs.

    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.01, 2.0]],
                           dict(osm_id=20, voltage=220.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0102, 2.0], [1.02, 2.0]],
                           dict(osm_id=21, voltage=220.0)),
    ]
    circuit, _ = power_features_to_circuit(features, endpoint_snap_m=50.0)
    assert circuit.lines[0].bus_to is not circuit.lines[1].bus_from


def test_connection_aggressiveness_selects_distinct_matching_policies() -> None:
    """Restrict, conservatively infer, or choose the nearest compatible endpoint.

    :return: None.
    """
    station: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0],
                                               dict(osm_id=10, voltage=220.0))
    first: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0002, 2.0], [1.01, 2.0]],
                                             dict(osm_id=20, voltage=220.0))
    second: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0102, 2.0], [1.02, 2.0]],
                                              dict(osm_id=21, voltage=220.0))
    source_only, _ = power_features_to_circuit([station, first, second], endpoint_snap_m=50.0,
                                                connection_aggressiveness=ConnectionAggressiveness.SameOsmLine)
    conservative, _ = power_features_to_circuit([station, first, second], endpoint_snap_m=50.0,
                                                 connection_aggressiveness=ConnectionAggressiveness.Conservative)
    nearest, logger = power_features_to_circuit([station, first, second], endpoint_snap_m=50.0,
                                                connection_aggressiveness=ConnectionAggressiveness.Nearest)
    assert source_only.lines[0].bus_from.substation.code == ''
    assert conservative.lines[0].bus_from.substation.code == '10'
    assert conservative.lines[0].bus_to is not conservative.lines[1].bus_from
    assert nearest.lines[0].bus_from.substation.code == '10'
    assert nearest.lines[0].bus_to is nearest.lines[1].bus_from
    assert imported_island_count(nearest) < imported_island_count(conservative)
    assert any('nearest compatible' in entry.msg for entry in logger.entries)
    second.properties['osm_id'] = 20
    matching_source, _ = power_features_to_circuit([first, second], endpoint_snap_m=50.0,
                                                    connection_aggressiveness=ConnectionAggressiveness.SameOsmLine)
    assert matching_source.lines[0].bus_to is matching_source.lines[1].bus_from


def test_nearest_mode_does_not_join_mismatched_voltages_or_create_short_line_loop() -> None:
    """Nearest matching preserves voltage compatibility and avoids inferred self-loops.

    :return: None.
    """
    features: list[PowerFeature] = [
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.01, 2.0]],
                           dict(osm_id=20, voltage=220.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0101, 2.0], [1.0102, 2.0]],
                           dict(osm_id=21, voltage=220.0)),
        make_power_feature(PowerLayer.Line, 'LineString', [[1.0102, 2.0001], [1.02, 2.0]],
                           dict(osm_id=22, voltage=110.0)),
    ]
    circuit, _ = power_features_to_circuit(features, endpoint_snap_m=50.0,
                                            connection_aggressiveness=ConnectionAggressiveness.Nearest)
    assert circuit.lines[1].bus_from is circuit.lines[0].bus_to
    assert circuit.lines[1].bus_from is not circuit.lines[1].bus_to
    assert circuit.lines[2].bus_from is not circuit.lines[1].bus_to


def test_repeat_import_reuses_saved_edited_objects_and_connects_new_line(tmp_path: Path) -> None:
    """Retain edited imported objects after reload and rebind new equipment to them.

    :param tmp_path: Temporary directory for the saved circuit.
    :return: None.
    """
    station: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0],
                                               dict(osm_id=10, voltage=220.0))
    line: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.0]],
                                            dict(osm_id=20, voltage=220.0))
    generator: PowerFeature = make_power_feature(PowerLayer.Generator, 'Point', [1.0, 2.0],
                                                 dict(osm_id=30, voltage=220.0, source='solar', output=5.0))
    original, _ = power_features_to_circuit([station, line, generator])
    original.substations[0].name = 'User station'
    original.substations[0].code = 'user station code'
    original.substations[0].comment = 'User station comment'
    original.lines[0].name = 'User line'
    original.lines[0].code = 'user line code'
    original.lines[0].comment = 'User line comment'
    original.lines[0].R = 0.42
    original.generators[0].Pmax = 123.0
    original.technologies[0].code = 'user technology code'
    path: Path = tmp_path / 'edited_osm.veragrid'
    assert not FileSave(original, str(path)).save().has_errors()
    target: MultiCircuit = FileOpen(str(path)).open()
    new_line: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [0.9, 2.0]],
                                                dict(osm_id=21, voltage=220.0))
    incoming, logger = power_features_to_circuit([station, line, generator, new_line])
    plan = reconcile_power_import(incoming, target, logger)
    assert incoming.substations[0].idtag in plan.skipped
    assert incoming.lines[0].idtag in plan.skipped and incoming.generators[0].idtag in plan.skipped
    assert incoming.technologies[0].idtag in plan.skipped
    assert incoming.lines[1].idtag not in plan.skipped
    assert incoming.lines[1].bus_from is target.lines[0].bus_from
    assert target.lines[0].name == 'User line' and target.lines[0].R == 0.42
    assert target.lines[0].code == 'user line code' and target.lines[0].comment == 'User line comment'
    assert target.substations[0].name == 'User station' and target.substations[0].comment == 'User station comment'
    assert target.generators[0].Pmax == 123.0
    assert target.technologies[0].code == 'user technology code'


def test_repeat_import_matches_legacy_random_ids_by_osm_provenance() -> None:
    """Recognize previously imported OSM objects created before stable IDs.

    :return: None.
    """
    station: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0],
                                               dict(osm_id=10, voltage=220.0))
    line: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.0]],
                                            dict(osm_id=20, voltage=220.0))
    target, _ = power_features_to_circuit([station, line])
    for group in (target.substations, target.voltage_levels, target.buses, target.lines):
        for device in group:
            device.idtag = uuid.uuid4().hex
    incoming, logger = power_features_to_circuit([station, line])
    plan = reconcile_power_import(incoming, target, logger)
    assert all(site.idtag in plan.skipped for site in incoming.substations)
    assert all(level.idtag in plan.skipped for level in incoming.voltage_levels)
    assert all(bus.idtag in plan.skipped for bus in incoming.buses)
    assert incoming.lines[0].idtag in plan.skipped


def test_new_import_refuses_to_change_an_edited_bus_voltage() -> None:
    """Do not attach a new line to an existing bus with a conflicting edited voltage.

    :return: None.
    """
    station: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0],
                                               dict(osm_id=10, voltage=220.0))
    first: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.0]],
                                             dict(osm_id=20, voltage=220.0))
    second: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [0.9, 2.0]],
                                              dict(osm_id=21, voltage=220.0))
    target, _ = power_features_to_circuit([station, first])
    existing_bus: Bus = target.lines[0].bus_from
    existing_bus.Vnom = 110.0
    repeated, repeated_log = power_features_to_circuit([station, first])
    plan = reconcile_power_import(repeated, target, repeated_log)
    assert repeated.lines[0].idtag in plan.skipped
    incoming, logger = power_features_to_circuit([station, first, second])
    with pytest.raises(ValueError, match='existing bus|Existing bus'):
        reconcile_power_import(incoming, target, logger)
    assert existing_bus.Vnom == 110.0 and len(target.lines) == 1


def test_repeat_import_reuses_a_manually_merged_osm_substation() -> None:
    """Retain source identities stored in a surviving merged substation's code.

    :return: None.
    """
    first: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.0, 2.0],
                                             dict(osm_id=10, voltage=220.0))
    second: PowerFeature = make_power_feature(PowerLayer.SubstationPoint, 'Point', [1.1, 2.0],
                                              dict(osm_id=11, voltage=110.0))
    target, _ = power_features_to_circuit([first, second])
    survivor = target.substations[0]
    removed = target.substations[1]
    survivor.code = '10,11'
    for level in target.voltage_levels:
        if level.substation is removed:
            level.substation = survivor
        else:
            pass
    for bus in target.buses:
        if bus.substation is removed:
            bus.substation = survivor
        else:
            pass
    target.substations.remove(removed)
    incoming, logger = power_features_to_circuit([first, second])
    plan = reconcile_power_import(incoming, target, logger)
    assert plan.existing[incoming.substations[0].idtag] is survivor
    assert plan.existing[incoming.substations[1].idtag] is survivor
    assert all(level.idtag in plan.skipped for level in incoming.voltage_levels)
    assert all(bus.idtag in plan.skipped for bus in incoming.buses)
    assert len(target.substations) == 1 and survivor.code == '10,11'


def test_skipped_changed_line_fragment_does_not_add_orphan_endpoints() -> None:
    """Skipping an unverified fragment must not create extra isolated buses.

    :return: None.
    """
    first: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.0]],
                                             dict(osm_id=20, voltage=220.0))
    different: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.2, 2.0], [1.3, 2.0]],
                                                 dict(osm_id=20, voltage=220.0))
    target, _ = power_features_to_circuit([first])
    incoming, logger = power_features_to_circuit([different])
    plan = reconcile_power_import(incoming, target, logger)
    assert incoming.lines[0].idtag in plan.skipped
    assert all(site.idtag in plan.skipped for site in incoming.substations)
    assert all(level.idtag in plan.skipped for level in incoming.voltage_levels)
    assert all(bus.idtag in plan.skipped for bus in incoming.buses)
    assert any('possible new or changed geometry' in entry.msg for entry in logger.entries)


def test_repeat_import_ignores_and_preserves_time_series_profiles() -> None:
    """Match objects even when their time axes and profiles differ completely.

    :return: None.
    """
    line: PowerFeature = make_power_feature(PowerLayer.Line, 'LineString', [[1.0, 2.0], [1.1, 2.0]],
                                            dict(osm_id=20, voltage=220.0))
    generator: PowerFeature = make_power_feature(PowerLayer.Generator, 'Point', [1.0, 2.0],
                                                 dict(osm_id=30, voltage=220.0, output=5.0))
    target, _ = power_features_to_circuit([line, generator])
    incoming, logger = power_features_to_circuit([line, generator])
    target.create_profiles(steps=2, step_length=1, step_unit='h')
    incoming.create_profiles(steps=3, step_length=1, step_unit='h')
    target.lines[0].active_prof.set(np.array([True, False]))
    target.generators[0].P_prof.set(np.array([10.0, 20.0]))
    incoming.lines[0].active_prof.set(np.array([False, False, True]))
    incoming.generators[0].P_prof.set(np.array([30.0, 40.0, 50.0]))
    existing_line_profile = target.lines[0].active_prof
    existing_generator_profile = target.generators[0].P_prof
    existing_times = target.time_profile.copy()
    plan = reconcile_power_import(incoming, target, logger)
    assert incoming.lines[0].idtag in plan.skipped
    assert incoming.generators[0].idtag in plan.skipped
    assert target.lines[0].active_prof is existing_line_profile
    assert target.generators[0].P_prof is existing_generator_profile
    np.testing.assert_array_equal(target.lines[0].active_prof.toarray(), [True, False])
    np.testing.assert_array_equal(target.generators[0].P_prof.toarray(), [10.0, 20.0])
    assert target.time_profile.equals(existing_times)
