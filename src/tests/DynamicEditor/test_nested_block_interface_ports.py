# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Nested block ports must behave as connections, never as measurement blocks.

Inside a composite block (for example a Generic block opened with Ctrl+click)
each public input and output is shown as one port shell. These tests fix the
contract of those shells: explicit ``BLOCK_INPUT``/``BLOCK_OUTPUT`` diagram
nodes, protected connection items after every scene rebuild, and in-place
migration of diagrams saved with the older ``INPUT_CONN``/``OUTPUT_CONN`` types.
"""
from __future__ import annotations

import sys
from typing import List

from PySide6 import QtWidgets

from VeraGrid.Gui.DynamicModelEditor.Editor import dynamic_editor_graphics as graph
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGrid.Gui.DynamicModelEditor.Editor.interface_port_roles import (
    classify_interface_node,
    get_interface_node_type,
    get_node_block_type,
    migrate_legacy_block_port_nodes,
)
from VeraGridEngine.Devices.Diagrams.block_diagram import BlockDiagram, BlockDiagramNode
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Templates.device_template_materialization import create_generic_block
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode, InterfaceNodeRole


def get_qt_application() -> QtWidgets.QApplication:
    """Retain one QApplication for graphical tests.

    :return: Existing or newly created application.
    """
    application: QtWidgets.QApplication | None = QtWidgets.QApplication.instance()
    if application is None:
        return QtWidgets.QApplication(sys.argv)
    else:
        return application


def count_port_nodes(diagram: BlockDiagram) -> tuple[int, int]:
    """Count the explicit block-port nodes of one diagram.

    :param diagram: Diagram to inspect.
    :return: ``(BLOCK_INPUT count, BLOCK_OUTPUT count)``.
    """
    input_count: int = 0
    output_count: int = 0
    node: BlockDiagramNode
    for node in diagram.node_data.values():
        node_block_type: BlockType | None = get_node_block_type(node.tpe)
        if node_block_type == BlockType.BLOCK_INPUT:
            input_count += 1
        elif node_block_type == BlockType.BLOCK_OUTPUT:
            output_count += 1
        else:
            pass
    return input_count, output_count


def build_legacy_nested_generic(var_factory: VarFactory) -> Block:
    """Build a Generic block whose diagram uses the legacy port node types.

    :param var_factory: Factory owning every symbolic identity.
    :return: Generic block with one input and one output shell.
    """
    owner: Block = create_generic_block(var_factory=var_factory, inputs=1, outputs=1, name="legacy_generic")
    input_shell: Block = Block(name=owner.in_vars[0].name, out_vars=list((owner.in_vars[0],)))
    output_shell: Block = Block(name=owner.out_vars[0].name, in_vars=list((owner.out_vars[0],)))
    owner.add(input_shell)
    owner.add(output_shell)
    owner.diagram.add_node(name=input_shell.name, x=0.0, y=0.0,
                           tpe=BlockType.INPUT_CONN.name, device_uid=input_shell.uid)
    owner.diagram.add_node(name=output_shell.name, x=300.0, y=0.0,
                           tpe=BlockType.OUTPUT_CONN.name, device_uid=output_shell.uid)
    return owner


def build_nested_editor(block: Block, var_factory: VarFactory) -> DynamicBlockEditorGUI:
    """Open one block in a nested (non-root) RMS editor.

    :param block: Block to edit from inside.
    :param var_factory: Factory owning the block's symbolic identities.
    :return: Editor instance.
    """
    circuit: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name="Bus")
    circuit.add_bus(bus)
    device: Generator = Generator(name="Device")
    circuit.add_generator(bus, device)
    return DynamicBlockEditorGUI(
        var_factory=var_factory,
        current_block=block,
        api_object=device,
        current_theme="Light",
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
        circuit=circuit,
        is_root_editor=False,
        modal=False,
    )


def get_port_scene_items(editor: DynamicBlockEditorGUI) -> List[graph.ProtectedConnectionBlockItem]:
    """Return the protected connection items (ports and measurements) of the scene.

    :param editor: Editor whose scene is inspected.
    :return: Matching items.
    """
    return list(item for item in editor.scene.items() if isinstance(item, graph.ProtectedConnectionBlockItem))


def get_measurement_scene_items(editor: DynamicBlockEditorGUI) -> List[graph.MeasurementsItem]:
    """Return the measurement items of the scene.

    :param editor: Editor whose scene is inspected.
    :return: Matching items.
    """
    return list(item for item in editor.scene.items() if isinstance(item, graph.MeasurementsItem))


def close_editor(editor: DynamicBlockEditorGUI, application: QtWidgets.QApplication) -> None:
    """Close an editor without triggering the unsaved-changes prompt.

    :param editor: Editor to close.
    :param application: Running Qt application.
    :return: None.
    """
    editor.has_unapplied_changes = False
    editor.close()
    application.processEvents()


def test_role_classification_separates_block_ports_from_network_boundaries() -> None:
    """Shape and editor level decide the role of every interface node.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    signal: Var = var_factory.add_var(name="input0")
    shell: Block = Block(name="input0", out_vars=list((signal,)))
    grouped: Block = Block(
        name=BlockType.INPUT_CONN.name,
        out_vars=list((var_factory.add_var(name="Vm"), var_factory.add_var(name="Va"),)),
    )

    assert classify_interface_node(BlockType.BLOCK_INPUT, shell, True) == InterfaceNodeRole.BLOCK_INPUT_PORT
    assert classify_interface_node(BlockType.INPUT_CONN, shell, False) == InterfaceNodeRole.BLOCK_INPUT_PORT
    assert classify_interface_node(BlockType.INPUT_CONN, shell, True) == InterfaceNodeRole.NETWORK_BOUNDARY
    assert classify_interface_node(BlockType.INPUT_CONN, grouped, False) == InterfaceNodeRole.NETWORK_BOUNDARY
    assert classify_interface_node(BlockType.BLOCK_OUTPUT, shell, False) == InterfaceNodeRole.NONE
    assert get_node_block_type(get_interface_node_type(BlockType.INPUT_CONN,
                                                       is_root_editor=False)) == BlockType.BLOCK_INPUT
    assert get_node_block_type(get_interface_node_type(BlockType.OUTPUT_CONN,
                                                       is_root_editor=True)) == BlockType.OUTPUT_CONN


