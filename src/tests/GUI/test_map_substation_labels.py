# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from pathlib import Path

from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from VeraGrid.Gui.Diagrams.MapWidget.Substation.substation_graphic_item import SubstationGraphicItem
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget
from VeraGrid.Gui.Diagrams.MapWidget.map_widget import MapView
from VeraGrid.Gui.Diagrams.graphics_manager import GraphicsManager
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import DeviceType


class MapLabelEditor:
    """Provide the map operations used by the substation graphic."""

    __slots__ = ('diagram', 'graphics_manager', 'map', 'scene', 'substation_names_action')

    def __init__(self, diagram: MapDiagram, map_widget: 'MapLabelViewport') -> None:
        """Attach a diagram and a viewport to the fixture.

        :param diagram: Diagram being edited.
        :param map_widget: Map viewport owner.
        :return: None.
        """
        self.diagram: MapDiagram = diagram
        self.graphics_manager: GraphicsManager = GraphicsManager()
        self.map: MapLabelViewport = map_widget
        self.scene: QtWidgets.QGraphicsScene = map_widget.view.scene()
        self.substation_names_action: QtGui.QAction = QtGui.QAction(map_widget.view)
        self.substation_names_action.setCheckable(True)

    def add_to_scene(self, graphic_object: QtWidgets.QGraphicsItem) -> None:
        """Add the graphic to the map scene.

        :param graphic_object: Graphic to display.
        :return: None.
        """
        self.scene.addItem(graphic_object)

    def get_substation_scale(self) -> float:
        """Provide the map's substation size for the test fixture.

        :return: Substation size in scene units.
        """
        return self.diagram.min_bus_width

    def to_x_y(self, lat: float, lon: float) -> tuple[float, float]:
        """Map geographic coordinates to the test scene.

        :param lat: Latitude.
        :param lon: Longitude.
        :return: Scene coordinates.
        """
        return lon, lat

    def to_lat_lon(self, x: float, y: float) -> tuple[float, float]:
        """Map scene coordinates back to the test geography.

        :param x: Scene x coordinate.
        :param y: Scene y coordinate.
        :return: Latitude and longitude.
        """
        return y, x

    def update_diagram_element(self, device: Substation, latitude: float, longitude: float,
                               graphic_object: SubstationGraphicItem) -> None:
        """Use the production map update path.

        :param device: Substation device.
        :param latitude: Latitude.
        :param longitude: Longitude.
        :param graphic_object: Substation graphic.
        :return: None.
        """
        GridMapWidget.update_diagram_element(self, device=device, latitude=latitude,
                                             longitude=longitude, graphic_object=graphic_object)

    def update_label_drwaing_status(self, device: Substation, draw_labels: bool) -> None:
        """Persist label visibility.

        :param device: Substation device.
        :param draw_labels: Whether names should be drawn.
        :return: None.
        """
        location: MapLocation | None = self.diagram.query_point(device)
        if isinstance(location, MapLocation):
            location.draw_labels = draw_labels
        else:
            pass


class MapLabelViewport:
    """Expose the view through the same path as a map widget."""

    __slots__ = ('view', 'block_movement', 'pan_moves')

    def __init__(self) -> None:
        """Initialize the map event fixture.

        :return: None.
        """
        self.view: MapView | None = None
        self.block_movement: bool = False
        self.pan_moves: int = 0

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:
        """Accept a map press.

        :param event: Mouse press.
        :return: None.
        """
        pass

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:
        """Accept a map release.

        :param event: Mouse release.
        :return: None.
        """
        pass

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:
        """Count map panning attempts.

        :param event: Mouse movement.
        :return: None.
        """
        self.pan_moves += 1

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:
        """Accept viewport resizing.

        :param event: Resize event.
        :return: None.
        """
        pass


