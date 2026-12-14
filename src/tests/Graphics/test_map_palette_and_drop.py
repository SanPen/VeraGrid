# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
import sys
from pathlib import Path
from typing import Any, List

from PySide6.QtCore import QMimeData, QModelIndex, QPoint, QPointF, Qt, QTimer
from PySide6.QtGui import QDragMoveEvent, QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog

from VeraGrid.Gui.Diagrams.MapWidget.Substation.substation_graphic_item import SubstationGraphicItem
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.TileProviders.mercator import MercatorTiles
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import (
    GridMapWidget,
    MapLibraryModel,
)
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_palette import SchematicPaletteWidget
from VeraGrid.Gui.Icons import icons_rc
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType


class _MapGuiStub:
    """
    Minimal GUI stub required to instantiate ``GridMapWidget`` in tests.
    """

    __slots__ = ("circuit", "tile_sources", "tile_index_dict", "diagrams_tab", "__weakref__")

    def __init__(self, circuit: MultiCircuit, tile_src: Tiles) -> None:
        """
        Store the active circuit and tile source.

        :param circuit: Circuit under test.
        :param tile_src: Tile source stub.
        :return: None.
        """
        self.circuit: MultiCircuit = circuit
        self.tile_sources: List[Any] = [tile_src]
        self.tile_index_dict: dict[str, int] = {tile_src.tile_set_name: 0}
        self.diagrams_tab: _MapGuiStub = self

    def show_warning_toast(self, msg: str) -> None:
        """
        Ignore warning toast messages in tests.

        :param msg: Warning message.
        :return: None.
        """
        return None


class _TilesStub(MercatorTiles):
    """
    Offline tile source stub that avoids network requests during map widget tests.
    """

    def __init__(self, tiles_dir: str) -> None:
        """
        Initialize an offline tile stub.

        :param tiles_dir: Temporary directory for tile cache.
        :return: None.
        """
        super().__init__(
            tiles_dir=tiles_dir,
            min_zoom=0,
            max_zoom=6,
            start_workers=False,
        )

    def copy(self) -> "_TilesStub":
        """
        Return an offline copy without starting network worker threads.

        :return: Offline _TilesStub copy.
        """
        return _TilesStub(tiles_dir=self.tiles_dir)

    def GetTile(self, x: int, y: int) -> Any:
        """
        Return the pending placeholder pixmap without fetching remote tiles.

        :param x: Tile X index.
        :param y: Tile Y index.
        :return: Placeholder QPixmap.
        """
        return self.pending_tile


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


