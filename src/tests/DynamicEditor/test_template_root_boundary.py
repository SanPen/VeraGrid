# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""A device opened with an assigned template shows the same root boundary as an empty one.

Assigning a dynamic template binds the device inputs to the bus variables,
which keep the neutral bus names (``Vm``, ``Va``, ``v_A``...). The editor must
still present one grouped input boundary whose ports are labelled with the
device terminals (``Vmf``, ``Vmt``, ``vf_A``...), already wired to the model,
both in RMS and in EMT.
"""
from __future__ import annotations

import sys
from typing import List

import pytest
from PySide6 import QtWidgets

import VeraGridEngine.api as gce
from VeraGrid.Gui.DynamicModelEditor.Editor import dynamic_editor_graphics as graph
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGrid.Gui.DynamicModelEditor.Editor.interface_port_roles import (
    get_node_block_type,
    is_measurement_block_type,
)
from VeraGrid.Gui.DynamicModelEditor.Workspace.dynamic_editor_workspace_session import (
    DynamicEditorWorkspaceSession,
)
from VeraGrid.Gui.DynamicModelEditor.Workspace.dynamic_editor_workspace_window import (
    DynamicEditorWorkspaceWindow,
)
from VeraGridEngine.Devices.Diagrams.block_diagram import BlockDiagramConnection, BlockDiagramNode
from VeraGridEngine.Devices.types import ALL_DEV_TYPES
from VeraGridEngine.Templates.default_load_rms_template import get_load_rms_template
from VeraGridEngine.Templates.Emt.dc_line.dc_line_emt_template import get_dc_line_emt_template
from VeraGridEngine.Templates.Emt.line.pi_line_emt_template import get_pi_line_emt_template
from VeraGridEngine.Templates.Rms.dc_line.dc_line_rms_template_v2 import build_dc_line_rms_v2
from VeraGridEngine.Templates.Rms.line.line_rms_template import get_line_rms_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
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


def build_line_circuit(mode: DynamicSimulationMode, with_template: bool) -> tuple[gce.MultiCircuit, gce.Line]:
    """Build a two-bus grid whose line optionally carries a dynamic template.

    :param mode: Simulation domain of the assigned template.
    :param with_template: Whether the line receives the library template.
    :return: Circuit and its line.
    """
    circuit: gce.MultiCircuit = gce.MultiCircuit(Sbase=100, fbase=50.0)
    bus_from: gce.Bus = gce.Bus(name="Bus 2", Vnom=10.0)
    bus_to: gce.Bus = gce.Bus(name="Bus 1", Vnom=10.0)
    circuit.add_bus(bus_from)
    circuit.add_bus(bus_to)
    line: gce.Line = gce.Line(bus_from=bus_from, bus_to=bus_to, name="Line 2", r=0.01, x=0.1)
    circuit.add_line(line)

    # Assigning the template is the user action that binds the model to the buses.
    if with_template:
        if mode == DynamicSimulationMode.RMS:
            line.rms_template = get_line_rms_template(vfactory=circuit.var_factory)
        else:
            line.emt_template = get_pi_line_emt_template(vf=circuit.var_factory,
                                                         phN=False,
                                                         phA=True,
                                                         phB=True,
                                                         phC=True)
    else:
        pass
    return circuit, line


def build_dc_line_circuit(mode: DynamicSimulationMode, with_template: bool) -> tuple[gce.MultiCircuit, gce.DcLine]:
    """Build a two-bus DC grid whose line optionally carries a dynamic template.

    Both ends of a DC line are bound to a bus variable with the same name and
    the same reference, so nothing but the bus identity tells them apart.

    :param mode: Simulation domain of the assigned template.
    :param with_template: Whether the line receives the library template.
    :return: Circuit and its DC line.
    """
    circuit: gce.MultiCircuit = gce.MultiCircuit(Sbase=100, fbase=50.0)
    bus_from: gce.Bus = gce.Bus(name="Bus 1", Vnom=10.0, is_dc=True)
    bus_to: gce.Bus = gce.Bus(name="Bus 2", Vnom=10.0, is_dc=True)
    circuit.add_bus(bus_from)
    circuit.add_bus(bus_to)
    dc_line: gce.DcLine = gce.DcLine(bus_from=bus_from, bus_to=bus_to, name="DC line 1")
    circuit.add_dc_line(dc_line)

    # Assigning the template is the user action that binds the model to the buses.
    if with_template:
        if mode == DynamicSimulationMode.RMS:
            dc_line.rms_template = build_dc_line_rms_v2(vfactory=circuit.var_factory)
        else:
            dc_line.emt_template = get_dc_line_emt_template(vf=circuit.var_factory)
    else:
        pass
    return circuit, dc_line


def build_branch_circuit(mode: DynamicSimulationMode,
                         with_template: bool,
                         is_dc: bool) -> tuple[gce.MultiCircuit, gce.Line | gce.DcLine]:
    """Build the AC or the DC two-bus grid of one test case.

    :param mode: Simulation domain of the assigned template.
    :param with_template: Whether the branch receives the library template.
    :param is_dc: Whether the branch is a DC line between DC buses.
    :return: Circuit and its branch.
    """
    if is_dc:
        return build_dc_line_circuit(mode=mode, with_template=with_template)
    else:
        return build_line_circuit(mode=mode, with_template=with_template)


def open_root_editor(session: DynamicEditorWorkspaceSession,
                     api_object: ALL_DEV_TYPES,
                     circuit: gce.MultiCircuit,
                     mode: DynamicSimulationMode) -> DynamicBlockEditorGUI:
    """Open the dynamic editor of one device through the workspace, as the GUI does.

    :param session: Workspace session owning the opened window.
    :param api_object: Device whose model is edited.
    :param circuit: Circuit owning the device.
    :param mode: Simulation domain to open.
    :return: Root block editor of the device.
    """
    workspace: DynamicEditorWorkspaceWindow = DynamicEditorWorkspaceWindow(session=session)
    workspace.open_dynamic_editor_for(api_object, circuit, preferred_mode=mode)
    editor: DynamicBlockEditorGUI | None = workspace.get_current_block_editor()
    assert editor is not None
    return editor


def close_root_editor(session: DynamicEditorWorkspaceSession,
                      editor: DynamicBlockEditorGUI,
                      application: QtWidgets.QApplication) -> None:
    """Close the workspace of one test without the unsaved-changes question.

    Laying out a template for the first time is an unapplied edit, and closing
    would ask whether to keep it. The tests never save, so the edit is dropped.

    :param session: Workspace session owning the editor window.
    :param editor: Root block editor opened by the test.
    :param application: Running Qt application.
    :return: None.
    """
    editor.has_unapplied_changes = False
    session.reset_for_tests()
    application.processEvents()


def get_boundary_item(editor: DynamicBlockEditorGUI, block_type: BlockType) -> graph.MeasurementsItem:
    """Return the single root boundary item of one direction.

    :param editor: Root block editor.
    :param block_type: ``INPUT_CONN`` or ``OUTPUT_CONN``.
    :return: Graphics item of that boundary.
    """
    boundary_uids: List[int] = list()
    node: BlockDiagramNode
    for node in editor.diagram.node_data.values():
        node_block_type: BlockType | None = get_node_block_type(node.tpe)
        # A measurement block in place of the grouped boundary is the defect
        # this module guards against, so it must not exist at all.
        assert not is_measurement_block_type(node_block_type)
        if node_block_type == block_type:
            boundary_uids.append(node.device_uid)
        else:
            pass
    assert len(boundary_uids) == 1

    boundary_items: List[graph.MeasurementsItem] = list()
    scene_item: QtWidgets.QGraphicsItem
    for scene_item in editor.scene.items():
        if isinstance(scene_item, graph.MeasurementsItem):
            if scene_item.subsys is not None and scene_item.subsys.uid == boundary_uids[0]:
                boundary_items.append(scene_item)
            else:
                pass
        else:
            pass
    assert len(boundary_items) == 1
    return boundary_items[0]


def get_output_labels(item: graph.MeasurementsItem) -> List[str]:
    """Return the text drawn next to every output port of one item.

    :param item: Boundary graphics item.
    :return: Ordered output port labels.
    """
    labels: List[str] = list()
    label_item: QtWidgets.QGraphicsTextItem
    for label_item in item.output_labels:
        labels.append(label_item.toPlainText())
    return labels


def get_variable_names(variables: List[Var]) -> List[str]:
    """Return the symbolic names of a variable list.

    :param variables: Variables to read.
    :return: Ordered variable names.
    """
    names: List[str] = list()
    variable: Var
    for variable in variables:
        names.append(variable.name)
    return names


@pytest.mark.parametrize(
    ("mode", "is_dc", "terminal_labels", "bus_names"),
    list((
        (DynamicSimulationMode.RMS,
         False,
         list(("Vmf", "Vaf", "Vmt", "Vat")),
         list(("Vm", "Va", "Vm", "Va"))),
        (DynamicSimulationMode.EMT,
         False,
         list(("vf_A", "vf_B", "vf_C", "vt_A", "vt_B", "vt_C")),
         list(("v_A", "v_B", "v_C", "v_A", "v_B", "v_C"))),
        (DynamicSimulationMode.RMS,
         True,
         list(("Vf_dc", "Vt_dc")),
         list(("Vdc", "Vdc"))),
        (DynamicSimulationMode.EMT,
         True,
         list(("Vf_dc", "Vt_dc")),
         list(("v_DC", "v_DC"))),
    )),
)
def test_line_with_template_opens_with_one_wired_terminal_boundary(
        mode: DynamicSimulationMode,
        is_dc: bool,
        terminal_labels: List[str],
        bus_names: List[str],
) -> None:
    """Open a templated line and find its inputs grouped, labelled and wired once.

    :param mode: Simulation domain under test.
    :param is_dc: Whether the line is a DC line between DC buses.
    :param terminal_labels: Labels expected on the input boundary.
    :param bus_names: Names the bound variables keep from their buses.
    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    session: DynamicEditorWorkspaceSession = DynamicEditorWorkspaceSession()
    circuit: gce.MultiCircuit
    line: gce.Line | gce.DcLine
    circuit, line = build_branch_circuit(mode=mode, with_template=True, is_dc=is_dc)
    editor: DynamicBlockEditorGUI = open_root_editor(session=session, api_object=line, circuit=circuit, mode=mode)

    # One grouped input boundary lists both terminals exactly once.
    input_item: graph.MeasurementsItem = get_boundary_item(editor=editor, block_type=BlockType.INPUT_CONN)
    assert get_output_labels(item=input_item) == terminal_labels

    # The labels are presentation only: the bound variables keep the neutral
    # bus names that injections connected to the same bus rely on.
    assert get_variable_names(variables=editor.main_block.in_vars) == bus_names

    # The template block is the only model child besides the two boundaries.
    output_item: graph.MeasurementsItem = get_boundary_item(editor=editor, block_type=BlockType.OUTPUT_CONN)
    model_blocks: List[Block] = list()
    child: Block
    for child in editor.main_block.children:
        if child is input_item.subsys or child is output_item.subsys:
            pass
        else:
            model_blocks.append(child)
    assert len(model_blocks) == 1

    # Every model input is fed by one wire leaving the matching boundary port.
    fed_input_ports: List[int] = list()
    connection: BlockDiagramConnection
    for connection in editor.diagram.con_data.values():
        if connection.to_uid == model_blocks[0].uid:
            assert connection.from_uid == input_item.subsys.uid
            assert connection.port_number_from == connection.port_number_to
            fed_input_ports.append(connection.port_number_to)
        else:
            pass
    assert sorted(fed_input_ports) == list(range(len(terminal_labels)))

    # Drawing the wires must leave every terminal on its own bus variable: a
    # wire crossing the two ends would merge them into a single identity.
    input_identities: set[int] = set()
    input_var: Var
    for input_var in editor.main_block.in_vars:
        input_identities.add(input_var.uid)
    assert len(input_identities) == len(terminal_labels)

    close_root_editor(session=session, editor=editor, application=application)


