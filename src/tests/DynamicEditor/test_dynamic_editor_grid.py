# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""End-to-end workflow: the dynamic editor grid places blocks, ports and router elbows on it."""
from __future__ import annotations

from PySide6 import QtWidgets
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

import VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_editor_graphics as graph
from VeraGrid.Gui.DynamicModelEditor.Editor.Routing.routing_graph import RoutingGraph
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGridEngine.Devices.Diagrams.block_diagram import BlockDiagram
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode, DynEditorGraphicsModes

GRID_SPACING: float = graph.EditorGraphicsCommonFeatures.GRID_SPACING


def _build_editor(qt_app: QtWidgets.QApplication) -> DynamicBlockEditorGUI:
    """
    Open an empty dynamic editor big enough for the mouse workflows.

    :param qt_app: Qt application that processes the events.
    :return: Visible editor.
    """
    circuit: MultiCircuit = MultiCircuit()
    root_block: Block = Block(name="grid_root")
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=circuit.var_factory,
        root_block=root_block,
        current_block=root_block,
        api_object=Generator(name="Grid owner"),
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
    return editor


def _close_editor(editor: DynamicBlockEditorGUI, qt_app: QtWidgets.QApplication) -> None:
    """
    Close one editor opened by these tests.

    :param editor: Editor to close.
    :param qt_app: Qt application that processes the events.
    :return: None.
    """
    editor.prepare_to_delete()
    editor.close()
    editor.deleteLater()
    qt_app.processEvents()


def _drag_with_mouse(editor: DynamicBlockEditorGUI, qt_app: QtWidgets.QApplication,
                     start_scene: QPointF, delta_x: float, delta_y: float) -> None:
    """
    Press at one scene point, move in several steps and release, as a user does.

    :param editor: Editor whose view receives the mouse events.
    :param qt_app: Qt application that processes the events.
    :param start_scene: Scene point where the button is pressed.
    :param delta_x: Horizontal scene displacement.
    :param delta_y: Vertical scene displacement.
    :return: None.
    """
    viewport: QtWidgets.QWidget = editor.view.viewport()
    start: QPoint = editor.view.mapFromScene(start_scene)
    QTest.mouseMove(viewport, start)
    qt_app.processEvents()
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    qt_app.processEvents()
    step_count: int = 7
    end: QPoint = start
    step_index: int
    for step_index in range(1, step_count + 1):
        end = editor.view.mapFromScene(QPointF(start_scene.x() + delta_x * step_index / step_count,
                                               start_scene.y() + delta_y * step_index / step_count))
        QTest.mouseMove(viewport, end)
        qt_app.processEvents()
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    qt_app.processEvents()


def _drag_block(editor: DynamicBlockEditorGUI, qt_app: QtWidgets.QApplication,
                block_item: graph.GenericBlockItem, delta_x: float, delta_y: float) -> None:
    """
    Drag one block by its centre.

    :param editor: Editor whose view receives the mouse events.
    :param qt_app: Qt application that processes the events.
    :param block_item: Block to drag.
    :param delta_x: Horizontal scene displacement.
    :param delta_y: Vertical scene displacement.
    :return: None.
    """
    _drag_with_mouse(editor=editor, qt_app=qt_app, start_scene=block_item.sceneBoundingRect().center(),
                     delta_x=delta_x, delta_y=delta_y)


def _is_on_grid(value: float) -> bool:
    """
    Return whether one coordinate lies on a grid line.

    :param value: Scene coordinate.
    :return: ``True`` for a multiple of the grid spacing.
    """
    return abs(value / GRID_SPACING - round(value / GRID_SPACING)) < 1.0e-6


def _get_bends(routing_graph: RoutingGraph) -> list[tuple[float, float]]:
    """
    Return the visible elbows of one orthogonal route.

    :param routing_graph: Route to inspect.
    :return: Coordinates where the route changes direction.
    """
    route_points: list[tuple[float, float]] = list()
    for route_node in routing_graph.get_ordered_nodes():
        route_points.append((route_node.get_position().get_x(), route_node.get_position().get_y()))
    bends: list[tuple[float, float]] = list()
    point_index: int
    for point_index in range(1, len(route_points) - 1):
        incoming_horizontal: bool = route_points[point_index - 1][1] == route_points[point_index][1]
        outgoing_horizontal: bool = route_points[point_index][1] == route_points[point_index + 1][1]
        if incoming_horizontal != outgoing_horizontal:
            bends.append(route_points[point_index])
        else:
            pass
    return bends


