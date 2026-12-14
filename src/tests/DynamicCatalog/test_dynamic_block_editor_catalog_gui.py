# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import shiboken6
from PySide6 import QtCore, QtGui, QtWidgets

import VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor as dynamic_block_editor_module
import VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_editor_graphics as graph
import VeraGrid.Gui.SymbolicBlockTemplateEditor.symbolic_block_template_editor as symbolic_template_editor_module
import VeraGridEngine.api as gce
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGrid.Gui.DynamicModelEditor.Editor.user_symbolic_template_export_dialog import (
    UserSymbolicTemplateExportDialog,
)
from VeraGrid.Gui.dialog_lifecycle import delete_dialog_safely
from VeraGrid.Gui.SymbolicBlockTemplateEditor.symbolic_block_template_editor import (
    SymbolicBlockTemplateEditorDialog,
)
from VeraGridEngine.basic_structures import Logger
from VeraGrid.Gui.DynamicModelEditor.Editor.BlockProperties import DynamicBlockPropertiesDialog
from VeraGrid.Gui.DynamicModelEditor.Workspace.Tabs.dynamic_editor_tab import DynamicEditorDocument
from VeraGrid.Gui.DynamicModelEditor.Editor.DynamicLibrary.dynamic_editor_library import (
    DerivativePresetDescriptor,
    DynamicEditorLibrary,
    IntegratorPresetDescriptor,
    LibraryDeviceTemplateSpec,
    get_dynamic_library_device_specs,
    get_dynamic_library_international_standard_descriptors,
    get_dynamic_library_procedural_descriptors,
)
from VeraGridEngine.Devices.Diagrams.block_diagram import (
    BlockDiagramConnection,
    BlockDiagramNode,
    BlockDiagramSignalPair,
)
from VeraGridEngine.Devices.Dynamic.emt_template import EmtModelTemplate
from VeraGridEngine.Devices.Dynamic.fmu_template import FmuTemplate
from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import Connection, VarFactory
from VeraGridEngine.Templates.template_catalogue import BasicBlockTemplateDescriptor
from VeraGridEngine.Templates.template_catalogue import BASIC_BLOCKS_BY_KEY
from VeraGridEngine.Templates.template_catalogue import signal_pair
from VeraGridEngine.Templates.template_catalogue import (
    ProceduralBlockTemplateDescriptor,
)
from VeraGridEngine.Templates.template_catalogue import (
    InternationalStandardTemplateDescriptor,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Var
from VeraGrid.Gui.DynamicModelEditor.Editor.interface_port_roles import get_node_block_type
from VeraGridEngine.enumerations import BlockType
from VeraGridEngine.enumerations import DynamicSimulationMode
from VeraGridEngine.enumerations import DynEditorGraphicsModes
from VeraGridEngine.enumerations import DeviceType
from VeraGridEngine.enumerations import FileType
from VeraGridEngine.enumerations import InternationalStandardModel
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.IO.veragrid.user_symbolic_block_io import (
    export_user_symbolic_template,
    import_symbolic_templates_from_circuit,
    open_user_symbolic_template_archive,
)
from VeraGridEngine.Templates.device_template_materialization import build_dynamic_library_device_template
from VeraGridEngine.Templates.Rms.load_characteristics.load_rms_template import get_load_rms_template

pytestmark = pytest.mark.filterwarnings("error")


class _ApiStub:
    """
    Minimal API object accepted by the dynamic block editor tests.
    """

    __slots__ = ("name", "rms_template", "emt_template", "device_type")

    def __init__(self, device_type: DeviceType = DeviceType.NoDevice) -> None:
        """Create a minimal device context for one library mode.

        :param device_type: Device family whose specific leaves are exposed.
        :return: None.
        """
        self.name = "Stub"
        self.rms_template = None
        self.emt_template = None
        self.device_type = device_type


class _AcceptedMeasurementsDialog:
    """
    Deterministic measurement dialog replacement for edit-path tests.
    """

    __slots__ = ("_bus",)

    def __init__(
            self,
            buses: list[gce.Bus],
            measurement_vars_dict: dict[str, dict[BlockType, list[VarPowerFlowReferenceType]]],
            initial_bus: gce.Bus | None = None,
            initial_block_type: BlockType | None = None,
            initial_input_references: list[VarPowerFlowReferenceType] | None = None,
            initial_output_references: list[VarPowerFlowReferenceType] | None = None,
            parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """Store the bus that the editor supplies to the modal constructor.

        :param buses: Available bus list.
        :param measurement_vars_dict: Measurement references by bus domain.
        :param initial_bus: Initially selected bus.
        :param initial_block_type: Initially selected measurement type.
        :param initial_input_references: Initial input references.
        :param initial_output_references: Initial output references.
        :param parent: Optional parent widget.
        :return: None.
        """
        assert len(measurement_vars_dict) > 0
        assert initial_block_type is not None
        assert initial_input_references is not None
        assert initial_output_references is not None
        assert parent is not None
        if initial_bus is not None:
            self._bus: gce.Bus = initial_bus
        else:
            self._bus = buses[0]

    def exec(self) -> QtWidgets.QDialog.DialogCode:
        """Return an accepted modal result.

        :return: Accepted dialog code.
        """
        return QtWidgets.QDialog.DialogCode.Accepted

    def get_user_info(
            self,
    ) -> tuple[gce.Bus, BlockType, list[VarPowerFlowReferenceType], list[VarPowerFlowReferenceType]]:
        """Return one deterministic edited measurement configuration.

        :return: Bus, block type, input references, and output references.
        """
        return (
            self._bus,
            BlockType.MEASUREMENTS_VOLTAGE_ANGLE,
            list((VarPowerFlowReferenceType.Vm,)),
            list((VarPowerFlowReferenceType.Va,)),
        )


def _get_app() -> QtWidgets.QApplication:
    """
    Get or create the Qt application used by GUI tests.
    """

    app: QtWidgets.QApplication | None = QtWidgets.QApplication.instance()
    if app is None:
        return QtWidgets.QApplication(sys.argv)
    else:
        return app


def _reject_symbolic_template_domain_change(
        text: str,
        title: str | None = None,
        parent: QtWidgets.QWidget | None = None,
) -> bool:
    """Reject a domain change after validating its safety warning.

    :param text: Confirmation text shown by the editor.
    :param title: Confirmation-window title.
    :param parent: Dialog that owns the confirmation.
    :return: Always ``False`` to emulate selecting No.
    """
    assert "without adapting its mathematical model or network interface" in text
    assert title == "Are You Sure You Want to Change the Template Domain?"
    assert isinstance(parent, SymbolicBlockTemplateEditorDialog)
    return False


def _accept_symbolic_template_domain_change(
        text: str,
        title: str | None = None,
        parent: QtWidgets.QWidget | None = None,
) -> bool:
    """Accept a domain change after validating its safety warning.

    :param text: Confirmation text shown by the editor.
    :param title: Confirmation-window title.
    :param parent: Dialog that owns the confirmation.
    :return: Always ``True`` to emulate selecting Yes.
    """
    assert "RMS phasor connections" in text
    assert "three-phase ABC connections" in text
    assert title == "Are You Sure You Want to Change the Template Domain?"
    assert isinstance(parent, SymbolicBlockTemplateEditorDialog)
    return True


def _select_catalog_test_color() -> QtGui.QColor:
    """Return the deterministic colour selected by colour-menu tests.

    :return: Test colour.
    """
    return QtGui.QColor("#117733")


def _collect_pending_resources() -> None:
    """
    Keep the test hook available without invoking Python's garbage collector.
    """
    return None

def _find_index_by_label(model: QtCore.QAbstractItemModel,
                         label: str,
                         parent: QtCore.QModelIndex = QtCore.QModelIndex()) -> QtCore.QModelIndex:
    """
    Find one recursive model index by visible label.
    """

    row_count: int = model.rowCount(parent)
    row: int
    for row in range(row_count):
        index = model.index(row, 0, parent)
        if str(model.data(index, QtCore.Qt.ItemDataRole.DisplayRole)) == label:
            return index

        child = _find_index_by_label(model, label, index)
        if child.isValid():
            return child
        else:
            pass

    return QtCore.QModelIndex()


def _find_index_by_path(
        model: QtCore.QAbstractItemModel,
        path: tuple[str, ...],
        parent: QtCore.QModelIndex = QtCore.QModelIndex(),
) -> QtCore.QModelIndex:
    """Find one model index by following an exact sequence of labels.

    :param model: Tree model being inspected.
    :param path: Ordered labels below ``parent``.
    :param parent: Optional starting index.
    :return: Final matching index or an invalid index when the path is absent.
    """
    current_parent: QtCore.QModelIndex = parent
    path_label: str
    for path_label in path:
        matching_index: QtCore.QModelIndex = QtCore.QModelIndex()
        row: int
        for row in range(model.rowCount(current_parent)):
            candidate_index: QtCore.QModelIndex = model.index(row, 0, current_parent)
            candidate_label: str = str(model.data(candidate_index, QtCore.Qt.ItemDataRole.DisplayRole))
            if candidate_label == path_label:
                matching_index = candidate_index
            else:
                pass
        if matching_index.isValid():
            current_parent = matching_index
        else:
            return QtCore.QModelIndex()
    return current_parent


def _collect_leaf_labels(model: QtCore.QAbstractItemModel,
                         parent: QtCore.QModelIndex = QtCore.QModelIndex()) -> list[str]:
    """
    Collect all visible leaf labels from one recursive model.
    """

    labels: list[str] = list()
    row_count: int = model.rowCount(parent)
    row: int

    for row in range(row_count):
        index = model.index(row, 0, parent)
        if model.rowCount(index) == 0:
            labels.append(str(model.data(index, QtCore.Qt.ItemDataRole.DisplayRole)))
        else:
            labels.extend(_collect_leaf_labels(model, index))

    return labels


def _collect_leaf_payloads(
        model: QtCore.QAbstractItemModel,
        payload_role: int,
        parent: QtCore.QModelIndex = QtCore.QModelIndex(),
) -> list[object]:
    """Collect every typed leaf payload below one model index.

    :param model: Tree model being inspected.
    :param payload_role: Item-data role containing the Library payload.
    :param parent: Root below which leaves are collected.
    :return: Ordered leaf payloads.
    """
    payloads: list[object] = list()
    row: int
    for row in range(model.rowCount(parent)):
        index: QtCore.QModelIndex = model.index(row, 0, parent)
        if model.rowCount(index) == 0:
            payload: object = model.data(index, payload_role)
            payloads.append(payload)
        else:
            payloads.extend(_collect_leaf_payloads(model, payload_role, index))
    return payloads


def _collect_direct_child_labels(
        model: QtCore.QAbstractItemModel,
        parent: QtCore.QModelIndex,
) -> list[str]:
    """Collect the visible labels immediately below one category.

    :param model: Tree model being inspected.
    :param parent: Category whose direct children are requested.
    :return: Ordered direct-child labels.
    """
    labels: list[str] = list()
    row: int
    for row in range(model.rowCount(parent)):
        child_index: QtCore.QModelIndex = model.index(row, 0, parent)
        labels.append(str(model.data(child_index, QtCore.Qt.ItemDataRole.DisplayRole)))
    return labels


def _assert_functional_leaf_descriptions(parent_item: QtGui.QStandardItem) -> None:
    """Assert that every descendant leaf has a functional description.

    :param parent_item: Root item whose descendant leaves are inspected.
    :return: None.
    """
    row: int
    for row in range(parent_item.rowCount()):
        child_item: QtGui.QStandardItem = parent_item.child(row, 0)
        if child_item.hasChildren():
            _assert_functional_leaf_descriptions(parent_item=child_item)
        else:
            description_item: QtGui.QStandardItem = parent_item.child(row, 1)
            description: str = description_item.text().strip()
            assert len(description) > 0
            assert not description.startswith("Inputs:")


def _build_editor(mode: DynamicSimulationMode = DynamicSimulationMode.EMT,
                  api_object=None,
                  circuit=None) -> DynamicBlockEditorGUI:
    """
    Build one dynamic block editor instance for GUI tests.
    """


    if circuit is None:
        circuit = MultiCircuit()

    _get_app()
    resolved_api_object = api_object if api_object is not None else _ApiStub()
    editor = DynamicBlockEditorGUI(
        var_factory=VarFactory(),
        current_block=Block(),
        api_object=resolved_api_object,
        current_theme="Light",
        mode=mode,
        templates_list=list(),
        circuit=circuit,
        is_root_editor=False,
        modal=False,
    )
    editor.show()
    editor.activateWindow()
    return editor


def test_closed_standalone_editor_releases_native_window() -> None:
    """Release the native editor after an accepted close.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    editor: DynamicBlockEditorGUI = _build_editor()
    editor.close()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    application.processEvents()
    assert not shiboken6.isValid(editor)


def _build_catalog_block_item(editor: DynamicBlockEditorGUI,
                              template_key: str) -> graph.GenericBlockItem:
    """
    Materialize one catalog block on the editor canvas.

    :param editor: Dynamic editor receiving the catalogue block.
    :param template_key: Stable Basic Block Catalog template key.
    :return: Materialized generic template item.
    """

    descriptor: BasicBlockTemplateDescriptor = BASIC_BLOCKS_BY_KEY[template_key]
    block_item: object = editor.create_library_payload_item(descriptor, 10.0, 20.0)
    assert isinstance(block_item, graph.GenericBlockItem)
    return block_item

def _label_texts(label_items) -> list[str]:
    """
    Collect plain-text labels from one graphics label list.
    """

    return [item.toPlainText() for item in label_items]


def _port_name_prefixes(block_item) -> list[str]:
    """
    Extract stable name prefixes from one block item input port list.
    """

    prefixes: list[str] = list()
    for port in block_item.inputs:
        assert port.base_var is not None
        full_name = port.base_var.name
        if full_name.startswith("grd_up_"):
            prefixes.append("grd_up")
        elif full_name.startswith("grd_down_"):
            prefixes.append("grd_down")
        elif full_name.startswith("y_max_"):
            prefixes.append("y_max")
        elif full_name.startswith("y_min_"):
            prefixes.append("y_min")
        elif full_name.startswith("yi_"):
            prefixes.append("yi")
        else:
            prefixes.append(full_name)

    return prefixes


def _port_full_names(block_item) -> list[str]:
    """
    Extract full input port names from one block item.
    """

    names: list[str] = list()
    for port in block_item.inputs:
        assert port.base_var is not None
        names.append(port.base_var.name)
    return names


def _find_prefixed_event_constant(block: Block, prefix: str) -> float:
    """
    Find one constant-valued event entry whose key name starts with ``prefix``.
    """

    parameter_var, parameter_expr = next(
        ((var, expr) for var, expr in block.event_dict.items() if var.name.startswith(prefix)),
        (None, None),
    )
    if parameter_var is not None and parameter_expr is not None:
        assert parameter_expr.value is not None
        return float(parameter_expr.value)
    else:
        pass

    child: Block
    for child in block.children:
        parameter_var, parameter_expr = next(
            ((var, expr) for var, expr in child.event_dict.items() if var.name.startswith(prefix)),
            (None, None),
        )
        if parameter_var is not None and parameter_expr is not None:
            assert parameter_expr.value is not None
            return float(parameter_expr.value)
        else:
            pass

    raise AssertionError(f"Missing event constant with prefix '{prefix}'")


def _state_var_names(block: Block) -> list[str]:
    """
    Return the symbolic state-variable names of one block.
    """

    return list(var.name for var in block.state_vars)


def _find_scene_block_item(editor: DynamicBlockEditorGUI, block_uid: int):
    """
    Find one visible scene block item by symbolic block uid.
    """

    scene_item: object
    for scene_item in editor.scene.items():
        if isinstance(scene_item, dynamic_block_editor_module.BlockItem):
            if scene_item.subsys is not None and scene_item.subsys.uid == block_uid:
                return scene_item
            else:
                pass
        else:
            pass

    raise AssertionError(f"Missing scene block item for uid '{block_uid}'")


def _assert_index_has_icon(index: QtCore.QModelIndex) -> None:
    """
    Assert that a model index exposes a non-empty decoration icon.

    :param index: Index expected to hold an icon.
    :return: None.
    """
    icon_data: object = index.data(QtCore.Qt.ItemDataRole.DecorationRole)
    assert isinstance(icon_data, QtGui.QIcon)
    assert not icon_data.isNull()


def test_emt_editor_exposes_flat_categorized_basic_block_catalog() -> None:
    editor = _build_editor(DynamicSimulationMode.EMT)
    source_model = editor.library.library_model
    basic_item = source_model.invisibleRootItem().child(0)
    const_index: QtCore.QModelIndex = _find_index_by_path(
        source_model,
        ("Basic", "Mathematical functions", "Constants", "Configurable constant"),
    )
    moving_average_index: QtCore.QModelIndex = _find_index_by_path(
        source_model,
        (
            "Basic",
            "Memory and discrete-time",
            "Moving average",
            "Moving average",
        ),
    )

    assert source_model.columnCount() == 2
    assert source_model.headerData(0, QtCore.Qt.Orientation.Horizontal) == "Name"
    assert source_model.headerData(1, QtCore.Qt.Orientation.Horizontal) == "Description"
    assert basic_item.text() == "Basic"
    basic_index: QtCore.QModelIndex = source_model.indexFromItem(basic_item)
    proxy_basic_index: QtCore.QModelIndex = editor.library_proxy_model.mapFromSource(basic_index)
    assert editor.ui.libraryTreeView.isExpanded(proxy_basic_index)

    # Basic remains discoverable on opening the editor, but its semantic
    # categories stay folded until the user selects one or performs a search.
    basic_category_row: int
    for basic_category_row in range(source_model.rowCount(basic_index)):
        source_category_index: QtCore.QModelIndex = source_model.index(
            basic_category_row,
            0,
            basic_index,
        )
        proxy_category_index: QtCore.QModelIndex = editor.library_proxy_model.mapFromSource(
            source_category_index,
        )
        assert not editor.ui.libraryTreeView.isExpanded(proxy_category_index)

    assert _find_index_by_path(
        source_model,
        ("Basic", "Mathematical functions", "Constants", "Constant 2pi"),
    ).isValid()
    assert _find_index_by_path(
        source_model,
        ("Basic", "Mathematical functions", "Gain", "2pi"),
    ).isValid()
    assert _find_index_by_label(source_model, "Constant C").isValid()
    assert _find_index_by_label(source_model, "2pi (form A)").isValid()
    assert _find_index_by_label(source_model, "2pi (form B)").isValid()
    assert _find_index_by_label(source_model, "C [param: C; form B]").isValid()
    _assert_functional_leaf_descriptions(parent_item=basic_item)
    _assert_index_has_icon(source_model.index(0, 0))
    assert const_index.isValid()
    _assert_index_has_icon(const_index)
    assert (
        source_model.data(const_index.siblingAtColumn(1), QtCore.Qt.ItemDataRole.DisplayRole)
        == "Produces a configurable constant signal"
    )
    assert moving_average_index.isValid()
    _assert_index_has_icon(moving_average_index)
    assert source_model.data(
        moving_average_index.siblingAtColumn(1),
        QtCore.Qt.ItemDataRole.DisplayRole,
    ) is not None

    editor.close()


def test_rms_editor_exposes_flat_basic_block_catalog() -> None:
    editor = _build_editor(DynamicSimulationMode.RMS)
    source_model = editor.library.library_model
    basic_item = source_model.invisibleRootItem().child(0)

    assert basic_item.text() == "Basic"
    assert basic_item.child(0).text() == "Mathematical functions"
    assert not _find_index_by_label(source_model, "Native", source_model.indexFromItem(basic_item)).isValid()
    _assert_functional_leaf_descriptions(parent_item=basic_item)

    editor.close()


# def test_library_search_button_and_shortcut_filter_basic_catalog() -> None:
#     _collect_pending_resources()
#     editor = _build_editor(DynamicSimulationMode.EMT)
#     editor.raise_()
#     QTest.qWaitForWindowExposed(editor)
#     QtWidgets.QApplication.processEvents()
#     descriptor_by_key = BASIC_BLOCKS_BY_KEY
#     park_label = descriptor_by_key["park_transform_dq"].display_label
#     limit_label = descriptor_by_key["limit"].display_label
#
#     assert editor.ui.librarySearchLineEdit.isVisible()
#     editor.ui.librarySearchLineEdit.clearFocus()
#     QTest.keyClick(editor, QtCore.Qt.Key.Key_F, QtCore.Qt.KeyboardModifier.ControlModifier)
#     QtWidgets.QApplication.processEvents()
#     QTest.qWait(100)
#
#     assert editor.ui.librarySearchLineEdit.hasFocus()
#
#     editor.ui.librarySearchLineEdit.clearFocus()
#     editor.focus_library_search()
#     QtWidgets.QApplication.processEvents()
#     QTest.qWait(100)
#     assert editor.ui.librarySearchLineEdit.hasFocus()
#
#     editor.ui.librarySearchLineEdit.setText("park transform")
#     QtWidgets.QApplication.processEvents()
#
#     visible_leaf_labels = _collect_leaf_labels(editor.library_proxy_model)
#     assert park_label in visible_leaf_labels
#     assert limit_label not in visible_leaf_labels
#
#
#     editor.close()
#     editor.deleteLater()
#     QtWidgets.QApplication.processEvents()
#     QTest.qWait(50)
#     QtWidgets.QApplication.processEvents()


def test_proxy_drag_payload_materializes_catalog_template() -> None:
    editor = _build_editor(DynamicSimulationMode.EMT)
    descriptor = BASIC_BLOCKS_BY_KEY["pade_approximant_r12_incforward"]
    source_index = _find_index_by_path(
        editor.library.library_model,
        ("Basic", *descriptor.category_path, descriptor.display_label),
    )

    assert source_index.isValid()

    proxy_index = editor.library_proxy_model.mapFromSource(source_index)
    assert proxy_index.isValid()

    mime_data = editor.library_proxy_model.mimeData([proxy_index])
    payload = editor.get_library_payload_from_mime_data(mime_data)

    assert payload is not None
    assert isinstance(payload, BasicBlockTemplateDescriptor)
    assert payload.template_key == "pade_approximant_r12_incforward"

    children_before: int = len(editor.main_block.children)
    block_item = editor.create_library_payload_item(payload, 10.0, 20.0)

    assert block_item is not None
    assert len(editor.main_block.children) == children_before + 1
    assert block_item.subsys is editor.main_block.children[-1]
    assert block_item.subsys.name == "Pade approximant R12 _incforward__100"

    editor.has_unapplied_changes = False
    editor.close()


def test_proxy_drag_payload_materializes_integrator_preset() -> None:
    """Integrator presets must survive MIME decoding and create their dynamic item.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    source_index: QtCore.QModelIndex = _find_index_by_path(
        editor.library.library_model,
        (
            "Basic",
            "Continuous dynamics",
            "Integrators",
            "Integrator",
        ),
    )
    assert source_index.isValid()

    proxy_index: QtCore.QModelIndex = editor.library_proxy_model.mapFromSource(source_index)
    assert proxy_index.isValid()
    mime_data: QtCore.QMimeData = editor.library_proxy_model.mimeData(list((proxy_index,)))
    payload: object = editor.get_library_payload_from_mime_data(mime_data)

    assert isinstance(payload, IntegratorPresetDescriptor)
    children_before: int = len(editor.main_block.children)
    block_item: object = editor.create_library_payload_item(
        payload=payload,
        x_pos=10.0,
        y_pos=20.0,
    )

    assert isinstance(block_item, graph.IntegratorItem)
    assert len(editor.main_block.children) == children_before + 1
    assert block_item.subsys is editor.main_block.children[-1]

    editor.has_unapplied_changes = False
    editor.close()


def test_proxy_drag_payload_materializes_derivative_preset() -> None:
    """Derivative presets must decode and create their dedicated canvas item.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    source_index: QtCore.QModelIndex = _find_index_by_path(
        editor.library.library_model,
        (
            "Basic",
            "Continuous dynamics",
            "Derivatives",
            "Filtered derivative s/(1+Ts)",
        ),
    )
    assert source_index.isValid()

    proxy_index: QtCore.QModelIndex = editor.library_proxy_model.mapFromSource(source_index)
    assert proxy_index.isValid()
    mime_data: QtCore.QMimeData = editor.library_proxy_model.mimeData(list((proxy_index,)))
    payload: object = editor.get_library_payload_from_mime_data(mime_data)

    assert isinstance(payload, DerivativePresetDescriptor)
    children_before: int = len(editor.main_block.children)
    block_item: object = editor.create_library_payload_item(
        payload=payload,
        x_pos=10.0,
        y_pos=20.0,
    )

    assert isinstance(block_item, graph.DerivativeItem)
    assert len(editor.main_block.children) == children_before + 1
    assert block_item.subsys is editor.main_block.children[-1]

    editor.has_unapplied_changes = False
    editor.close()


def test_procedural_library_double_click_materializes_canvas_block() -> None:
    """A procedural leaf double-click must use the normal template creation path.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    descriptor: ProceduralBlockTemplateDescriptor = list(
        get_dynamic_library_procedural_descriptors()
    )[0]
    source_index: QtCore.QModelIndex = _find_index_by_label(
        editor.library.library_model,
        descriptor.display_label,
    )
    proxy_index: QtCore.QModelIndex = editor.library_proxy_model.mapFromSource(source_index)
    children_before: int = len(editor.main_block.children)

    editor.on_library_item_double_clicked(proxy_index)

    assert len(editor.main_block.children) == children_before + 1
    inserted_block: Block = editor.main_block.children[-1]
    assert len(inserted_block.procedural_logic) == 1
    assert inserted_block.procedural_logic[0].logic_tpe == descriptor.logic_tpe
    assert get_node_block_type(editor.diagram.node_data[inserted_block.uid].tpe) == BlockType.PROCEDURAL_LOGIC

    editor.has_unapplied_changes = False
    editor.close()


def test_rms_library_exposes_every_international_standard_descriptor() -> None:
    """Place every standard exactly once in Devices or categorized Controls.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    collected_models: list[InternationalStandardModel] = list()
    rms_library: DynamicEditorLibrary = DynamicEditorLibrary(
        api_object=_ApiStub(device_type=DeviceType.GeneratorDevice),
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
    )
    devices_root: QtCore.QModelIndex = _find_index_by_label(
        rms_library.library_model,
        "Devices",
    )
    assert devices_root.isValid()
    device_payload: object
    for device_payload in _collect_leaf_payloads(
            rms_library.library_model,
            rms_library.block_role,
            devices_root,
    ):
        if isinstance(device_payload, LibraryDeviceTemplateSpec) and isinstance(
                device_payload.source,
                InternationalStandardTemplateDescriptor,
        ):
            collected_models.append(device_payload.source.model)
        else:
            pass

    controls_root: QtCore.QModelIndex = _find_index_by_label(
        rms_library.library_model,
        "Controls",
    )
    assert controls_root.isValid()
    control_payload: object
    for control_payload in _collect_leaf_payloads(
            rms_library.library_model,
            rms_library.block_role,
            controls_root,
    ):
        if isinstance(control_payload, InternationalStandardTemplateDescriptor):
            collected_models.append(control_payload.model)
        else:
            pass

    expected_models: list[InternationalStandardModel] = list(
        descriptor.model
        for descriptor in get_dynamic_library_international_standard_descriptors()
    )
    assert len(collected_models) == len(set(collected_models))
    assert set(collected_models) == set(expected_models)

    emt_editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    emt_standards_root: QtCore.QModelIndex = _find_index_by_label(
        emt_editor.library.library_model,
        "International standards",
    )
    assert not emt_standards_root.isValid()
    emt_editor.has_unapplied_changes = False
    emt_editor.close()


@pytest.mark.parametrize(
    "mode",
    (DynamicSimulationMode.RMS, DynamicSimulationMode.EMT),
)
def test_device_library_is_independent_of_host_device_type(
        mode: DynamicSimulationMode,
) -> None:
    """Expose the same ordered domain catalogue for every editor host.

    :param mode: Dynamic simulation domain whose device catalogue is inspected.
    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    reference_labels: list[str] | None = None
    device_type: DeviceType
    for device_type in (
            DeviceType.GeneratorDevice,
            DeviceType.LoadDevice,
            DeviceType.BatteryDevice,
    ):
        dynamic_library: DynamicEditorLibrary = DynamicEditorLibrary(
            api_object=_ApiStub(device_type=device_type),
            mode=mode,
            templates_list=list(),
        )
        devices_root: QtCore.QModelIndex = _find_index_by_label(
            dynamic_library.library_model,
            "Devices",
        )
        assert devices_root.isValid()
        device_labels: list[str] = _collect_leaf_labels(
            dynamic_library.library_model,
            devices_root,
        )
        if reference_labels is None:
            reference_labels = device_labels
        else:
            assert device_labels == reference_labels

    assert reference_labels is not None
    assert len(reference_labels) > 0
    application.processEvents()


def test_controls_removed_from_catalogue_remain_in_dynamic_library() -> None:
    """Keep native control-building blocks available in the RMS editor.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    generator_library: DynamicEditorLibrary = DynamicEditorLibrary(
        api_object=_ApiStub(device_type=DeviceType.GeneratorDevice),
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
    )
    generator_labels: set[str] = set(_collect_leaf_labels(generator_library.library_model))
    expected_generator_controls: set[str] = set((
        "PLL transformer",
        "PI current controller",
        "PI power controller",
        "Governor",
        "Stabilizer",
        "Exciter",
    ))
    assert expected_generator_controls.issubset(generator_labels)

    vsc_library: DynamicEditorLibrary = DynamicEditorLibrary(
        api_object=_ApiStub(device_type=DeviceType.VscDevice),
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
    )
    vsc_labels: set[str] = set(_collect_leaf_labels(vsc_library.library_model))
    assert "GFL converter" in vsc_labels
    application.processEvents()


def test_library_separates_catalogue_and_user_templates() -> None:
    """Project RMS and EMT templates into provenance-specific Library branches.

    :return: None.
    """
    _get_app()

    # RMS templates share one source list, while their provenance determines
    # only the Library branch in which each template appears.
    rms_catalogue_template: RmsModelTemplate = RmsModelTemplate(name="RMS catalogue model")
    rms_user_template: RmsModelTemplate = RmsModelTemplate(name="RMS user model")
    rms_user_template.is_user_defined = True
    fmu_template: FmuTemplate = FmuTemplate(name="RMS FMU model")
    rms_library: DynamicEditorLibrary = DynamicEditorLibrary(
        api_object=_ApiStub(device_type=DeviceType.GeneratorDevice),
        mode=DynamicSimulationMode.RMS,
        templates_list=list((rms_catalogue_template, rms_user_template, fmu_template)),
    )

    rms_templates_index: QtCore.QModelIndex = _find_index_by_path(
        rms_library.library_model,
        ("Templates",),
    )
    rms_available_index: QtCore.QModelIndex = _find_index_by_path(
        rms_library.library_model,
        ("Templates", "Available"),
    )
    rms_user_index: QtCore.QModelIndex = _find_index_by_path(
        rms_library.library_model,
        ("Templates", "User templates"),
    )

    assert _collect_direct_child_labels(
        rms_library.library_model,
        rms_templates_index,
    ) == list(("Available", "User templates"))
    assert set(_collect_leaf_labels(rms_library.library_model, rms_available_index)) == set((
        "RMS catalogue model",
        "RMS FMU model",
    ))
    assert _collect_leaf_labels(rms_library.library_model, rms_user_index) == list(("RMS user model",))
    assert rms_library.library_model.data(
        _find_index_by_path(
            rms_library.library_model,
            ("Templates", "User templates", "RMS user model"),
        ),
        rms_library.block_role,
    ) is rms_user_template

    # EMT uses the same projection and therefore requires no separate circuit
    # collection or drag-and-drop implementation.
    emt_catalogue_template: EmtModelTemplate = EmtModelTemplate(name="EMT catalogue model")
    emt_user_template: EmtModelTemplate = EmtModelTemplate(name="EMT user model")
    emt_user_template.is_user_defined = True
    emt_library: DynamicEditorLibrary = DynamicEditorLibrary(
        api_object=_ApiStub(device_type=DeviceType.GeneratorDevice),
        mode=DynamicSimulationMode.EMT,
        templates_list=list((emt_catalogue_template, emt_user_template)),
    )
    emt_available_index: QtCore.QModelIndex = _find_index_by_path(
        emt_library.library_model,
        ("Templates", "Available"),
    )
    emt_user_index: QtCore.QModelIndex = _find_index_by_path(
        emt_library.library_model,
        ("Templates", "User templates"),
    )

    assert _collect_leaf_labels(emt_library.library_model, emt_available_index) == list((
        "EMT catalogue model",
    ))
    assert _collect_leaf_labels(emt_library.library_model, emt_user_index) == list(("EMT user model",))
    assert emt_library.library_model.data(
        _find_index_by_path(
            emt_library.library_model,
            ("Templates", "User templates", "EMT user model"),
        ),
        emt_library.block_role,
    ) is emt_user_template


def test_user_symbolic_archive_preserves_internal_signal_pair(tmp_path: Path) -> None:
    """Preserve a From/To pair through export, import, and editor rebuild.

    :param tmp_path: Pytest-owned destination for the temporary block archive.
    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()

    # Build the same symbolic and Qt-free diagram state authored by the editor
    # when one reusable composite contains a From/Goto signal pair.
    vf1: VarFactory = VarFactory()
    from_block: Block
    to_block: Block
    from_block, to_block = signal_pair(var_factory=vf1, item_name="1")
    source_block: Block = Block(
        name="Signal pair user model",
        children=list((from_block, to_block)),
        in_vars=list(from_block.in_vars),
        out_vars=list(to_block.out_vars),
    )
    source_block.diagram.add_node(
        name=from_block.name,
        x=-50.0,
        y=0.0,
        tpe="signal_in",
        device_uid=from_block.uid,
    )
    source_block.diagram.add_node(
        name=to_block.name,
        x=50.0,
        y=0.0,
        tpe="signal_out",
        device_uid=to_block.uid,
    )

    archive_path: Path = tmp_path / "signal_pair.vgblock"
    source_template: RmsModelTemplate = RmsModelTemplate(name=source_block.name)
    source_template.comment = "Signal-pair persistence fixture"
    source_template.block = source_block
    export_user_symbolic_template(
        file_name=str(archive_path),
        template=source_template,
        source_var_factory=vf1,
    )

    # The .vgblock uses the complete VeraGrid contract while containing only
    # one RMS template and no electrical-network devices.
    archive_open: FileOpen = FileOpen(
        file_name=str(archive_path),
        options=FileOpenOptions(file_type=FileType.VeraGrid),
    )
    archive_circuit: MultiCircuit | None = archive_open.open()
    assert archive_open.logger.error_count() == 0
    assert archive_circuit is not None
    assert len(archive_circuit.rms_models) == 1
    assert len(archive_circuit.emt_models) == 0
    assert archive_circuit.get_all_elements_number() == (
        len(archive_circuit.rms_models)
        + len(archive_circuit.emt_models)
        + archive_circuit.get_scenarios_number()
    )
    assert len(archive_circuit.diagrams) == 0
    assert len(archive_circuit.buses) == 0
    assert len(archive_circuit.lines) == 0
    assert len(archive_circuit.loads) == 0
    assert archive_circuit.rms_models[0].comment == source_template.comment
    assert archive_circuit.rms_models[0].is_user_defined

    # Import into a different circuit so persisted identities must be remapped
    # while the pair still resolves to one destination-factory variable.
    opened_archive: MultiCircuit | None
    open_logger: Logger
    opened_archive, open_logger = open_user_symbolic_template_archive(
        file_name=str(archive_path),
    )
    assert open_logger.error_count() == 0
    assert opened_archive is not None
    circuit: MultiCircuit = MultiCircuit()
    imported_templates: list[RmsModelTemplate | EmtModelTemplate] = import_symbolic_templates_from_circuit(
        source_circuit=opened_archive,
        target_circuit=circuit,
    )
    assert len(imported_templates) == 1
    assert isinstance(imported_templates[0], RmsModelTemplate)
    imported_template: RmsModelTemplate = imported_templates[0]
    assert imported_template.is_user_defined
    assert imported_template.comment == source_template.comment

    restored_from_block: Block | None = None
    restored_to_block: Block | None = None
    restored_child: Block
    for restored_child in imported_template.block.children:
        if restored_child.name == "From1":
            restored_from_block = restored_child
        elif restored_child.name == "To1":
            restored_to_block = restored_child
        else:
            pass

    assert restored_from_block is not None
    assert restored_to_block is not None
    assert restored_from_block.in_vars[0] is restored_to_block.out_vars[0]
    restored_node_types: set[str] = set()
    restored_node: BlockDiagramNode
    for restored_node in imported_template.block.diagram.node_data.values():
        restored_node_types.add(restored_node.tpe)
    assert restored_node_types == set(("signal_in", "signal_out"))

    # Reopen the imported template through the same private editor document
    # used by a workspace tab and verify the graphics pair is reconstructed.
    document: DynamicEditorDocument = DynamicEditorDocument(
        original_root_block=imported_template.block,
        source_var_factory=circuit.var_factory,
    )
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=document.working_var_factory,
        root_block=document.working_root_block,
        current_block=document.working_root_block,
        api_object=_ApiStub(),
        circuit=circuit,
        current_theme=DynEditorGraphicsModes.LIGHT,
        mode=DynamicSimulationMode.RMS,
        templates_list=list((imported_template,)),
        is_root_editor=False,
        modal=False,
        workspace_embedded=True,
        document=document,
    )
    paired_items: list[graph.PairedItem] = list()
    scene_item: QtWidgets.QGraphicsItem
    for scene_item in editor.scene.items():
        if isinstance(scene_item, graph.PairedItem):
            paired_items.append(scene_item)
        else:
            pass

    assert len(paired_items) == 2
    signal_input_item: graph.PairedItem | None = None
    signal_output_item: graph.PairedItem | None = None
    paired_item: graph.PairedItem
    for paired_item in paired_items:
        if paired_item.is_signal_in:
            signal_input_item = paired_item
        else:
            signal_output_item = paired_item

    assert signal_input_item is not None
    assert signal_output_item is not None
    assert signal_input_item.get_signal_var() is signal_output_item.get_signal_var()
    assert signal_input_item.paired_items is not None
    assert signal_output_item in signal_input_item.paired_items

    # A raw tag is an internal implementation child, not an independent model
    # root. Selecting it directly must therefore produce no export candidate.
    signal_input_item.setSelected(True)
    signal_output_item.setSelected(True)
    assert editor.get_selected_blocks_for_export() == list()
    assert not editor.ui.actionExport_selected_user_symbolic_models.icon().isNull()

    editor.has_unapplied_changes = False
    editor.prepare_to_delete()
    editor.close()
    application.processEvents()


def test_user_symbolic_archive_stores_emt_template_metadata(tmp_path: Path) -> None:
    """Store an EMT template without requiring import-time domain metadata.

    :param tmp_path: Pytest-owned archive directory.
    :return: None.
    """
    source_var_factory: VarFactory = VarFactory()
    source_block: Block = Block(name="EMT reusable model")
    source_template: EmtModelTemplate = EmtModelTemplate(name="EMT reusable model")
    source_template.code = "EMT_USER_MODEL"
    source_template.comment = "Portable EMT symbolic template"
    source_template.tpe = DeviceType.LoadDevice
    source_template.block = source_block
    archive_path: Path = tmp_path / "emt_model.vgblock"

    export_user_symbolic_template(
        file_name=str(archive_path),
        template=source_template,
        source_var_factory=source_var_factory,
    )

    archive_open: FileOpen = FileOpen(
        file_name=str(archive_path),
        options=FileOpenOptions(file_type=FileType.VeraGrid),
    )
    archive_circuit: MultiCircuit | None = archive_open.open()
    assert archive_open.logger.error_count() == 0
    assert archive_circuit is not None
    assert len(archive_circuit.rms_models) == 0
    assert len(archive_circuit.emt_models) == 1
    assert archive_circuit.get_all_elements_number() == (
        len(archive_circuit.rms_models)
        + len(archive_circuit.emt_models)
        + archive_circuit.get_scenarios_number()
    )
    assert len(archive_circuit.diagrams) == 0
    stored_template: EmtModelTemplate = archive_circuit.emt_models[0]
    assert stored_template.name == source_template.name
    assert stored_template.code == source_template.code
    assert stored_template.comment == source_template.comment
    assert stored_template.tpe is source_template.tpe
    assert stored_template.is_user_defined
    assert stored_template.block.name == source_block.name


def test_user_symbolic_export_metadata_respects_the_block_contract() -> None:
    """Offer device families only when the symbolic root has a device boundary.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()

    # A pure control component cannot be attached as a complete device model,
    # even when export starts from a device editor.
    component_dialog: UserSymbolicTemplateExportDialog = UserSymbolicTemplateExportDialog(
        block=Block(name="Reusable controller"),
        preferred_device_type=DeviceType.LoadDevice,
    )
    assert component_dialog.ui.deviceTypeComboBox.count() == 1
    assert component_dialog.ui.deviceTypeComboBox.currentData() is DeviceType.NoDevice

    # A load block declares canonical power-flow references. The active device
    # family is therefore available and selected without matching by name.
    device_template: RmsModelTemplate = get_load_rms_template(
        vfactory=VarFactory(),
        name="Reusable load",
    )
    device_dialog: UserSymbolicTemplateExportDialog = UserSymbolicTemplateExportDialog(
        block=device_template.block,
        preferred_device_type=DeviceType.LoadDevice,
    )
    assert device_dialog.ui.deviceTypeComboBox.count() > 1
    assert device_dialog.ui.deviceTypeComboBox.currentData() is DeviceType.LoadDevice
    device_dialog.ui.commentPlainTextEdit.setPlainText("  Portable load model  ")
    export_button: QtWidgets.QPushButton | None = device_dialog.ui.buttonBox.button(
        QtWidgets.QDialogButtonBox.StandardButton.Ok,
    )
    assert export_button is not None
    export_button.click()
    assert device_dialog.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert device_dialog.get_device_type() is DeviceType.LoadDevice
    assert device_dialog.get_comment() == "Portable load model"

    delete_dialog_safely(dialog=component_dialog)
    delete_dialog_safely(dialog=device_dialog)
    application.processEvents()


def test_symbolic_template_import_editor_configures_both_archive_formats(
        tmp_path: Path,
) -> None:
    """Display and independently configure both symbolic archive formats.

    :param tmp_path: Pytest-owned directory for both VeraGrid archives.
    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()

    # A .vgblock is a normal VeraGrid archive containing exactly one template.
    block_var_factory: VarFactory = VarFactory()
    block_template: RmsModelTemplate = get_load_rms_template(
        vfactory=block_var_factory,
        name="Portable RMS load",
    )
    block_template.comment = "One reusable load model"
    block_archive_path: Path = tmp_path / "portable_load.vgblock"
    export_user_symbolic_template(
        file_name=str(block_archive_path),
        template=block_template,
        source_var_factory=block_var_factory,
    )
    block_dialog: SymbolicBlockTemplateEditorDialog = SymbolicBlockTemplateEditorDialog(
        circuit=MultiCircuit(name="Block import target"),
    )
    block_dialog._load_user_block_archive(file_name=str(block_archive_path))

    assert block_dialog.ui.templatesTableWidget.columnCount() == 4
    assert block_dialog.ui.templatesTableWidget.rowCount() == 1
    assert block_dialog.ui.templatesTableWidget.cellWidget(0, 0) is None
    assert block_dialog.ui.templatesTableWidget.cellWidget(0, 2) is None
    block_domain_item: QtWidgets.QTableWidgetItem | None = (
        block_dialog.ui.templatesTableWidget.item(0, 0)
    )
    block_name_item: QtWidgets.QTableWidgetItem | None = (
        block_dialog.ui.templatesTableWidget.item(0, 1)
    )
    block_device_item: QtWidgets.QTableWidgetItem | None = (
        block_dialog.ui.templatesTableWidget.item(0, 2)
    )
    block_comment_item: QtWidgets.QTableWidgetItem | None = (
        block_dialog.ui.templatesTableWidget.item(0, 3)
    )
    assert block_domain_item is not None
    assert block_name_item is not None
    assert block_device_item is not None
    assert block_comment_item is not None
    assert block_domain_item.text() == "RMS"
    assert block_domain_item.data(QtCore.Qt.ItemDataRole.UserRole) is DynamicSimulationMode.RMS
    assert block_name_item.text() == block_template.name
    assert block_device_item.text() == block_template.tpe.value
    assert block_device_item.data(QtCore.Qt.ItemDataRole.UserRole) is block_template.tpe
    assert block_comment_item.text() == block_template.comment
    assert block_dialog.ui.statusLabel.text() == (
        "1 RMS templates and 0 EMT templates will be imported."
    )

    # A project source uses the same columns while preserving collection order
    # and metadata for every stored RMS and EMT template.
    project_circuit: MultiCircuit = MultiCircuit(name="Template source project")
    project_rms_template: RmsModelTemplate = get_load_rms_template(
        vfactory=project_circuit.var_factory,
        name="Project RMS load",
    )
    project_rms_template.code = "PROJECT_RMS"
    project_rms_template.comment = "RMS project template"
    project_emt_template: EmtModelTemplate = EmtModelTemplate(name="Project EMT source")
    project_emt_template.code = "PROJECT_EMT"
    project_emt_template.tpe = DeviceType.VscDevice
    project_emt_template.comment = "EMT project template"
    project_emt_template.block = Block(name=project_emt_template.name)
    project_circuit.add_rms_model(obj=project_rms_template)
    project_circuit.add_emt_model(obj=project_emt_template)
    project_path: Path = tmp_path / "template_source.veragrid"
    project_save_logger: Logger = FileSave(
        circuit=project_circuit,
        file_name=str(project_path),
    ).save()
    assert project_save_logger.error_count() == 0

    project_target_circuit: MultiCircuit = MultiCircuit(name="Project import target")
    project_dialog: SymbolicBlockTemplateEditorDialog = SymbolicBlockTemplateEditorDialog(
        circuit=project_target_circuit,
    )
    project_dialog._load_veragrid_project(file_name=str(project_path))
    assert project_dialog.ui.templatesTableWidget.rowCount() == 2
    rms_domain_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(0, 0)
    )
    rms_name_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(0, 1)
    )
    rms_device_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(0, 2)
    )
    rms_comment_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(0, 3)
    )
    emt_domain_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(1, 0)
    )
    emt_name_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(1, 1)
    )
    emt_device_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(1, 2)
    )
    emt_comment_item: QtWidgets.QTableWidgetItem | None = (
        project_dialog.ui.templatesTableWidget.item(1, 3)
    )
    assert rms_domain_item is not None
    assert rms_name_item is not None
    assert rms_device_item is not None
    assert rms_comment_item is not None
    assert emt_domain_item is not None
    assert emt_name_item is not None
    assert emt_device_item is not None
    assert emt_comment_item is not None
    assert rms_domain_item.data(QtCore.Qt.ItemDataRole.UserRole) is DynamicSimulationMode.RMS
    assert rms_comment_item.text() == project_rms_template.comment
    assert emt_domain_item.data(QtCore.Qt.ItemDataRole.UserRole) is DynamicSimulationMode.EMT
    assert emt_name_item.text() == project_emt_template.name
    assert emt_device_item.data(QtCore.Qt.ItemDataRole.UserRole) is project_emt_template.tpe
    assert emt_comment_item.text() == project_emt_template.comment
    assert project_dialog.ui.statusLabel.text() == (
        "1 RMS templates and 1 EMT templates will be imported."
    )

    # Configure each row independently and cross-convert both domains. The
    # driver must preserve row order while registering the proper target type.
    rms_domain_item.setData(
        QtCore.Qt.ItemDataRole.UserRole,
        DynamicSimulationMode.EMT,
    )
    rms_domain_item.setText("EMT")
    rms_device_item.setData(
        QtCore.Qt.ItemDataRole.UserRole,
        DeviceType.GeneratorDevice,
    )
    rms_device_item.setText(DeviceType.GeneratorDevice.value)
    rms_name_item.setText("Converted EMT generator")
    rms_comment_item.setText("Converted from the RMS project row")
    emt_domain_item.setData(
        QtCore.Qt.ItemDataRole.UserRole,
        DynamicSimulationMode.RMS,
    )
    emt_domain_item.setText("RMS")
    emt_device_item.setData(
        QtCore.Qt.ItemDataRole.UserRole,
        DeviceType.LoadDevice,
    )
    emt_device_item.setText(DeviceType.LoadDevice.value)
    emt_name_item.setText("Converted RMS load")
    emt_comment_item.setText("Converted from the EMT project row")
    project_dialog._accept_import()

    imported_templates: list[RmsModelTemplate | EmtModelTemplate] = (
        project_dialog.get_imported_templates()
    )
    assert project_dialog.result() == QtWidgets.QDialog.DialogCode.Accepted
    assert len(imported_templates) == 2
    assert isinstance(imported_templates[0], EmtModelTemplate)
    assert isinstance(imported_templates[1], RmsModelTemplate)
    assert imported_templates[0].name == "Converted EMT generator"
    assert imported_templates[0].code == project_rms_template.code
    assert imported_templates[0].tpe is DeviceType.GeneratorDevice
    assert imported_templates[0].comment == "Converted from the RMS project row"
    assert imported_templates[0].is_user_defined
    assert imported_templates[0].block is not project_rms_template.block
    assert imported_templates[0].block.name == project_rms_template.block.name
    assert imported_templates[1].name == "Converted RMS load"
    assert imported_templates[1].code == project_emt_template.code
    assert imported_templates[1].tpe is DeviceType.LoadDevice
    assert imported_templates[1].comment == "Converted from the EMT project row"
    assert imported_templates[1].is_user_defined
    assert imported_templates[1].block is not project_emt_template.block
    assert imported_templates[1].block.name == project_emt_template.block.name
    assert len(project_target_circuit.rms_models) == 1
    assert len(project_target_circuit.emt_models) == 1

    delete_dialog_safely(dialog=block_dialog)
    delete_dialog_safely(dialog=project_dialog)
    application.processEvents()