def _build_map_mime_data(model: MapLibraryModel, device_type: DeviceType) -> QMimeData:
    """
    Build QMimeData from the map library tree item matching ``device_type``.

    :param model: Map library model.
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
    raise AssertionError(f"Missing {device_type} in MapLibraryModel")


def _accept_active_modal_dialog() -> None:
    """
    Accept the currently active modal QDialog if one is open.

    :return: None.
    """
    dlg = QApplication.activeModalWidget()
    if isinstance(dlg, QDialog):
        dlg.accept()
    else:
        pass


def test_map_library_model_and_palette_structure(tmp_path: Path) -> None:
    """
    Verify MapLibraryModel tree structure, drag flags, retranslate, and GridMapWidget palette.
    """
    app: QApplication = _ensure_qapplication()
    assert icons_rc is not None

    circuit: MultiCircuit = MultiCircuit()
    diagram: MapDiagram = MapDiagram(name="map-palette-test")
    tile_src: _TilesStub = _TilesStub(tiles_dir=str(tmp_path))
    widget: GridMapWidget = GridMapWidget(
        gui=_MapGuiStub(circuit=circuit, tile_src=tile_src),
        tile_src=tile_src,
        start_level=5,
        longitude=0.0,
        latitude=0.0,
        name="map-palette-test",
        diagram=diagram,
    )
    widget.show()
    app.processEvents()

    assert isinstance(widget.library_view, SchematicPaletteWidget)
    sections = widget.library_view.get_sections()
    assert len(sections) == 3

    model: MapLibraryModel = widget.library_model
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
            found_types.append(child_item.data(Qt.ItemDataRole.UserRole))

    assert category_names == ["Nodes", "Branches", "Injections"]
    assert DeviceType.SubstationDevice in found_types
    assert DeviceType.LineDevice in found_types
    assert DeviceType.LoadDevice in found_types

    # Search filtering narrows visible sections.
    widget.library_view.get_search_edit().setText("Line")
    app.processEvents()
    assert not sections[0].isVisible()
    assert sections[1].isVisible()
    assert not sections[2].isVisible()

    model.retranslate()
    widget.library_view.retranslate()
    widget.close()


def test_map_line_drop_start_cancel_on_void_and_complete_on_second_substation(tmp_path: Path) -> None:
    """
    Verify dropping a line onto a map substation starts line drawing, void click cancels, and second substation click creates the line.
    """
    app: QApplication = _ensure_qapplication()
    circuit: MultiCircuit = MultiCircuit()
    se1: Substation = Substation(name="SE 1", latitude=41.0, longitude=2.0)
    se2: Substation = Substation(name="SE 2", latitude=41.5, longitude=2.5)
    b1: Bus = Bus(name="B1", Vnom=20.0, substation=se1)
    b2: Bus = Bus(name="B2", Vnom=20.0, substation=se2)
    circuit.add_substation(se1)
    circuit.add_substation(se2)
    circuit.add_bus(b1)
    circuit.add_bus(b2)

    diagram: MapDiagram = MapDiagram(name="map-line-drop-test")
    tile_src: _TilesStub = _TilesStub(tiles_dir=str(tmp_path))
    widget: GridMapWidget = GridMapWidget(
        gui=_MapGuiStub(circuit=circuit, tile_src=tile_src),
        tile_src=tile_src,
        start_level=5,
        longitude=2.25,
        latitude=41.25,
        name="map-line-drop-test",
        diagram=diagram,
    )
    widget.show()
    app.processEvents()

    x1, y1 = widget.to_x_y(lat=se1.latitude, lon=se1.longitude)
    x2, y2 = widget.to_x_y(lat=se2.latitude, lon=se2.longitude)
    se1_gr: SubstationGraphicItem = widget.add_api_substation(api_object=se1, lat=se1.latitude, lon=se1.longitude)
    se2_gr: SubstationGraphicItem = widget.add_api_substation(api_object=se2, lat=se2.latitude, lon=se2.longitude)
    se1_gr.setPos(x1, y1)
    se2_gr.setPos(x2, y2)
    app.processEvents()

    se1_view: QPoint = widget.map.view.mapFromScene(se1_gr.sceneBoundingRect().center())
    se2_view: QPoint = widget.map.view.mapFromScene(se2_gr.sceneBoundingRect().center())
    void_view: QPoint = QPoint(5, 5)

    line_mime: QMimeData = _build_map_mime_data(model=widget.library_model, device_type=DeviceType.LineDevice)

    # Dragging Line over empty map space is rejected; over SE 1 is accepted.
    empty_move: QDragMoveEvent = QDragMoveEvent(
        void_view,
        Qt.DropAction.CopyAction,
        line_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    assert not widget.handle_library_drag_move(empty_move)

    se1_move: QDragMoveEvent = QDragMoveEvent(
        se1_view,
        Qt.DropAction.CopyAction,
        line_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    assert widget.handle_library_drag_move(se1_move)

    # Drop Line onto SE 1 -> starts preview line; click void -> cancels.
    drop_se1: QDropEvent = QDropEvent(
        QPointF(se1_view),
        Qt.DropAction.CopyAction,
        line_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.dropEvent(drop_se1)
    assert drop_se1.isAccepted()
    assert widget.has_pending_map_branch()

    QTest.mouseClick(widget.map.view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, void_view)
    assert not widget.has_pending_map_branch()
    assert len(circuit.lines) == 0

    # Drop Line onto SE 1, then click SE 2 -> opens NewMapLineDialogue and creates the line.
    drop_se1_again: QDropEvent = QDropEvent(
        QPointF(se1_view),
        Qt.DropAction.CopyAction,
        line_mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    widget.dropEvent(drop_se1_again)
    assert widget.has_pending_map_branch()

    QTimer.singleShot(50, _accept_active_modal_dialog)
    QTest.mouseClick(widget.map.view.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, se2_view)
    assert not widget.has_pending_map_branch()
    assert len(circuit.lines) == 1

    widget.close()
