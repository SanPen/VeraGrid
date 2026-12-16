# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Run the OSM infrastructure import away from the GUI thread."""

from PySide6.QtCore import QObject, QRunnable, Signal

from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_infrastructure import extract_power_area
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_to_circuit import power_features_to_circuit, ConnectionAggressiveness
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_area import filter_power_area
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_grid_assembly import assemble_osm_transmission
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.basic_structures import Logger


class PowerImportSignals(QObject):
    """Deliver a finished import or an error to the map."""

    succeeded = Signal(object, object)
    failed = Signal(str)


class PowerImportWorker(QRunnable):
    """Fetch visible tiles and assemble an independent circuit."""

    def __init__(self, west: float, south: float, east: float, north: float,
                 zoom: int, cache_dir: str, skip_percent: float, endpoint_snap_m: float = 50.0,
                 connection_aggressiveness: ConnectionAggressiveness = ConnectionAggressiveness.Conservative,
                 assemble: bool = False, minimum_voltage: float = 60.0, maximum_gap_km: float = 5.0,
                 frequency: float = 50.0) -> None:
        """Keep the immutable import settings for the worker.

        :param west: Western longitude.
        :param south: Southern latitude.
        :param east: Eastern longitude.
        :param north: Northern latitude.
        :param zoom: Vector tile zoom.
        :param cache_dir: Vector tile cache directory.
        :param skip_percent: Percentage of intermediate waypoints to omit.
        :param endpoint_snap_m: Maximum inferred endpoint connection distance in metres.
        :param connection_aggressiveness: Policy for inferred endpoint connections.
        :return: None.
        """
        super().__init__()
        self.west: float = west
        self.south: float = south
        self.east: float = east
        self.north: float = north
        self.zoom: int = zoom
        self.cache_dir: str = cache_dir
        self.skip_percent: float = skip_percent
        self.endpoint_snap_m: float = endpoint_snap_m
        self.connection_aggressiveness: ConnectionAggressiveness = connection_aggressiveness
        self.assemble: bool = assemble
        self.minimum_voltage: float = minimum_voltage
        self.maximum_gap_km: float = maximum_gap_km
        self.frequency: float = frequency
        self.signals: PowerImportSignals = PowerImportSignals()

    def run(self) -> None:
        """Fetch and convert features without touching the live circuit.

        :return: None.
        """
        try:
            features = extract_power_area(self.west, self.south, self.east, self.north, self.zoom, self.cache_dir)
            features = filter_power_area(features, self.west, self.south, self.east, self.north)
            circuit: MultiCircuit
            logger: Logger
            if self.assemble:
                circuit, logger = assemble_osm_transmission(features, self.minimum_voltage, self.maximum_gap_km,
                                                            self.frequency, self.endpoint_snap_m, self.skip_percent)
            else:
                circuit, logger = power_features_to_circuit(features, waypoint_skip_percent=self.skip_percent,
                                                            endpoint_snap_m=self.endpoint_snap_m,
                                                            connection_aggressiveness=self.connection_aggressiveness)
            self.signals.succeeded.emit(circuit, logger)
        except Exception as error:
            self.signals.failed.emit(str(error))