def test_selected_blocks_export_as_one_composite_user_model(tmp_path: Path) -> None:
    """Wrap the complete selected subgraph in one decomposable user template.

    :param tmp_path: Pytest-owned destination for the temporary block archive.
    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    editor: DynamicBlockEditorGUI = _build_editor(mode=DynamicSimulationMode.RMS)

    # Build two ordinary canvas blocks and connect their only internal signal
    # through the same scene path used by an interactive editor connection.
    source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=100.0,
        y_pos=100.0,
    )
    target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=300.0,
        y_pos=100.0,
    )
    assert source_item is not None
    assert target_item is not None
    editor.scene.connect_ports(source_item.outputs[0], target_item.inputs[0])
    assert len(editor.diagram.con_data) == 1

    editor.scene.clearSelection()
    source_item.setSelected(True)
    target_item.setSelected(True)
    selected_blocks: list[Block] = editor.get_selected_blocks_for_export()
    exported_root: Block | None = editor.build_user_symbolic_export_block(
        selected_blocks=selected_blocks,
        name="Connected user model",
    )

    # The selected blocks become children of one generic parent. Only the two
    # ports not consumed by the internal wire remain on its public interface.
    # Boundary graphics are editor projections and are not archive children.
    assert exported_root is not None
    assert exported_root.is_decomposable
    assert exported_root.children == selected_blocks
    assert exported_root.in_vars == list((source_item.subsys.in_vars[0],))
    assert exported_root.out_vars == list((target_item.subsys.out_vars[0],))
    assert len(exported_root.diagram.node_data) == 2
    assert len(exported_root.diagram.con_data) == 1

    # Exercise the normal VeraGrid archive path. One wrapper root must import
    # as one template with the internal edge intact.
    archive_path: Path = tmp_path / "connected_user_model.vgblock"
    source_template: RmsModelTemplate = RmsModelTemplate(name=exported_root.name)
    source_template.block = exported_root
    export_user_symbolic_template(
        file_name=str(archive_path),
        template=source_template,
        source_var_factory=editor.var_factory,
    )
    opened_archive: MultiCircuit | None
    open_logger: Logger
    opened_archive, open_logger = open_user_symbolic_template_archive(
        file_name=str(archive_path),
    )
    assert open_logger.error_count() == 0
    assert opened_archive is not None
    destination_circuit: MultiCircuit = MultiCircuit()
    imported_templates: list[RmsModelTemplate | EmtModelTemplate] = import_symbolic_templates_from_circuit(
        source_circuit=opened_archive,
        target_circuit=destination_circuit,
    )
    assert len(imported_templates) == 1
    assert isinstance(imported_templates[0], RmsModelTemplate)
    assert imported_templates[0].is_user_defined
    imported_root: Block = imported_templates[0].block
    assert imported_root.name == "Connected user model"
    assert len(imported_root.children) == 2
    assert len(imported_root.in_vars) == 1
    assert len(imported_root.out_vars) == 1
    assert len(imported_root.diagram.node_data) == 2
    assert len(imported_root.diagram.con_data) == 1
    assert imported_root.children[0].out_vars[0].uid == imported_root.children[1].in_vars[0].uid

    # Opening the imported model creates its visual boundary from the public
    # root variables without changing the archived symbolic child structure.
    document: DynamicEditorDocument = DynamicEditorDocument(
        original_root_block=imported_root,
        source_var_factory=destination_circuit.var_factory,
    )
    imported_editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=document.working_var_factory,
        root_block=document.working_root_block,
        current_block=document.working_root_block,
        api_object=_ApiStub(),
        circuit=destination_circuit,
        current_theme=DynEditorGraphicsModes.LIGHT,
        mode=DynamicSimulationMode.RMS,
        templates_list=list((imported_templates[0],)),
        is_root_editor=False,
        modal=False,
        workspace_embedded=True,
        document=document,
    )
    imported_node_types: list[str] = list()
    imported_node: BlockDiagramNode
    for imported_node in imported_editor.diagram.node_data.values():
        imported_node_types.append(imported_node.tpe)
    # Inside a nested block the public ports are persisted as block ports,
    # never as device network boundaries.
    assert imported_node_types.count(BlockType.BLOCK_INPUT.name) == 1
    assert imported_node_types.count(BlockType.BLOCK_OUTPUT.name) == 1
    assert len(imported_editor.main_block.children) == 4
    assert len(imported_editor.diagram.con_data) == 3

    imported_editor.has_unapplied_changes = False
    imported_editor.prepare_to_delete()
    imported_editor.close()

    editor.has_unapplied_changes = False
    editor.prepare_to_delete()
    editor.close()
    application.processEvents()


@pytest.mark.parametrize("persist_legacy_wrappers", list((False, True)))
def test_user_symbolic_device_template_uses_canonical_root_interface(
        persist_legacy_wrappers: bool,
) -> None:
    """Project a user-authored diagram through the normal RMS device boundary.

    :param persist_legacy_wrappers: Whether to emulate the former archive boundary.
    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    circuit: MultiCircuit = MultiCircuit()
    bus: gce.Bus = gce.Bus(name="Load bus", Vnom=20.0)
    load: gce.Load = gce.Load(name="Load")
    circuit.add_bus(bus)
    circuit.add_load(bus=bus, api_obj=load)

    # A user template carries authored internal graphics but the same symbolic
    # root port contract as a catalogue template.
    template: RmsModelTemplate = get_load_rms_template(circuit.var_factory)
    template.name = "User load"
    template.is_user_defined = True
    internal_block: Block = template.block.children[0]
    template.block.diagram.add_node(
        name=internal_block.name,
        x=100.0,
        y=100.0,
        tpe=BlockType.LOAD_RMS.name,
        device_uid=internal_block.uid,
    )
    if persist_legacy_wrappers:
        connection_uid: int = 1
        port_index: int
        interface_var: Var
        for port_index, interface_var in enumerate(template.block.in_vars):
            input_wrapper: Block = Block(
                name=interface_var.name,
                out_vars=list((interface_var,)),
            )
            template.block.add(input_wrapper)
            template.block.diagram.add_node(
                name=input_wrapper.name,
                x=-100.0,
                y=float(port_index) * 100.0,
                tpe=BlockType.INPUT_CONN.name,
                device_uid=input_wrapper.uid,
            )
            template.block.diagram.add_branch(
                connectionitem_uid=connection_uid,
                device_uid_from=input_wrapper.uid,
                device_uid_to=internal_block.uid,
                port_number_from=0,
                port_number_to=port_index,
                color="#000000",
            )
            connection_uid += 1
        for port_index, interface_var in enumerate(template.block.out_vars):
            output_wrapper: Block = Block(
                name=interface_var.name,
                in_vars=list((interface_var,)),
            )
            template.block.add(output_wrapper)
            template.block.diagram.add_node(
                name=output_wrapper.name,
                x=300.0,
                y=float(port_index) * 100.0,
                tpe=BlockType.OUTPUT_CONN.name,
                device_uid=output_wrapper.uid,
            )
            template.block.diagram.add_branch(
                connectionitem_uid=connection_uid,
                device_uid_from=internal_block.uid,
                device_uid_to=output_wrapper.uid,
                port_number_from=port_index,
                port_number_to=0,
                color="#000000",
            )
            connection_uid += 1
    else:
        pass
    circuit.add_rms_model(obj=template)
    load.rms_template = template

    document: DynamicEditorDocument = DynamicEditorDocument(
        original_root_block=load.rms_model,
        source_var_factory=circuit.var_factory,
    )
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=document.working_var_factory,
        root_block=document.working_root_block,
        current_block=document.working_root_block,
        api_object=load,
        circuit=circuit,
        current_theme=DynEditorGraphicsModes.LIGHT,
        mode=DynamicSimulationMode.RMS,
        templates_list=list((template,)),
        is_root_editor=True,
        modal=False,
        workspace_embedded=True,
        document=document,
    )

    node_types: list[str] = list()
    node: BlockDiagramNode
    for node in editor.diagram.node_data.values():
        node_types.append(node.tpe)
    # The device root groups its public inputs in one input boundary, exactly
    # as a device without a model does; the former per-variable input shells
    # must not survive next to it.
    assert node_types.count(BlockType.INPUT_CONN.name) == 1
    assert node_types.count(BlockType.OUTPUT_CONN.name) == 1
    assert node_types.count(BlockType.MEASUREMENTS_VOLTAGE_ANGLE.name) == 0

    child_names: list[str] = list()
    child: Block
    for child in editor.main_block.children:
        child_names.append(child.name)
    assert "Vm" not in child_names
    assert "Va" not in child_names
    assert "Pl" not in child_names
    assert "Ql" not in child_names

    editor.has_unapplied_changes = False
    editor.prepare_to_delete()
    editor.close()
    application.processEvents()


