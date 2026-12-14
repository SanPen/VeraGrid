# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Limit extracted vector features to a selected geographic rectangle."""

from typing import Any

from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_infrastructure import PowerFeature
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_to_circuit import ring_contains


def clip_power_segment(first: list[float], second: list[float], west: float, south: float,
                       east: float, north: float) -> tuple[list[float], list[float]] | None:
    """Clip a geographic segment to a rectangle using parametric bounds.

    :param first: First longitude and latitude.
    :param second: Second longitude and latitude.
    :param west: Western longitude.
    :param south: Southern latitude.
    :param east: Eastern longitude.
    :param north: Northern latitude.
    :return: Clipped endpoints, or None when disjoint.
    """
    dx: float = second[0] - first[0]
    dy: float = second[1] - first[1]
    lower: float = 0.0
    upper: float = 1.0
    for direction, distance in ((-dx, first[0] - west), (dx, east - first[0]),
                                (-dy, first[1] - south), (dy, north - first[1])):
        if direction == 0.0:
            if distance < 0.0:
                return None
            else:
                pass
        else:
            ratio: float = distance / direction
            if direction < 0.0:
                lower = max(lower, ratio)
            else:
                upper = min(upper, ratio)
            if lower > upper:
                return None
            else:
                pass
    return ([first[0] + lower * dx, first[1] + lower * dy],
            [first[0] + upper * dx, first[1] + upper * dy])


def clip_power_lines(points: list[list[float]], west: float, south: float, east: float,
                     north: float) -> list[list[list[float]]]:
    """Clip a polyline into its connected portions inside the selected area.

    :param points: Ordered geographic points.
    :param west: Western longitude.
    :param south: Southern latitude.
    :param east: Eastern longitude.
    :param north: Northern latitude.
    :return: Nonempty clipped line fragments.
    """
    parts: list[list[list[float]]] = list()
    current: list[list[float]] = list()
    for index in range(1, len(points)):
        segment: tuple[list[float], list[float]] | None = clip_power_segment(
            points[index - 1], points[index], west, south, east, north)
        if segment is None or segment[0] == segment[1]:
            if len(current) > 1:
                parts.append(current)
            else:
                pass
            current = list()
        elif current and current[-1] == segment[0]:
            current.append(segment[1])
        else:
            if len(current) > 1:
                parts.append(current)
            else:
                pass
            current = list((segment[0], segment[1]))
    if len(current) > 1:
        parts.append(current)
    else:
        pass
    return parts


def power_polygon_intersects(polygon: list[Any], west: float, south: float, east: float, north: float) -> bool:
    """Check whether a polygon, including holes, intersects the selected box.

    :param polygon: Polygon rings in longitude and latitude.
    :param west: Western longitude.
    :param south: Southern latitude.
    :param east: Eastern longitude.
    :param north: Northern latitude.
    :return: Whether the polygon intersects the box.
    """
    for ring in polygon:
        for point in ring:
            if west <= point[0] <= east and south <= point[1] <= north:
                return True
            else:
                pass
        for index in range(len(ring)):
            if clip_power_segment(ring[index - 1], ring[index], west, south, east, north) is not None:
                return True
            else:
                pass
    if polygon:
        for corner in ((west, south), (east, south), (east, north), (west, north)):
            if ring_contains(corner, polygon[0]) and not any(ring_contains(corner, ring) for ring in polygon[1:]):
                return True
            else:
                pass
    else:
        pass
    return False


def filter_power_area(features: list[PowerFeature], west: float, south: float,
                      east: float, north: float) -> list[PowerFeature]:
    """Filter points and footprints and clip lines to the selected map area.

    Footprints that intersect the rectangle retain their complete tile geometry
    so they can still associate line endpoints with their substations.

    :param features: Features extracted from intersecting tiles.
    :param west: Western longitude.
    :param south: Southern latitude.
    :param east: Eastern longitude.
    :param north: Northern latitude.
    :return: Features intersecting the chosen rectangle.
    """
    selected: list[PowerFeature] = list()
    for feature in features:
        coordinates: list[Any] = feature.coordinates
        if feature.geometry_type == 'Point':
            if len(coordinates) == 2 and west <= coordinates[0] <= east and south <= coordinates[1] <= north:
                selected.append(feature)
            else:
                pass
        elif feature.geometry_type in ('LineString', 'MultiLineString'):
            lines: list[Any] = [coordinates] if feature.geometry_type == 'LineString' else coordinates
            for line in lines:
                for part in clip_power_lines(line, west, south, east, north):
                    selected.append(PowerFeature(feature.layer, feature.feature_id, 'LineString', part,
                                                 feature.properties, feature.zoom, feature.tile_x, feature.tile_y))
        elif feature.geometry_type == 'Polygon':
            if power_polygon_intersects(coordinates, west, south, east, north):
                selected.append(feature)
            else:
                pass
        elif feature.geometry_type == 'MultiPolygon':
            if any(power_polygon_intersects(polygon, west, south, east, north) for polygon in coordinates):
                selected.append(feature)
            else:
                pass
        else:
            pass
    return selected
