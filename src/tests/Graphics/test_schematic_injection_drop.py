# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import sys
from typing import Any, List, Tuple

from PySide6.QtCore import QMimeData, QModelIndex, QPoint, QPointF, Qt
from PySide6.QtGui import QDragMoveEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QGraphicsSceneMouseEvent, QListView

from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.vsc_graphics import VscGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.vsc_graphics_3term import VscGraphicItem3Term
from VeraGrid.Gui.Diagrams.SchematicWidget.Fluid.fluid_node_graphics import FluidNodeGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Substation.bus_graphics import BusGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_palette import SchematicPaletteWidget
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import (
    BUS_INJECTION_DEVICE_TYPES,
    FLUID_INJECTION_DEVICE_TYPES,
    SchematicLibraryModel,
    SchematicWidget,
)
from VeraGrid.Gui.Icons import icons_rc
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.Fluid.fluid_node import FluidNode
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import BusGraphicType, DeviceType


class _DiagramGuiStub:
    """
    Minimal GUI stub required to instantiate ``SchematicWidget`` in tests.
    """

    __slots__ = ("circuit", "__weakref__")

    def __init__(self, circuit: MultiCircuit) -> None:
        """
        Store the active circuit.

        :param circuit: Circuit under test.
        :return: None.
        """
        self.circuit: MultiCircuit = circuit


def _ensure_qapplication() -> QApplication:
    """
    Return the active QApplication instance, creating one if needed.

    :return: Active QApplication.
    """
    app: QApplication | None = QApplication.instance()
    if app is None:
        return QApplication(sys.argv)
    else:
        return app


def _get_circuit_count_for_injection(circuit: MultiCircuit, device_type: DeviceType) -> int:
    """
    Return the number of devices of a given injection type in ``circuit``.

    :param circuit: Circuit to inspect.
    :param device_type: Injection device type.
    :return: Count of devices in the circuit.
    """
    if device_type == DeviceType.LoadDevice:
        return len(circuit.loads)
    elif device_type == DeviceType.CurrentInjectionDevice:
        return len(circuit.current_injections)
    elif device_type == DeviceType.ShuntDevice:
        return len(circuit.shunts)
    elif device_type == DeviceType.ControllableShuntDevice:
        return len(circuit.controllable_shunts)
    elif device_type == DeviceType.StatcomDevice:
        return len(circuit.statcoms)
    elif device_type == DeviceType.SvcDevice:
        return len(circuit.svcs)
    elif device_type == DeviceType.SynchronousCompensatorDevice:
        return len(circuit.synchronous_compensators)
    elif device_type == DeviceType.GeneratorDevice:
        return len(circuit.generators)
    elif device_type == DeviceType.StaticGeneratorDevice:
        return len(circuit.static_generators)
    elif device_type == DeviceType.BatteryDevice:
        return len(circuit.batteries)
    elif device_type == DeviceType.ExternalGridDevice:
        return len(circuit.external_grids)
    else:
        return 0


def _build_mime_data_for_device(model: SchematicLibraryModel, device_type: DeviceType) -> QMimeData:
    """
    Build QMimeData from the library model tree item matching ``device_type``.

    :param model: Schematic library model.
    :param device_type: Target device type.
    :return: Serialized QMimeData.
    """
    cat_row: int
    for cat_row in range(model.rowCount()):
        cat_idx: QModelIndex = model.index(cat_row, 0)
        child_row: int
        for child_row in range(model.rowCount(cat_idx)):
            child_idx: QModelIndex = model.index(child_row, 0, cat_idx)
            if model.data(child_idx, Qt.ItemDataRole.UserRole) == device_type:
                return model.mimeData([child_idx])
            else:
                pass
    raise AssertionError(f"Missing {device_type} in SchematicLibraryModel")


