# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Editing the public interface of composite blocks.

These tests fix the behaviour of the port editing tools: new ports are named
``inputN``/``outputN``, removing a port shifts the wires of the parent
diagram, copying and pasting a port creates a new public port, dropping a wire
on the left half of a composite block adds an input, and the port entries of
the library only appear inside a block.
"""
from __future__ import annotations

import sys
from typing import List

from PySide6 import QtWidgets

from VeraGrid.Gui.DynamicModelEditor.Editor import dynamic_editor_graphics as graph
from VeraGrid.Gui.DynamicModelEditor.Editor.block_interface_editor import (
    BlockInterfaceEditor,
    can_edit_block_interface,
    count_content_children,
    find_parent_block,
    get_next_port_name,
    get_port_shells,
    has_network_ports,
    is_port_used_by_equations,
)
from VeraGrid.Gui.DynamicModelEditor.Editor.interface_port_roles import get_node_block_type
from VeraGrid.Gui.DynamicModelEditor.Editor.DynamicLibrary.dynamic_editor_library import (
    DynamicEditorLibrary,
    LibraryLeafSpec,
)
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGridEngine.Devices.Diagrams.block_diagram import BlockDiagram, BlockDiagramConnection, BlockDiagramNode
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Devices.Injections.generator import Generator
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Templates.device_template_materialization import create_generic_block
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Expr, Var
from VeraGridEngine.enumerations import BlockType, DynamicSimulationMode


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


def build_editor(block: Block, root_block: Block, var_factory: VarFactory) -> DynamicBlockEditorGUI:
    """Open one block in a nested (non-root) RMS editor.

    :param block: Block to edit from inside.
    :param root_block: Top-level working block that contains ``block``.
    :param var_factory: Factory owning the symbolic identities.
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
        root_block=root_block,
        api_object=device,
        current_theme="Light",
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
        circuit=circuit,
        is_root_editor=False,
        modal=False,
    )


def close_editor(editor: DynamicBlockEditorGUI, application: QtWidgets.QApplication) -> None:
    """Close an editor without triggering the unsaved-changes prompt.

    :param editor: Editor to close.
    :param application: Running Qt application.
    :return: None.
    """
    editor.has_unapplied_changes = False
    editor.close()
    application.processEvents()


def get_port_items(editor: DynamicBlockEditorGUI) -> List[graph.InterfacePortItem]:
    """Return the port shells drawn in one editor.

    :param editor: Editor whose scene is inspected.
    :return: Port items.
    """
    return list(item for item in editor.scene.items() if isinstance(item, graph.InterfacePortItem))


def add_child_node(owner: Block, child: Block, x_pos: float) -> None:
    """Add one Generic child to a block and to its diagram.

    :param owner: Block receiving the child.
    :param child: Generic block to add.
    :param x_pos: Scene x coordinate of the child.
    :return: None.
    """
    owner.add(child)
    owner.diagram.add_node(name=child.name, x=x_pos, y=0.0, tpe=BlockType.GENERIC.name, device_uid=child.uid)


def build_parent_with_wired_generic(var_factory: VarFactory) -> tuple[Block, Block, Block]:
    """Build a parent block where one source feeds both inputs of a Generic.

    :param var_factory: Factory owning the symbolic identities.
    :return: ``(parent, source, generic)``.
    """
    parent: Block = Block(name="parent")
    source: Block = create_generic_block(var_factory=var_factory, inputs=0, outputs=2, name="source")
    generic: Block = create_generic_block(var_factory=var_factory, inputs=2, outputs=1, name="generic")
    add_child_node(parent, source, 0.0)
    add_child_node(parent, generic, 300.0)
    port_index: int
    for port_index in range(2):
        var_factory.register_symbolic_connection(source_var=source.out_vars[port_index],
                                                 target_var=generic.in_vars[port_index])
        parent.diagram.add_branch(connectionitem_uid=1000 + port_index,
                                  device_uid_from=source.uid,
                                  device_uid_to=generic.uid,
                                  port_number_from=port_index,
                                  port_number_to=port_index)
    return parent, source, generic