def test_catalogue_template_user_archive_preserves_dynamic_model_contract(
        tmp_path: Path,
) -> None:
    """Preserve structural catalogue selections through the user archive path.

    :param tmp_path: Pytest-owned destination for the temporary block archive.
    :return: None.
    """
    source_circuit: MultiCircuit = MultiCircuit()
    catalogue_spec: LibraryDeviceTemplateSpec | None = None
    candidate_spec: LibraryDeviceTemplateSpec
    for candidate_spec in get_dynamic_library_device_specs(
            mode=DynamicSimulationMode.RMS,
    ):
        if candidate_spec.source == BlockType.GFL_VSC_HVDC_RMS:
            catalogue_spec = candidate_spec
        else:
            pass

    assert catalogue_spec is not None
    catalogue_template: RmsModelTemplate | EmtModelTemplate | None = (
        build_dynamic_library_device_template(
            spec=catalogue_spec,
            var_factory=source_circuit.var_factory,
        )
    )
    assert isinstance(catalogue_template, RmsModelTemplate)
    source_contract_kind: str | None = catalogue_template.block.modal_template_kind
    source_contract_config: dict[str, str | int | float | bool | None] | None = (
        catalogue_template.block.modal_template_config
    )
    assert source_contract_kind is not None
    assert source_contract_config is not None

    # Export the materialized catalogue template through the self-contained
    # archive used by the GUI and API, without retaining its Python builder.
    archive_path: Path = tmp_path / "catalogue_contract.vgblock"
    export_user_symbolic_template(
        file_name=str(archive_path),
        template=catalogue_template,
        source_var_factory=source_circuit.var_factory,
    )

    # Import the stored RMS template while keeping the structural choices
    # required by the General Structure editor.
    opened_archive: MultiCircuit | None
    open_logger: Logger
    opened_archive, open_logger = open_user_symbolic_template_archive(
        file_name=str(archive_path),
    )
    assert open_logger.error_count() == 0
    assert opened_archive is not None
    destination_circuit: MultiCircuit = MultiCircuit()
    imported_templates: list[RmsModelTemplate | EmtModelTemplate] = import_symbolic_templates_from_circuit(
        source_circuit=opened_archive,
        target_circuit=destination_circuit,
    )
    assert len(imported_templates) == 1
    assert isinstance(imported_templates[0], RmsModelTemplate)
    imported_template: RmsModelTemplate = imported_templates[0]
    assert imported_template.is_user_defined
    assert destination_circuit.rms_models == list((imported_template,))
    assert imported_template.block.modal_template_kind == source_contract_kind
    assert imported_template.block.modal_template_config == source_contract_config
    assert imported_template.block.modal_template_config is not source_contract_config


