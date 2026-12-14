# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""End-to-end workflow: one block output feeding several inputs in the dynamic editor."""
from __future__ import annotations

from PySide6 import QtWidgets
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

import VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_editor_graphics as graph
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode, DynEditorGraphicsModes


def _drag_wire(editor: DynamicBlockEditorGUI, qt_app: QtWidgets.QApplication,
               source_port: graph.PortItem, target_port: graph.PortItem) -> None:
    """
    Draw one wire with the mouse, from one port to another, as a user does.

    :param editor: Editor whose view receives the mouse events.
    :param qt_app: Qt application that processes the events.
    :param source_port: Port where the button is pressed.
    :param target_port: Port where the button is released.
    :return: None.
    """
    viewport: QtWidgets.QWidget = editor.view.viewport()
    # Aim at the centre of each port's hit area: an input port's anchor is the
    # tip of its triangle, which lies on the boundary of its hit circle, so a
    # release there misses the port and lands on the block body instead.
    start: QPoint = editor.view.mapFromScene(source_port.sceneBoundingRect().center())
    end: QPoint = editor.view.mapFromScene(target_port.sceneBoundingRect().center())

    # Press, move through the canvas and release on the target, so the scene
    # handlers see the same event sequence as an interactive drag.
    QTest.mouseMove(viewport, start)
    qt_app.processEvents()
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
    qt_app.processEvents()
    QTest.mouseMove(viewport, QPoint((start.x() + end.x()) // 2, (start.y() + end.y()) // 2))
    qt_app.processEvents()
    QTest.mouseMove(viewport, end)
    qt_app.processEvents()
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
    qt_app.processEvents()


def _get_connection_items(editor: DynamicBlockEditorGUI) -> list[graph.ConnectionItem]:
    """
    Return the connection items currently drawn in the editor scene.

    :param editor: Editor to inspect.
    :return: Connection items in the scene.
    """
    connection_items: list[graph.ConnectionItem] = list()
    scene_item: QtWidgets.QGraphicsItem
    for scene_item in editor.scene.items():
        if isinstance(scene_item, graph.ConnectionItem):
            connection_items.append(scene_item)
        else:
            pass
    return connection_items


def _assert_input_fed_by_output(editor: DynamicBlockEditorGUI,
                                output_port: graph.PortItem,
                                input_port: graph.PortItem) -> None:
    """
    Check that the symbolic connection makes one input read one output.

    :param editor: Editor owning the variable factory.
    :param output_port: Driving output port.
    :param input_port: Driven input port.
    :return: None.
    """
    output_uid: int = output_port.subsystem.subsys.out_vars[output_port.index].non_mutable_uid
    input_uid: int = input_port.subsystem.subsys.in_vars[input_port.index].non_mutable_uid
    assert editor.var_factory.get_connection_source_non_mutable_uid(input_uid) == output_uid


def test_output_port_feeds_several_inputs_by_mouse(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    Wire one output to two inputs with the mouse, delete one wire and round-trip the routes.

    A connected output is not drawn until hovered, but it must stay reachable
    so a second wire can start from it.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    circuit: MultiCircuit = MultiCircuit()
    root_block: Block = Block(name="fanout_root")
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=circuit.var_factory,
        root_block=root_block,
        current_block=root_block,
        api_object=Generator(name="Fan-out owner"),
        circuit=circuit,
        mode=DynamicSimulationMode.RMS,
        current_theme=DynEditorGraphicsModes.LIGHT,
        templates_list=list(),
        is_root_editor=False,
        modal=False,
        workspace_embedded=False,
        block2blocktype=dict(),
    )
    editor.resize(1200, 800)
    editor.show()
    qt_app.processEvents()

    try:
        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=120.0)
        first_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=400.0, y_pos=40.0)
        second_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=400.0, y_pos=260.0)
        assert source_item is not None and first_item is not None and second_item is not None
        editor.view.centerOn(QPointF(330.0, 180.0))
        qt_app.processEvents()

        output_port: graph.PortItem = source_item.outputs[0]
        first_input: graph.PortItem = first_item.inputs[0]
        second_input: graph.PortItem = second_item.inputs[0]

        # First wire: the output becomes connected and is no longer drawn, but
        # it must remain visible to Qt so the scene still finds it.
        _drag_wire(editor=editor, qt_app=qt_app, source_port=output_port, target_port=first_input)
        assert len(editor.diagram.con_data) == 1
        assert output_port.is_connected()
        assert output_port in editor.scene.items(output_port.scenePos())

        # Second wire from the same, already connected output.
        _drag_wire(editor=editor, qt_app=qt_app, source_port=output_port, target_port=second_input)
        assert len(editor.diagram.con_data) == 2
        assert output_port.connections is not None and len(output_port.connections) == 2
        connection_items: list[graph.ConnectionItem] = _get_connection_items(editor)
        assert len(connection_items) == 2
        connection_item: graph.ConnectionItem
        for connection_item in connection_items:
            assert connection_item.source_port is output_port
            assert editor._qt_routing_session.get_graph(connection_item.con_uid) is not None
        _assert_input_fed_by_output(editor=editor, output_port=output_port, input_port=first_input)
        _assert_input_fed_by_output(editor=editor, output_port=output_port, input_port=second_input)

        # A connected input still admits a single wire: a drop on it is ignored.
        _drag_wire(editor=editor, qt_app=qt_app, source_port=output_port, target_port=first_input)
        assert len(editor.diagram.con_data) == 2

        # Both routes survive a persistence round trip unchanged.
        exported_payloads: dict[int, dict[str, object]] = dict()
        for connection_item in connection_items:
            assert editor.persist_connection_routing_graph_payload(connection_item)
            payload: dict[str, object] | None = editor._qt_routing_session.export_connection_payload(
                connection_item.con_uid)
            assert payload is not None
            exported_payloads[connection_item.con_uid] = payload
            assert editor.unregister_connection_from_routing_graph(connection_item)
            assert editor.hydrate_connection_routing_graph_payload(connection_item)
            assert editor._qt_routing_session.export_connection_payload(
                connection_item.con_uid) == exported_payloads[connection_item.con_uid]

        # Deleting one wire keeps the other and the output stays connected.
        removed_item: graph.ConnectionItem = next(
            item for item in connection_items if item.target_port is first_input)
        kept_item: graph.ConnectionItem = next(
            item for item in connection_items if item.target_port is second_input)
        editor.remove_connection_item(removed_item)
        qt_app.processEvents()
        assert len(editor.diagram.con_data) == 1
        assert kept_item.con_uid in editor.diagram.con_data
        assert output_port.connections is not None and output_port.connections == [kept_item]
        assert not first_input.is_connected()
        assert first_input.isVisible()
        _assert_input_fed_by_output(editor=editor, output_port=output_port, input_port=second_input)
    finally:
        editor.prepare_to_delete()
        editor.close()
        editor.deleteLater()
        qt_app.processEvents()