def test_new_port_names_skip_used_names() -> None:
    """New ports take the first free ``inputN``/``outputN`` name.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=2, outputs=0, name="generic")
    generic.in_vars[0].name = "input1"
    assert get_next_port_name(generic, True) == "input0"
    assert get_next_port_name(generic, False) == "output0"

    interface: BlockInterfaceEditor = BlockInterfaceEditor(var_factory=var_factory)
    assert interface.add_port(generic, True).name == "input0"
    assert interface.add_port(generic, True).name == "input2"
    assert len(generic.in_vars) == 4


def test_only_composite_blocks_have_an_editable_interface() -> None:
    """Generic blocks and blocks with content children are editable; shells are not.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=1, outputs=1, name="generic")
    interface: BlockInterfaceEditor = BlockInterfaceEditor(var_factory=var_factory)
    assert interface.synchronize_port_shells(generic) is False  # never opened: nothing to draw
    interface.add_port_shell(generic, generic.in_vars[0], True)
    assert interface.synchronize_port_shells(generic) is True  # the output shell is added
    assert len(get_port_shells(generic)) == 2

    # Port shells alone never turn an equation block into a composite one.
    assert count_content_children(generic) == 0
    assert can_edit_block_interface(generic, BlockType.GENERIC) is True
    assert can_edit_block_interface(generic, None) is False
    assert can_edit_block_interface(generic, BlockType.BLOCK_INPUT) is False
    assert can_edit_block_interface(None, BlockType.GENERIC) is False


def test_removing_a_port_shifts_the_parent_wires() -> None:
    """Removing input 0 disconnects its wire and moves the next wire to index 0.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    parent: Block
    source: Block
    generic: Block
    parent, source, generic = build_parent_with_wired_generic(var_factory)
    interface: BlockInterfaceEditor = BlockInterfaceEditor(var_factory=var_factory)

    assert find_parent_block(parent, generic) is parent
    kept_name: str = generic.in_vars[1].name
    assert interface.remove_port(generic, generic.in_vars[0], parent) is True

    assert list(var.name for var in generic.in_vars) == list((kept_name,))
    assert list(parent.diagram.con_data.keys()) == list((1001,))
    assert parent.diagram.con_data[1001].port_number_to == 0


def test_nested_editor_draws_numbered_port_capsules() -> None:
    """Inside a Generic block every port is an InterfacePortItem numbered by position.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=2, outputs=1, name="generic")

    editor: DynamicBlockEditorGUI = build_editor(generic, generic, var_factory)
    editor.rebuild_scene_from_diagram()

    ports: List[graph.InterfacePortItem] = get_port_items(editor)
    assert len(ports) == 3
    input_numbers: List[int] = sorted(port.port_number for port in ports if port.is_input_port())
    output_numbers: List[int] = sorted(port.port_number for port in ports if not port.is_input_port())
    assert input_numbers == list((1, 2))
    assert output_numbers == list((1,))
    close_editor(editor, application)


def test_paste_of_a_port_creates_a_new_public_input() -> None:
    """Copying and pasting an input port adds ``input2`` to the block.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=2, outputs=1, name="generic")

    editor: DynamicBlockEditorGUI = build_editor(generic, generic, var_factory)
    editor.rebuild_scene_from_diagram()
    editor.scene.clearSelection()
    input_port: graph.InterfacePortItem = next(port for port in get_port_items(editor) if port.is_input_port())
    input_port.setSelected(True)

    editor.copy_selected_blocks()
    editor.paste_copied_blocks()

    assert list(var.name for var in generic.in_vars)[-1] == "input2"
    assert len(generic.in_vars) == 3
    assert len(get_port_items(editor)) == 4
    assert sum(1 for shell, node_key, is_input in get_port_shells(generic) if is_input) == 3
    close_editor(editor, application)


def test_deleting_a_port_item_removes_the_public_port() -> None:
    """Deleting an input shell removes the variable and renumbers the rest.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    parent: Block
    source: Block
    generic: Block
    parent, source, generic = build_parent_with_wired_generic(var_factory)

    editor: DynamicBlockEditorGUI = build_editor(generic, parent, var_factory)
    editor.rebuild_scene_from_diagram()
    first_input: graph.InterfacePortItem = next(
        port for port in get_port_items(editor) if port.is_input_port() and port.port_number == 1
    )
    editor.remove_item(first_input)

    assert len(generic.in_vars) == 1
    remaining_inputs: List[graph.InterfacePortItem] = list(
        port for port in get_port_items(editor) if port.is_input_port()
    )
    assert len(remaining_inputs) == 1
    assert remaining_inputs[0].port_number == 1
    assert list(parent.diagram.con_data.keys()) == list((1001,))
    close_editor(editor, application)