def test_selected_blocks_include_their_internal_signal_pair() -> None:
    """Keep From/To implementation nodes joining two selected blocks.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    editor: DynamicBlockEditorGUI = _build_editor(mode=DynamicSimulationMode.RMS)
    source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=100.0,
        y_pos=100.0,
    )
    target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=400.0,
        y_pos=100.0,
    )
    signal_pair_items: tuple[graph.PairedItem, graph.PairedItem] | None = (
        editor.create_signal_pair_item(x_pos=250.0, y_pos=100.0)
    )
    assert source_item is not None
    assert target_item is not None
    assert signal_pair_items is not None
    signal_input_item: graph.PairedItem = signal_pair_items[0]
    signal_output_item: graph.PairedItem = signal_pair_items[1]
    editor.scene.connect_ports(source_item.outputs[0], signal_input_item.inputs[0])
    editor.scene.connect_ports(signal_output_item.outputs[0], target_item.inputs[0])

    # The user selects only the functional blocks. The signal tags are internal
    # representation nodes and must be included through their structural
    # signal-pair relation.
    editor.scene.clearSelection()
    source_item.setSelected(True)
    target_item.setSelected(True)
    selected_blocks: List[Block] = editor.get_selected_blocks_for_export()
    assert len(selected_blocks) == 2
    exported_root: Block | None = editor.build_user_symbolic_export_block(
        selected_blocks=selected_blocks,
        name="Signal pair selection",
    )
    assert exported_root is not None
    assert len(exported_root.children) == 4
    assert signal_input_item.subsys in exported_root.children
    assert signal_output_item.subsys in exported_root.children
    assert exported_root.in_vars == list((source_item.subsys.in_vars[0],))
    assert exported_root.out_vars == list((target_item.subsys.out_vars[0],))
    assert len(exported_root.diagram.con_data) == 2
    exported_signal_pair: BlockDiagramSignalPair | None = exported_root.diagram.get_signal_pair(
        signal_pair_uid=signal_input_item.subsys.uid,
    )
    assert exported_signal_pair is not None
    assert exported_signal_pair.get_to_block_uids() == (signal_output_item.subsys.uid,)

    node_types: set[str] = set()
    node: BlockDiagramNode
    for node in exported_root.diagram.node_data.values():
        node_types.add(node.tpe)
    assert "signal_in" in node_types
    assert "signal_out" in node_types
    assert BlockType.INPUT_CONN.name not in node_types
    assert BlockType.OUTPUT_CONN.name not in node_types

    # Rebuilding the public boundary must not alter a complete internal pair.
    # Its source-to-From and To-to-consumer branches remain authoritative.
    document: DynamicEditorDocument = DynamicEditorDocument(
        original_root_block=exported_root,
        source_var_factory=editor.var_factory,
    )
    projection_editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=document.working_var_factory,
        root_block=document.working_root_block,
        current_block=document.working_root_block,
        api_object=_ApiStub(),
        circuit=editor.circuit,
        current_theme=DynEditorGraphicsModes.LIGHT,
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
        is_root_editor=False,
        modal=False,
        workspace_embedded=True,
        document=document,
    )
    projected_signal_input_uids: set[int] = set()
    projected_signal_output_uids: set[int] = set()
    projection_node: BlockDiagramNode
    for projection_node in projection_editor.diagram.node_data.values():
        if projection_node.tpe == "signal_in":
            projected_signal_input_uids.add(projection_node.device_uid)
        elif projection_node.tpe == "signal_out":
            projected_signal_output_uids.add(projection_node.device_uid)
        else:
            pass

    incoming_signal_connections: int = 0
    outgoing_signal_connections: int = 0
    projection_connection: BlockDiagramConnection
    for projection_connection in projection_editor.diagram.con_data.values():
        if projection_connection.to_uid in projected_signal_input_uids:
            incoming_signal_connections += 1
        else:
            pass
        if projection_connection.from_uid in projected_signal_output_uids:
            outgoing_signal_connections += 1
        else:
            pass
    assert incoming_signal_connections == 1
    assert outgoing_signal_connections == 1

    projection_editor.has_unapplied_changes = False
    projection_editor.prepare_to_delete()
    projection_editor.close()
    editor.has_unapplied_changes = False
    editor.prepare_to_delete()
    editor.close()
    application.processEvents()


def test_device_export_preserves_root_contract_and_output_signal_pair() -> None:
    """Keep the device interface authoritative over free internal diagnostic ports.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    editor: DynamicBlockEditorGUI = _build_editor(mode=DynamicSimulationMode.RMS)
    editor.is_root_editor = True

    # Declare the same kind of public contract used by an RMS load device.
    # Internal component ports may repeat these references, but they must not
    # become additional public ports when the selected hierarchy is exported.
    root_vm: Var = editor.var_factory.add_var(
        name="Vm",
        reference=VarPowerFlowReferenceType.Vm,
    )
    root_va: Var = editor.var_factory.add_var(
        name="Va",
        reference=VarPowerFlowReferenceType.Va,
    )
    root_p: Var = editor.var_factory.add_var(
        name="P",
        reference=VarPowerFlowReferenceType.P,
    )
    root_q: Var = editor.var_factory.add_var(
        name="Q",
        reference=VarPowerFlowReferenceType.Q,
    )
    editor.main_block.in_vars = list((root_vm, root_va))
    editor.main_block.out_vars = list((root_p, root_q))
    editor.main_block.external_mapping = dict((
        (VarPowerFlowReferenceType.Vm, root_vm),
        (VarPowerFlowReferenceType.Va, root_va),
        (VarPowerFlowReferenceType.P, root_p),
        (VarPowerFlowReferenceType.Q, root_q),
    ))

    input_boundary: Block = Block(name=BlockType.INPUT_CONN.name)
    output_boundary: Block = Block(name=BlockType.OUTPUT_CONN.name)
    editor.diagram.add_node(
        name=input_boundary.name,
        x=0.0,
        y=0.0,
        tpe=BlockType.INPUT_CONN.name,
        device_uid=input_boundary.uid,
    )
    editor.diagram.add_node(
        name=output_boundary.name,
        x=600.0,
        y=0.0,
        tpe=BlockType.OUTPUT_CONN.name,
        device_uid=output_boundary.uid,
    )

    component_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=250.0,
        y_pos=100.0,
    )
    diagnostic_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=500.0,
        y_pos=250.0,
    )
    input_signal_pair_items: tuple[graph.PairedItem, graph.PairedItem] | None = (
        editor.create_signal_pair_item(x_pos=100.0, y_pos=100.0)
    )
    output_signal_pair_items: tuple[graph.PairedItem, graph.PairedItem] | None = (
        editor.create_signal_pair_item(x_pos=450.0, y_pos=100.0)
    )
    assert component_item is not None
    assert diagnostic_item is not None
    assert input_signal_pair_items is not None
    assert output_signal_pair_items is not None
    input_signal_from_item: graph.PairedItem = input_signal_pair_items[0]
    input_signal_to_item: graph.PairedItem = input_signal_pair_items[1]
    output_signal_from_item: graph.PairedItem = output_signal_pair_items[0]
    output_signal_to_item: graph.PairedItem = output_signal_pair_items[1]
    editor.scene.connect_ports(input_signal_to_item.outputs[0], component_item.inputs[0])
    editor.scene.connect_ports(component_item.outputs[0], output_signal_from_item.inputs[0])
    editor.var_factory.add_connection(
        var_to_subs=root_p,
        incoming_var=output_signal_to_item.subsys.out_vars[0],
    )
    editor.var_factory.add_connection(
        var_to_subs=input_signal_from_item.subsys.in_vars[0],
        incoming_var=root_vm,
    )

    editor.scene.clearSelection()
    component_item.setSelected(True)
    diagnostic_item.setSelected(True)
    selected_blocks: list[Block] = editor.get_selected_blocks_for_export()
    exported_root: Block | None = editor.build_user_symbolic_export_block(
        selected_blocks=selected_blocks,
        name="RMS load contract",
    )

    assert exported_root is not None
    assert exported_root.in_vars == list((root_vm, root_va))
    assert exported_root.out_vars == list((
        output_signal_to_item.subsys.out_vars[0],
        diagnostic_item.subsys.out_vars[0],
    ))
    assert exported_root.external_mapping == dict((
        (VarPowerFlowReferenceType.Vm, root_vm),
        (VarPowerFlowReferenceType.Va, root_va),
        (VarPowerFlowReferenceType.P, output_signal_to_item.subsys.out_vars[0]),
    ))
    assert input_signal_from_item.subsys in exported_root.children
    assert input_signal_to_item.subsys in exported_root.children
    assert output_signal_from_item.subsys in exported_root.children
    assert output_signal_to_item.subsys in exported_root.children
    exported_signal_pair: BlockDiagramSignalPair | None = exported_root.diagram.get_signal_pair(
        signal_pair_uid=output_signal_from_item.subsys.uid,
    )
    assert exported_signal_pair is not None
    assert exported_signal_pair.get_to_block_uids() == (output_signal_to_item.subsys.uid,)

    # Reopen the exported hierarchy as one nested block. The Vm wrapper may
    # semantically match both the From tag and its downstream consumer, but the
    # structural signal-pair route allows only the wrapper-to-From graphical edge.
    document: DynamicEditorDocument = DynamicEditorDocument(
        original_root_block=exported_root,
        source_var_factory=editor.var_factory,
    )
    projection_editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=document.working_var_factory,
        root_block=document.working_root_block,
        current_block=document.working_root_block,
        api_object=_ApiStub(),
        circuit=editor.circuit,
        current_theme=DynEditorGraphicsModes.LIGHT,
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
        is_root_editor=False,
        modal=False,
        workspace_embedded=True,
        document=document,
    )
    interface_input_uids: set[int] = set()
    interface_output_uids: set[int] = set()
    signal_from_uids: set[int] = set()
    signal_to_uids: set[int] = set()
    projection_node: BlockDiagramNode
    for projection_node in projection_editor.diagram.node_data.values():
        if get_node_block_type(projection_node.tpe) == BlockType.BLOCK_INPUT:
            interface_input_uids.add(projection_node.device_uid)
        elif get_node_block_type(projection_node.tpe) == BlockType.BLOCK_OUTPUT:
            interface_output_uids.add(projection_node.device_uid)
        elif projection_node.tpe == "signal_in":
            signal_from_uids.add(projection_node.device_uid)
        elif projection_node.tpe == "signal_out":
            signal_to_uids.add(projection_node.device_uid)
        else:
            pass

    boundary_input_connections: list[BlockDiagramConnection] = list()
    boundary_output_connections: list[BlockDiagramConnection] = list()
    signal_pair_boundary_output_connections: int = 0
    projection_connection: BlockDiagramConnection
    for projection_connection in projection_editor.diagram.con_data.values():
        if projection_connection.from_uid in interface_input_uids:
            boundary_input_connections.append(projection_connection)
        else:
            pass
        if projection_connection.to_uid in interface_output_uids:
            boundary_output_connections.append(projection_connection)
            if projection_connection.from_uid in signal_to_uids:
                signal_pair_boundary_output_connections += 1
            else:
                pass
        else:
            pass
    assert len(interface_input_uids) == 2
    assert len(interface_output_uids) == 2
    assert len(boundary_input_connections) == 1
    assert boundary_input_connections[0].to_uid in signal_from_uids
    assert len(boundary_output_connections) == 2
    assert signal_pair_boundary_output_connections == 1
    projection_editor.is_root_editor = True
    assert projection_editor._get_visible_root_output_vars() == list((
        document.working_root_block.external_mapping[VarPowerFlowReferenceType.P],
    ))
    projection_editor.is_root_editor = False

    projection_editor.has_unapplied_changes = False
    projection_editor.prepare_to_delete()
    projection_editor.close()
    editor.has_unapplied_changes = False
    editor.prepare_to_delete()
    editor.close()
    application.processEvents()


