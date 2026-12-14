# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import numpy as np

from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_geometry import RoutingGeometry
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_scene_geometry import RoutingSegmentObstacle


def count_segment_crossings(
        start_x: np.ndarray,
        start_y: np.ndarray,
        end_x: np.ndarray,
        end_y: np.ndarray,
        obstacle_segments: tuple[RoutingSegmentObstacle, ...],
        geometry: RoutingGeometry,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Count, for many segments at once, the foreign wire segments each one touches.

    The rule is the one of ``RoutingConstraintEngine.segment_intersects_other_connection``
    applied to every pair: collinear segments touch when their lines are within
    the alignment tolerance and their closed extents overlap; perpendicular
    segments touch when their crossing point lies on both closed segments;
    a segment without an orthogonal axis touches nothing.

    :param start_x: Start x coordinate of every segment.
    :param start_y: Start y coordinate of every segment.
    :param end_x: End x coordinate of every segment.
    :param end_y: End y coordinate of every segment.
    :param obstacle_segments: Segments of the other connections.
    :param geometry: Geometry giving the alignment tolerance and numerical epsilon.
    :return: Number of touched obstacles for every segment, and how many of
        them are parallel to it, that is, touched along a shared line.
    """
    # Largest number of edge-obstacle pairs compared in one block. It bounds
    # the memory of the comparison matrices in very large diagrams.
    maximum_pairs_per_block: int = 2_000_000
    segment_count: int = int(start_x.shape[0])
    crossing_counts: np.ndarray = np.zeros(segment_count, dtype=np.int64)
    along_counts: np.ndarray = np.zeros(segment_count, dtype=np.int64)
    threshold: float = geometry.get_visual_alignment_threshold()
    epsilon: float = geometry.get_numerical_epsilon()
    if segment_count == 0 or len(obstacle_segments) == 0:
        return crossing_counts, along_counts
    else:
        pass

    # Obstacle coordinates in one array per column.
    obstacle_count: int = len(obstacle_segments)
    obstacle_start_x: np.ndarray = np.empty(obstacle_count, dtype=np.float64)
    obstacle_start_y: np.ndarray = np.empty(obstacle_count, dtype=np.float64)
    obstacle_end_x: np.ndarray = np.empty(obstacle_count, dtype=np.float64)
    obstacle_end_y: np.ndarray = np.empty(obstacle_count, dtype=np.float64)
    obstacle_index: int
    obstacle_segment: RoutingSegmentObstacle
    for obstacle_index, obstacle_segment in enumerate(obstacle_segments):
        obstacle_start_x[obstacle_index] = obstacle_segment.get_start_position().get_x()
        obstacle_start_y[obstacle_index] = obstacle_segment.get_start_position().get_y()
        obstacle_end_x[obstacle_index] = obstacle_segment.get_end_position().get_x()
        obstacle_end_y[obstacle_index] = obstacle_segment.get_end_position().get_y()

    # Only obstacles near the box of all segments can touch any of them: a
    # touching obstacle shares a point with a segment, or lies within the
    # alignment tolerance of it when both are collinear.
    near_segments: np.ndarray = (
        (np.maximum(obstacle_start_x, obstacle_end_x) >= np.minimum(start_x, end_x).min() - threshold)
        & (np.minimum(obstacle_start_x, obstacle_end_x) <= np.maximum(start_x, end_x).max() + threshold)
        & (np.maximum(obstacle_start_y, obstacle_end_y) >= np.minimum(start_y, end_y).min() - threshold)
        & (np.minimum(obstacle_start_y, obstacle_end_y) <= np.maximum(start_y, end_y).max() + threshold)
    )
    obstacle_start_x = obstacle_start_x[near_segments]
    obstacle_start_y = obstacle_start_y[near_segments]
    obstacle_end_x = obstacle_end_x[near_segments]
    obstacle_end_y = obstacle_end_y[near_segments]
    near_obstacle_count: int = int(obstacle_start_x.shape[0])
    if near_obstacle_count == 0:
        return crossing_counts, along_counts
    else:
        pass

    obstacle_horizontal: np.ndarray
    obstacle_vertical: np.ndarray
    obstacle_horizontal, obstacle_vertical = _classify_axes(
        start_x=obstacle_start_x,
        start_y=obstacle_start_y,
        end_x=obstacle_end_x,
        end_y=obstacle_end_y,
        threshold=threshold,
        epsilon=epsilon,
    )
    segment_horizontal: np.ndarray
    segment_vertical: np.ndarray
    segment_horizontal, segment_vertical = _classify_axes(
        start_x=start_x,
        start_y=start_y,
        end_x=end_x,
        end_y=end_y,
        threshold=threshold,
        epsilon=epsilon,
    )
    obstacle_minimum_x: np.ndarray = np.minimum(obstacle_start_x, obstacle_end_x)
    obstacle_maximum_x: np.ndarray = np.maximum(obstacle_start_x, obstacle_end_x)
    obstacle_minimum_y: np.ndarray = np.minimum(obstacle_start_y, obstacle_end_y)
    obstacle_maximum_y: np.ndarray = np.maximum(obstacle_start_y, obstacle_end_y)
    segment_minimum_x: np.ndarray = np.minimum(start_x, end_x)
    segment_maximum_x: np.ndarray = np.maximum(start_x, end_x)
    segment_minimum_y: np.ndarray = np.minimum(start_y, end_y)
    segment_maximum_y: np.ndarray = np.maximum(start_y, end_y)

    # Segments are compared in blocks so the pair matrices stay bounded.
    block_size: int = max(1, maximum_pairs_per_block // near_obstacle_count)
    block_start: int
    for block_start in range(0, segment_count, block_size):
        block_end: int = min(segment_count, block_start + block_size)
        # Rows are segments of this block, columns are obstacles.
        row_horizontal: np.ndarray = segment_horizontal[block_start:block_end, np.newaxis]
        row_vertical: np.ndarray = segment_vertical[block_start:block_end, np.newaxis]
        row_start_x: np.ndarray = start_x[block_start:block_end, np.newaxis]
        row_start_y: np.ndarray = start_y[block_start:block_end, np.newaxis]
        row_minimum_x: np.ndarray = segment_minimum_x[block_start:block_end, np.newaxis]
        row_maximum_x: np.ndarray = segment_maximum_x[block_start:block_end, np.newaxis]
        row_minimum_y: np.ndarray = segment_minimum_y[block_start:block_end, np.newaxis]
        row_maximum_y: np.ndarray = segment_maximum_y[block_start:block_end, np.newaxis]

        # Two horizontal segments: same line within tolerance, overlapping x extents.
        both_horizontal: np.ndarray = (
            row_horizontal
            & obstacle_horizontal
            & (np.abs(row_start_y - obstacle_start_y) <= threshold)
            & (np.maximum(row_minimum_x, obstacle_minimum_x) <= np.minimum(row_maximum_x, obstacle_maximum_x))
        )
        # Two vertical segments: same line within tolerance, overlapping y extents.
        both_vertical: np.ndarray = (
            row_vertical
            & obstacle_vertical
            & (np.abs(row_start_x - obstacle_start_x) <= threshold)
            & (np.maximum(row_minimum_y, obstacle_minimum_y) <= np.minimum(row_maximum_y, obstacle_maximum_y))
        )
        # Horizontal segment and vertical obstacle: their crossing point lies on both.
        horizontal_on_vertical: np.ndarray = (
            row_horizontal
            & obstacle_vertical
            & (row_minimum_x <= obstacle_start_x)
            & (obstacle_start_x <= row_maximum_x)
            & (obstacle_minimum_y <= row_start_y)
            & (row_start_y <= obstacle_maximum_y)
        )
        # Vertical segment and horizontal obstacle: their crossing point lies on both.
        vertical_on_horizontal: np.ndarray = (
            row_vertical
            & obstacle_horizontal
            & (obstacle_minimum_x <= row_start_x)
            & (row_start_x <= obstacle_maximum_x)
            & (row_minimum_y <= obstacle_start_y)
            & (obstacle_start_y <= row_maximum_y)
        )
        crossing_counts[block_start:block_end] = (
            both_horizontal | both_vertical | horizontal_on_vertical | vertical_on_horizontal
        ).sum(axis=1)
        along_counts[block_start:block_end] = (both_horizontal | both_vertical).sum(axis=1)
    return crossing_counts, along_counts


def _classify_axes(
        start_x: np.ndarray,
        start_y: np.ndarray,
        end_x: np.ndarray,
        end_y: np.ndarray,
        threshold: float,
        epsilon: float,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Classify many segments as horizontal or vertical like ``RoutingGeometry.derive_axis``.

    :param start_x: Start x coordinates.
    :param start_y: Start y coordinates.
    :param end_x: End x coordinates.
    :param end_y: End y coordinates.
    :param threshold: Visual alignment tolerance.
    :param epsilon: Numerical tolerance for a degenerate segment.
    :return: Horizontal mask and vertical mask; a segment in neither has no axis.
    """
    delta_x: np.ndarray = np.abs(start_x - end_x)
    delta_y: np.ndarray = np.abs(start_y - end_y)
    same_x: np.ndarray = delta_x <= threshold
    same_y: np.ndarray = delta_y <= threshold

    # A short segment aligned on both axes takes its longer extent, unless it
    # is a single point, which has no axis.
    short_segment: np.ndarray = same_x & same_y & ~((delta_x <= epsilon) & (delta_y <= epsilon))
    horizontal: np.ndarray = (same_y & ~same_x) | (short_segment & (delta_x >= delta_y))
    vertical: np.ndarray = (same_x & ~same_y) | (short_segment & (delta_x < delta_y))
    return horizontal, vertical