def _assert_bends_on_grid(routing_graph: RoutingGraph) -> list[tuple[float, float]]:
    """
    Check that every visible elbow of one route lies on the grid.

    :param routing_graph: Route to inspect.
    :return: The route elbows.
    """
    bends: list[tuple[float, float]] = _get_bends(routing_graph)
    bend: tuple[float, float]
    for bend in bends:
        assert _is_on_grid(bend[0]) and _is_on_grid(bend[1]), bends
    return bends


def test_grid_snaps_blocks_ports_and_router_elbows(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    With the grid enabled, dropped blocks, their ports and every router elbow lie on the grid.

    Blocks are created off the grid and only snap when dropped, as in the
    schematic editor. The route is then forced through a detour and back, and
    one of its segments is dragged: every elbow stays on the grid.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        # The toolbar button enables the grid of this diagram.
        editor.ui.action_grid.trigger()
        qt_app.processEvents()
        assert editor.diagram.grid_enabled

        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=103.0, y_pos=121.0)
        target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=407.0, y_pos=43.0)
        assert source_item is not None and target_item is not None
        editor.view.centerOn(QPointF(450.0, 250.0))
        qt_app.processEvents()

        # Nothing moves until it is edited; a drop puts block and ports on the grid.
        _drag_block(editor=editor, qt_app=qt_app, block_item=source_item, delta_x=0.0, delta_y=1.0)
        _drag_block(editor=editor, qt_app=qt_app, block_item=target_item, delta_x=0.0, delta_y=1.0)
        block_item: graph.GenericBlockItem
        for block_item in (source_item, target_item):
            assert _is_on_grid(block_item.pos().x()) and _is_on_grid(block_item.pos().y())
        assert _is_on_grid(source_item.outputs[0].scenePos().y())
        assert _is_on_grid(target_item.inputs[0].scenePos().y())

        editor.scene.connect_ports(source_item.outputs[0], target_item.inputs[0])
        qt_app.processEvents()
        connection_item: graph.ConnectionItem = source_item.outputs[0].connections[0]
        routing_graph: RoutingGraph | None = editor._qt_routing_session.get_graph(connection_item.con_uid)
        assert routing_graph is not None
        assert len(_assert_bends_on_grid(routing_graph)) == 2

        # A detour around both blocks also keeps its elbows on the grid, and
        # once it is no longer needed the simple route returns.
        _drag_block(editor=editor, qt_app=qt_app, block_item=target_item, delta_x=-400.0, delta_y=300.0)
        assert len(_assert_bends_on_grid(routing_graph)) == 4
        _drag_block(editor=editor, qt_app=qt_app, block_item=target_item, delta_x=400.0, delta_y=-100.0)
        bends: list[tuple[float, float]] = _assert_bends_on_grid(routing_graph)
        assert len(bends) == 2

        # A dragged segment follows the pointer snapped to the grid.
        vertical_x: float = bends[0][0]
        segment_middle: QPointF = QPointF(vertical_x, (bends[0][1] + bends[1][1]) / 2.0)
        _drag_with_mouse(editor=editor, qt_app=qt_app, start_scene=segment_middle, delta_x=21.0, delta_y=0.0)
        moved_bends: list[tuple[float, float]] = _assert_bends_on_grid(routing_graph)
        assert moved_bends[0][0] == vertical_x + 2.0 * GRID_SPACING
    finally:
        _close_editor(editor=editor, qt_app=qt_app)