def test_selected_blocks_share_one_boundary_input_through_signal_pair() -> None:
    """Expose one input when an external From tag feeds two selected consumers.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    editor: DynamicBlockEditorGUI = _build_editor(mode=DynamicSimulationMode.RMS)
    source_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=100.0,
        y_pos=100.0,
    )
    first_target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=400.0,
        y_pos=100.0,
    )
    second_target_item: graph.GenericBlockItem | None = editor.create_generic_block_item(
        block_type=BlockType.GENERIC,
        x_pos=400.0,
        y_pos=250.0,
    )
    signal_pair_items: tuple[graph.PairedItem, graph.PairedItem] | None = (
        editor.create_signal_pair_item(x_pos=250.0, y_pos=100.0)
    )
    assert source_item is not None
    assert first_target_item is not None
    assert second_target_item is not None
    assert signal_pair_items is not None
    signal_input_item: graph.PairedItem = signal_pair_items[0]
    first_signal_output_item: graph.PairedItem = signal_pair_items[1]
    second_signal_output_item: graph.PairedItem | None = graph.duplicate_paired_item(
        original=first_signal_output_item,
    )
    assert second_signal_output_item is not None

    # The source remains outside the exported selection. Both To tags carry its
    # signal to selected consumers and therefore require their shared From owner.
    editor.scene.connect_ports(source_item.outputs[0], signal_input_item.inputs[0])
    editor.scene.connect_ports(first_signal_output_item.outputs[0], first_target_item.inputs[0])
    editor.scene.connect_ports(second_signal_output_item.outputs[0], second_target_item.inputs[0])
    editor.scene.clearSelection()
    first_target_item.setSelected(True)
    second_target_item.setSelected(True)

    selected_blocks: list[Block] = editor.get_selected_blocks_for_export()
    exported_root: Block | None = editor.build_user_symbolic_export_block(
        selected_blocks=selected_blocks,
        name="Shared signal boundary",
    )
    assert exported_root is not None

    # The archive retains the routing structure but exposes its effective signal
    # only once, so a nested block or device template receives one public input.
    assert len(exported_root.children) == 5
    assert signal_input_item.subsys in exported_root.children
    assert first_signal_output_item.subsys in exported_root.children
    assert second_signal_output_item.subsys in exported_root.children
    assert len(exported_root.in_vars) == 1
    assert exported_root.in_vars[0].uid == signal_input_item.subsys.in_vars[0].uid
    assert len(exported_root.diagram.con_data) == 2
    exported_signal_pair: BlockDiagramSignalPair | None = exported_root.diagram.get_signal_pair(
        signal_pair_uid=signal_input_item.subsys.uid,
    )
    assert exported_signal_pair is not None
    assert exported_signal_pair.get_to_block_uids() == (
        first_signal_output_item.subsys.uid,
        second_signal_output_item.subsys.uid,
    )

    signal_input_nodes: int = 0
    signal_output_nodes: int = 0
    node: BlockDiagramNode
    for node in exported_root.diagram.node_data.values():
        if node.tpe == "signal_in":
            signal_input_nodes += 1
        elif node.tpe == "signal_out":
            signal_output_nodes += 1
        else:
            pass
    assert signal_input_nodes == 1
    assert signal_output_nodes == 2

    # The generated public input uses the unconnected From as its sole internal
    # anchor. The two persisted To branches remain the only consumer routes.
    document: DynamicEditorDocument = DynamicEditorDocument(
        original_root_block=exported_root,
        source_var_factory=editor.var_factory,
    )
    projection_editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=document.working_var_factory,
        root_block=document.working_root_block,
        current_block=document.working_root_block,
        api_object=_ApiStub(),
        circuit=editor.circuit,
        current_theme=DynEditorGraphicsModes.LIGHT,
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
        is_root_editor=False,
        modal=False,
        workspace_embedded=True,
        document=document,
    )
    interface_input_uids: set[int] = set()
    projected_signal_input_uids: set[int] = set()
    projected_signal_output_uids: set[int] = set()
    projection_node: BlockDiagramNode
    for projection_node in projection_editor.diagram.node_data.values():
        if get_node_block_type(projection_node.tpe) == BlockType.BLOCK_INPUT:
            interface_input_uids.add(projection_node.device_uid)
        elif projection_node.tpe == "signal_in":
            projected_signal_input_uids.add(projection_node.device_uid)
        elif projection_node.tpe == "signal_out":
            projected_signal_output_uids.add(projection_node.device_uid)
        else:
            pass

    boundary_connections: list[BlockDiagramConnection] = list()
    projected_signal_output_connections: list[BlockDiagramConnection] = list()
    projection_connection: BlockDiagramConnection
    for projection_connection in projection_editor.diagram.con_data.values():
        if projection_connection.from_uid in interface_input_uids:
            boundary_connections.append(projection_connection)
        else:
            pass
        if projection_connection.from_uid in projected_signal_output_uids:
            projected_signal_output_connections.append(projection_connection)
        else:
            pass

    assert len(interface_input_uids) == 1
    assert len(projected_signal_input_uids) == 1
    assert len(projected_signal_output_uids) == 2
    assert len(boundary_connections) == 1
    assert boundary_connections[0].to_uid in projected_signal_input_uids
    assert len(projected_signal_output_connections) == 2

    projection_editor.has_unapplied_changes = False
    projection_editor.prepare_to_delete()
    projection_editor.close()
    editor.has_unapplied_changes = False
    editor.prepare_to_delete()
    editor.close()
    application.processEvents()


def test_workspace_rms_device_clone_preserves_internal_symbolic_connections() -> None:
    """Preserve directed controller wiring when a workspace drops a fresh RMS device.

    A workspace owns a private working ``VarFactory`` in addition to the
    persistent circuit factory.  Fresh native-device templates must be cloned
    from the factory that actually built them; otherwise their variables survive
    while the internal connection graph is silently lost.

    :return: None.
    """
    application: QtWidgets.QApplication = _get_app()
    circuit: MultiCircuit = MultiCircuit()
    persistent_root: Block = Block(name="RMS device root")
    document: DynamicEditorDocument = DynamicEditorDocument(
        original_root_block=persistent_root,
        source_var_factory=circuit.var_factory,
    )
    editor: DynamicBlockEditorGUI = DynamicBlockEditorGUI(
        var_factory=document.working_var_factory,
        current_block=document.working_root_block,
        root_block=document.working_root_block,
        api_object=_ApiStub(device_type=DeviceType.GeneratorDevice),
        current_theme="Light",
        mode=DynamicSimulationMode.RMS,
        templates_list=list(),
        circuit=circuit,
        is_root_editor=False,
        modal=False,
        document=document,
    )
    editor.show()
    application.processEvents()

    source_index: QtCore.QModelIndex = _find_index_by_label(
        editor.library.library_model,
        "Complete generator",
    )
    assert source_index.isValid()
    payload: object = editor.library.library_model.data(source_index, editor.block_role)
    assert isinstance(payload, LibraryDeviceTemplateSpec)

    block_item: object = editor.create_library_payload_item(
        payload=payload,
        x_pos=10.0,
        y_pos=20.0,
    )
    assert isinstance(block_item, graph.GenericBlockItem)
    assert block_item.subsys is not None

    # Resolve the complete speed-signal fan-out generically from port roles and
    # the semantic shared-reference identity. Composite wrappers may expose the
    # same owned variable again at a parent boundary, so stable identities must
    # be de-duplicated before evaluating the connection graph.
    omega_output_vars: list[Var] = list()
    omega_input_vars: list[Var] = list()
    omega_output_non_mutable_uids: set[int] = set()
    omega_input_non_mutable_uids: set[int] = set()
    candidate_block: Block
    candidate_var: Var
    for candidate_block in block_item.subsys.get_all_blocks():
        for candidate_var in candidate_block.out_vars:
            if (candidate_var.shared_ref is not None
                    and candidate_var.shared_ref.name == "omega_reference"):
                if candidate_var.non_mutable_uid not in omega_output_non_mutable_uids:
                    omega_output_vars.append(candidate_var)
                    omega_output_non_mutable_uids.add(candidate_var.non_mutable_uid)
                else:
                    pass
            else:
                pass
        for candidate_var in candidate_block.in_vars:
            if (candidate_var.shared_ref is not None
                    and candidate_var.shared_ref.name == "omega_reference"):
                if candidate_var.non_mutable_uid not in omega_input_non_mutable_uids:
                    omega_input_vars.append(candidate_var)
                    omega_input_non_mutable_uids.add(candidate_var.non_mutable_uid)
                else:
                    pass
            else:
                pass

    assert len(omega_output_vars) == 1
    assert len(omega_input_vars) >= 2
    omega_source: Var = omega_output_vars[0]
    connection_records: list[Connection] | None = document.working_var_factory.get_connections_dict().get(
        omega_source.non_mutable_uid,
        None,
    )
    assert connection_records is not None
    connected_target_uids: set[int] = set()
    connection_record: Connection
    for connection_record in connection_records:
        connected_target_uids.add(connection_record.non_mutable_uid)

    omega_input: Var
    for omega_input in omega_input_vars:
        assert omega_input.non_mutable_uid != omega_source.non_mutable_uid
        assert omega_input.uid == omega_source.uid
        assert omega_input.non_mutable_uid in connected_target_uids

    editor.has_unapplied_changes = False
    editor.close()


def test_international_standard_library_payload_materializes_canvas_block() -> None:
    """Create an RMS canvas block from the typed international-standard payload.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(
        DynamicSimulationMode.RMS,
        api_object=_ApiStub(device_type=DeviceType.GeneratorDevice),
    )
    descriptor: InternationalStandardTemplateDescriptor = list(
        get_dynamic_library_international_standard_descriptors()
    )[0]
    devices_root: QtCore.QModelIndex = _find_index_by_label(
        editor.library.library_model,
        "Devices",
    )
    source_index: QtCore.QModelIndex = _find_index_by_label(
        editor.library.library_model,
        descriptor.display_label,
        devices_root,
    )
    proxy_index: QtCore.QModelIndex = editor.library_proxy_model.mapFromSource(source_index)
    mime_data: QtCore.QMimeData = editor.library_proxy_model.mimeData(list((proxy_index,)))
    payload: object = editor.get_library_payload_from_mime_data(mime_data)
    children_before: int = len(editor.main_block.children)

    assert isinstance(payload, LibraryDeviceTemplateSpec)
    assert isinstance(payload.source, InternationalStandardTemplateDescriptor)
    assert payload.source.model == descriptor.model
    block_item: object = editor.create_library_payload_item(payload, 10.0, 20.0)
    assert isinstance(block_item, graph.GenericBlockItem)
    assert len(editor.main_block.children) == children_before + 1
    assert block_item.subsys is editor.main_block.children[-1]

    editor.has_unapplied_changes = False
    editor.close()


