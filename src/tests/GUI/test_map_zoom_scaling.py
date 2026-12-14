# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Exercise map zoom bursts, final graphic sizing and pending-update cleanup."""

from pathlib import Path

import pytest
from PySide6 import QtCore, QtGui, QtTest, QtWidgets

from VeraGrid.Gui.Diagrams.MapWidget.Tiles.TileProviders.mercator import MercatorTiles
from VeraGrid.Gui.Diagrams.MapWidget.Branches.map_line_container import MapLineContainer
from VeraGrid.Gui.Diagrams.MapWidget.Branches.map_line_segment import MapLineSegment
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.sequence_line_type import SequenceLineType
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Substation.substation import Substation
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType


class OfflineMapTiles(MercatorTiles):
    """Keep map geometry real without starting tile download workers."""

    __slots__ = ()

    def __init__(self, directory: str) -> None:
        """Initialize an offline Mercator tile source.

        :param directory: Isolated tile cache directory.
        :return: None.
        """
        super().__init__(tiles_dir=directory, start_workers=False)

    def copy(self) -> "OfflineMapTiles":
        """Preserve the offline behavior when the map takes ownership.

        :return: Independent source without worker threads.
        """
        return OfflineMapTiles(directory=self.tiles_dir)


class MapZoomOwner:
    """Provide a real two-substation circuit for the production map widget."""

    __slots__ = ('circuit', 'tile_sources', 'tile_index_dict', 'diagrams_tab')

    def __init__(self) -> None:
        """Build the circuit shown during navigation.

        :return: None.
        """
        self.circuit: MultiCircuit = MultiCircuit()
        self.tile_sources: list[MercatorTiles] = list()
        self.tile_index_dict: dict[str, int] = dict()
        self.diagrams_tab: MapZoomOwner = self
        first: Substation = Substation(name='North', latitude=41.0, longitude=-3.0)
        second: Substation = Substation(name='South', latitude=40.0, longitude=-3.0)
        self.circuit.add_substation(first)
        self.circuit.add_substation(second)
        first_bus: Bus = Bus(name='North 220', substation=first, Vnom=220.0)
        second_bus: Bus = Bus(name='South 220', substation=second, Vnom=220.0)
        self.circuit.add_bus(first_bus)
        self.circuit.add_bus(second_bus)
        self.circuit.add_line(Line(bus_from=first_bus, bus_to=second_bus, name='North-South'))

    def call_delete_db_element(self, caller: GridMapWidget, api_obj: Line) -> None:
        """Accept deletion propagation from the map.

        :param caller: Originating map.
        :param api_obj: Deleted line.
        :return: None.
        """
        pass

    def show_info_toast(self, message: str) -> None:
        """Accept the map's completion notification.

        :param message: Notification text.
        :return: None.
        """
        pass


def activate_map_merge_menu() -> None:
    """Activate the merge action from the open line context menu.

    :return: None.
    """
    menu: QtWidgets.QWidget = QtWidgets.QApplication.activePopupWidget()
    assert isinstance(menu, QtWidgets.QMenu)
    actions: list = [action for action in menu.actions() if 'Merge selected lines' in action.text()]
    assert len(actions) == 1
    menu.setActiveAction(actions[0])
    QtTest.QTest.keyClick(menu, QtCore.Qt.Key.Key_Return)


def decline_substation_deletion() -> None:
    """Keep the joint substation after the merge.

    :return: None.
    """
    dialog: QtWidgets.QWidget = QtWidgets.QApplication.activeModalWidget()
    assert isinstance(dialog, QtWidgets.QMessageBox)
    dialog.button(QtWidgets.QMessageBox.StandardButton.No).click()