@pytest.mark.parametrize(
    ("mode", "is_dc"),
    list((
        (DynamicSimulationMode.RMS, False),
        (DynamicSimulationMode.EMT, False),
        (DynamicSimulationMode.RMS, True),
        (DynamicSimulationMode.EMT, True),
    )),
)
def test_line_boundary_labels_do_not_depend_on_the_template(mode: DynamicSimulationMode, is_dc: bool) -> None:
    """Show the same terminal labels for a line with and without a template.

    :param mode: Simulation domain under test.
    :param is_dc: Whether the line is a DC line between DC buses.
    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    labels_by_case: List[List[str]] = list()
    with_template: bool
    for with_template in (False, True):
        session: DynamicEditorWorkspaceSession = DynamicEditorWorkspaceSession()
        circuit: gce.MultiCircuit
        line: gce.Line | gce.DcLine
        circuit, line = build_branch_circuit(mode=mode, with_template=with_template, is_dc=is_dc)
        editor: DynamicBlockEditorGUI = open_root_editor(session=session, api_object=line, circuit=circuit, mode=mode)
        input_item: graph.MeasurementsItem = get_boundary_item(editor=editor, block_type=BlockType.INPUT_CONN)
        labels_by_case.append(get_output_labels(item=input_item))
        close_root_editor(session=session, editor=editor, application=application)

    assert labels_by_case[0] == labels_by_case[1]


def test_injection_with_rms_template_keeps_bus_labels() -> None:
    """Keep the neutral bus labels on the input boundary of a templated injection.

    :return: None.
    """
    application: QtWidgets.QApplication = get_qt_application()
    session: DynamicEditorWorkspaceSession = DynamicEditorWorkspaceSession()
    circuit: gce.MultiCircuit = gce.MultiCircuit(Sbase=100, fbase=50.0)
    bus: gce.Bus = gce.Bus(name="Bus 1", Vnom=10.0)
    circuit.add_bus(bus)
    load: gce.Load = gce.Load()
    circuit.add_load(bus=bus, api_obj=load)
    load.rms_template = get_load_rms_template(vfactory=circuit.var_factory)

    editor: DynamicBlockEditorGUI = open_root_editor(session=session,
                                                     api_object=load,
                                                     circuit=circuit,
                                                     mode=DynamicSimulationMode.RMS)

    # An injection has a single terminal, so its labels are the bus names.
    input_item: graph.MeasurementsItem = get_boundary_item(editor=editor, block_type=BlockType.INPUT_CONN)
    assert get_output_labels(item=input_item) == list(("Vm", "Va"))

    close_root_editor(session=session, editor=editor, application=application)