def test_limit_signal_variant_exposes_signal_ports_while_parameter_variant_does_not() -> None:
    editor = _build_editor(DynamicSimulationMode.EMT)
    signal_block = _build_catalog_block_item(editor, "limit_s_form_b")
    parameter_block = _build_catalog_block_item(editor, "limit_p_form_c")

    assert len(signal_block.inputs) == 3
    assert _port_name_prefixes(signal_block) == ["yi", "y_max", "y_min"]

    assert len(parameter_block.inputs) == 1
    assert _port_name_prefixes(parameter_block) == ["yi"]
    assert {const.name for const in parameter_block.subsys.event_dict.values()} == {"y_max", "y_min"}

    editor.has_unapplied_changes = False
    editor.close()


def test_rate_limiter_signal_variant_exposes_gradient_ports_while_parameter_variant_keeps_parameter_table() -> None:
    editor = _build_editor(DynamicSimulationMode.EMT)
    signal_block = _build_catalog_block_item(editor, "rate_limiter_s")
    parameter_block = _build_catalog_block_item(editor, "rate_limiter_p_form_c")

    assert len(signal_block.inputs) == 3
    assert _port_name_prefixes(signal_block) == ["yi", "grd_up", "grd_down"]

    assert len(parameter_block.inputs) == 1
    assert _port_name_prefixes(parameter_block) == ["yi"]
    assert {const.name for const in parameter_block.subsys.event_dict.values()} == {"grd"}

    editor.has_unapplied_changes = False
    editor.close()