def test_grid_settings_persist_with_the_diagram(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    The grid switch is saved with the diagram, and old files load without a grid.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        editor.ui.action_grid.trigger()
        qt_app.processEvents()

        reloaded_diagram: BlockDiagram = BlockDiagram()
        reloaded_diagram.parse(editor.diagram.to_dict())
        assert reloaded_diagram.grid_enabled

        copied_diagram: BlockDiagram = editor.diagram.copy()
        assert copied_diagram.grid_enabled
    finally:
        _close_editor(editor=editor, qt_app=qt_app)

    # A diagram saved before the grid existed has no grid switch.
    legacy_diagram: BlockDiagram = BlockDiagram()
    legacy_diagram.parse(dict())
    assert not legacy_diagram.grid_enabled


def test_grid_snaps_block_and_wire_while_dragging(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    During a drag, before release, the block and its wire preview already follow the grid.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        editor.ui.action_grid.trigger()
        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=120.0)
        target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=410.0, y_pos=40.0)
        assert source_item is not None and target_item is not None
        editor.view.centerOn(QPointF(450.0, 250.0))
        qt_app.processEvents()
        editor.scene.connect_ports(source_item.outputs[0], target_item.inputs[0])
        qt_app.processEvents()
        connection_item: graph.ConnectionItem = source_item.outputs[0].connections[0]

        # Press and move without releasing: the drag is still in progress.
        viewport: QtWidgets.QWidget = editor.view.viewport()
        start_scene: QPointF = target_item.sceneBoundingRect().center()
        start: QPoint = editor.view.mapFromScene(start_scene)
        QTest.mouseMove(viewport, start)
        qt_app.processEvents()
        QTest.mousePress(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
        qt_app.processEvents()
        end: QPoint = editor.view.mapFromScene(QPointF(start_scene.x() + 37.0, start_scene.y() + 93.0))
        QTest.mouseMove(viewport, end)
        qt_app.processEvents()

        assert _is_on_grid(target_item.pos().x()) and _is_on_grid(target_item.pos().y())
        assert _is_on_grid(target_item.inputs[0].scenePos().y())
        routing_graph: RoutingGraph | None = editor._qt_routing_session.get_graph(connection_item.con_uid)
        assert routing_graph is not None
        _assert_bends_on_grid(routing_graph)

        QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
        qt_app.processEvents()
        _assert_bends_on_grid(routing_graph)
    finally:
        _close_editor(editor=editor, qt_app=qt_app)


def test_without_grid_dropped_blocks_keep_their_position(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    With the grid disabled, a dropped block keeps the exact position it was dragged to.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        assert not editor.diagram.grid_enabled
        block_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=103.0, y_pos=121.0)
        assert block_item is not None
        editor.view.centerOn(QPointF(300.0, 200.0))
        qt_app.processEvents()

        _drag_block(editor=editor, qt_app=qt_app, block_item=block_item, delta_x=4.3, delta_y=4.3)
        assert not _is_on_grid(block_item.pos().x())
        assert not _is_on_grid(block_item.pos().y())
    finally:
        _close_editor(editor=editor, qt_app=qt_app)


def test_library_blocks_and_all_their_ports_land_on_the_grid(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    A block placed from the library lands on the grid with every port on a grid point.

    Block sizes are whole grid steps, so ports on the right edge, ports of
    blocks whose width depends on their labels and the four ports of the round
    sum all fall on grid points, not only the ports of the left edge.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        editor.ui.action_grid.trigger()
        qt_app.processEvents()

        block_type: BlockType
        offset: float = 0.0
        for block_type in (BlockType.GENERIC, BlockType.GAIN, BlockType.SUM, BlockType.PI_CURRENT_CONTROLLER):
            # The requested position is off the grid on purpose.
            block_item = editor.create_library_payload_item(
                payload=block_type, x_pos=103.0 + offset, y_pos=121.0 + offset / 2.0)
            qt_app.processEvents()
            assert block_item is not None
            assert _is_on_grid(block_item.pos().x()) and _is_on_grid(block_item.pos().y())
            port: graph.PortItem
            for port in list(block_item.inputs) + list(block_item.outputs):
                assert _is_on_grid(port.scenePos().x()), (block_type, port.scenePos())
                assert _is_on_grid(port.scenePos().y()), (block_type, port.scenePos())
            offset += 250.0
    finally:
        _close_editor(editor=editor, qt_app=qt_app)