def test_wire_drop_on_a_generic_block_adds_and_connects_an_input() -> None:
    """Dropping a wire on a Generic block adds one input wired to the source.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    outer: Block = create_generic_block(var_factory=var_factory, inputs=0, outputs=0, name="outer")
    source: Block = create_generic_block(var_factory=var_factory, inputs=0, outputs=1, name="source")
    target: Block = create_generic_block(var_factory=var_factory, inputs=1, outputs=1, name="target")
    add_child_node(outer, source, 0.0)
    add_child_node(outer, target, 300.0)

    editor: DynamicBlockEditorGUI = build_editor(outer, outer, var_factory)
    editor.rebuild_scene_from_diagram()
    source_item: graph.DynamicBlockGraphicsItem | None = editor.get_scene_item_by_block_uid(source.uid)
    target_item: graph.DynamicBlockGraphicsItem | None = editor.get_scene_item_by_block_uid(target.uid)
    assert isinstance(target_item, graph.GenericBlockItem)
    assert source_item is not None

    assert editor.add_input_port_by_wire_drop(target_item=target_item, source_port=source_item.outputs[0]) is True

    # The new input is appended after the existing one. Its displayed name is
    # not checked: a wire substitutes the target input by the source signal.
    assert len(target.in_vars) == 2
    assert target.in_vars[0].name == "input0"
    new_wires: List[BlockDiagramConnection] = list(
        connection for connection in outer.diagram.con_data.values()
        if connection.from_uid == source.uid and connection.to_uid == target.uid
    )
    assert len(new_wires) == 1
    assert new_wires[0].port_number_to == 1
    close_editor(editor, application)


def test_library_offers_port_entries_only_inside_blocks() -> None:
    """The Tools section lists Input/Output port only for nested editors.

    :return: None.
    """
    get_qt_application()
    nested: DynamicEditorLibrary = DynamicEditorLibrary(None, DynamicSimulationMode.RMS, list(),
                                                        include_block_ports=True)
    device_level: DynamicEditorLibrary = DynamicEditorLibrary(None, DynamicSimulationMode.RMS, list())

    # Only block-type leaves matter here; other Tools leaves carry descriptors.
    nested_payloads: List[BlockType] = list(spec.payload for spec in nested.tree_structure["Tools"]
                                            if isinstance(spec, LibraryLeafSpec)
                                            and isinstance(spec.payload, BlockType))
    device_payloads: List[BlockType] = list(spec.payload for spec in device_level.tree_structure["Tools"]
                                            if isinstance(spec, LibraryLeafSpec)
                                            and isinstance(spec.payload, BlockType))
    assert BlockType.BLOCK_INPUT in nested_payloads
    assert BlockType.BLOCK_OUTPUT in nested_payloads
    assert BlockType.BLOCK_INPUT not in device_payloads
    assert BlockType.BLOCK_OUTPUT not in device_payloads


def get_behaviour_snapshot(block: Block) -> List[str]:
    """Summarize everything that defines the behaviour of one block.

    Port shells are presentation only, so they are left out of the summary.

    :param block: Block to summarize.
    :return: Comparable text lines.
    """
    lines: List[str] = list()
    variable: Var
    for variable in block.in_vars:
        lines.append(f"in {variable.uid} {variable.name}")
    for variable in block.out_vars:
        lines.append(f"out {variable.uid} {variable.name}")
    for variable in block.init_eqs.keys():
        lines.append(f"init {variable.uid} {block.init_eqs[variable]}")
    equation: Expr
    for equation in block.state_eqs:
        lines.append(f"state {equation}")
    for equation in block.algebraic_eqs:
        lines.append(f"algebraic {equation}")
    return lines


def test_legacy_block_opens_without_changing_its_behaviour() -> None:
    """A block saved by an older version keeps its interface, equations and wires.

    The legacy diagram uses ``INPUT_CONN``/``OUTPUT_CONN`` port nodes and has
    no shell for ``input1`` (a port added from the properties dialog). Opening
    it converts the port nodes, draws the missing port, and changes nothing
    that takes part in the simulation.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    parent: Block
    source: Block
    generic: Block
    parent, source, generic = build_parent_with_wired_generic(var_factory)
    input_shell: Block = Block(name=generic.in_vars[0].name, out_vars=list((generic.in_vars[0],)))
    output_shell: Block = Block(name=generic.out_vars[0].name, in_vars=list((generic.out_vars[0],)))
    generic.add(input_shell)
    generic.add(output_shell)
    generic.diagram.add_node(name=input_shell.name, x=0.0, y=0.0,
                             tpe=BlockType.INPUT_CONN.name, device_uid=input_shell.uid)
    generic.diagram.add_node(name=output_shell.name, x=300.0, y=0.0,
                             tpe=BlockType.OUTPUT_CONN.name, device_uid=output_shell.uid)

    behaviour_before: List[str] = get_behaviour_snapshot(generic)
    parent_wires_before: List[tuple[int, int, int, int]] = sorted(
        (connection.from_uid, connection.to_uid, connection.port_number_from, connection.port_number_to)
        for connection in parent.diagram.con_data.values()
    )

    editor: DynamicBlockEditorGUI = build_editor(generic, parent, var_factory)
    editor.rebuild_scene_from_diagram()

    assert get_behaviour_snapshot(generic) == behaviour_before
    assert sorted(
        (connection.from_uid, connection.to_uid, connection.port_number_from, connection.port_number_to)
        for connection in parent.diagram.con_data.values()
    ) == parent_wires_before
    assert count_port_nodes(generic.diagram) == (2, 1)
    assert generic.diagram.node_data[input_shell.uid].x == 0.0
    ports: List[graph.InterfacePortItem] = get_port_items(editor)
    assert sorted(port.port_number for port in ports if port.is_input_port()) == list((1, 2))
    assert len(get_scene_items_of_type(editor, graph.MeasurementsItem)) == 0
    close_editor(editor, application)

    # Reopening the converted block is a no-op.
    reopened: DynamicBlockEditorGUI = build_editor(generic, parent, var_factory)
    reopened.rebuild_scene_from_diagram()
    assert len(get_port_items(reopened)) == 3
    assert get_behaviour_snapshot(generic) == behaviour_before
    close_editor(reopened, application)