def test_side_panel_contains_only_library_while_modal_loads_block_parameters() -> None:
    """The editor owns only Library while Block properties owns parameter editing."""
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    block_item: graph.GenericBlockItem = _build_catalog_block_item(editor, "pulse")
    assert block_item.subsys is not None

    editor.ui.toolBox.setCurrentWidget(editor.ui.page_7)
    editor.scene.clearSelection()
    block_item.setSelected(True)
    QtWidgets.QApplication.processEvents()

    assert editor.ui.toolBox.count() == 1
    assert editor.ui.toolBox.currentWidget() is editor.ui.page_7

    dialogue: DynamicBlockPropertiesDialog = DynamicBlockPropertiesDialog(
        block=block_item.subsys,
        block_type_name=graph.EditorGraphicsCommonFeatures.TEMPLATE_NODE_TYPE,
        var_factory=editor.var_factory,
    )
    assert dialogue._parameter_model.rowCount() > 0
    dialogue.close()

    editor.has_unapplied_changes = False
    editor.close()


def test_canvas_request_opens_restructured_block_properties() -> None:
    """Open the Designer-backed editor through the canvas controller path.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    block_item: graph.GenericBlockItem = _build_catalog_block_item(editor, "pulse")
    assert block_item.subsys is not None

    # Double click and the ``Edit block`` context action both end at this
    # controller method, so exercise the shared path without synthesizing a
    # platform-dependent native mouse event.
    editor.request_open_block_properties(block_item.subsys)

    dialogue: DynamicBlockPropertiesDialog | None = editor._block_properties_dialogue
    assert dialogue is not None
    tab_titles: list[str] = list()
    tab_index: int
    for tab_index in range(dialogue.ui.tab_widget.count()):
        tab_titles.append(dialogue.ui.tab_widget.tabText(tab_index))
    assert tab_titles == list(("General options", "DAE model", "LaTeX rendering"))
    assert editor._block_properties_dialogue is dialogue

    editor.close_block_properties_dialogue()
    editor.has_unapplied_changes = False
    editor.close()


def test_custom_block_color_survives_canvas_rebuild() -> None:
    """Keep a custom block fill after the properties path rebuilds the scene.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    block_item: graph.GenericBlockItem = _build_catalog_block_item(editor, "pulse")
    assert block_item.subsys is not None
    block_uid: int = block_item.subsys.uid
    custom_color: str = "#bb2244"
    diagram_node: BlockDiagramNode | None = editor.get_diagram_node_for_block_uid(block_uid)
    assert diagram_node is not None

    diagram_node.color = custom_color
    editor.apply_diagram_node_color_to_block_item(block_item)
    assert block_item.brush().color().name() == custom_color

    editor.rebuild_scene_from_diagram()

    rebuilt_item: object = editor.get_scene_item_by_block_uid(block_uid)
    assert isinstance(rebuilt_item, graph.GenericBlockItem)
    assert rebuilt_item.brush().color().name() == custom_color

    editor.has_unapplied_changes = False
    editor.close()


def test_change_color_handles_arithmetic_blocks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Apply the context-menu fill colour to compact arithmetic blocks.

    :param monkeypatch: Pytest monkeypatch fixture.
    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    block_item: graph.RoundBaseArithmeticOpItem | graph.RectBaseArithmeticOpItem | None = (
        editor.create_basic_arithmetic_op_item(BlockType.SUM, 10.0, 20.0)
    )
    assert isinstance(block_item, graph.RoundBaseArithmeticOpItem)
    assert block_item.subsys is not None
    custom_color: str = "#117733"

    monkeypatch.setattr(graph.QColorDialog, "getColor", _select_catalog_test_color)

    editor.scene.change_item_fill_color(block_item)
    diagram_node: BlockDiagramNode | None = editor.get_diagram_node_for_block_uid(block_item.subsys.uid)
    assert diagram_node is not None
    assert block_item.brush().color().name() == custom_color
    assert diagram_node.color == custom_color

    editor.has_unapplied_changes = False
    editor.close()


