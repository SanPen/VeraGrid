from __future__ import annotations

import unittest

from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.route_builder import RouteBuilder
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_constraint_engine import RoutingConstraintEngine
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_editor import RoutingEditor
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_elements import RoutingNode
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_elements import RoutingNodeKind
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_elements import RoutingPoint
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_elements import RoutingSegment
from VeraGridEngine.enumerations import RoutingPortSide
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_graph import RoutingGraph


class TestRoutingEngineCore(unittest.TestCase):
    """
    Validate the new Phase 1 routing core using only the standard library.
    """

    def _assert_stubbed_route_is_port_perpendicular(self, routing_graph: RoutingGraph) -> None:
        """
        Verify that one stubbed builder route is perpendicular at both ports.

        :param routing_graph: Graph built in stub mode.
        :returns: None.
        """
        constraint_engine: RoutingConstraintEngine = RoutingConstraintEngine(routing_graph)
        source_node: RoutingNode | None = routing_graph.get_source_node()
        destination_node: RoutingNode | None = routing_graph.get_destination_node()

        self.assertIsNotNone(source_node)
        self.assertIsNotNone(destination_node)

        assert source_node is not None
        assert destination_node is not None

        source_neighbours: list[RoutingNode] = routing_graph.adjacent_nodes(source_node.get_node_id())
        destination_neighbours: list[RoutingNode] = routing_graph.adjacent_nodes(destination_node.get_node_id())

        self.assertEqual(len(source_neighbours), 1)
        self.assertEqual(len(destination_neighbours), 1)
        self.assertTrue(
            constraint_engine.is_port_connection_perpendicular(
                port_node=source_node,
                neighbour_node=source_neighbours[0],
            )
        )
        self.assertTrue(
            constraint_engine.is_port_connection_perpendicular(
                port_node=destination_node,
                neighbour_node=destination_neighbours[0],
            )
        )

    def _build_route(self, destination_position: RoutingPoint) -> RoutingGraph:
        """
        Build one route from a right-side source port at the origin.

        Ports are far enough apart to fit both port stubs and their mandatory
        straight continuations, as wires between real blocks always are.

        :param destination_position: Position of the left-side destination port.
        :returns: Built routing graph.
        """
        route_builder: RouteBuilder = RouteBuilder(
            source_position=RoutingPoint(0.0, 0.0),
            destination_position=destination_position,
            source_port_side=RoutingPortSide.RIGHT,
            destination_port_side=RoutingPortSide.LEFT,
        )
        return route_builder.build()

    def _node_positions(self, routing_graph: RoutingGraph) -> list[tuple[int, float, float]]:
        """
        List every node of one route with its position, in route order.

        :param routing_graph: Route to inspect.
        :returns: Node identifier and coordinates of every node.
        """
        positions: list[tuple[int, float, float]] = list()
        route_node: RoutingNode
        for route_node in routing_graph.get_ordered_nodes():
            positions.append((route_node.get_node_id(),
                              route_node.get_position().get_x(),
                              route_node.get_position().get_y()))
        return positions

    def test_build_aligned_connection_is_valid(self) -> None:
        """
        Verify that one aligned connection becomes one straight stubbed route.

        The route runs port, stub, stub continuation, the opposite
        continuation, stub and port, all on one line.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 0.0))

        self.assertTrue(routing_graph.validate().is_valid())
        self.assertEqual(len(routing_graph.get_nodes()), 6)
        self.assertEqual(len(routing_graph.get_segments()), 5)
        self.assertEqual(
            [route_node.get_kind() for route_node in routing_graph.get_ordered_nodes()],
            [
                RoutingNodeKind.PORT,
                RoutingNodeKind.STUB,
                RoutingNodeKind.ELBOW,
                RoutingNodeKind.ELBOW,
                RoutingNodeKind.STUB,
                RoutingNodeKind.PORT,
            ],
        )
        route_node: RoutingNode
        for route_node in routing_graph.get_nodes():
            self.assertEqual(route_node.get_position().get_y(), 0.0)
        self._assert_stubbed_route_is_port_perpendicular(routing_graph)

    def test_build_non_aligned_connection_is_valid(self) -> None:
        """
        Verify that one non-aligned connection becomes one stubbed dogleg.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 40.0))

        self.assertTrue(routing_graph.validate().is_valid())
        self.assertEqual(len(routing_graph.get_nodes()), 8)
        self.assertEqual(len(routing_graph.get_segments()), 7)
        self._assert_stubbed_route_is_port_perpendicular(routing_graph)

    def test_ordered_traversal_follows_source_to_destination(self) -> None:
        """
        Verify that graph traversal derives stable route order.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 40.0))

        ordered_nodes = routing_graph.get_ordered_nodes()
        ordered_segments = routing_graph.get_ordered_segments()

        self.assertEqual(len(ordered_nodes), 8)
        self.assertEqual(len(ordered_segments), 7)
        self.assertEqual(ordered_nodes[0].get_node_id(), routing_graph.get_source_node_id())
        self.assertEqual(ordered_nodes[-1].get_node_id(), routing_graph.get_destination_node_id())
        self.assertEqual(
            [route_node.get_kind() for route_node in ordered_nodes],
            [
                RoutingNodeKind.PORT,
                RoutingNodeKind.STUB,
                RoutingNodeKind.ELBOW,
                RoutingNodeKind.ELBOW,
                RoutingNodeKind.ELBOW,
                RoutingNodeKind.ELBOW,
                RoutingNodeKind.STUB,
                RoutingNodeKind.PORT,
            ],
        )

    def test_move_elbow_preserves_identity_and_validity(self) -> None:
        """
        Verify that moving one elbow snaps it to a legal corner and keeps ids.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 40.0))
        routing_editor: RoutingEditor = RoutingEditor(routing_graph)
        ordered_before: list[int] = [route_node.get_node_id() for route_node in routing_graph.get_ordered_nodes()]

        # The first dogleg elbow may only sit on one of the two corners spanned
        # by its neighbours; the request is projected to the closest one.
        self.assertTrue(routing_editor.move_elbow(5, RoutingPoint(20.0, 35.0)))
        ordered_after: list[int] = [route_node.get_node_id() for route_node in routing_graph.get_ordered_nodes()]

        self.assertTrue(routing_graph.validate().is_valid())
        self.assertEqual(ordered_before, ordered_after)
        self.assertEqual(routing_graph.get_node(5).get_position().get_x(), 16.0)
        self.assertEqual(routing_graph.get_node(5).get_position().get_y(), 40.0)

    def test_move_segment_moves_only_interior_segment(self) -> None:
        """
        Verify that sliding the dogleg segment moves only its two elbows.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 40.0))
        routing_editor: RoutingEditor = RoutingEditor(routing_graph)
        constraint_engine: RoutingConstraintEngine = RoutingConstraintEngine(routing_graph)
        positions_before: list[tuple[int, float, float]] = self._node_positions(routing_graph)
        segment_ids_before: list[int] = [
            route_segment.get_segment_id() for route_segment in routing_graph.get_ordered_segments()
        ]

        # Segment 4 is the vertical dogleg between elbows 5 and 6.
        self.assertTrue(routing_editor.move_segment(4, 10.0))
        self.assertTrue(routing_graph.validate().is_valid())
        self.assertEqual(
            [route_segment.get_segment_id() for route_segment in routing_graph.get_ordered_segments()],
            segment_ids_before,
        )

        expected_positions: list[tuple[int, float, float]] = list()
        node_id: int
        x_pos: float
        y_pos: float
        for node_id, x_pos, y_pos in positions_before:
            if node_id in (5, 6):
                expected_positions.append((node_id, x_pos + 10.0, y_pos))
            else:
                expected_positions.append((node_id, x_pos, y_pos))
        self.assertEqual(self._node_positions(routing_graph), expected_positions)

        route_segment: RoutingSegment
        for route_segment in routing_graph.get_ordered_segments():
            self.assertTrue(constraint_engine.is_segment_orthogonal(route_segment))
            self.assertTrue(constraint_engine.is_segment_long_enough(route_segment))

    def test_move_segment_rejects_port_adjacent_segment(self) -> None:
        """
        Verify that the port stub and its continuation cannot be slid.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 40.0))
        routing_editor: RoutingEditor = RoutingEditor(routing_graph)
        positions_before: list[tuple[int, float, float]] = self._node_positions(routing_graph)

        self.assertFalse(routing_editor.move_segment(1, 2.0))
        self.assertFalse(routing_editor.move_segment(2, 2.0))
        self.assertTrue(routing_graph.validate().is_valid())
        self.assertEqual(self._node_positions(routing_graph), positions_before)

    def test_update_port_is_local_and_valid(self) -> None:
        """
        Verify that moving the source port only reshapes the source side.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 40.0))
        routing_editor: RoutingEditor = RoutingEditor(routing_graph)
        positions_before: list[tuple[int, float, float]] = self._node_positions(routing_graph)

        self.assertTrue(routing_editor.update_port(1, RoutingPoint(0.0, 10.0)))
        self.assertTrue(routing_graph.validate().is_valid())

        # The port, its stub, the continuation and the first dogleg elbow
        # follow the port; the destination half of the route stays untouched.
        expected_positions: list[tuple[int, float, float]] = list()
        node_id: int
        x_pos: float
        y_pos: float
        for node_id, x_pos, y_pos in positions_before:
            if node_id in (1, 3, 4, 5):
                expected_positions.append((node_id, x_pos, y_pos + 10.0))
            else:
                expected_positions.append((node_id, x_pos, y_pos))
        self.assertEqual(self._node_positions(routing_graph), expected_positions)
        self._assert_stubbed_route_is_port_perpendicular(routing_graph)

    def test_update_port_preserves_node_and_segment_identity(self) -> None:
        """
        Verify that updating one port preserves stable node and segment ids.

        :returns: None.
        """
        routing_graph: RoutingGraph = self._build_route(RoutingPoint(100.0, 40.0))
        routing_editor: RoutingEditor = RoutingEditor(routing_graph)

        node_ids_before: list[int] = [route_node.get_node_id() for route_node in routing_graph.get_ordered_nodes()]
        segment_ids_before: list[int] = [
            route_segment.get_segment_id() for route_segment in routing_graph.get_ordered_segments()
        ]

        self.assertTrue(routing_editor.update_port(2, RoutingPoint(100.0, 50.0)))

        node_ids_after: list[int] = [route_node.get_node_id() for route_node in routing_graph.get_ordered_nodes()]
        segment_ids_after: list[int] = [
            route_segment.get_segment_id() for route_segment in routing_graph.get_ordered_segments()
        ]
        self.assertTrue(routing_graph.validate().is_valid())
        self.assertEqual(node_ids_before, node_ids_after)
        self.assertEqual(segment_ids_before, segment_ids_after)


if __name__ == "__main__":
    unittest.main()