def test_map_merge_selected_sequence_lines(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Merge two selected map lines through the context menu with their sequence template.

    :param qt_app: Application used to deliver menu and dialog events.
    :param tmp_path: Isolated tile cache directory.
    :return: None.
    """
    widget: GridMapWidget = build_map(tmp_path=tmp_path)
    try:
        first: Line = widget.circuit.lines[0]
        joint: Bus = first.bus_to
        station: Substation = Substation(name='Third', latitude=39.0, longitude=-3.0)
        widget.circuit.add_substation(station)
        last: Bus = widget.circuit.add_bus(Bus(name='Third 220', substation=station, Vnom=220.0))
        widget.diagram.set_point(station, MapLocation(latitude=station.latitude, longitude=station.longitude,
                                                       api_object=station))
        widget.add_api_substation(station, lat=station.latitude, lon=station.longitude)
        template: SequenceLineType = SequenceLineType(name='cable', Vnom=220.0, R=0.1, X=0.2)
        first.length = 10.0
        first.apply_template(obj=template, Sbase=widget.circuit.Sbase, freq=widget.circuit.fBase)
        second: Line = Line(name='South-Third', bus_from=joint, bus_to=last, length=20.0)
        second.apply_template(obj=template, Sbase=widget.circuit.Sbase, freq=widget.circuit.fBase)
        widget.circuit.add_line(second)
        widget.diagram.set_point(second, MapLocation(api_object=second))
        second_graphic: MapLineContainer = widget.add_api_line(second)
        first_graphic: MapLineContainer = widget.graphics_manager.query(first)
        first_graphic.polyline.setSelected(True)
        second_graphic.polyline.setSelected(True)
        assert len(widget.get_selected_line_segments_tuple()) == 2
        widget.show()
        qt_app.processEvents()
        click_position: QtCore.QPoint = widget.map.view.mapFromScene(
            first_graphic.polyline.path().pointAtPercent(0.5))
        assert isinstance(widget.map.view.itemAt(click_position), MapLineSegment)
        QtTest.QTest.mouseClick(widget.map.view.viewport(), QtCore.Qt.MouseButton.RightButton,
                                pos=click_position)
        assert len(widget.get_selected_line_segments_tuple()) == 2
        QtCore.QTimer.singleShot(0, activate_map_merge_menu)
        QtCore.QTimer.singleShot(100, decline_substation_deletion)
        context_event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(
            QtGui.QContextMenuEvent.Reason.Mouse, click_position,
            widget.map.view.viewport().mapToGlobal(click_position))
        QtWidgets.QApplication.sendEvent(widget.map.view.viewport(), context_event)
        assert len(widget.circuit.lines) == 1
        merged: Line = widget.circuit.lines[0]
        assert merged.template is template
        assert merged.length == pytest.approx(30.0)
        assert merged.R == pytest.approx(0.1 * 30.0 * widget.circuit.Sbase / 220.0 ** 2, abs=1e-6)
        assert {merged.bus_from, merged.bus_to} == {first.bus_from, last}
        assert any(location.lat == joint.substation.latitude and location.long == joint.substation.longitude
                   for location in merged.locations.data)
    finally:
        widget.prepare_to_delete()
        widget.close()


def build_map(tmp_path: Path) -> GridMapWidget:
    """Construct the actual map editor with substations and a branch.

    :param tmp_path: Isolated tile cache directory.
    :return: Map editor ready to receive fractional zoom updates.
    """
    owner: MapZoomOwner = MapZoomOwner()
    diagram: MapDiagram = MapDiagram(name='Navigation')
    diagram.automatic_device_scaling = True
    station: Substation
    for station in owner.circuit.substations:
        diagram.set_point(station, MapLocation(latitude=station.latitude, longitude=station.longitude,
                                               api_object=station))
    branch: Line = owner.circuit.lines[0]
    diagram.set_point(branch, MapLocation(api_object=branch))
    source: OfflineMapTiles = OfflineMapTiles(directory=str(tmp_path))
    owner.tile_sources.append(source)
    owner.tile_index_dict[source.tile_set_name] = 0
    widget: GridMapWidget = GridMapWidget(gui=owner, tile_src=source, start_level=6, longitude=-3.0,
                                          latitude=40.5, name='Navigation', diagram=diagram)
    widget.resize(900, 650)
    return widget


def test_zoom_burst_keeps_transform_immediate_and_applies_final_sizes(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Coalesce a trackpad gesture while preserving final network geometry.

    :param qt_app: Shared application delivering the timer event.
    :param tmp_path: Isolated tile cache directory.
    :return: None.
    """
    widget: GridMapWidget = build_map(tmp_path=tmp_path)
    updates: QtTest.QSignalSpy = QtTest.QSignalSpy(widget._device_size_timer.timeout)
    initial_scale: float = widget.map.view.schema_zoom
    initial_width: float = widget._last_branch_width
    try:
        # A burst of high-resolution wheel steps must not synchronously walk
        # the full network for every intermediate scale.
        step: int
        for step in range(20):
            assert widget.map.apply_fractional_zoom_steps(steps=0.025)
        assert widget.map.view.schema_zoom > initial_scale
        assert widget._last_branch_width == initial_width
        assert updates.count() == 0
        QtTest.QTest.qWait(180)
        assert updates.count() == 1
        assert widget._last_branch_width == pytest.approx(widget.get_branch_width())
        assert widget._last_arrow_width == pytest.approx(widget.get_arrow_scale())
        assert widget._last_substation_width == pytest.approx(widget.get_substation_scale())
        # Test the drawn branch, not just the cached size values.
        branch: Line = widget.circuit.lines[0]
        graphic: MapLineContainer = widget.graphics_manager.get_device_type_dict(DeviceType.LineDevice)[branch.idtag]
        segment: MapLineSegment = graphic.segments_list[0]
        assert segment.get_width() == pytest.approx(widget.get_branch_width())
        assert segment.get_arrow_size() == pytest.approx(widget.get_arrow_scale())
    finally:
        widget.prepare_to_delete()
        widget.close()


def test_manual_scaling_supersedes_a_pending_zoom_update(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Apply manual settings immediately without a stale automatic callback.

    :param qt_app: Shared application delivering timer events.
    :param tmp_path: Isolated tile cache directory.
    :return: None.
    """
    widget: GridMapWidget = build_map(tmp_path=tmp_path)
    updates: QtTest.QSignalSpy = QtTest.QSignalSpy(widget._device_size_timer.timeout)
    try:
        assert widget.map.apply_fractional_zoom_steps(steps=0.1)
        widget.diagram.min_branch_width = 4.0
        widget.set_automatic_device_scaling(enabled=False)
        assert widget._last_branch_width == 4.0
        # With the setting disabled, further zoom gestures must retain manual
        # sizes without scheduling any network-wide automatic size update.
        initial_scale: float = widget.map.view.schema_zoom
        step: int
        for step in range(20):
            assert widget.map.apply_fractional_zoom_steps(steps=0.025)
        assert widget.map.view.schema_zoom > initial_scale
        assert not widget._device_size_timer.isActive()
        QtTest.QTest.qWait(180)
        assert updates.count() == 0
        assert widget._last_branch_width == 4.0
    finally:
        widget.prepare_to_delete()
        widget.close()


def test_clearing_map_cancels_pending_graphic_updates(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Do not resize a discarded scene after a zoom and project replacement.

    :param qt_app: Shared application delivering timer events.
    :param tmp_path: Isolated tile cache directory.
    :return: None.
    """
    widget: GridMapWidget = build_map(tmp_path=tmp_path)
    updates: QtTest.QSignalSpy = QtTest.QSignalSpy(widget._device_size_timer.timeout)
    try:
        assert widget.map.apply_fractional_zoom_steps(steps=0.1)
        widget.clear()
        QtTest.QTest.qWait(180)
        assert updates.count() == 0
        assert widget.diagram_scene.items() == list()
    finally:
        widget.prepare_to_delete()
        widget.close()
