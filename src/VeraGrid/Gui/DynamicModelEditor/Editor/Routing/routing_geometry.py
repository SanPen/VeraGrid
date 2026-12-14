# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.001--.0-

from __future__ import annotations

import math

from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_elements import RoutingPoint
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_policy import RoutingGridRounding
from VeraGridEngine.enumerations import RoutingPortSide
from VeraGridEngine.enumerations import RoutingAxis


class RoutingGeometry:
    """
    Provide the shared geometric criteria used by the routing engine.

    The routing engine distinguishes between numerical equality and visual
    alignment. Numerical equality exists only to keep floating-point operations
    stable. Visual alignment drives every visible routing decision so that the
    builder, editor and renderer all react to the same geometry in the same
    way.

    :return: None.
    """

    __slots__ = ("_numerical_epsilon", "_visual_alignment_threshold", "_port_stub_length")

    def __init__(self) -> None:
        """
        Build the shared routing geometry helper.

        The visual threshold is tied to the current editor port radius, which is
        6 px in ``dynamic_editor_graphics.PortItem``. Using half that radius
        gives one 3 px tolerance: differences smaller than half the visible port
        body are not visually distinguishable as misalignment to the user.

        :return: None.
        """
        self._numerical_epsilon: float = 1.0e-9
        self._visual_alignment_threshold: float = 3.0
        self._port_stub_length: float = 8.0

    def get_numerical_epsilon(self) -> float:
        """
        Return the tolerance below which two coordinates are the same number.

        :return: Numerical epsilon.
        """
        return self._numerical_epsilon

    def get_visual_alignment_threshold(self) -> float:
        """
        Return the shared visual alignment threshold.

        :return: Visual alignment threshold in pixels.
        """
        return self._visual_alignment_threshold

    def build_port_stub_point(
            self,
            port_position: RoutingPoint,
            port_side: RoutingPortSide,
    ) -> RoutingPoint:
        """
        Build the endpoint of one fixed-length port stub.

        The builder and the editor must use exactly the same stub geometry so
        route creation and later local port updates keep the same topology and
        the same fixed stub length.

        :param port_position: Port position.
        :param port_side: Physical side of the port.
        :return: Stub endpoint.
        """
        if port_side == RoutingPortSide.LEFT:
            return RoutingPoint(
                port_position.get_x() - self._port_stub_length,
                port_position.get_y(),
            )
        elif port_side == RoutingPortSide.RIGHT:
            return RoutingPoint(
                port_position.get_x() + self._port_stub_length,
                port_position.get_y(),
            )
        elif port_side == RoutingPortSide.TOP:
            return RoutingPoint(
                port_position.get_x(),
                port_position.get_y() - self._port_stub_length,
            )
        else:
            return RoutingPoint(
                port_position.get_x(),
                port_position.get_y() + self._port_stub_length,
            )

    def build_stub_continuation_point(
            self,
            stub_position: RoutingPoint,
            port_side: RoutingPortSide,
            grid_spacing: float | None = None,
    ) -> RoutingPoint:
        """
        Build the default straight continuation beyond one fixed port stub.

        The continuation uses the same direction and construction length as
        the stub. It provides movable route geometry without requiring the
        fixed PORT -> STUB attachment itself to stretch. With a grid, the
        continuation is pushed outwards to the next grid line: it is where the
        route may first turn, so every route built from it starts on the grid.

        :param stub_position: Fixed endpoint of the port stub.
        :param port_side: Physical side defining the outward direction.
        :param grid_spacing: Diagram grid spacing, or ``None`` without a grid.
        :return: Default continuation endpoint.
        """
        continuation_point: RoutingPoint = self.build_port_stub_point(
            port_position=stub_position,
            port_side=port_side,
        )
        if port_side == RoutingPortSide.LEFT:
            continuation_point.set_x(self.snap_to_grid(value=continuation_point.get_x(), grid_spacing=grid_spacing,
                                                       rounding=RoutingGridRounding.DOWN))
        elif port_side == RoutingPortSide.RIGHT:
            continuation_point.set_x(self.snap_to_grid(value=continuation_point.get_x(), grid_spacing=grid_spacing,
                                                       rounding=RoutingGridRounding.UP))
        elif port_side == RoutingPortSide.TOP:
            continuation_point.set_y(self.snap_to_grid(value=continuation_point.get_y(), grid_spacing=grid_spacing,
                                                       rounding=RoutingGridRounding.DOWN))
        else:
            continuation_point.set_y(self.snap_to_grid(value=continuation_point.get_y(), grid_spacing=grid_spacing,
                                                       rounding=RoutingGridRounding.UP))
        return continuation_point

    def snap_to_grid(self, value: float, grid_spacing: float | None, rounding: RoutingGridRounding) -> float:
        """
        Move one coordinate onto the diagram grid.

        :param value: Coordinate to snap.
        :param grid_spacing: Diagram grid spacing, or ``None`` without a grid.
        :param rounding: Grid line to choose relative to the coordinate.
        :return: Snapped coordinate, or the original one without a grid.
        """
        if grid_spacing is None:
            return value
        elif rounding == RoutingGridRounding.DOWN:
            # The epsilon keeps a coordinate already on a grid line, up to
            # floating-point noise, on that same line.
            return math.floor(value / grid_spacing + self._numerical_epsilon) * grid_spacing
        elif rounding == RoutingGridRounding.UP:
            return math.ceil(value / grid_spacing - self._numerical_epsilon) * grid_spacing
        else:
            return round(value / grid_spacing) * grid_spacing

    def are_x_aligned_values(self, first_x: float, second_x: float) -> bool:
        """
        Return whether two x coordinates are visually aligned.

        :param first_x: First x coordinate.
        :param second_x: Second x coordinate.
        :return: ``True`` when both x coordinates are visually aligned.
        """
        difference: float = abs(float(first_x) - float(second_x))
        if difference <= self._visual_alignment_threshold:
            return True
        else:
            return False

    def are_y_aligned_values(self, first_y: float, second_y: float) -> bool:
        """
        Return whether two y coordinates are visually aligned.

        :param first_y: First y coordinate.
        :param second_y: Second y coordinate.
        :return: ``True`` when both y coordinates are visually aligned.
        """
        difference: float = abs(float(first_y) - float(second_y))
        if difference <= self._visual_alignment_threshold:
            return True
        else:
            return False

    def are_x_aligned(self, first_point: RoutingPoint, second_point: RoutingPoint) -> bool:
        """
        Return whether two points are visually aligned on x.

        :param first_point: First point.
        :param second_point: Second point.
        :return: ``True`` when both points are visually aligned on x.
        """
        return self.are_x_aligned_values(first_point.get_x(), second_point.get_x())

    def are_y_aligned(self, first_point: RoutingPoint, second_point: RoutingPoint) -> bool:
        """
        Return whether two points are visually aligned on y.

        :param first_point: First point.
        :param second_point: Second point.
        :return: ``True`` when both points are visually aligned on y.
        """
        return self.are_y_aligned_values(first_point.get_y(), second_point.get_y())

    def are_orthogonally_aligned(self, first_point: RoutingPoint, second_point: RoutingPoint) -> bool:
        """
        Return whether two points can be joined by one orthogonal segment.

        :param first_point: First point.
        :param second_point: Second point.
        :return: ``True`` when one horizontal or vertical segment is sufficient.
        """
        if self.are_x_aligned(first_point, second_point):
            return True
        elif self.are_y_aligned(first_point, second_point):
            return True
        else:
            return False

    def derive_axis(
            self,
            start_x: float,
            start_y: float,
            end_x: float,
            end_y: float,
    ) -> RoutingAxis | None:
        """
        Derive the visually dominant axis of one segment.

        :param start_x: Start x coordinate.
        :param start_y: Start y coordinate.
        :param end_x: End x coordinate.
        :param end_y: End y coordinate.
        :return: Derived axis or ``None`` when the segment is not aligned.
        """
        same_x: bool = self.are_x_aligned_values(start_x, end_x)
        same_y: bool = self.are_y_aligned_values(start_y, end_y)

        if same_y and not same_x:
            return RoutingAxis.HORIZONTAL
        elif same_x and not same_y:
            return RoutingAxis.VERTICAL
        elif same_x and same_y:
            delta_x: float = abs(float(start_x) - float(end_x))
            delta_y: float = abs(float(start_y) - float(end_y))
            if delta_x <= self._numerical_epsilon and delta_y <= self._numerical_epsilon:
                return None
            elif delta_x >= delta_y:
                return RoutingAxis.HORIZONTAL
            else:
                return RoutingAxis.VERTICAL
        else:
            return None

    def are_points_numerically_equal(self, first_point: RoutingPoint, second_point: RoutingPoint) -> bool:
        """
        Return whether two points are numerically equal.

        :param first_point: First point.
        :param second_point: Second point.
        :return: ``True`` when both coordinates match numerically.
        """
        same_x: bool = abs(first_point.get_x() - second_point.get_x()) <= self._numerical_epsilon
        same_y: bool = abs(first_point.get_y() - second_point.get_y()) <= self._numerical_epsilon
        if same_x and same_y:
            return True
        else:
            return False
