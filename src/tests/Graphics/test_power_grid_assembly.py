# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise the OSM-to-connected-transmission-grid workflow."""

from pathlib import Path

from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_infrastructure import PowerFeature, PowerLayer
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_grid_assembly import assemble_osm_transmission
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_circuit_enrichment import active_topology
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver
from VeraGridEngine.Simulations.PowerFlow.power_flow_options import PowerFlowOptions
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_import_reconcile import (reconcile_power_import,
                                                                              validate_assembled_power_import)
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
import pytest


def test_assemble_nearby_osm_fragments_and_run_power_flow(tmp_path: Path) -> None:
    """Connect, parameterize, save and solve an OSM transmission estimate.

    :param tmp_path: Temporary directory for the assembled project.
    :return: None.
    """
    features: list[PowerFeature] = [
        PowerFeature(PowerLayer.Line, 1, 'LineString', [[0.0, 0.0], [0.01, 0.0]],
                     dict(osm_id=1, voltage=66.0), 12, 1, 1),
        PowerFeature(PowerLayer.Line, 2, 'LineString', [[0.011, 0.0], [0.02, 0.0]],
                     dict(osm_id=2, voltage=66.0), 12, 1, 1),
        PowerFeature(PowerLayer.Line, 3, 'LineString', [[0.0, 1.0], [0.01, 1.0]],
                     dict(osm_id=3, voltage=20.0), 12, 1, 1),
        PowerFeature(PowerLayer.PlantPoint, 4, 'Point', [0.01, 0.0],
                     dict(osm_id=4, output='120.0', name='Mapped plant'), 12, 1, 1),
    ]
    circuit, logger = assemble_osm_transmission(features, 60.0, 0.2, 50.0, endpoint_snap_m=0.0)
    assert len(circuit.lines) == 3 and all(line.active and line.X > 0.0 for line in circuit.lines)
    assert all(line.rate == 0.0 for line in circuit.lines)
    assert len(circuit.generators) == 1 and circuit.generators[0].Pmax == 120.0
    assert not circuit.generators[0].active
    roots = active_topology(circuit, False, False)
    assert len({roots[bus.idtag] for bus in circuit.buses}) == 1
    assert any('inferred island connection' in entry.msg for entry in logger.entries)
    repeated, _ = assemble_osm_transmission(features, 60.0, 0.2, 50.0, endpoint_snap_m=0.0)
    assert {line.idtag for line in circuit.lines} == {line.idtag for line in repeated.lines}
    path: Path = tmp_path / 'assembled.veragrid'
    assert not FileSave(circuit, str(path)).save().has_errors()
    restored = FileOpen(str(path)).open()
    driver: PowerFlowDriver = PowerFlowDriver(restored, PowerFlowOptions())
    driver.run()
    assert driver.results.converged


def test_distribution_tower_and_transformer_estimates() -> None:
    """Use editable fallback templates for a mapped 66/20 kV connection.

    :return: None.
    """
    features: list[PowerFeature] = [
        PowerFeature(PowerLayer.SubstationPoint, 1, 'Point', [1.0, 2.0],
                     dict(osm_id=1), 12, 1, 1),
        PowerFeature(PowerLayer.Line, 2, 'LineString', [[1.0, 2.0], [1.02, 2.0]],
                     dict(osm_id=2, voltage=66.0), 12, 1, 1),
        PowerFeature(PowerLayer.Line, 3, 'LineString', [[1.0, 2.0], [0.98, 2.0]],
                     dict(osm_id=3, voltage=20.0), 12, 1, 1),
    ]
    circuit, logger = assemble_osm_transmission(features, 11.0, 0.1, 50.0, endpoint_snap_m=0.0)
    assert len(circuit.overhead_line_types) == 1 and len(circuit.wire_types) == 1
    assert len(circuit.transformers2w) == 1 and circuit.transformers2w[0].active
    assert circuit.transformers2w[0].template.name == 'Estimated 66/20 kV'
    assert all(line.active and line.X > 0.0 for line in circuit.lines)
    assert any('Estimated transformer from catalogue' in entry.msg for entry in logger.entries)


def test_assembled_import_rejects_disconnected_existing_grid() -> None:
    """Keep the existing project unchanged when merging would leave multiple islands.

    :return: None.
    """
    feature: PowerFeature = PowerFeature(PowerLayer.Line, 1, 'LineString', [[1.0, 2.0], [1.01, 2.0]],
                                         dict(osm_id=1, voltage=20.0), 12, 1, 1)
    imported, logger = assemble_osm_transmission([feature], 11.0, 0.2, 50.0)
    target: MultiCircuit = MultiCircuit()
    old: Bus = Bus(name='Existing isolated bus', Vnom=20.0)
    target.add_bus(old)
    plan = reconcile_power_import(imported, target, logger)
    with pytest.raises(ValueError, match='2 active electrical islands'):
        validate_assembled_power_import(imported, target, plan)
    assert target.buses == [old] and not target.lines
