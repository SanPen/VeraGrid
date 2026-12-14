# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import heapq

from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_elements import RoutingPoint
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_geometry import RoutingGeometry
from VeraGridEngine.enumerations import RoutingPortSide


class RoutingBendBounds:
    """
    Fewest bends any route between two ports can have, whatever the obstacles.

    Obstacles only remove routes, so no valid route bends less than the best
    route of an empty diagram. A route already at that minimum cannot be
    simplified, and searching for a simpler one is pointless.

    :return: None.
    """

    __slots__ = ("_minimum_bends", "_minimum_bends_with_turn")

    def __init__(self, minimum_bends: int, minimum_bends_with_turn: int) -> None:
        """
        Build one pair of bend bounds.

        :param minimum_bends: Fewest bends of any route.
        :param minimum_bends_with_turn: Fewest bends of any route that is not one straight line.
        :return: None.
        """
        self._minimum_bends: int = minimum_bends
        self._minimum_bends_with_turn: int = minimum_bends_with_turn

    def get_minimum_bends(self) -> int:
        """
        Return the fewest bends of any route between the two ports.

        :return: Minimum bend count.
        """
        return self._minimum_bends

    def get_minimum_bends_with_turn(self) -> int:
        """
        Return the fewest bends of any route that is not one straight line.

        :return: Minimum bend count once at least one turn is made.
        """
        return self._minimum_bends_with_turn


def build_route_bend_bounds(
        source_position: RoutingPoint,
        source_port_side: RoutingPortSide,
        destination_position: RoutingPoint,
        destination_port_side: RoutingPortSide,
        grid_spacing: float | None,
) -> RoutingBendBounds:
    """
    Compute the bend bounds of every route between two ports in an empty diagram.

    A route leaves the source continuation in the outward direction of the
    source port and reaches the destination continuation heading into the
    destination port. Bends are counted like ``RoutingGraph.count_bends``,
    which treats coordinates closer than the alignment tolerance as aligned,
    so every combination of snapping such nearly equal coordinates is tried
    and the lowest bound kept: the result never exceeds the real count.

    :param source_position: Source port position.
    :param source_port_side: Physical side of the source port.
    :param destination_position: Destination port position.
    :param destination_port_side: Physical side of the destination port.
    :param grid_spacing: Diagram grid spacing, or ``None`` without a grid.
    :return: Bend bounds of the connection.
    """
    geometry: RoutingGeometry = RoutingGeometry()
    threshold: float = geometry.get_visual_alignment_threshold()

    # The free part of a route runs between the two continuations, exactly as
    # in the route builder.
    source_continuation: RoutingPoint = geometry.build_stub_continuation_point(
        stub_position=geometry.build_port_stub_point(port_position=source_position, port_side=source_port_side),
        port_side=source_port_side,
        grid_spacing=grid_spacing,
    )
    destination_continuation: RoutingPoint = geometry.build_stub_continuation_point(
        stub_position=geometry.build_port_stub_point(
            port_position=destination_position,
            port_side=destination_port_side,
        ),
        port_side=destination_port_side,
        grid_spacing=grid_spacing,
    )
    start_direction: tuple[int, int] = _build_outward_direction(port_side=source_port_side)
    destination_outward: tuple[int, int] = _build_outward_direction(port_side=destination_port_side)
    end_direction: tuple[int, int] = (-destination_outward[0], -destination_outward[1])

    # Nearly equal coordinates may count as aligned, so both readings are tried.
    end_x_values: list[float] = list((destination_continuation.get_x(),))
    difference_x: float = abs(destination_continuation.get_x() - source_continuation.get_x())
    if 0.0 < difference_x <= threshold:
        end_x_values.append(source_continuation.get_x())
    else:
        pass
    end_y_values: list[float] = list((destination_continuation.get_y(),))
    difference_y: float = abs(destination_continuation.get_y() - source_continuation.get_y())
    if 0.0 < difference_y <= threshold:
        end_y_values.append(source_continuation.get_y())
    else:
        pass

    minimum_bends: int | None = None
    minimum_bends_with_turn: int | None = None
    end_x: float
    end_y: float
    for end_x in end_x_values:
        for end_y in end_y_values:
            variant_bounds: tuple[int, int] = _search_minimum_bends(
                start_x=source_continuation.get_x(),
                start_y=source_continuation.get_y(),
                end_x=end_x,
                end_y=end_y,
                start_direction=start_direction,
                end_direction=end_direction,
            )
            if minimum_bends is None or variant_bounds[0] < minimum_bends:
                minimum_bends = variant_bounds[0]
            else:
                pass
            if minimum_bends_with_turn is None or variant_bounds[1] < minimum_bends_with_turn:
                minimum_bends_with_turn = variant_bounds[1]
            else:
                pass

    if minimum_bends is None or minimum_bends_with_turn is None:
        return RoutingBendBounds(minimum_bends=0, minimum_bends_with_turn=0)
    else:
        return RoutingBendBounds(
            minimum_bends=minimum_bends,
            minimum_bends_with_turn=minimum_bends_with_turn,
        )


