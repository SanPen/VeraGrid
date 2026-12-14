# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""End-to-end workflow: a wire only reacts to the pointer along its segments."""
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
    root_block: Block = Block(name="hit_area_root")
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=circuit.var_factory,
        root_block=root_block,
        current_block=root_block,
        api_object=Generator(name="Hit area owner"),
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


def _press_and_release(editor: DynamicBlockEditorGUI, qt_app: QtWidgets.QApplication,
                       scene_point: QPointF) -> bool:
    """
    Click one scene point and report whether a wire took the click.

    :param editor: Editor whose view receives the mouse events.
    :param qt_app: Qt application that processes the events.
    :param scene_point: Scene point that is clicked.
    :return: ``True`` when a wire grabbed the mouse on the press.
    """
    viewport: QtWidgets.QWidget = editor.view.viewport()
    point: QPoint = editor.view.mapFromScene(scene_point)
    QTest.mouseMove(viewport, point)
    qt_app.processEvents()
    QTest.mousePress(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    qt_app.processEvents()
    wire_grabbed: bool = isinstance(editor.scene.mouseGrabberItem(), graph.ConnectionItem)
    QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, point)
    qt_app.processEvents()
    return wire_grabbed


def test_bent_wire_ignores_clicks_between_its_segments(
        dynamic_editor_qt_application: QtWidgets.QApplication,
) -> None:
    """
    A Z-shaped wire takes clicks on its segments but not in the area they enclose.

    Before, the click area of an open path also contained the polygon closing
    it, so a bent wire stole the clicks meant for other wires inside that area.

    :param dynamic_editor_qt_application: Session Qt application of the Dynamic Editor tests.
    :return: None.
    """
    qt_app: QtWidgets.QApplication = dynamic_editor_qt_application
    editor: DynamicBlockEditorGUI = _build_editor(qt_app=qt_app)
    try:
        source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=100.0, y_pos=300.0)
        target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
            block_type=BlockType.GENERIC, x_pos=700.0, y_pos=50.0)
        assert source_item is not None and target_item is not None
        editor.view.centerOn(QPointF(450.0, 200.0))
        qt_app.processEvents()
        editor.scene.connect_ports(source_item.outputs[0], target_item.inputs[0])
        qt_app.processEvents()
        connection_item: graph.ConnectionItem = source_item.outputs[0].connections[0]

        # The route goes right, up along one vertical segment, then right again.
        path: QPainterPath = connection_item.path()
        vertical_x: float = path.elementAt(3).x
        lower_y: float = path.elementAt(3).y
        upper_y: float = path.elementAt(4).y
        target_x: float = path.elementAt(path.elementCount() - 1).x
        assert path.elementAt(4).x == vertical_x and upper_y < lower_y

        # A point inside the closing polygon, far from every segment, is empty.
        enclosed_point: QPointF = QPointF((vertical_x + target_x) / 2.0, upper_y + 35.0)
        assert not _press_and_release(editor=editor, qt_app=qt_app, scene_point=enclosed_point)

        # A point on the vertical segment is still taken by the wire.
        segment_point: QPointF = QPointF(vertical_x, (lower_y + upper_y) / 2.0)
        assert _press_and_release(editor=editor, qt_app=qt_app, scene_point=segment_point)
    finally:
        _close_editor(editor=editor, qt_app=qt_app)