def test_schematic_library_model_contains_all_injections() -> None:
    """
    Verify all bus injection device types are organized under tree categories and survive retranslate.
    """
    _ensure_qapplication()
    assert icons_rc is not None

    model: SchematicLibraryModel = SchematicLibraryModel()
    category_names: List[str] = list()
    found_types: List[DeviceType] = list()

    cat_row: int
    for cat_row in range(model.rowCount()):
        cat_item = model.item(cat_row, 0)
        assert cat_item is not None
        cat_idx: QModelIndex = model.index(cat_row, 0)
        assert not (model.flags(cat_idx) & Qt.ItemFlag.ItemIsDragEnabled)
        category_names.append(cat_item.text())

        child_row: int
        for child_row in range(cat_item.rowCount()):
            child_item = cat_item.child(child_row, 0)
            assert child_item is not None
            child_idx: QModelIndex = model.index(child_row, 0, cat_idx)
            assert bool(model.flags(child_idx) & Qt.ItemFlag.ItemIsDragEnabled)
            assert not child_item.icon().isNull()
            device_type: Any = child_item.data(Qt.ItemDataRole.UserRole)
            assert isinstance(device_type, DeviceType)
            found_types.append(device_type)

    assert category_names == ["Nodes", "Branches", "Injections", "Fluid injections"]

    injection_type: DeviceType
    for injection_type in BUS_INJECTION_DEVICE_TYPES:
        assert injection_type in found_types

    fluid_type: DeviceType
    for fluid_type in FLUID_INJECTION_DEVICE_TYPES:
        assert fluid_type in found_types

    model.retranslate()
    retranslated_types: List[DeviceType] = list()
    for cat_row in range(model.rowCount()):
        cat_item = model.item(cat_row, 0)
        assert cat_item is not None
        child_row: int
        for child_row in range(cat_item.rowCount()):
            child_item = cat_item.child(child_row, 0)
            assert child_item is not None
            retranslated_types.append(child_item.data(Qt.ItemDataRole.UserRole))

    assert retranslated_types == found_types


