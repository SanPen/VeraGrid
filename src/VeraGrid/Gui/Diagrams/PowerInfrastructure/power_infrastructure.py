# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Extract geographic power features from OpenInfraMap vector tiles.

Tiles are display data: geometry may be clipped, generalized or duplicated
between tiles, and feature IDs are not guaranteed to be OSM object IDs.
"""

import gzip
import io
import math
import time
from enum import Enum
from pathlib import Path
from typing import Any

from VeraGrid.Gui.Diagrams.MapWidget.Tiles.vector_tile_decoder import decode
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.vector_tile_worker import cache_map_data, download_map_data


class PowerLayer(Enum):
    """OpenInfraMap power layers exposed for extraction."""

    Line = 'power_line'
    Plant = 'power_plant'
    PlantPoint = 'power_plant_point'
    Generator = 'power_generator'
    GeneratorArea = 'power_generator_area'
    Substation = 'power_substation'
    SubstationPoint = 'power_substation_point'
    Transformer = 'power_transformer'
    Switch = 'power_switch'
    Compensator = 'power_compensator'
    Tower = 'power_tower'
    PortalWay = 'power_portal_way'


class PowerFeature:
    """One unmerged feature fragment from an OpenInfraMap power tile."""

    __slots__ = ('layer', 'feature_id', 'geometry_type', 'coordinates', 'properties', 'zoom', 'tile_x', 'tile_y')

    def __init__(self, layer: PowerLayer, feature_id: int, geometry_type: str, coordinates: list[Any],
                 properties: dict[str, Any], zoom: int, tile_x: int, tile_y: int) -> None:
        """Keep source attributes and geographic geometry together.

        :param layer: Original vector tile layer.
        :param feature_id: Vector tile feature ID; not necessarily an OSM ID.
        :param geometry_type: GeoJSON geometry type.
        :param coordinates: Longitude/latitude coordinates in GeoJSON nesting order.
        :param properties: Attributes actually provided by the tile.
        :param zoom: Source tile zoom.
        :param tile_x: Source tile column.
        :param tile_y: Source tile row.
        :return: None.
        """
        self.layer: PowerLayer = layer
        self.feature_id: int = feature_id
        self.geometry_type: str = geometry_type
        self.coordinates: list[Any] = coordinates
        self.properties: dict[str, Any] = properties
        self.zoom: int = zoom
        self.tile_x: int = tile_x
        self.tile_y: int = tile_y


def geographic_coordinates(coordinates: list[Any], extent: int, zoom: int, tile_x: int, tile_y: int) -> list[Any]:
    """Convert a decoded geometry's tile-local coordinates to longitude and latitude.

    :param coordinates: Point or nested GeoJSON coordinate lists.
    :param extent: Vector tile coordinate extent.
    :param zoom: Source tile zoom.
    :param tile_x: Source tile column.
    :param tile_y: Source tile row.
    :return: Coordinates in longitude/latitude order, preserving geometry nesting.
    """
    if len(coordinates) == 2 and isinstance(coordinates[0], (int, float)) and isinstance(coordinates[1], (int, float)):
        tile_count: int = 2 ** zoom
        x: float = (tile_x + coordinates[0] / extent) / tile_count
        y: float = (tile_y + coordinates[1] / extent) / tile_count
        longitude: float = x * 360.0 - 180.0
        latitude: float = math.degrees(2.0 * math.atan(math.tanh(math.pi * (1.0 - 2.0 * y) / 2.0)))
        return list((longitude, latitude))
    else:
        return [geographic_coordinates(part, extent, zoom, tile_x, tile_y) for part in coordinates]


def extract_power_tile(zoom: int, tile_x: int, tile_y: int, cache_dir: str) -> list[PowerFeature]:
    """Read or fetch one OpenInfraMap power tile and extract its features.

    The cache directory is the ``openfreemap_vectors`` directory used by the
    map worker. Stale cached data is used if the provider cannot be reached.
    Returned records are individual tile fragments; callers must not assume
    that features from multiple tiles are distinct or electrically connected.

    :param zoom: Source zoom from 0 to 17.
    :param tile_x: Web Mercator tile column.
    :param tile_y: Web Mercator tile row.
    :param cache_dir: Existing vector cache root.
    :return: Power infrastructure feature fragments and their attributes.
    :raises ValueError: If tile coordinates or downloaded data are invalid.
    :raises OSError: If the tile is unavailable and no cached copy exists.
    """
    if not 0 <= zoom <= 17 or not 0 <= tile_x < 2 ** zoom or not 0 <= tile_y < 2 ** zoom:
        raise ValueError('Invalid OpenInfraMap tile coordinates')
    else:
        pass
    path: Path = Path(cache_dir) / 'openinframap' / 'power' / str(zoom) / str(tile_x) / f'{tile_y}.pbf'
    payload: bytes | None = None
    fresh: bool = False
    downloaded: bool = False
    try:
        with path.open('rb') as cached_file:
            payload = cached_file.read(16777217)
        fresh = time.time() - path.stat().st_mtime < 604800.0
    except OSError:
        pass
    if not fresh:
        try:
            payload = download_map_data(f'https://openinframap.org/map/power/{zoom}/{tile_x}/{tile_y}.pbf', 16777216)
            downloaded = True
        except OSError:
            if payload is None:
                raise
            else:
                pass
    else:
        pass
    if payload is None or len(payload) > 16777216:
        raise ValueError('OpenInfraMap tile exceeds the download size limit')
    else:
        pass
    raw_payload: bytes = payload
    if payload[:2] == b'\x1f\x8b':
        with gzip.GzipFile(fileobj=io.BytesIO(payload)) as compressed:
            payload = compressed.read(16777217)
    else:
        pass
    if len(payload) > 16777216:
        raise ValueError('OpenInfraMap tile exceeds the decode size limit')
    else:
        pass
    layers: dict[str, Any] = decode(payload)
    if downloaded:
        # Cache the received bytes only after the tile has decoded successfully.
        cache_map_data(path, raw_payload)
    else:
        pass
    result: list[PowerFeature] = list()
    for layer_type in PowerLayer:
        layer: dict[str, Any] | None = layers.get(layer_type.value, None)
        if layer is not None:
            extent: int = layer['extent']
            for feature in layer['features']:
                geometry: dict[str, Any] = feature['geometry']
                result.append(PowerFeature(layer=layer_type, feature_id=feature['id'],
                                           geometry_type=geometry['type'],
                                           coordinates=geographic_coordinates(geometry['coordinates'], extent,
                                                                              zoom, tile_x, tile_y),
                                           properties=feature['properties'], zoom=zoom, tile_x=tile_x, tile_y=tile_y))
        else:
            pass
    return result


def extract_power_area(west: float, south: float, east: float, north: float,
                       zoom: int, cache_dir: str) -> list[PowerFeature]:
    """Extract power features from tiles covering a geographic bounding box.

    The result contains complete tile fragments, including features outside the
    requested box and possible duplicates. Areas crossing the antimeridian must
    be requested as two boxes; each request is limited to 256 tiles.

    :param west: Western longitude in degrees.
    :param south: Southern latitude in degrees.
    :param east: Eastern longitude in degrees.
    :param north: Northern latitude in degrees.
    :param zoom: Source zoom from 0 to 17; higher zooms contain more detail.
    :param cache_dir: Existing vector cache root.
    :return: Power features from the tiles intersecting the box.
    :raises ValueError: If the bounding box or zoom is invalid or too large.
    :raises OSError: If a tile cannot be fetched and no cached copy exists.
    """
    if not (-180.0 <= west < east <= 180.0 and -85.05112878 <= south < north <= 85.05112878
            and 0 <= zoom <= 17):
        raise ValueError('Invalid OpenInfraMap area or zoom')
    else:
        pass
    tile_count: int = 2 ** zoom
    first_x: int = max(0, min(tile_count - 1, int((west + 180.0) / 360.0 * tile_count)))
    last_x: int = max(0, min(tile_count - 1, int((east + 180.0) / 360.0 * tile_count)))
    first_y: int = max(0, min(tile_count - 1, int(
        (1.0 - math.asinh(math.tan(math.radians(north))) / math.pi) / 2.0 * tile_count)))
    last_y: int = max(0, min(tile_count - 1, int(
        (1.0 - math.asinh(math.tan(math.radians(south))) / math.pi) / 2.0 * tile_count)))
    if (last_x - first_x + 1) * (last_y - first_y + 1) > 256:
        raise ValueError('OpenInfraMap area exceeds the 256 tile limit')
    else:
        pass
    features: list[PowerFeature] = list()
    for tile_x in range(first_x, last_x + 1):
        for tile_y in range(first_y, last_y + 1):
            features.extend(extract_power_tile(zoom, tile_x, tile_y, cache_dir))
    return features
