# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""End-to-end workflow: a free input port attracts the wire being drawn near it."""
from __future__ import annotations

from PySide6 import QtWidgets
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QPainterPath
from PySide6.QtTest import QTest

import VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_editor_graphics as graph
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode, DynEditorGraphicsModes


def _build_editor(qt_app: QtWidgets.QApplication) -> DynamicBlockEditorGUI:
    """
    Open an empty dynamic editor big enough for the mouse workflows.

    :param qt_app: Qt application that processes the events.
    :return: Visible editor.
    """
    circuit: MultiCircuit = MultiCircuit()
    root_block: Block = Block(name="attraction_root")
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=circuit.var_factory,
        root_block=root_block,
        current_block=root_block,
        api_object=Generator(name="Attraction owner"),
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


def _draw_wire_towards(editor: DynamicBlockEditorGUI, qt_app: QtWidgets.QApplication,
                       source_port: graph.PortItem, end_scene: QPointF) -> tuple[QPointF, bool]:
    """
    Draw a wire from one output and release it at one scene point.

    :param editor: Editor whose view receives the mouse events.
    :param qt_app: Qt application that processes the events.
    :param source_port: Output where the wire starts.
    :param end_scene: Scene point where the button is released.
    :return: End of the preview wire just before the release, and whether any
        input was highlighted as attracting at that moment.
    """
    viewport: QtWidgets.QWidget = editor.view.viewport()
    start: QPoint = editor.view.mapFromScene(source_port.sceneBoundingRect().center())
    QTest.mouseMove(viewport, start)
    qt_app.processEvents()
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    qt_app.processEvents()
    middle: QPoint = editor.view.mapFromScene(
        QPointF((source_port.scenePos().x() + end_scene.x()) / 2.0, end_scene.y()))
    QTest.mouseMove(viewport, middle)
    qt_app.processEvents()
    end: QPoint = editor.view.mapFromScene(end_scene)
    QTest.mouseMove(viewport, end)
    qt_app.processEvents()

    assert editor.scene.temp_line is not None
    preview_path: QPainterPath = editor.scene.temp_line.path()
    preview_end: QPointF = QPointF(preview_path.elementAt(preview_path.elementCount() - 1).x,
                                   preview_path.elementAt(preview_path.elementCount() - 1).y)
    highlighted: bool = editor.scene._attracting_port is not None

    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    qt_app.processEvents()
    return preview_end, highlighted


def _is_connected_to(output_port: graph.PortItem, input_port: graph.PortItem) -> bool:
    """
    Return whether one output already feeds one input.

    :param output_port: Driving output.
    :param input_port: Candidate driven input.
    :return: ``True`` when a connection joins both ports.
    """
    if output_port.connections is None:
        return False
    else:
        connection_item: graph.ConnectionItem
        for connection_item in output_port.connections:
            if connection_item.target_port is input_port:
                return True
            else:
                pass
        return False


def test_free_input_attracts_wire_within_screen_radius(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    Releasing a wire near a free input connects it; farther away nothing connects.

    The radius is measured on screen: zooming in shrinks it in scene units.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=200.0)
        target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=500.0, y_pos=100.0)
        assert source_item is not None and target_item is not None
        editor.view.centerOn(QPointF(400.0, 200.0))
        qt_app.processEvents()
        output_port: graph.PortItem = source_item.outputs[0]
        input_port: graph.PortItem = target_item.inputs[0]
        radius: float = graph.EditorGraphicsCommonFeatures.PORT_ATTRACTION_RADIUS

        # Beyond the radius the preview follows the pointer and nothing connects.
        far_point: QPointF = QPointF(input_port.scenePos().x() - 1.5 * radius, input_port.scenePos().y())
        preview_end: QPointF
        highlighted: bool
        preview_end, highlighted = _draw_wire_towards(editor=editor, qt_app=qt_app,
                                                      source_port=output_port, end_scene=far_point)
        assert not highlighted
        assert preview_end != input_port.scenePos()
        assert not _is_connected_to(output_port=output_port, input_port=input_port)

        # Within the radius the preview snaps to the input and the release connects.
        near_point: QPointF = QPointF(input_port.scenePos().x() - 0.6 * radius,
                                      input_port.scenePos().y() + 0.3 * radius)
        preview_end, highlighted = _draw_wire_towards(editor=editor, qt_app=qt_app,
                                                      source_port=output_port, end_scene=near_point)
        assert highlighted
        assert preview_end == input_port.scenePos()
        assert _is_connected_to(output_port=output_port, input_port=input_port)
        assert editor.scene._attracting_port is None
        assert not input_port._attracting
    finally:
        _close_editor(editor=editor, qt_app=qt_app)


def test_attraction_radius_is_measured_on_screen(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    At double zoom, a point within the radius in scene units is outside it on screen.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=200.0)
        target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=500.0, y_pos=100.0)
        assert source_item is not None and target_item is not None
        editor.view.scale(2.0, 2.0)
        editor.view.centerOn(QPointF(400.0, 200.0))
        qt_app.processEvents()
        output_port: graph.PortItem = source_item.outputs[0]
        input_port: graph.PortItem = target_item.inputs[0]
        radius: float = graph.EditorGraphicsCommonFeatures.PORT_ATTRACTION_RADIUS

        # 0.75 radius in scene units is 1.5 radius on screen: no attraction.
        far_point: QPointF = QPointF(input_port.scenePos().x() - 0.75 * radius, input_port.scenePos().y())
        preview_end: QPointF
        highlighted: bool
        preview_end, highlighted = _draw_wire_towards(editor=editor, qt_app=qt_app,
                                                      source_port=output_port, end_scene=far_point)
        assert not highlighted
        assert not _is_connected_to(output_port=output_port, input_port=input_port)

        # 0.4 radius in scene units is 0.8 radius on screen: attraction.
        near_point: QPointF = QPointF(input_port.scenePos().x() - 0.4 * radius, input_port.scenePos().y())
        preview_end, highlighted = _draw_wire_towards(editor=editor, qt_app=qt_app,
                                                      source_port=output_port, end_scene=near_point)
        assert highlighted
        assert preview_end == input_port.scenePos()
        assert _is_connected_to(output_port=output_port, input_port=input_port)
    finally:
        _close_editor(editor=editor, qt_app=qt_app)


def test_connected_input_does_not_attract(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    An input that already has its single connection does not attract another wire.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=200.0)
        target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=500.0, y_pos=100.0)
        other_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=0.0)
        assert source_item is not None and target_item is not None and other_item is not None
        editor.view.centerOn(QPointF(400.0, 200.0))
        qt_app.processEvents()
        input_port: graph.PortItem = target_item.inputs[0]
        editor.scene.connect_ports(other_item.outputs[0], input_port)
        qt_app.processEvents()
        radius: float = graph.EditorGraphicsCommonFeatures.PORT_ATTRACTION_RADIUS

        near_point: QPointF = QPointF(input_port.scenePos().x() - 0.6 * radius,
                                      input_port.scenePos().y() + 0.3 * radius)
        preview_end: QPointF
        highlighted: bool
        preview_end, highlighted = _draw_wire_towards(editor=editor, qt_app=qt_app,
                                                      source_port=source_item.outputs[0], end_scene=near_point)
        assert not highlighted
        assert preview_end != input_port.scenePos()
        assert not _is_connected_to(output_port=source_item.outputs[0], input_port=input_port)
        assert len(editor.diagram.con_data) == 1
    finally:
        _close_editor(editor=editor, qt_app=qt_app)