def test_legacy_migration_only_converts_the_owner_ports() -> None:
    """Only shells exposing the owner's own variables are converted.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    owner: Block = build_legacy_nested_generic(var_factory)
    foreign_shell: Block = Block(name="foreign", out_vars=list((var_factory.add_var(name="foreign"),)))
    owner.add(foreign_shell)
    owner.diagram.add_node(name=foreign_shell.name, x=0.0, y=100.0,
                           tpe=BlockType.INPUT_CONN.name, device_uid=foreign_shell.uid)

    assert migrate_legacy_block_port_nodes(owner) == 2
    assert count_port_nodes(owner.diagram) == (1, 1)
    assert get_node_block_type(owner.diagram.node_data[foreign_shell.uid].tpe) == BlockType.INPUT_CONN
    # A second pass is a no-op.
    assert migrate_legacy_block_port_nodes(owner) == 0


def test_new_generic_ports_are_protected_items_after_rebuild_and_reopen() -> None:
    """A fresh Generic block exposes its ports as connection shells.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=2, outputs=1, name="generic")

    editor: DynamicBlockEditorGUI = build_nested_editor(generic, var_factory)
    editor.rebuild_scene_from_diagram()

    ports: List[graph.ProtectedConnectionBlockItem] = get_port_scene_items(editor)
    assert len(ports) == 3
    assert len(get_measurement_scene_items(editor)) == 0
    assert all(isinstance(port, graph.InterfacePortItem) for port in ports)
    assert count_port_nodes(generic.diagram) == (2, 1)
    assert all(get_node_block_type(node.tpe) not in (BlockType.INPUT_CONN, BlockType.OUTPUT_CONN)
               for node in generic.diagram.node_data.values())
    close_editor(editor, application)

    # Reopening must neither duplicate the ports nor turn them into measurements.
    reopened: DynamicBlockEditorGUI = build_nested_editor(generic, var_factory)
    reopened.rebuild_scene_from_diagram()
    assert len(get_port_scene_items(reopened)) == 3
    assert len(get_measurement_scene_items(reopened)) == 0
    assert count_port_nodes(generic.diagram) == (2, 1)
    close_editor(reopened, application)


def test_legacy_nested_ports_are_migrated_when_the_block_is_opened() -> None:
    """Diagrams saved with INPUT_CONN/OUTPUT_CONN ports open as block ports.

    This is the case of the reported issue: the ``input0`` shell of a Generic
    block used to be rebuilt as a measurement block and opened the
    measurement dialog on double click.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    owner: Block = build_legacy_nested_generic(var_factory)

    editor: DynamicBlockEditorGUI = build_nested_editor(owner, var_factory)
    editor.rebuild_scene_from_diagram()

    ports: List[graph.ProtectedConnectionBlockItem] = get_port_scene_items(editor)
    assert len(ports) == 2
    assert len(get_measurement_scene_items(editor)) == 0
    assert all(isinstance(port, graph.InterfacePortItem) for port in ports)
    assert count_port_nodes(owner.diagram) == (1, 1)
    # Positions survive the migration.
    input_port: graph.ProtectedConnectionBlockItem = next(port for port in ports if len(port.subsys.out_vars) == 1)
    assert input_port.pos().x() == 0.0
    close_editor(editor, application)