def test_arithmetic_block_movement_updates_its_own_diagram_node() -> None:
    """Persist each arithmetic item position through its instance callback.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    first_item: graph.RoundBaseArithmeticOpItem | graph.RectBaseArithmeticOpItem | None = (
        editor.create_basic_arithmetic_op_item(BlockType.SUM, 10.0, 20.0)
    )
    second_item: graph.RoundBaseArithmeticOpItem | graph.RectBaseArithmeticOpItem | None = (
        editor.create_basic_arithmetic_op_item(BlockType.SUM, 200.0, 220.0)
    )
    assert isinstance(first_item, graph.RoundBaseArithmeticOpItem)
    assert isinstance(second_item, graph.RoundBaseArithmeticOpItem)

    first_node: BlockDiagramNode | None = editor.get_diagram_node_for_block_uid(
        first_item.subsys.uid
    )
    second_node: BlockDiagramNode | None = editor.get_diagram_node_for_block_uid(
        second_item.subsys.uid
    )
    assert first_node is not None
    assert second_node is not None

    # Moving the first SUM must update only its own persisted position. The old
    # class-level callback accidentally wrote through the last-created SUM.
    assert first_item.position_changed_callback is not second_item.position_changed_callback
    first_position_before: tuple[float, float] = (first_node.x, first_node.y)
    second_position_before: tuple[float, float] = (second_node.x, second_node.y)
    first_item.setPos(first_item.pos() + QtCore.QPointF(70.0, 100.0))
    assert (first_node.x, first_node.y) != first_position_before
    assert (second_node.x, second_node.y) == second_position_before

    editor.has_unapplied_changes = False
    editor.close()


def test_measurement_block_enforces_reference_io_constraints() -> None:
    """Force measurement references into their physical input/output side.

    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    bus: gce.Bus = gce.Bus(name="Bus 1", Vnom=10.0)
    circuit.add_bus(bus)
    editor: DynamicBlockEditorGUI = _build_editor(
        mode=DynamicSimulationMode.RMS,
        circuit=circuit,
    )
    p_var: Var = editor.var_factory.add_var("P", VarPowerFlowReferenceType.P, True)
    q_var: Var = editor.var_factory.add_var("Q", VarPowerFlowReferenceType.Q, True)
    editor.main_block.external_mapping.update(
        dict((
            (VarPowerFlowReferenceType.P, p_var),
            (VarPowerFlowReferenceType.Q, q_var),
        ))
    )

    block: Block = editor.create_measurements_block(
        bus=bus,
        block_type=BlockType.MEASUREMENTS_VOLTAGE_ANGLE,
        ref_inputs=list((VarPowerFlowReferenceType.Vm, VarPowerFlowReferenceType.Va)),
        ref_outputs=list((VarPowerFlowReferenceType.P, VarPowerFlowReferenceType.Q)),
    )

    input_references: list[VarPowerFlowReferenceType] = editor.get_measurements_dialog_refs_from_vars(block.in_vars)
    output_references: list[VarPowerFlowReferenceType] = editor.get_measurements_dialog_refs_from_vars(block.out_vars)
    assert input_references == list((VarPowerFlowReferenceType.P, VarPowerFlowReferenceType.Q))
    assert output_references == list((VarPowerFlowReferenceType.Vm, VarPowerFlowReferenceType.Va))

    editor.has_unapplied_changes = False
    editor.close()


def test_measurement_color_action_survives_measurement_edit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep a measurement item custom fill after its edit dialog rebuilds it.

    :param monkeypatch: Pytest monkeypatch fixture.
    :return: None.
    """
    circuit: MultiCircuit = MultiCircuit()
    bus: gce.Bus = gce.Bus(name="Bus 1", Vnom=10.0)
    circuit.add_bus(bus)
    editor: DynamicBlockEditorGUI = _build_editor(
        mode=DynamicSimulationMode.RMS,
        circuit=circuit,
    )
    measurement_item: graph.MeasurementsItem | None = editor.create_measurements_block_item(
        x_pos=10.0,
        y_pos=20.0,
        bus=bus,
        block_type=BlockType.MEASUREMENTS_VOLTAGE_ANGLE,
        ref_inputs=list(),
        ref_outputs=list((VarPowerFlowReferenceType.Vm, VarPowerFlowReferenceType.Va)),
    )
    assert isinstance(measurement_item, graph.MeasurementsItem)
    assert measurement_item.subsys is not None

    custom_color: str = "#117733"
    monkeypatch.setattr(graph.QColorDialog, "getColor", _select_catalog_test_color)
    editor.scene.change_item_fill_color(measurement_item)
    old_block_uid: int = measurement_item.subsys.uid
    old_diagram_node: BlockDiagramNode | None = editor.get_diagram_node_for_block_uid(old_block_uid)
    assert old_diagram_node is not None
    assert measurement_item.brush().color().name() == custom_color
    assert old_diagram_node.color == custom_color
    assert old_diagram_node.api_object_name == bus.idtag

    monkeypatch.setattr(
        dynamic_block_editor_module,
        "MeasurementsDialog",
        _AcceptedMeasurementsDialog,
    )
    editor.open_measurements_editor(
        source_item=measurement_item,
        x_pos=30.0,
        y_pos=40.0,
    )

    assert old_block_uid not in editor.diagram.node_data
    assert editor.get_scene_item_by_block_uid(old_block_uid) is None
    child_block: Block
    for child_block in editor.main_block.children:
        assert child_block.uid != old_block_uid

    measurement_items: list[graph.MeasurementsItem] = list()
    scene_item: object
    for scene_item in editor.scene.items():
        if isinstance(scene_item, graph.MeasurementsItem):
            measurement_items.append(scene_item)
        else:
            pass

    edited_item: graph.MeasurementsItem | None = None
    candidate_item: graph.MeasurementsItem
    for candidate_item in measurement_items:
        if candidate_item.scenePos() == QtCore.QPointF(30.0, 40.0):
            edited_item = candidate_item
        else:
            pass

    assert edited_item is not None
    assert edited_item.subsys is not None
    edited_diagram_node: BlockDiagramNode | None = editor.get_diagram_node_for_block_uid(
        edited_item.subsys.uid,
    )
    assert edited_diagram_node is not None
    assert edited_item.brush().color().name() == custom_color
    assert edited_diagram_node.color == custom_color
    assert edited_diagram_node.api_object_name == bus.idtag
    assert [var.ref for var in edited_item.subsys.in_vars] == list()
    assert [var.ref for var in edited_item.subsys.out_vars] == list((
        VarPowerFlowReferenceType.Vm,
        VarPowerFlowReferenceType.Va,
    ))

    editor.has_unapplied_changes = False
    editor.close()


def test_modal_parameter_edit_preserves_non_structural_block_identity() -> None:
    """Editing a catalogue constant must not reconstruct the symbolic block."""
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    block_item: graph.GenericBlockItem = _build_catalog_block_item(editor, "pulse")
    assert block_item.subsys is not None
    target_block: Block = block_item.subsys
    dialogue: DynamicBlockPropertiesDialog = DynamicBlockPropertiesDialog(
        block=target_block,
        block_type_name=graph.EditorGraphicsCommonFeatures.TEMPLATE_NODE_TYPE,
        var_factory=editor.var_factory,
    )
    dialogue.blockApplied.connect(editor.on_block_properties_applied)
    assert dialogue._parameter_model.rowCount() > 0
    value_index: QtCore.QModelIndex = dialogue._parameter_model.index(0, 2)
    assert dialogue._parameter_model.data(value_index) == "None"
    changed_value: float = 1.0

    assert dialogue._parameter_model.setData(
        value_index,
        changed_value,
        QtCore.Qt.ItemDataRole.EditRole,
    )
    dialogue.apply_changes()

    assert editor.get_block_from_main_block(target_block.uid) is target_block
    assert float(str(dialogue._parameter_model.data(value_index))) == changed_value
    dialogue.close()

    editor.has_unapplied_changes = False
    editor.close()


def test_parameter_modal_separates_runtime_modes_for_pulse_block() -> None:
    """General options separates events from Python-authored retained modes.

    :return: None.
    """
    editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    block_item: graph.GenericBlockItem = _build_catalog_block_item(editor, "pulse")
    assert block_item.subsys is not None
    dialogue: DynamicBlockPropertiesDialog = DynamicBlockPropertiesDialog(
        block=block_item.subsys,
        block_type_name=graph.EditorGraphicsCommonFeatures.TEMPLATE_NODE_TYPE,
        var_factory=editor.var_factory,
    )

    row_types: list[str] = list()
    row_index: int
    for row_index in range(dialogue._parameter_model.rowCount()):
        index: QtCore.QModelIndex = dialogue._parameter_model.index(row_index, 0)
        row_types.append(str(dialogue._parameter_model.data(index, QtCore.Qt.ItemDataRole.DisplayRole)))

    assert any(row_type.startswith("Dynamic parameter") for row_type in row_types)
    assert not any(row_type.startswith("Mode parameter") for row_type in row_types)
    assert dialogue._retained_mode_model.rowCount() > 0
    python_source: str = dialogue._equation_buffers[0].get_code()
    assert "retained_modes = {" in python_source
    assert "procedural_logic = [" in python_source
    mode_row_index: int
    for mode_row_index in range(dialogue._retained_mode_model.rowCount()):
        mode_name_index: QtCore.QModelIndex = dialogue._retained_mode_model.index(
            mode_row_index,
            0,
        )
        mode_name: str = str(
            dialogue._retained_mode_model.data(
                mode_name_index,
                QtCore.Qt.ItemDataRole.DisplayRole,
            )
        )
        assert f"{mode_name}:" in python_source
    tab_titles: list[str] = list()
    tab_index: int
    for tab_index in range(dialogue.ui.tab_widget.count()):
        tab_titles.append(dialogue.ui.tab_widget.tabText(tab_index))
    assert "Runtime logic" not in tab_titles
    dialogue.close()

    editor.has_unapplied_changes = False
    editor.close()


def test_line_emt_editor_exposes_jmarti_device_block() -> None:
    """Keep every EMT line drawing exactly once below ``Devices``.

    :return: None.
    """
    circuit: gce.MultiCircuit = gce.MultiCircuit(Sbase=25.0, fbase=60.0)
    bus0: gce.Bus = gce.Bus(name="BusLineDevice0", Vnom=13.8)
    bus1: gce.Bus = gce.Bus(name="BusLineDevice1", Vnom=13.8)
    line: gce.Line = gce.Line(name="LineDeviceGui", bus_from=bus0, bus_to=bus1)
    editor: DynamicBlockEditorGUI = _build_editor(
        DynamicSimulationMode.EMT,
        api_object=line,
        circuit=circuit,
    )
    devices_root: QtCore.QModelIndex = _find_index_by_label(
        editor.library.library_model,
        "Devices",
    )
    assert devices_root.isValid()
    leaf_labels: list[str] = _collect_leaf_labels(
        editor.library.library_model,
        devices_root,
    )

    expected_line_labels: tuple[str, ...] = (
        "PI line (ABC)",
        "Bergeron line (ABC)",
        "JMarti line",
    )
    expected_label: str
    for expected_label in expected_line_labels:
        assert leaf_labels.count(expected_label) == 1

    editor.has_unapplied_changes = False
    editor.close()


def test_ground_emt_block_is_available_from_library() -> None:
    editor = _build_editor(DynamicSimulationMode.EMT)
    block_item = editor.create_library_payload_item(BlockType.GROUND_EMT, 10.0, 20.0)

    assert block_item is not None
    assert len(block_item.inputs) == 1
    assert len(block_item.outputs) == 1

    editor.has_unapplied_changes = False
    editor.close()


def test_fault_library_branch_is_emt_only_and_creates_valid_default() -> None:
    """Expose one directly usable fault leaf only in the EMT catalogue.

    :return: None.
    """
    emt_editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.EMT)
    source_root: QtGui.QStandardItem = emt_editor.library.library_model.invisibleRootItem()
    source_top_level_labels: list[str] = list()
    source_row: int
    for source_row in range(source_root.rowCount()):
        source_top_level_labels.append(source_root.child(source_row).text())
    assert source_top_level_labels[:3] == list(("Basic", "Faults", "Devices"))

    faults_root: QtCore.QModelIndex = _find_index_by_label(
        emt_editor.library.library_model,
        "Faults",
    )
    assert faults_root.isValid()
    assert _collect_leaf_labels(
        emt_editor.library.library_model,
        faults_root,
    ) == list(("Fault EMT",))

    proxy_faults_root: QtCore.QModelIndex = _find_index_by_label(
        emt_editor.library_proxy_model,
        "Faults",
    )
    assert proxy_faults_root.isValid()
    assert _collect_leaf_labels(
        emt_editor.library_proxy_model,
        proxy_faults_root,
    ) == list(("Fault EMT",))

    emt_editor.on_library_search_text_changed("LLG")
    searched_fault_leaf: QtCore.QModelIndex = _find_index_by_label(
        emt_editor.library_proxy_model,
        "Fault EMT",
    )
    assert searched_fault_leaf.isValid()
    emt_editor.on_library_search_text_changed("")

    block_item: graph.GenericBlockItem | None = emt_editor.create_library_payload_item(
        BlockType.FAULT_EMT,
        10.0,
        20.0,
    )
    assert block_item is not None
    assert len(block_item.inputs) == 6
    assert len(block_item.outputs) == 6
    emt_editor.has_unapplied_changes = False
    emt_editor.close()

    rms_editor: DynamicBlockEditorGUI = _build_editor(DynamicSimulationMode.RMS)
    rms_faults_root: QtCore.QModelIndex = _find_index_by_label(
        rms_editor.library.library_model,
        "Faults",
    )
    assert not rms_faults_root.isValid()
    rms_editor.has_unapplied_changes = False
    rms_editor.close()