def _build_outward_direction(port_side: RoutingPortSide) -> tuple[int, int]:
    """
    Return the unit direction leaving a block through one of its sides.

    :param port_side: Physical side of the port.
    :return: Direction as ``(x step, y step)`` in scene coordinates.
    """
    if port_side == RoutingPortSide.LEFT:
        return -1, 0
    elif port_side == RoutingPortSide.RIGHT:
        return 1, 0
    elif port_side == RoutingPortSide.TOP:
        return 0, -1
    else:
        return 0, 1


def _search_minimum_bends(
        start_x: float,
        start_y: float,
        end_x: float,
        end_y: float,
        start_direction: tuple[int, int],
        end_direction: tuple[int, int],
) -> tuple[int, int]:
    """
    Find the fewest bends of a directed orthogonal path in an empty plane.

    In an empty plane only the order of coordinates matters, so the lines
    through both ends, the line between them and one line beyond each side
    represent every way a path can run. The path moves forward along its
    direction, turns by a right angle at a bend, never turns twice at the same
    point (that would reverse over itself) and must reach the end heading in
    the end direction, turning there once if needed.

    :param start_x: Start x coordinate.
    :param start_y: Start y coordinate.
    :param end_x: End x coordinate.
    :param end_y: End y coordinate.
    :param start_direction: Direction of the path at the start.
    :param end_direction: Direction the path must have when it ends.
    :return: Fewest bends of any path, and of any path with at least one turn.
    """
    x_values: list[float] = sorted(set((
        start_x,
        end_x,
        (start_x + end_x) / 2.0,
        min(start_x, end_x) - 100.0,
        max(start_x, end_x) + 100.0,
    )))
    y_values: list[float] = sorted(set((
        start_y,
        end_y,
        (start_y + end_y) / 2.0,
        min(start_y, end_y) - 100.0,
        max(start_y, end_y) + 100.0,
    )))
    start_x_index: int = x_values.index(start_x)
    start_y_index: int = y_values.index(start_y)
    end_x_index: int = x_values.index(end_x)
    end_y_index: int = y_values.index(end_y)
    unreachable: int = 1_000_000
    best_bends: int = unreachable
    best_bends_with_turn: int = unreachable

    # State: bends so far, position indexes, direction, whether the path has
    # just turned at this point, and whether it has turned at all.
    queue: list[tuple[int, int, int, int, int, bool, bool]] = list((
        (0, start_x_index, start_y_index, start_direction[0], start_direction[1], False, False),
    ))
    visited: set[tuple[int, int, int, int, bool, bool]] = set()
    while len(queue) > 0:
        bends: int
        x_index: int
        y_index: int
        direction_x: int
        direction_y: int
        just_turned: bool
        has_turned: bool
        bends, x_index, y_index, direction_x, direction_y, just_turned, has_turned = heapq.heappop(queue)
        state: tuple[int, int, int, int, bool, bool] = (
            x_index, y_index, direction_x, direction_y, just_turned, has_turned,
        )
        if state in visited:
            pass
        else:
            visited.add(state)

            # Reaching the end: heading the end direction costs nothing more,
            # a perpendicular heading costs one last bend, and an opposite
            # heading would reverse over the destination stub.
            if x_index == end_x_index and y_index == end_y_index:
                if (direction_x, direction_y) == end_direction:
                    best_bends = min(best_bends, bends)
                    if has_turned:
                        best_bends_with_turn = min(best_bends_with_turn, bends)
                    else:
                        pass
                elif (direction_x, direction_y) != (-end_direction[0], -end_direction[1]) and not just_turned:
                    best_bends = min(best_bends, bends + 1)
                    best_bends_with_turn = min(best_bends_with_turn, bends + 1)
                else:
                    pass
            else:
                pass

            # Move forward to the next line along the current direction.
            next_x_index: int = x_index + direction_x
            next_y_index: int = y_index + direction_y
            if 0 <= next_x_index < len(x_values) and 0 <= next_y_index < len(y_values):
                heapq.heappush(queue, (bends, next_x_index, next_y_index, direction_x, direction_y,
                                       False, has_turned))
            else:
                pass

            # Turn by a right angle, at most once at the same point.
            if not just_turned:
                heapq.heappush(queue, (bends + 1, x_index, y_index, direction_y, direction_x, True, True))
                heapq.heappush(queue, (bends + 1, x_index, y_index, -direction_y, -direction_x, True, True))
            else:
                pass
    return best_bends, best_bends_with_turn