def test_drag_move_and_drop_all_injections_onto_bus() -> None:
    """
    Verify dragging and dropping each injection type onto a bus adds it, while dropping on empty space is ignored.
    """
    app: QApplication = _ensure_qapplication()
    circuit: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name="Bus 0", Vnom=20.0)
    circuit.add_bus(bus)

    diagram: SchematicDiagram = SchematicDiagram(name="injection-drop-test")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=diagram)
    assert isinstance(widget.library_view, SchematicPaletteWidget)
    widget.show()
    app.processEvents()

    bus_graphic: BusGraphicItem = widget.create_bus_graphics(bus=bus, x=100.0, y=100.0, h=20, w=80)
    widget.add_to_scene(graphic_object=bus_graphic)
    widget.update_diagram_element(
        device=bus,
        x=100.0,
        y=100.0,
        w=bus_graphic.w,
        h=bus_graphic.h,
        r=0.0,
        draw_labels=bus_graphic.draw_labels,
        graphic_object=bus_graphic,
    )
    app.processEvents()

    bus_center_scene: QPointF = bus_graphic.sceneBoundingRect().center()
    bus_view_pos: QPoint = widget.editor_graphics_view.mapFromScene(bus_center_scene)
    empty_view_pos: QPoint = widget.editor_graphics_view.mapFromScene(QPointF(-500.0, -500.0))

    # Dragging an injection over empty space must be ignored; over a bus it must be accepted.
    load_mime: QMimeData = _build_mime_data_for_device(model=widget.library_model, device_type=DeviceType.LoadDevice)
    empty_move: QDragMoveEvent = QDragMoveEvent(
        empty_view_pos,
        Qt.DropAction.CopyAction,
        load_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDragMoveEvent(empty_move)
    assert not empty_move.isAccepted()

    bus_move: QDragMoveEvent = QDragMoveEvent(
        bus_view_pos,
        Qt.DropAction.CopyAction,
        load_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDragMoveEvent(bus_move)
    assert bus_move.isAccepted()

    # Dropping an injection onto empty space must not create any device.
    empty_drop: QDropEvent = QDropEvent(
        QPointF(empty_view_pos),
        Qt.DropAction.CopyAction,
        load_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDropEvent(empty_drop)
    assert not empty_drop.isAccepted()
    assert len(circuit.loads) == 0

    # Dropping each injection onto the bus must add one circuit device and one child graphic.
    expected_children: int = 0
    injection_type: DeviceType
    for injection_type in BUS_INJECTION_DEVICE_TYPES:
        before_count: int = _get_circuit_count_for_injection(circuit=circuit, device_type=injection_type)
        mime_data: QMimeData = _build_mime_data_for_device(model=widget.library_model, device_type=injection_type)
        drop_event: QDropEvent = QDropEvent(
            QPointF(bus_view_pos),
            Qt.DropAction.CopyAction,
            mime_data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        widget.graphicsDropEvent(drop_event)
        assert drop_event.isAccepted()

        after_count: int = _get_circuit_count_for_injection(circuit=circuit, device_type=injection_type)
        assert after_count == before_count + 1
        expected_children += 1
        assert len(bus_graphic._child_graphics) == expected_children

    widget.close()


def test_connectivity_bus_injections_centered_nexus_and_layout() -> None:
    """
    Verify injections on a Connectivity bus have centered child nexus anchors and symmetric spacing.
    """
    app: QApplication = _ensure_qapplication()
    circuit: MultiCircuit = MultiCircuit()
    bus: Bus = Bus(name="Conn Bus", Vnom=20.0, graphic_type=BusGraphicType.Connectivity)
    circuit.add_bus(bus)

    diagram: SchematicDiagram = SchematicDiagram(name="connectivity-injection-test")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=diagram)
    widget.show()
    widget._is_loading_diagram = False
    app.processEvents()

    bus_graphic: BusGraphicItem = widget.create_bus_graphics(bus=bus, x=200.0, y=200.0, h=40, w=40)
    widget.add_to_scene(graphic_object=bus_graphic)
    widget.update_diagram_element(
        device=bus,
        x=200.0,
        y=200.0,
        w=bus_graphic.w,
        h=bus_graphic.h,
        r=0.0,
        draw_labels=bus_graphic.draw_labels,
        graphic_object=bus_graphic,
    )
    app.processEvents()

    bus_graphic.add_injection_by_type(device_type=DeviceType.CurrentInjectionDevice)
    bus_graphic.add_injection_by_type(device_type=DeviceType.LoadDevice)
    bus_graphic.add_injection_by_type(device_type=DeviceType.ControllableShuntDevice)
    app.processEvents()

    assert len(bus_graphic._child_graphics) == 3

    # Every child injection's nexus anchor must hit the horizontal center of its top edge.
    child_centers_x: List[float] = list()
    child_graphic: Any
    for child_graphic in bus_graphic._child_graphics:
        dock = child_graphic.get_dock_metadata()
        local_anchor: QPointF = child_graphic.get_child_anchor_local_point_from_dock(dock=dock)
        assert abs(local_anchor.x() - float(child_graphic.w) * 0.5) < 1e-6
        assert abs(local_anchor.y()) < 1e-6
        child_centers_x.append(float(child_graphic.x()) + float(child_graphic.w) * 0.5)

    bus_center_x: float = float(bus_graphic.w) * 0.5
    assert abs(child_centers_x[1] - bus_center_x) < 1e-6
    assert child_centers_x[0] < child_centers_x[1] < child_centers_x[2]
    assert abs((child_centers_x[1] - child_centers_x[0]) - (child_centers_x[2] - child_centers_x[1])) < 1e-6

    widget.close()


def test_drag_move_and_drop_fluid_injections_onto_fluid_node() -> None:
    """
    Verify dragging and dropping turbine, pump, and P2X onto a fluid node adds them and rejects other targets.
    """
    app: QApplication = _ensure_qapplication()
    circuit: MultiCircuit = MultiCircuit()
    fluid_node: FluidNode = FluidNode(name="Fluid 0")
    circuit.add_fluid_node(fluid_node)

    diagram: SchematicDiagram = SchematicDiagram(name="fluid-injection-drop-test")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=diagram)
    widget.show()
    app.processEvents()

    fluid_graphic: FluidNodeGraphicItem = widget.create_fluid_node_graphics(node=fluid_node, x=150.0, y=150.0, h=20, w=80)
    widget.add_to_scene(graphic_object=fluid_graphic)
    widget.update_diagram_element(
        device=fluid_node,
        x=150.0,
        y=150.0,
        w=fluid_graphic.w,
        h=fluid_graphic.h,
        r=0.0,
        draw_labels=fluid_graphic.draw_labels,
        graphic_object=fluid_graphic,
    )
    app.processEvents()

    fluid_center_scene: QPointF = fluid_graphic.sceneBoundingRect().center()
    fluid_view_pos: QPoint = widget.editor_graphics_view.mapFromScene(fluid_center_scene)
    empty_view_pos: QPoint = widget.editor_graphics_view.mapFromScene(QPointF(-500.0, -500.0))

    turbine_mime: QMimeData = _build_mime_data_for_device(
        model=widget.library_model,
        device_type=DeviceType.FluidTurbineDevice,
    )
    empty_move: QDragMoveEvent = QDragMoveEvent(
        empty_view_pos,
        Qt.DropAction.CopyAction,
        turbine_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDragMoveEvent(empty_move)
    assert not empty_move.isAccepted()

    fluid_move: QDragMoveEvent = QDragMoveEvent(
        fluid_view_pos,
        Qt.DropAction.CopyAction,
        turbine_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDragMoveEvent(fluid_move)
    assert fluid_move.isAccepted()

    empty_drop: QDropEvent = QDropEvent(
        QPointF(empty_view_pos),
        Qt.DropAction.CopyAction,
        turbine_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDropEvent(empty_drop)
    assert not empty_drop.isAccepted()
    assert circuit.get_fluid_turbines_number() == 0

    fluid_type: DeviceType
    for fluid_type in FLUID_INJECTION_DEVICE_TYPES:
        mime_data: QMimeData = _build_mime_data_for_device(model=widget.library_model, device_type=fluid_type)
        drop_event: QDropEvent = QDropEvent(
            QPointF(fluid_view_pos),
            Qt.DropAction.CopyAction,
            mime_data,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        widget.graphicsDropEvent(drop_event)
        assert drop_event.isAccepted()

    assert circuit.get_fluid_turbines_number() == 1
    assert circuit.get_fluid_pumps_number() == 1
    assert circuit.get_fluid_p2xs_number() == 1
    assert len(fluid_graphic._child_graphics) == 3

    widget.close()


def _build_mime_data_for_device_variant(model: SchematicLibraryModel,
                                        device_type: DeviceType,
                                        variant: str) -> QMimeData:
    """
    Build QMimeData from the library model tree item matching ``device_type`` and ``variant``.

    :param model: Schematic library model.
    :param device_type: Target device type.
    :param variant: Variant tag (e.g. '', 'branch', 'dc').
    :return: Serialized QMimeData.
    """
    cat_row: int
    for cat_row in range(model.rowCount()):
        cat_idx: QModelIndex = model.index(cat_row, 0)
        child_row: int
        for child_row in range(model.rowCount(cat_idx)):
            child_idx: QModelIndex = model.index(child_row, 0, cat_idx)
            child_variant: Any = model.data(child_idx, Qt.ItemDataRole.UserRole + 2)
            norm_variant: str = str(child_variant) if isinstance(child_variant, str) else ""
            if model.data(child_idx, Qt.ItemDataRole.UserRole) == device_type and norm_variant == variant:
                return model.mimeData([child_idx])
            else:
                pass
    raise AssertionError(f"Missing ({device_type}, variant={variant!r}) in SchematicLibraryModel")


def _build_mime_data_for_device_mode(model: SchematicLibraryModel,
                                     device_type: DeviceType,
                                     is_branch_mode: bool) -> QMimeData:
    """
    Build QMimeData from the library model tree item matching ``device_type`` and ``is_branch_mode``.

    :param model: Schematic library model.
    :param device_type: Target device type.
    :param is_branch_mode: Whether to select the branch-mode variant.
    :return: Serialized QMimeData.
    """
    variant: str = "branch" if is_branch_mode else ""
    return _build_mime_data_for_device_variant(model=model, device_type=device_type, variant=variant)


def _make_scene_release_event(scene_pos: QPointF) -> QGraphicsSceneMouseEvent:
    """
    Create a left-button QGraphicsSceneMouseEvent at ``scene_pos`` for branch completion tests.

    :param scene_pos: Scene coordinates of the mouse release.
    :return: Configured QGraphicsSceneMouseEvent.
    """
    event: QGraphicsSceneMouseEvent = QGraphicsSceneMouseEvent(QGraphicsSceneMouseEvent.Type.GraphicsSceneMouseRelease)
    event.setScenePos(scene_pos)
    event.setButton(Qt.MouseButton.LeftButton)
    return event


def test_branch_drop_start_line_finish_on_second_bus_and_cancel_on_void() -> None:
    """
    Verify dropping a branch onto a bus starts a line, clicking void cancels it, and clicking a second bus converts it.
    """
    app: QApplication = _ensure_qapplication()
    circuit: MultiCircuit = MultiCircuit()
    bus_a: Bus = Bus(name="Bus A", Vnom=20.0)
    bus_b: Bus = Bus(name="Bus B", Vnom=20.0)
    bus_dc: Bus = Bus(name="Bus DC", Vnom=20.0, is_dc=True)
    circuit.add_bus(bus_a)
    circuit.add_bus(bus_b)
    circuit.add_bus(bus_dc)

    diagram: SchematicDiagram = SchematicDiagram(name="branch-drop-test")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=diagram)
    widget.show()
    widget._is_loading_diagram = False
    app.processEvents()

    bus_a_gr: BusGraphicItem = widget.create_bus_graphics(bus=bus_a, x=100.0, y=100.0, h=20, w=80)
    bus_b_gr: BusGraphicItem = widget.create_bus_graphics(bus=bus_b, x=300.0, y=100.0, h=20, w=80)
    bus_dc_gr: BusGraphicItem = widget.create_bus_graphics(bus=bus_dc, x=300.0, y=250.0, h=20, w=80)
    widget.add_to_scene(graphic_object=bus_a_gr)
    widget.add_to_scene(graphic_object=bus_b_gr)
    widget.add_to_scene(graphic_object=bus_dc_gr)
    app.processEvents()

    pos_a_view: QPoint = widget.editor_graphics_view.mapFromScene(bus_a_gr.sceneBoundingRect().center())
    pos_b_view: QPoint = widget.editor_graphics_view.mapFromScene(bus_b_gr.sceneBoundingRect().center())
    pos_dc_view: QPoint = widget.editor_graphics_view.mapFromScene(bus_dc_gr.sceneBoundingRect().center())
    void_view: QPoint = widget.editor_graphics_view.mapFromScene(QPointF(-400.0, -400.0))

    # 1. Drop Transformer2W onto Bus A -> starts line, then click void -> vanishes.
    tr_mime: QMimeData = _build_mime_data_for_device_mode(
        model=widget.library_model,
        device_type=DeviceType.Transformer2WDevice,
        is_branch_mode=True,
    )
    drop_tr: QDropEvent = QDropEvent(
        QPointF(pos_a_view),
        Qt.DropAction.CopyAction,
        tr_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDropEvent(drop_tr)
    assert drop_tr.isAccepted()
    assert widget.started_branch is not None

    QTest.mouseClick(widget.editor_graphics_view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, void_view)
    assert widget.started_branch is None
    assert len(circuit.transformers2w) == 0

    # 2. Drop HVDC line onto Bus A, click Bus B -> converts to HVDC line.
    hvdc_mime: QMimeData = _build_mime_data_for_device_mode(
        model=widget.library_model,
        device_type=DeviceType.HVDCLineDevice,
        is_branch_mode=True,
    )
    drop_hvdc: QDropEvent = QDropEvent(
        QPointF(pos_a_view),
        Qt.DropAction.CopyAction,
        hvdc_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDropEvent(drop_hvdc)
    assert widget.started_branch is not None

    QTest.mouseClick(widget.editor_graphics_view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pos_b_view)
    assert widget.started_branch is None
    assert len(circuit.hvdc_lines) == 1
    assert len(circuit.lines) == 0

    # 3. Drop VSC monopole (1-pole branch) onto Bus A, click Bus DC -> creates 2-terminal VSC.
    vsc_mono_mime: QMimeData = _build_mime_data_for_device_mode(
        model=widget.library_model,
        device_type=DeviceType.VscDevice,
        is_branch_mode=True,
    )
    drop_vsc_mono: QDropEvent = QDropEvent(
        QPointF(pos_a_view),
        Qt.DropAction.CopyAction,
        vsc_mono_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDropEvent(drop_vsc_mono)
    assert widget.started_branch is not None

    QTest.mouseClick(widget.editor_graphics_view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pos_dc_view)
    assert widget.started_branch is None
    assert len(circuit.vsc_devices) == 1
    assert isinstance(widget.graphics_manager.query(circuit.vsc_devices[0]), VscGraphicItem)

    # 4. Drop VSC bipolar (2-pole node) onto empty canvas -> creates 3-terminal VSC.
    vsc_bipolar_mime: QMimeData = _build_mime_data_for_device_mode(
        model=widget.library_model,
        device_type=DeviceType.VscDevice,
        is_branch_mode=False,
    )
    drop_vsc_bi: QDropEvent = QDropEvent(
        QPointF(widget.editor_graphics_view.mapFromScene(QPointF(50.0, 300.0))),
        Qt.DropAction.CopyAction,
        vsc_bipolar_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDropEvent(drop_vsc_bi)
    assert drop_vsc_bi.isAccepted()
    assert widget.started_branch is None
    assert len(circuit.vsc_devices) == 2
    assert isinstance(widget.graphics_manager.query(circuit.vsc_devices[1]), VscGraphicItem3Term)
    assert pos_a_view != pos_b_view

    # 5. Drop DC bus onto canvas -> creates a Bus with is_dc=True.
    dc_bus_mime: QMimeData = _build_mime_data_for_device_variant(
        model=widget.library_model,
        device_type=DeviceType.BusBarDevice,
        variant="dc",
    )
    drop_dc_bus: QDropEvent = QDropEvent(
        QPointF(widget.editor_graphics_view.mapFromScene(QPointF(150.0, 350.0))),
        Qt.DropAction.CopyAction,
        dc_bus_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.graphicsDropEvent(drop_dc_bus)
    assert drop_dc_bus.isAccepted()
    assert len(circuit.buses) == 4
    assert circuit.buses[-1].is_dc is True

    widget.close()


def test_schematic_palette_search_and_collapsible_sections() -> None:
    """
    Verify the searchable collapsible icon-grid palette filters categories and supports dragging items.
    """
    app: QApplication = _ensure_qapplication()
    circuit: MultiCircuit = MultiCircuit()
    diagram: SchematicDiagram = SchematicDiagram(name="palette-test")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=diagram)
    widget.show()
    app.processEvents()

    palette: SchematicPaletteWidget = widget.library_view
    assert isinstance(palette, SchematicPaletteWidget)
    sections = palette.get_sections()
    assert len(sections) == 4

    # Each section uses a wrapping IconMode QListView.
    for section in sections:
        icon_view = section.get_icon_view()
        assert icon_view.viewMode() == QListView.ViewMode.IconMode
        assert icon_view.isWrapping()
        assert section.isVisible()

    # Collapsing a section hides its icon grid.
    sections[0].get_header_button().setChecked(False)
    app.processEvents()
    assert not sections[0].get_icon_view().isVisible()

    # Searching for "VSC" hides unrelated categories and shows/expands Branches with VSC items.
    palette.get_search_edit().setText("VSC")
    app.processEvents()
    assert not sections[0].isVisible()  # Nodes
    assert sections[1].isVisible()      # Branches
    assert not sections[2].isVisible()  # Injections
    assert not sections[3].isVisible()  # Fluid injections
    branches_view = sections[1].get_icon_view()
    assert branches_view.model().rowCount(branches_view.rootIndex()) == 2

    # Dragging from the proxy model produces valid component/name MIME data.
    first_proxy_idx = branches_view.model().index(0, 0, branches_view.rootIndex())
    mime_data = branches_view.model().mimeData([first_proxy_idx])
    assert mime_data.hasFormat("component/name")

    # Clearing the search restores all sections and previous collapsed state.
    palette.get_search_edit().setText("")
    app.processEvents()
    for section in sections:
        assert section.isVisible()
    assert not sections[0].get_icon_view().isVisible()
    assert sections[1].get_icon_view().isVisible()

    widget.close()


def test_ac_dc_default_connection_creates_lcc() -> None:
    """
    Verify connecting an AC bus to a DC bus (or DC to AC) defaults to creating a 2-terminal LCC.
    """
    app: QApplication = _ensure_qapplication()
    circuit: MultiCircuit = MultiCircuit()
    bus_ac: Bus = Bus(name="AC Bus", Vnom=20.0, is_dc=False)
    bus_dc: Bus = Bus(name="DC Bus", Vnom=20.0, is_dc=True)
    circuit.add_bus(bus_ac)
    circuit.add_bus(bus_dc)

    diagram: SchematicDiagram = SchematicDiagram(name="ac-dc-default-lcc-test")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=diagram)
    widget.show()
    widget._is_loading_diagram = False
    app.processEvents()

    ac_gr: BusGraphicItem = widget.create_bus_graphics(bus=bus_ac, x=100.0, y=100.0, h=20, w=80)
    dc_gr: BusGraphicItem = widget.create_bus_graphics(bus=bus_dc, x=300.0, y=100.0, h=20, w=80)
    widget.add_to_scene(graphic_object=ac_gr)
    widget.add_to_scene(graphic_object=dc_gr)
    app.processEvents()

    ac_view: QPoint = widget.editor_graphics_view.mapFromScene(ac_gr.terminal.sceneBoundingRect().center())
    dc_view: QPoint = widget.editor_graphics_view.mapFromScene(dc_gr.terminal.sceneBoundingRect().center())

    # AC -> DC defaults to LCC.
    widget.start_connection(port=ac_gr.terminal)
    QTest.mouseClick(widget.editor_graphics_view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, dc_view)
    assert circuit.get_lcc_number() == 1
    assert len(circuit.vsc_devices) == 0

    # DC -> AC also defaults to LCC.
    widget.start_connection(port=dc_gr.terminal)
    QTest.mouseClick(widget.editor_graphics_view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, ac_view)
    assert circuit.get_lcc_number() == 2
    assert len(circuit.vsc_devices) == 0

    widget.close()
