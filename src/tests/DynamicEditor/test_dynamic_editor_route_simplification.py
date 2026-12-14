# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""End-to-end workflow: routes drop the detours they no longer need after block moves."""
from __future__ import annotations

from PySide6 import QtWidgets
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

import VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_editor_graphics as graph
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_graph import RoutingGraph
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode, DynEditorGraphicsModes


def _drag_block(editor: DynamicBlockEditorGUI, qt_app: QtWidgets.QApplication,
                block_item: graph.GenericBlockItem, delta_x: float, delta_y: float) -> None:
    """
    Drag one block with the mouse, in several steps, as a user does.

    :param editor: Editor whose view receives the mouse events.
    :param qt_app: Qt application that processes the events.
    :param block_item: Block to drag.
    :param delta_x: Horizontal scene displacement.
    :param delta_y: Vertical scene displacement.
    :return: None.
    """
    viewport: QtWidgets.QWidget = editor.view.viewport()
    start_scene: QPointF = block_item.sceneBoundingRect().center()
    start: QPoint = editor.view.mapFromScene(start_scene)
    QTest.mouseMove(viewport, start)
    qt_app.processEvents()
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    qt_app.processEvents()

    # Intermediate positions exercise the drag preview before the final drop.
    step_count: int = 8
    end: QPoint = start
    step_index: int
    for step_index in range(1, step_count + 1):
        end = editor.view.mapFromScene(QPointF(start_scene.x() + delta_x * step_index / step_count,
                                               start_scene.y() + delta_y * step_index / step_count))
        QTest.mouseMove(viewport, end)
        qt_app.processEvents()
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    qt_app.processEvents()


def _get_route_points(routing_graph: RoutingGraph) -> list[tuple[float, float]]:
    """
    Return the ordered node coordinates of one route.

    :param routing_graph: Route to inspect.
    :return: Ordered (x, y) coordinates from source to destination.
    """
    route_points: list[tuple[float, float]] = list()
    for route_node in routing_graph.get_ordered_nodes():
        route_points.append((route_node.get_position().get_x(), route_node.get_position().get_y()))
    return route_points


def _count_bends(route_points: list[tuple[float, float]]) -> int:
    """
    Count the visible direction changes of one orthogonal route.

    :param route_points: Ordered route coordinates.
    :return: Number of real bends.
    """
    bend_count: int = 0
    point_index: int
    for point_index in range(1, len(route_points) - 1):
        incoming_horizontal: bool = route_points[point_index - 1][1] == route_points[point_index][1]
        outgoing_horizontal: bool = route_points[point_index][1] == route_points[point_index + 1][1]
        if incoming_horizontal != outgoing_horizontal:
            bend_count += 1
        else:
            pass
    return bend_count


def test_block_move_removes_obsolete_detour_and_keeps_slid_segment(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    A detour disappears once the block returns, while a user-slid segment survives.

    The target is dragged behind the source, which needs a four-bend detour,
    and then back to its place, where two bends suffice. Afterwards the user
    slides the central segment and moves the target slightly: the route keeps
    two bends, so the slid coordinate must stay.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    circuit: MultiCircuit = MultiCircuit()
    root_block: Block = Block(name="simplification_root")
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=circuit.var_factory,
        root_block=root_block,
        current_block=root_block,
        api_object=Generator(name="Simplification owner"),
        circuit=circuit,
        mode=DynamicSimulationMode.RMS,
        current_theme=DynEditorGraphicsModes.LIGHT,
        templates_list=list(),
        is_root_editor=False,
        modal=False,
        workspace_embedded=False,
        block2blocktype=dict(),
    )
    editor.resize(1600, 1000)
    editor.show()
    qt_app.processEvents()

    try:
        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=120.0)
        target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=400.0, y_pos=40.0)
        assert source_item is not None and target_item is not None
        editor.view.centerOn(QPointF(450.0, 250.0))
        qt_app.processEvents()

        editor.scene.connect_ports(source_item.outputs[0], target_item.inputs[0])
        qt_app.processEvents()
        connection_item: graph.ConnectionItem = source_item.outputs[0].connections[0]
        routing_graph: RoutingGraph | None = editor._qt_routing_session.get_graph(connection_item.con_uid)
        assert routing_graph is not None
        initial_points: list[tuple[float, float]] = _get_route_points(routing_graph)
        assert _count_bends(initial_points) == 2

        # Behind the source the route needs a detour around both blocks.
        _drag_block(editor=editor, qt_app=qt_app, block_item=target_item, delta_x=-400.0, delta_y=300.0)
        assert _count_bends(_get_route_points(routing_graph)) == 4

        # Back at its place the detour is obsolete and the simple route returns.
        _drag_block(editor=editor, qt_app=qt_app, block_item=target_item, delta_x=400.0, delta_y=-300.0)
        assert _get_route_points(routing_graph) == initial_points

        # Slide the central vertical segment, then move the target slightly.
        central_segment_index: int = 3
        assert editor.move_connection_segment_with_routing_graph(
            item=connection_item, segment_index=central_segment_index, delta_x=25.0, delta_y=0.0)
        assert editor.finalize_connection_routing_graph_drag(connection_item)
        slid_x: float = _get_route_points(routing_graph)[central_segment_index][0]
        assert slid_x != initial_points[central_segment_index][0]

        _drag_block(editor=editor, qt_app=qt_app, block_item=target_item, delta_x=0.0, delta_y=40.0)
        moved_points: list[tuple[float, float]] = _get_route_points(routing_graph)
        assert _count_bends(moved_points) == 2
        assert moved_points[central_segment_index][0] == slid_x
    finally:
        editor.prepare_to_delete()
        editor.close()
        editor.deleteLater()
        qt_app.processEvents()