def test_map_substation_label_drag_and_round_trip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Keep a dragged label attached to its substation across movement and save/load.

    :param qt_app: Application used to deliver mouse events.
    :param tmp_path: Directory for the project round trip.
    :return: None.
    """
    substation: Substation = Substation(name='North', latitude=100, longitude=100)
    diagram: MapDiagram = MapDiagram(name='map')
    diagram.set_point(substation, MapLocation(latitude=100, longitude=100, api_object=substation))
    scene: QtWidgets.QGraphicsScene = QtWidgets.QGraphicsScene()
    map_widget: MapLabelViewport = MapLabelViewport()
    view: MapView = MapView(scene, map_widget)
    map_widget.view = view
    view.resize(600, 400)
    view.setSceneRect(0, 0, 300, 200)
    editor: MapLabelEditor = MapLabelEditor(diagram, map_widget)
    graphic: SubstationGraphicItem = SubstationGraphicItem(editor, substation, lat=100, lon=100, size=20)
    scene.addItem(graphic)
    editor.graphics_manager.add_device(substation, graphic)
    view.show()
    qt_app.processEvents()
    assert graphic.label.toPlainText() == 'North'
    assert not graphic.label.isVisible()
    GridMapWidget.set_substation_names_visible(editor, True)
    assert graphic.label.isVisible() and diagram.show_substation_names
    start: QtCore.QPoint = view.mapFromScene(graphic.label.mapToScene(QtCore.QPointF(5, 5)))
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), start + QtCore.QPoint(35, 20))
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start + QtCore.QPoint(35, 20))
    location: MapLocation = diagram.query_point(substation)
    assert abs(location.label_offset_x) > 1 and abs(location.label_offset_y) > 1
    assert map_widget.pan_moves == 0
    # Labels remain draggable and readable when the view zoom changes.
    view.scale(2.0, 2.0)
    qt_app.processEvents()
    zoom_start: QtCore.QPoint = view.mapFromScene(graphic.label.scenePos()) + QtCore.QPoint(5, 5)
    previous_offset: QtCore.QPointF = graphic.label.get_offset()
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=zoom_start)
    QtTest.QTest.mouseMove(view.viewport(), zoom_start + QtCore.QPoint(20, 10))
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton,
                              pos=zoom_start + QtCore.QPoint(20, 10))
    assert graphic.label.get_offset() != previous_offset
    assert map_widget.pan_moves == 0
    offset: QtCore.QPointF = graphic.label.get_offset()
    graphic.refresh_from_top_left(130, 140)
    assert graphic.label.get_offset() == offset
    assert diagram.query_point(substation) is location
    assert location.copy().label_offset_x == offset.x()
    GridMapWidget.set_substation_names_visible(editor, False)
    assert not graphic.label.isVisible() and not diagram.show_substation_names
    GridMapWidget.set_substation_names_visible(editor, True)
    assert graphic.label.isVisible() and diagram.show_substation_names
    graphic.move_to(lat=160, lon=170)
    assert graphic.label.get_offset() == offset
    restored: MapDiagram = MapDiagram()
    restored.parse_data(diagram.get_data_dict(), {DeviceType.SubstationDevice.value: {substation.idtag: substation}},
                        Logger())
    restored_editor: MapLabelEditor = MapLabelEditor(restored, map_widget)
    restored_graphic: SubstationGraphicItem = GridMapWidget.add_api_substation(restored_editor, substation,
                                                                              lat=150, lon=140)
    assert restored_graphic.label.get_offset() == offset
    assert restored_graphic.label.isVisible() and restored.show_substation_names
    # The same offset must survive an actual project file round trip.
    grid: MultiCircuit = MultiCircuit()
    grid.add_substation(substation)
    grid.add_diagram(diagram)
    output: Path = tmp_path / 'map-label.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    loaded_location: MapLocation = loaded.diagrams[0].query_point(loaded.substations[0])
    assert loaded_location.label_offset_x == offset.x()
    assert loaded_location.label_offset_y == offset.y()
    assert loaded.diagrams[0].show_substation_names
    assert diagram.copy().show_substation_names
    # A hidden setting must also survive saving and reopening the map.
    GridMapWidget.set_substation_names_visible(editor, False)
    hidden_output: Path = tmp_path / 'map-label-hidden.veragrid'
    assert not FileSave(circuit=grid, file_name=str(hidden_output)).save().has_errors()
    hidden_grid: MultiCircuit = FileOpen(str(hidden_output)).open()
    assert not hidden_grid.diagrams[0].show_substation_names
    hidden_location: MapLocation = hidden_grid.diagrams[0].query_point(hidden_grid.substations[0])
    assert hidden_location.label_offset_x == offset.x() and hidden_location.label_offset_y == offset.y()
    legacy_data: dict = diagram.get_data_dict()
    legacy_data.pop('show_substation_names')
    legacy: MapDiagram = MapDiagram()
    legacy.parse_data(legacy_data, {DeviceType.SubstationDevice.value: {substation.idtag: substation}}, Logger())
    assert not legacy.show_substation_names
    view.close()