def get_scene_items_of_type(editor: DynamicBlockEditorGUI, item_type: type) -> List[QtWidgets.QGraphicsItem]:
    """Return the scene items of one graphics class family.

    :param editor: Editor whose scene is inspected.
    :param item_type: Graphics class to collect.
    :return: Matching items.
    """
    return list(item for item in editor.scene.items() if isinstance(item, item_type))


def test_new_port_names_skip_internal_variable_names() -> None:
    """A new port never reuses the name of an internal variable of the block.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=1, outputs=0, name="generic")
    generic.algebraic_vars.append(var_factory.add_var(name="input1"))
    assert get_next_port_name(generic, True) == "input2"


def test_port_usage_in_equations_is_detected() -> None:
    """Only real uses count; the initialization of the port itself does not.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=2, outputs=1, name="generic")
    assert is_port_used_by_equations(generic, generic.out_vars[0]) is False

    internal: Var = var_factory.add_var(name="x")
    generic.algebraic_vars.append(internal)
    generic.algebraic_eqs.append(internal - generic.in_vars[1])
    assert is_port_used_by_equations(generic, generic.in_vars[1]) is True
    assert is_port_used_by_equations(generic, generic.in_vars[0]) is False


def test_blocks_with_network_ports_keep_their_interface() -> None:
    """Ports bound to network terminals are never edited from the canvas.

    :return: None.
    """
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=1, outputs=0, name="generic")
    generic.in_vars.append(var_factory.add_var(name="Vm", network_conn=True))
    assert has_network_ports(generic) is True
    assert can_edit_block_interface(generic, BlockType.GENERIC) is False


def test_deleting_a_port_used_by_equations_is_refused() -> None:
    """The editor keeps a port that the equations of the block still use.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    var_factory: VarFactory = VarFactory()
    generic: Block = create_generic_block(var_factory=var_factory, inputs=1, outputs=1, name="generic")
    internal: Var = var_factory.add_var(name="x")
    generic.algebraic_vars.append(internal)
    generic.algebraic_eqs.append(internal - generic.in_vars[0])

    editor: DynamicBlockEditorGUI = build_editor(generic, generic, var_factory)
    editor.rebuild_scene_from_diagram()
    input_port: graph.InterfacePortItem = next(port for port in get_port_items(editor) if port.is_input_port())
    editor.remove_item(input_port)

    assert len(generic.in_vars) == 1
    assert len(get_port_items(editor)) == 2
    close_editor(editor, application)
