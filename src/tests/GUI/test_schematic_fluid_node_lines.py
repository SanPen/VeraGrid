# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
from copy import deepcopy
import faulthandler
import multiprocessing
import xml.etree.ElementTree as ET
import numpy as np
from VeraGridEngine.Devices.Diagrams.palettes import Colormaps

from PySide6 import QtCore
from PySide6 import QtGui
from PySide6 import QtTest
from PySide6 import QtWidgets

from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics import LineGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics_template import LineGraphicTemplateItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Fluid.fluid_node_graphics import FluidNodeGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Substation.bus_graphics import BusGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget, generate_grid_diagram
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_auto_layout import calculate_schematic_layout
from VeraGrid.Gui.Diagrams.SchematicWidget.grouping_dialog import GroupingDistanceDialog
from VeraGrid.Gui.Diagrams.SchematicWidget.virtual_node_graphics import VirtualNodeGraphic
from VeraGrid.Gui.Diagrams.SchematicWidget.Injections.shunt_graphics import ShuntGraphicItem
from VeraGrid.Gui.Diagrams.graphics_manager import ALL_GRAPHICS
from VeraGrid.Gui.Icons import icons_rc
from VeraGridEngine.Devices.Branches.line import Line
from VeraGridEngine.Devices.Branches.switch import Switch
from VeraGridEngine.Devices.Branches.transformer3w import Transformer3W
from VeraGridEngine.Devices.Branches.transformerNw import TransformerNW
from VeraGridEngine.Devices.Branches.vsc import VSC
from VeraGridEngine.Devices.Branches.lcc import LCC
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.transformer3w_graphics import Transformer3WGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.transformerNw_graphics import TransformerNWGraphicItem
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.vsc_graphics_3term import VscGraphicItem3Term
from VeraGridEngine.Devices.Fluid.fluid_node import FluidNode
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Substation.bus import Bus
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.coordination_pair import ProtectionCoordinationPair
from VeraGridEngine.Devices.Injections.load import Load
from VeraGridEngine.Devices.Injections.shunt import Shunt
from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.diagram_virtual_node import DiagramVirtualNode
from VeraGridEngine.Devices.Diagrams.graphic_location import GraphicLocation
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.IO.file_open import FileOpen
from VeraGridEngine.IO.file_save import FileSave
from VeraGridEngine.Simulations.PowerFlow.power_flow_ts_driver import PowerFlowTimeSeriesDriver
from VeraGridEngine.enumerations import SchematicAutoRouteStyle, DeviceType
from VeraGrid.Gui.DeviceEditors.RelayDeviceEditor.relay_device_editor import RelayDeviceEditor
from VeraGrid.Gui.DeviceEditors.FuseDeviceEditor.fuse_device_editor import FuseDeviceEditor
from VeraGrid.Gui.DeviceEditors.TemplateDeviceEditor.template_device_editor import TemplateDeviceEditor
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Gui.Diagrams.diagrams_tab import DiagramsTabWidget
from VeraGrid.Gui.general_dialogues import DeleteDialogue, InputNumberDialogue, NewConnectedDeviceDialogue
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.Devices.Aggregation.zone import Zone
from VeraGridEngine.Devices.Substation.substation import Substation


def test_center_selected_bus_includes_attached_load(qt_app: QtWidgets.QApplication) -> None:
    """Fit a selected bus and its displaced load within the schematic viewport.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name='bus'))
    load: Load = grid.add_load(bus=bus)
    diagram: SchematicDiagram = SchematicDiagram(name='selected bus')
    diagram.update_graphic_location(api_object=bus, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=load, x=100, y=300)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    bus_graphic: BusGraphicItem = widget.graphics_manager.query(bus)
    load_graphic: QtWidgets.QGraphicsItem = widget.graphics_manager.query(load)
    load_graphic.setPos(-300, -250)
    bus_graphic.setSelected(True)
    widget.center_view()
    qt_app.processEvents()
    visible: QtCore.QRectF = widget.editor_graphics_view.mapToScene(
        widget.editor_graphics_view.viewport().rect()).boundingRect()
    assert visible.contains(load_graphic.sceneBoundingRect())
    assert visible.contains(bus_graphic.sceneBoundingRect())
    widget.close()


def test_diagram_keyboard_shortcuts(qt_app: QtWidgets.QApplication) -> None:
    """Check selection and zoom shortcuts on a visible schematic.

    :param qt_app: Qt application used to deliver keyboard events.
    :return: None.
    """
    # Place two buses apart so selection must include the whole scene.
    grid: MultiCircuit = MultiCircuit()
    first: Bus = grid.add_bus(Bus(name="first", Vnom=20.0))
    second: Bus = grid.add_bus(Bus(name="second", Vnom=20.0))
    diagram: SchematicDiagram = SchematicDiagram(name="shortcuts")
    diagram.update_graphic_location(api_object=first, x=0, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=second, x=3000, y=0, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    widget.editor_graphics_view.setFocus()
    qt_app.processEvents()

    # Exercise actual key delivery, including selection outside the viewport.
    QtTest.QTest.keyClick(widget.editor_graphics_view, QtCore.Qt.Key.Key_A, QtCore.Qt.KeyboardModifier.ControlModifier)
    assert widget.graphics_manager.query(first).isSelected()
    assert widget.graphics_manager.query(second).isSelected()
    scale: float = widget.editor_graphics_view.transform().m11()
    QtTest.QTest.keyClick(widget.editor_graphics_view, QtCore.Qt.Key.Key_Plus, QtCore.Qt.KeyboardModifier.ControlModifier)
    assert widget.editor_graphics_view.transform().m11() > scale
    widget.diagram_scene.clearSelection()
    second_graphic: BusGraphicItem = widget.graphics_manager.query(second)
    position: QtCore.QPointF = second_graphic.pos()
    QtTest.QTest.keyClick(widget.editor_graphics_view, QtCore.Qt.Key.Key_Plus,
                          QtCore.Qt.KeyboardModifier.ControlModifier | QtCore.Qt.KeyboardModifier.ShiftModifier)
    assert second_graphic.pos() != position
    widget.close()


def test_grouped_overview_does_not_create_hidden_bus_graphics(qt_app: QtWidgets.QApplication) -> None:
    """Draw a grouped overview directly from the reduced graph.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    first: Bus = grid.add_bus(Bus(name='first'))
    second: Bus = grid.add_bus(Bus(name='second'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    branch: Line = grid.add_line(Line(bus_from=first, bus_to=outside))
    diagram: SchematicDiagram = SchematicDiagram(name='overview')
    for index, bus in enumerate((first, second, outside)):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=branch)
    group: DiagramGroup = DiagramGroup(name='group', bus_ids=[first.idtag, second.idtag], x=200, y=100)
    assert diagram.add_group(group)
    diagram.grouped_overview = True
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    assert widget.graphics_manager.query(first) is None
    assert widget.graphics_manager.query(second) is None
    assert widget.graphics_manager.query(outside) is not None
    assert len(widget._overview_connections) == 1
    # Expanding the group creates its member graphics in this same widget.
    widget._group_graphics[group.idtag].setPos(group.x + 50, group.y)
    widget.expand_diagram_group(group, remove=True)
    assert widget.graphics_manager.query(first) is not None
    assert widget.graphics_manager.query(second) is not None
    assert diagram.query_point(first).x == 50
    assert widget.graphics_manager.query(branch) is not None
    assert len(widget._overview_connections) == 0
    widget.close()


def test_grouped_connections_attach_to_bus_terminal(qt_app: QtWidgets.QApplication) -> None:
    """Attach parallel overview lines to a rotated bus bar in either direction.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    grouped: Bus = grid.add_bus(Bus(name='grouped'))
    visible: Bus = grid.add_bus(Bus(name='visible'))
    branches: list[Line] = [grid.add_line(Line(bus_from=grouped, bus_to=visible)),
                            grid.add_line(Line(bus_from=visible, bus_to=grouped))]
    diagram: SchematicDiagram = SchematicDiagram(name='terminal')
    diagram.update_graphic_location(api_object=grouped, x=0, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=visible, x=400, y=200, w=180, h=40, r=90)
    for branch in branches:
        diagram.update_graphic_location(api_object=branch)
    group: DiagramGroup = DiagramGroup(name='group', bus_ids=[grouped.idtag], x=90, y=20)
    assert diagram.add_group(group)
    diagram.grouped_overview = True
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    bus_graphic: BusGraphicItem = widget.graphics_manager.query(visible)
    assert isinstance(bus_graphic, BusGraphicItem)
    assert len(widget._overview_connections) == 2
    for source, target, line, _ in widget._overview_connections:
        endpoint: QtCore.QPointF = line.line().p1() if source is bus_graphic else line.line().p2()
        assert source is bus_graphic or target is bus_graphic
        local: QtCore.QPointF = bus_graphic.terminal.mapFromScene(endpoint)
        assert bus_graphic.terminal.rect().contains(local)
        assert abs(local.y() - bus_graphic.terminal.rect().center().y()) < 1e-7
    widget.close()


def test_grouped_overview_nested_expansion_and_copy(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Expand one group without drawing members of another collapsed group.

    :param qt_app: Application used to initialize Qt graphics.
    :param tmp_path: Directory used for the project round trip.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    internal: Line = grid.add_line(Line(bus_from=buses[0], bus_to=buses[1]))
    boundary: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[2]))
    diagram: SchematicDiagram = SchematicDiagram(name='nested overview')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    for branch in (internal, boundary):
        diagram.update_graphic_location(api_object=branch)
    child: DiagramGroup = DiagramGroup(name='child', bus_ids=[buses[0].idtag], x=90, y=120)
    parent: DiagramGroup = DiagramGroup(name='parent', bus_ids=[buses[1].idtag], x=200, y=120,
                                        child_group_ids=[child.idtag])
    other: DiagramGroup = DiagramGroup(name='other', bus_ids=[buses[2].idtag, buses[3].idtag], x=800, y=120)
    assert diagram.add_group(child) and diagram.add_group(parent) and diagram.add_group(other)
    diagram.grouped_overview = True
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    assert child.idtag not in widget._group_graphics
    # A separate schematic includes the group's internal topology without opening the group.
    copied: SchematicDiagram = widget.create_schematic_from_group(parent)
    assert copied.query_point(buses[1]) is not None
    assert copied.query_point(buses[0]) is not None
    assert copied.query_point(internal) is not None
    assert parent.collapsed
    widget.expand_diagram_group(parent, remove=True)
    assert widget.graphics_manager.query(buses[1]) is not None
    assert widget.graphics_manager.query(buses[2]) is None
    assert widget._group_graphics[child.idtag].isVisible()
    assert len(widget._overview_connections) == 1
    assert widget.graphics_manager.query(internal).isVisible()
    # Reopening preserves the remaining grouped overview and does not materialize its buses.
    output: Path = tmp_path / 'grouped-overview.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    restored: SchematicDiagram = loaded.diagrams[0]
    restored_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=restored)
    assert restored.grouped_overview
    assert restored_widget.graphics_manager.query(loaded.buses[2]) is None
    assert len(restored_widget._overview_connections) == 2
    restored_widget.close()
    widget.close()


def test_grouped_overview_expands_three_terminal_converter(qt_app: QtWidgets.QApplication) -> None:
    """Reconnect all converter terminals after the DC group is expanded.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    positive: Bus = grid.add_bus(Bus(name='positive', is_dc=True))
    negative: Bus = grid.add_bus(Bus(name='negative', is_dc=True))
    ac: Bus = grid.add_bus(Bus(name='ac'))
    converter: VSC = VSC(bus_from=positive, bus_to=ac, bus_dc_n=negative)
    grid.add_vsc(converter)
    diagram: SchematicDiagram = SchematicDiagram(name='converter overview')
    for index, bus in enumerate((positive, negative, ac)):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=converter, x=300, y=300, w=80, h=80)
    group: DiagramGroup = DiagramGroup(name='dc', bus_ids=[positive.idtag, negative.idtag], x=200, y=100)
    assert diagram.add_group(group)
    diagram.grouped_overview = True
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic: VscGraphicItem3Term = widget.graphics_manager.query(converter)
    assert isinstance(graphic, VscGraphicItem3Term)
    assert len(widget._overview_connections) == 2
    assert widget._overview_connections[0][2].line() != widget._overview_connections[1][2].line()
    widget.expand_diagram_group(group, remove=True)
    graphic = widget.graphics_manager.query(converter)
    assert graphic.conn_line_ac is not None
    assert graphic.conn_line_dc_p is not None
    assert graphic.conn_line_dc_n is not None
    widget.close()


def test_lcc_schematic_round_trip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Draw an LCC with three terminals and reopen its native schematic.

    :param qt_app: Qt application for graphics.
    :param tmp_path: Temporary project directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    positive: Bus = grid.add_bus(Bus(name="positive", is_dc=True))
    negative: Bus = grid.add_bus(Bus(name="negative", is_dc=True))
    ac: Bus = grid.add_bus(Bus(name="AC"))
    converter: LCC = LCC(bus_from=positive, bus_to=ac, bus_dc_n=negative)
    grid.add_lcc(converter)
    generated: SchematicDiagram = generate_grid_diagram(grid)
    assert generated.query_point(converter) is not None
    diagram: SchematicDiagram = SchematicDiagram(name="LCC")
    for index, bus in enumerate((positive, negative, ac)):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=converter, x=300, y=300, w=80, h=80)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    qt_app.processEvents()
    graphic: VscGraphicItem3Term = widget.graphics_manager.query(converter)
    assert isinstance(graphic, VscGraphicItem3Term)
    assert graphic.conn_line_ac is not None and graphic.conn_line_dc_p is not None and graphic.conn_line_dc_n is not None
    output: Path = tmp_path / "lcc-schematic.veragrid"
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    reopened: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=loaded.diagrams[0])
    qt_app.processEvents()
    loaded_graphic = reopened.graphics_manager.query(loaded.lcc_devices[0])
    assert isinstance(loaded_graphic, VscGraphicItem3Term)
    assert loaded_graphic.conn_line_ac is not None and loaded_graphic.conn_line_dc_p is not None
    assert loaded_graphic.conn_line_dc_n is not None
    reopened.convert_converter_technology(loaded.lcc_devices[0], loaded_graphic)
    assert not loaded.lcc_devices and len(loaded.vsc_devices) == 1
    converted: VSC = loaded.vsc_devices[0]
    converted_graphic = reopened.graphics_manager.query(converted)
    assert isinstance(converted_graphic, VscGraphicItem3Term)
    assert converted_graphic.conn_line_ac is not None and converted_graphic.conn_line_dc_p is not None
    assert converted_graphic.conn_line_dc_n is not None
    assert converted.bus_from.name == "positive" and converted.bus_dc_n.name == "negative"
    reopened.convert_converter_technology(converted, converted_graphic)
    assert not loaded.vsc_devices and len(loaded.lcc_devices) == 1
    assert loaded.lcc_devices[0].bus_to.name == "AC"
    reopened.close()
    widget.close()


def test_lcc_converter_context_conversions(qt_app: QtWidgets.QApplication) -> None:
    """Convert a line to LCC, then between LCC and VSC with terminals preserved.

    :param qt_app: Qt application for graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    positive: Bus = grid.add_bus(Bus(name="DC+", is_dc=True))
    ac: Bus = grid.add_bus(Bus(name="AC"))
    line: Line = Line(bus_from=positive, bus_to=ac, name="Converter", rate=200.0)
    grid.add_line(line)
    diagram: SchematicDiagram = SchematicDiagram(name="Convert")
    diagram.update_graphic_location(api_object=positive, x=0, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=ac, x=400, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=line, x=0, y=0, w=0, h=0)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    qt_app.processEvents()
    line_graphic: LineGraphicItem = widget.graphics_manager.query(line)
    assert isinstance(line_graphic, LineGraphicItem)
    widget.convert_line_to_lcc(line, line_graphic)
    assert not grid.lines and len(grid.lcc_devices) == 1
    lcc: LCC = grid.lcc_devices[0]
    assert lcc.bus_from is positive and lcc.bus_to is ac and lcc.rate == 200.0
    graphic = widget.graphics_manager.query(lcc)
    assert graphic is not None
    widget.convert_converter_technology(lcc, graphic)
    assert not grid.lcc_devices and len(grid.vsc_devices) == 1
    vsc: VSC = grid.vsc_devices[0]
    assert vsc.bus_from is positive and vsc.bus_to is ac and vsc.rate == 200.0
    graphic = widget.graphics_manager.query(vsc)
    assert graphic is not None
    widget.convert_converter_technology(vsc, graphic)
    assert not grid.vsc_devices and len(grid.lcc_devices) == 1
    assert grid.lcc_devices[0].bus_from is positive and grid.lcc_devices[0].bus_to is ac
    assert diagram.query_point(grid.lcc_devices[0]) is not None
    widget.close()


def accept_lcc_database_dialog() -> None:
    """Select DC and AC buses in the open converter creation dialog.

    :return: None.
    """
    dialog = QtWidgets.QApplication.activeModalWidget()
    assert isinstance(dialog, NewConnectedDeviceDialogue)
    dialog.bus_connection.selected_buses[0] = dialog.buses[0]
    dialog.bus_connection.selected_buses[1] = dialog.buses[1]
    dialog.accept()


def test_lcc_database_creation(qt_app: QtWidgets.QApplication) -> None:
    """Create an LCC through the actual database action.

    :param qt_app: Qt application for the database and modal dialog.
    :return: None.
    """
    gui: VeraGridMainGUI = VeraGridMainGUI()
    grid: MultiCircuit = MultiCircuit()
    dc: Bus = grid.add_bus(Bus(name="DC", Vnom=500.0, is_dc=True))
    ac: Bus = grid.add_bus(Bus(name="AC", Vnom=200.0))
    gui.circuit = grid
    gui.database_tab.setup_objects_tree()
    tree = gui.database_tab.ui.dataStructuresTreeView
    model = tree.model()
    index: QtCore.QModelIndex = QtCore.QModelIndex()
    for group in range(model.rowCount()):
        parent: QtCore.QModelIndex = model.index(group, 0)
        for row in range(model.rowCount(parent)):
            candidate: QtCore.QModelIndex = model.index(row, 0, parent)
            if candidate.data(QtCore.Qt.ItemDataRole.UserRole) == DeviceType.LccDevice:
                index = candidate
            else:
                pass
    assert index.isValid()
    tree.setCurrentIndex(index)
    gui.database_tab.view_objects_data()
    QtCore.QTimer.singleShot(0, accept_lcc_database_dialog)
    gui.database_tab.add_objects()
    assert len(grid.lcc_devices) == 1
    assert grid.lcc_devices[0].bus_from is dc and grid.lcc_devices[0].bus_to is ac
    qt_app.processEvents()
    gui.circuit = MultiCircuit()
    gui.close()


def test_lcc_editor_shows_native_controls(qt_app: QtWidgets.QApplication) -> None:
    """Show LCC controls without exposing inherited VSC-only settings.

    :param qt_app: Qt application for editor construction.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    station: LCC = LCC()
    grid.add_lcc(station)
    editor: TemplateDeviceEditor = TemplateDeviceEditor(api_object=station, circuit=grid)
    assert "bridges" in editor.properties_model.attributes
    assert "lcc_control" in editor.properties_model.attributes
    assert "bus_dc_n" in editor.properties_model.attributes
    assert "control1" not in editor.properties_model.attributes
    assert "alpha1" not in editor.properties_model.attributes
    assert all(prop.name != "control1" for prop in editor.profile_properties)
    assert "control1" not in station.registered_properties
    qt_app.processEvents()
    editor.close()
    vsc: VSC = VSC()
    vsc_editor: TemplateDeviceEditor = TemplateDeviceEditor(api_object=vsc, circuit=grid)
    assert "control1" in vsc_editor.properties_model.attributes
    assert "alpha1" in vsc_editor.properties_model.attributes
    vsc_editor.close()


def test_lcc_example_schematics_render(qt_app: QtWidgets.QApplication) -> None:
    """Open each delivered example and attach all three converter terminals.

    :param qt_app: Qt application for graphics.
    :return: None.
    """
    folder: Path = Path(__file__).resolve().parents[3] / "Grids_and_profiles/grids/LCC examples"
    for filename in ("01_6_pulse.veragrid", "02_12_pulse.veragrid", "03_hybrid_lcc_vsc.veragrid"):
        circuit: MultiCircuit = FileOpen(str(folder / filename)).open()
        widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=circuit.diagrams[0])
        qt_app.processEvents()
        count: int = circuit.get_converter_number()
        widget._colour_vsc_results(vsc_Pf=np.ones(count), vsc_Pt=np.ones(count), vsc_Qt=np.zeros(count),
                                   vsc_losses=np.zeros(count), vsc_loading=np.ones(count),
                                   vsc_active=circuit.get_converter_actives(t_idx=None, scn_idx=0),
                                   loading_label="Loading",
                                   use_flow_based_width=False, min_branch_width=1, max_branch_width=3,
                                   loading_cmap=None, cmap=Colormaps.Green2Red, max_flow=1.0)
        for stations in (circuit.vsc_devices, circuit.lcc_devices):
            for station in stations:
                graphic = widget.graphics_manager.query(station)
                assert isinstance(graphic, VscGraphicItem3Term)
                assert "Power (from)" in graphic.toolTip()
                assert "Reactive power (to)" in graphic.toolTip()
                assert "Losses:" in graphic.toolTip()
                assert graphic.conn_line_ac is not None and graphic.conn_line_dc_p is not None
                assert graphic.conn_line_dc_n is not None
                assert graphic.conn_line_ac.arrow_p_from.isVisible()
                assert graphic.conn_line_dc_p.arrow_p_from.isVisible()
                assert not graphic.conn_line_dc_n.arrow_p_from.isVisible()
        widget.close()


def test_hybrid_time_series_colouring(qt_app: QtWidgets.QApplication) -> None:
    """Display mixed converter results and restore design colours.

    :param qt_app: Qt application for graphics.
    :return: None.
    """
    path: Path = (Path(__file__).resolve().parents[3] /
                  "Grids_and_profiles/grids/LCC examples/03_hybrid_lcc_vsc.veragrid")
    circuit: MultiCircuit = FileOpen(str(path)).open()
    circuit.create_profiles(steps=1, step_length=1, step_unit="h")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit), diagram=circuit.diagrams[0])
    results = PowerFlowTimeSeriesDriver(grid=circuit, scn_idx=0).results
    results.Pf_vsc[0, :] = [10.0, 20.0]
    results.Pfn_vsc[0, :] = [-1.0, -2.0]
    results.St_vsc[0, :] = [9.0 + 2.0j, 19.0 + 3.0j]
    results.loading_vsc[0, :] = [0.1, 0.2]
    widget.pf_ts_colouring(t_idx=0, results=results, cmap=Colormaps.Green2Red)
    for devices in (circuit.vsc_devices, circuit.lcc_devices):
        for converter in devices:
            graphic = widget.graphics_manager.query(converter)
            assert isinstance(graphic, VscGraphicItem3Term)
            assert "Power (from)" in graphic.toolTip()
            assert "Power (negative pole)" in graphic.toolTip()
            assert graphic.conn_line_ac.arrow_p_from.isVisible()
            assert graphic.conn_line_dc_n.arrow_p_from.isVisible()
    widget.default_colouring(t_idx=0, cmap=Colormaps.Green2Red)
    qt_app.processEvents()
    widget.close()


def test_grouped_overview_recollapse_uses_single_boundary(qt_app: QtWidgets.QApplication) -> None:
    """Re-collapsing a group retains one visible boundary connection.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    boundary: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[2]))
    diagram: SchematicDiagram = SchematicDiagram(name='recollapse')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=boundary)
    group: DiagramGroup = DiagramGroup(name='group', bus_ids=[buses[0].idtag, buses[1].idtag], x=200, y=100)
    assert diagram.add_group(group)
    diagram.grouped_overview = True
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget.expand_diagram_group(group, remove=False)
    widget.set_selected_buses(buses[:2])
    widget.collapse_selected_group()
    graphic: LineGraphicItem = widget.graphics_manager.query(boundary)
    assert isinstance(graphic, LineGraphicItem) and graphic.isVisible()
    assert graphic.group_from is group or graphic.group_to is group
    assert not widget._overview_connections
    widget.close()


def test_grouped_overview_expands_three_winding_transformer(qt_app: QtWidgets.QApplication) -> None:
    """Reconnect transformer windings when their buses become visible.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    transformer: Transformer3W = Transformer3W(bus1=buses[0], bus2=buses[1], bus3=buses[2])
    grid.add_transformer3w(transformer)
    diagram: SchematicDiagram = SchematicDiagram(name='transformer overview')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=transformer, x=300, y=300, w=80, h=80)
    for winding in (transformer.winding1, transformer.winding2, transformer.winding3):
        diagram.update_graphic_location(api_object=winding)
    group: DiagramGroup = DiagramGroup(name='group', bus_ids=[buses[0].idtag, buses[1].idtag], x=200, y=100)
    assert diagram.add_group(group)
    diagram.grouped_overview = True
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget.expand_diagram_group(group, remove=True)
    graphic: Transformer3WGraphicItem = widget.graphics_manager.query(transformer)
    assert isinstance(graphic, Transformer3WGraphicItem)
    assert all(connection is not None for connection in graphic.connection_lines)
    widget.close()


def test_grouped_schematic_creation(qt_app: QtWidgets.QApplication) -> None:
    """Create an area overview without first allocating its buses' graphics.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    area: Area = Area(name='area')
    grid.add_area(area)
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}', area=area)) for index in range(3)]
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = DiagramsTabWidget.add_complete_bus_branch_diagram_now(gui, 'grouped', DeviceType.AreaDevice)
    qt_app.processEvents()
    assert widget.diagram.grouped_overview
    assert len(widget.diagram.groups) == 1
    assert all(widget.graphics_manager.query(bus) is None for bus in buses)
    assert gui.new_diagram is widget.diagram
    # Grouped creation uses the same power-system layout as ordinary schematics.
    graph, nodes = widget.diagram.build_graph()
    expected: dict[int, np.ndarray] = calculate_schematic_layout(graph, 'power_system_layout')
    for index, device in enumerate(nodes):
        location = widget.diagram.query_point(device)
        assert np.allclose([location.x, location.y], expected[index] * 500.0)
    widget.expand_diagram_group(widget.diagram.groups[0], remove=True)
    positions: set[tuple[float, float]] = {(widget.diagram.query_point(bus).x, widget.diagram.query_point(bus).y)
                                           for bus in buses}
    assert len(positions) == len(buses)
    widget.close()


def test_grouped_creation_avoids_member_graphics_at_scale(qt_app: QtWidgets.QApplication) -> None:
    """Ensure initial Qt bus allocations do not grow with grouped membership.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    areas: list[Area] = [Area(name=f'area {index}') for index in range(10)]
    for area in areas:
        grid.add_area(area)
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}', area=areas[index // 200]))
                        for index in range(2000)]
    for index in range(len(buses) - 1):
        grid.add_line(Line(bus_from=buses[index], bus_to=buses[index + 1]))
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = DiagramsTabWidget.add_complete_bus_branch_diagram_now(gui, 'grouped', DeviceType.AreaDevice)
    qt_app.processEvents()
    assert len(widget._group_graphics) == len(areas)
    assert not widget.graphics_manager.get_device_type_dict(DeviceType.BusDevice)
    assert len(widget._overview_connections) == len(areas) - 1
    widget.expand_diagram_group(widget.diagram.groups[0], remove=True)
    assert len(widget.graphics_manager.get_device_type_dict(DeviceType.BusDevice)) == len(buses) // len(areas)
    widget.close()


def test_nested_grouped_schematic_creation(qt_app: QtWidgets.QApplication) -> None:
    """Create and expand nested groups without drawing hidden substations.

    :param qt_app: Application used to initialize Qt graphics.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    area: Area = Area(name='area')
    grid.add_area(area)
    stations: list[Substation] = [Substation(name=f'station {index}', area=area) for index in range(2)]
    for station in stations:
        grid.add_substation(station)
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}', substation=stations[index // 2]))
                        for index in range(4)]
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = DiagramsTabWidget.add_complete_bus_branch_diagram_now(
        gui, 'grouped', DeviceType.AreaDevice, DeviceType.SubstationDevice)
    qt_app.processEvents()
    root: DiagramGroup = widget.diagram.groups[-1]
    assert len(widget._group_graphics) == 1
    assert len(root.child_group_ids) == 2
    widget.expand_diagram_group(root, remove=True)
    assert all(widget.graphics_manager.query(bus) is None for bus in buses)
    assert len(widget._group_graphics) == 2
    visible_positions: set[tuple[float, float]] = {(group.x, group.y) for group in widget.diagram.groups}
    assert len(visible_positions) == 2
    child: DiagramGroup = widget.diagram.groups[0]
    widget.expand_diagram_group(child, remove=True)
    assert sum(widget.graphics_manager.query(bus) is not None for bus in buses) == 2
    widget.close()


class _DiagramGuiStub:
    """
    Minimal GUI object required by ``SchematicWidget``.
    """

    __slots__ = ("circuit", "new_diagram", "new_widget", "widgets", "navigation_bus", "diagram_widgets_list", "diagram_commands", "main_gui", "diagrams_tab", "database_tab", "__weakref__")

    def __init__(self, circuit: MultiCircuit) -> None:
        """
        Store the active circuit.

        :param circuit: Active circuit for the diagram widget.
        :return: None.
        """
        self.circuit: MultiCircuit = circuit
        self.new_diagram: SchematicDiagram | None = None
        self.new_widget: SchematicWidget | None = None
        self.widgets: list[SchematicWidget] = list()
        self.diagram_widgets_list: list[SchematicWidget] = list()
        self.navigation_bus: Bus | None = None
        self.diagram_commands: list[tuple[str, SchematicWidget]] = list()
        self.main_gui: _DiagramGuiStub = self
        self.diagrams_tab: _DiagramGuiStub = self
        self.database_tab: _DiagramGuiStub = self

    def new_bus_branch_diagram_from_bus(self, root_bus: Bus) -> None:
        """Record the bus passed to the existing navigation workflow.

        :param root_bus: Bus from which to create a vicinity diagram.
        :return: None.
        """
        self.navigation_bus = root_bus

    def get_time_series_scn_idx(self) -> int:
        """Return the active scenario index for the object editor.

        :return: Default scenario index.
        """
        return 0

    def refresh_schematic_protection(self) -> None:
        """Refresh registered schematic branch indicators.

        :return: None.
        """
        for widget in self.widgets:
            for branch in self.circuit.get_branches(add_vsc=False, add_hvdc=False, add_switch=True):
                graphic = widget.graphics_manager.query(branch)
                if isinstance(graphic, LineGraphicItem):
                    graphic.refresh_protection_markers()
                else:
                    pass

    def get_db_object_selected_type(self) -> DeviceType | None:
        """Return the database selection for the protection refresh.

        :return: No database selection in this schematic fixture.
        """
        return None

    def view_objects_data(self) -> None:
        """Provide the database refresh used by the schematic.

        :return: None.
        """
        pass

    def get_diagram_slider_index(self) -> int | None:
        """Return the current time index for a newly opened diagram."""
        return None

    def get_default_voltage(self) -> float:
        """Return the default voltage used by the fixture.

        :return: Default voltage in kV.
        """
        return 10.0

    def set_diagram_widget(self, widget: SchematicWidget) -> None:
        """Record the active schematic.

        :param widget: Schematic to activate.
        :return: None.
        """
        self.new_widget = widget

    def add_diagram_widget_and_diagram(self, diagram_widget: SchematicWidget, diagram: SchematicDiagram) -> None:
        """Record and register a diagram created by the schematic."""
        self.new_widget = diagram_widget
        self.new_diagram = diagram
        self.circuit.add_diagram(diagram)

    def set_diagrams_list_view(self) -> None:
        """Provide the diagram-list refresh action."""
        pass

    def show_warning_toast(self, message: str, duration: int = 2000) -> None:
        """
        Accept warning messages emitted by the diagram.

        :param message: Warning text.
        :param duration: Toast duration.
        :return: None.
        """
        del message
        del duration

    def show_error_toast(self, message: str, duration: int = 2000) -> None:
        """
        Accept error messages emitted by the diagram.

        :param message: Error text.
        :param duration: Toast duration.
        :return: None.
        """
        del message
        del duration

    def consolidate_diagram_coordinates(self) -> None:
        """Provide the canvas menu's coordinate action."""
        pass

    def color_buses_by(self, diagram_widget: SchematicWidget) -> None:
        """Provide the canvas menu's bus-colour action."""
        self.diagram_commands.append(('buses', diagram_widget))

    def color_lines_by(self, diagram_widget: SchematicWidget) -> None:
        """Provide the canvas menu's line-colour action."""
        self.diagram_commands.append(('lines', diagram_widget))

    def select_buses_by(self, diagram_widget: SchematicWidget) -> None:
        """Provide the canvas menu's bus-selection action."""
        self.diagram_commands.append(('select', diagram_widget))


class _VirtualNavigationGui(_DiagramGuiStub):
    """Exercise the real vicinity-diagram action with the lightweight GUI fixture."""

    __slots__ = ("active_widget",)

    def __init__(self, circuit: MultiCircuit) -> None:
        """Track which schematic is selected after navigation.

        :param circuit: Active circuit.
        :return: None.
        """
        super().__init__(circuit)
        self.active_widget: SchematicWidget | None = None

    def set_diagram_widget(self, widget: SchematicWidget) -> None:
        """Record the schematic selected by the navigation action.

        :param widget: Schematic to select.
        :return: None.
        """
        self.active_widget = widget

    def tr(self, text: str) -> str:
        """Return untranslated fixture text.

        :param text: Source text.
        :return: The source text.
        """
        return text

    def show_info_toast(self, message: str) -> None:
        """Accept the creation notification.

        :param message: Notification text.
        :return: None.
        """
        pass

    def new_bus_branch_diagram_from_bus(self, root_bus: Bus) -> None:
        """Run the application's real vicinity-diagram workflow.

        :param root_bus: Starting bus.
        :return: None.
        """
        DiagramsTabWidget.new_bus_branch_diagram_from_bus(self, root_bus)


class _VicinityDialogDriver:
    """Accept the existing vicinity-depth dialog."""

    __slots__ = ()

    def accept(self) -> None:
        """Choose one expansion level and accept.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, InputNumberDialogue)
        dialog.input_box.setValue(1)
        dialog.accept_click()


class _ReplaceCircuitDuringVicinityDialog:
    """Replace the active project while the vicinity dialog is open."""

    __slots__ = ('gui',)

    def __init__(self, gui: _VirtualNavigationGui) -> None:
        """Store the GUI whose circuit will be replaced.

        :param gui: Diagram owner.
        :return: None.
        """
        self.gui: _VirtualNavigationGui = gui

    def accept(self) -> None:
        """Replace the project before accepting the old dialog.

        :return: None.
        """
        self.gui.circuit = MultiCircuit()
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, InputNumberDialogue)
        dialog.accept_click()


class _SchematicCreationStub(QtWidgets.QWidget):
    """Record creation options selected in the schematic dialog."""

    def __init__(self) -> None:
        """Create an empty recorder.

        :return: None.
        """
        super().__init__()
        self.calls: list[tuple[DeviceType | None, DeviceType | None]] = list()
        self.circuit: MultiCircuit = MultiCircuit()
        self.warnings: list[str] = list()
        self.main_gui: _SchematicCreationStub = self
        self.diagrams_tab: _SchematicCreationStub = self

    def show_warning_toast(self, message: str) -> None:
        """Record an unavailable grouping warning.

        :param message: Warning text.
        :return: None.
        """
        self.warnings.append(message)

    def add_complete_bus_branch_diagram(self) -> None:
        """Record a request for an ungrouped schematic.

        :return: None.
        """
        self.calls.append((None, None))

    def add_complete_bus_branch_diagram_now(self, name: str, group_by: DeviceType | None,
                                            subgroup_by: DeviceType | None = None) -> None:
        """Record the grouping choices.

        :param name: Schematic name.
        :param group_by: Parent grouping association.
        :param subgroup_by: Optional nested grouping association.
        :return: None.
        """
        self.calls.append((group_by, subgroup_by))


class _SchematicCreationDialogDriver:
    """Choose a value in the schematic creation dialog."""

    __slots__ = ('choice', 'options', 'icons')

    def __init__(self, choice: str | None) -> None:
        """Store the value to select, or None to cancel.

        :param choice: Input value, or None to cancel.
        :return: None.
        """
        self.choice: str | None = choice
        self.options: list[str] = list()
        self.icons: list[bool] = list()

    def respond(self) -> None:
        """Complete the current dialog.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, QtWidgets.QInputDialog)
        combo: QtWidgets.QComboBox | None = dialog.findChild(QtWidgets.QComboBox)
        assert combo is not None
        self.options = [combo.itemText(index) for index in range(combo.count())]
        self.icons = [not combo.itemIcon(index).isNull() for index in range(combo.count())]
        if self.choice is None:
            dialog.reject()
        else:
            dialog.setTextValue(self.choice)
            dialog.accept()


def test_new_schematic_grouping_choices(qt_app: QtWidgets.QApplication) -> None:
    """Create grouped or ungrouped schematics and respect cancellation.

    :param qt_app: Application used to run the input dialogs.
    :return: None.
    """
    gui: _SchematicCreationStub = _SchematicCreationStub()
    driver: _SchematicCreationDialogDriver = _SchematicCreationDialogDriver('No grouping')
    QtCore.QTimer.singleShot(0, driver.respond)
    DiagramsTabWidget.create_schematic_with_options(gui)
    assert gui.calls == [(None, None)]
    assert driver.options == ['No grouping']
    area: Area = Area(name='area')
    gui.circuit.add_area(area)
    driver = _SchematicCreationDialogDriver('Area')
    QtCore.QTimer.singleShot(0, driver.respond)
    DiagramsTabWidget.create_schematic_with_options(gui)
    assert driver.options == ['No grouping', 'Area']
    assert driver.icons == [False, True]
    assert len(gui.calls) == 1 and len(gui.warnings) == 1
    zone: Zone = Zone(name='zone')
    gui.circuit.add_zone(zone)
    gui.circuit.add_bus(Bus(name='bus', area=area))
    driver = _SchematicCreationDialogDriver('Area')
    QtCore.QTimer.singleShot(0, driver.respond)
    DiagramsTabWidget.create_schematic_with_options(gui)
    assert driver.options == ['No grouping', 'Area', 'Zone']
    assert driver.icons == [False, True, True]
    assert gui.calls[-1] == (DeviceType.AreaDevice, None)
    driver = _SchematicCreationDialogDriver(None)
    QtCore.QTimer.singleShot(0, driver.respond)
    DiagramsTabWidget.create_schematic_with_options(gui)
    assert len(gui.calls) == 2
    gui.close()
    qt_app.processEvents()


class _GroupNameDialogDriver:
    """Complete the group-name dialog during a selection workflow test."""

    __slots__ = ()

    def accept(self) -> None:
        """Enter a group name and accept the currently open input dialog."""
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, QtWidgets.QInputDialog)
        dialog.setTextValue('selected area')
        dialog.accept()


class _GroupColorDialogDriver:
    """Choose a colour in the group colour dialog."""

    __slots__ = ()

    def accept(self) -> None:
        """Apply a distinctive colour and accept the dialog."""
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, QtWidgets.QColorDialog)
        dialog.setCurrentColor(QtGui.QColor('#2468ac'))
        dialog.accept()


class _GroupingDistanceDialogDriver:
    """Set or cancel the automatic grouping distance dialog."""

    __slots__ = ('distance',)

    def __init__(self, distance: int = 300) -> None:
        """
        Store the distance to apply.

        :param distance: Neighbour distance in schematic units.
        """
        self.distance: int = distance

    def accept(self) -> None:
        """Set the slider and accept the dialog."""
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, GroupingDistanceDialog)
        dialog.slider.setValue(self.distance)
        assert dialog.distance.value() == self.distance
        dialog.accept()

    def reject(self) -> None:
        """Cancel the dialog without changing the diagram."""
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, GroupingDistanceDialog)
        dialog.reject()


class _ModalCloseDriver:
    """Record the parent of a modal dialog and close it."""

    __slots__ = ('parents',)

    def __init__(self, parents: list[object]) -> None:
        """
        Store the list that receives each observed modal dialog parent.

        :param parents: List to append each modal dialog's parent widget to.
        """
        self.parents: list[object] = parents

    def close(self) -> None:
        """Record the active modal dialog's parent and reject it."""
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        if isinstance(dialog, QtWidgets.QDialog):
            self.parents.append(dialog.parent())
            dialog.reject()
        else:
            pass


class _GroupMenuDriver:
    """Choose a group context-menu action during a Qt scene test."""

    __slots__ = ('found', 'timeout', 'action_name', 'action_names', 'action_icons', 'modal_parents')

    def __init__(self, action_name: str, modal_parents: list[object] | None = None) -> None:
        """
        Create a timeout so a failed menu interaction cannot hang the test.

        :param action_name: Name of the menu item to select.
        :param modal_parents: Optional list to record modal dialog parents triggered by the action.
        """
        self.found: bool = False
        self.action_name: str = action_name
        self.action_names: list[str] = list()
        self.action_icons: dict[str, bool] = dict()
        self.modal_parents: list[object] | None = modal_parents
        self.timeout: QtCore.QTimer = QtCore.QTimer()
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.close_menu)

    def select_action(self) -> None:
        """Click the requested action if the group menu is open."""
        menu = QtWidgets.QApplication.activePopupWidget()
        if isinstance(menu, QtWidgets.QMenu):
            self.action_names = [action.text() for action in menu.actions()]
            self.action_icons = {action.text(): not action.icon().isNull() for action in menu.actions()}
            for action in menu.actions():
                if action.text() == self.action_name:
                    self.found = True
                    if self.action_name in ('Group selected buses', 'Rename'):
                        QtCore.QTimer.singleShot(0, _GroupNameDialogDriver().accept)
                    elif self.action_name == 'Change colour':
                        QtCore.QTimer.singleShot(0, _GroupColorDialogDriver().accept)
                    else:
                        pass
                    QtTest.QTest.mouseClick(menu, QtCore.Qt.MouseButton.LeftButton,
                                           pos=menu.actionGeometry(action).center())
                    return
                else:
                    pass
        else:
            pass

    def close_menu(self) -> None:
        """Dismiss a menu that did not respond to the simulated click."""
        menu = QtWidgets.QApplication.activePopupWidget()
        if isinstance(menu, QtWidgets.QMenu):
            menu.close()
        else:
            pass


class _RelayEditorDriver:
    """Fill and close the relay editor opened from the schematic."""

    __slots__ = ()

    def apply(self) -> None:
        """Enter a curve point and close the active relay editor.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, RelayDeviceEditor)
        dialog.add_curve_point()
        dialog.phase_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1'))
        dialog.phase_table.setItem(0, 1, QtWidgets.QTableWidgetItem('2'))
        dialog.apply_curves()
        dialog.accept()


class _FuseEditorDriver:
    """Fill and close the fuse editor opened from the schematic."""

    __slots__ = ()

    def apply(self) -> None:
        """Enter a fuse curve and accept the editor.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, FuseDeviceEditor)
        dialog.add_curve_point()
        dialog.curve_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1'))
        dialog.curve_table.setItem(0, 1, QtWidgets.QTableWidgetItem('3'))
        dialog.apply_curve()
        dialog.accept()


class _ProtectionMarkerEditorDriver:
    """Move a relay to the other terminal using its marker's editor."""

    __slots__ = ()

    def apply(self) -> None:
        """Edit the name and monitored terminal through the properties model.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, RelayDeviceEditor)
        name_row: int = dialog.properties_model.attributes.index('name')
        terminal_row: int = dialog.properties_model.attributes.index('terminal_to')
        assert dialog.properties_model.setData(dialog.properties_model.index(name_row, 0), 'renamed relay',
                                               QtCore.Qt.ItemDataRole.EditRole)
        assert dialog.properties_model.setData(dialog.properties_model.index(terminal_row, 0),
                                               QtCore.Qt.CheckState.Checked,
                                               QtCore.Qt.ItemDataRole.CheckStateRole)
        dialog.accept()


class _RecloserEditorDriver:
    """Configure fast and delayed recloser curves through the schematic."""

    __slots__ = ()

    def apply(self) -> None:
        """Edit and apply both phase characteristics.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, RelayDeviceEditor)
        reset_row: int = dialog.properties_model.attributes.index('reset_time')
        assert dialog.properties_model.setData(dialog.properties_model.index(reset_row, 0), 3.25,
                                               QtCore.Qt.ItemDataRole.EditRole)
        for attribute in ('directional_enabled', 'distance_enabled'):
            row: int = dialog.properties_model.attributes.index(attribute)
            assert dialog.properties_model.setData(dialog.properties_model.index(row, 0),
                                                   QtCore.Qt.CheckState.Checked, QtCore.Qt.ItemDataRole.CheckStateRole)
        dialog.add_curve_point()
        dialog.phase_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1'))
        dialog.phase_table.setItem(0, 1, QtWidgets.QTableWidgetItem('0.2'))
        dialog.curve_selector.setCurrentIndex(2)
        dialog.add_curve_point()
        assert dialog.phase_delayed_table is not None
        dialog.phase_delayed_table.setItem(0, 0, QtWidgets.QTableWidgetItem('1'))
        dialog.phase_delayed_table.setItem(0, 1, QtWidgets.QTableWidgetItem('0.6'))
        dialog.apply_curves()
        assert not dialog.curve_error.text()
        dialog.accept()


def test_schematic_add_relay_and_save(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Add and edit a relay through a branch menu, then reload the project.

    :param qt_app: Qt application.
    :param tmp_path: Project output directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_from: Bus = grid.add_bus(Bus(name='from', Vnom=20.0))
    bus_to: Bus = grid.add_bus(Bus(name='to', Vnom=20.0))
    line: Line = grid.add_line(Line(name='feeder', bus_from=bus_from, bus_to=bus_to))
    diagram: SchematicDiagram = SchematicDiagram(name='protection')
    diagram.update_graphic_location(api_object=bus_from, x=0, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=bus_to, x=300, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=line)
    grid.add_diagram(diagram)
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    second_diagram: SchematicDiagram = SchematicDiagram(name='second protection view')
    second_diagram.orthogonal_grid_enabled = True
    second_diagram.orthogonal_grid_spacing = 25.0
    second_diagram.update_graphic_location(api_object=bus_from, x=0, y=0, w=180, h=40)
    second_diagram.update_graphic_location(api_object=bus_to, x=300, y=0, w=180, h=40)
    second_diagram.update_graphic_location(api_object=line)
    grid.add_diagram(second_diagram)
    second_widget: SchematicWidget = SchematicWidget(gui=gui, diagram=second_diagram)
    gui.widgets.extend((widget, second_widget))
    widget.show()
    second_widget.show()
    qt_app.processEvents()
    graphic = widget.graphics_manager.query(line)
    assert isinstance(graphic, LineGraphicItem)
    menu: QtWidgets.QMenu = QtWidgets.QMenu()
    graphic.add_protection_menu(menu)
    for label in ('Add overcurrent relay', 'Add fuse', 'Add recloser'):
        assert not next(item for item in menu.actions() if item.text() == label).icon().isNull()
    action = next(item for item in menu.actions() if item.text() == 'Add overcurrent relay')
    driver: _RelayEditorDriver = _RelayEditorDriver()
    QtCore.QTimer.singleShot(0, driver.apply)
    action.trigger()
    relays = grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    assert len(relays) == 1
    assert relays[0].device is line
    assert relays[0].phase_curve.to_list() == [[1.0, 2.0]]
    assert graphic._protection_markers[0].isVisible()
    assert len(graphic._protection_markers) == 1
    second_graphic = second_widget.graphics_manager.query(line)
    assert isinstance(second_graphic, LineGraphicItem)
    assert second_graphic._protection_markers[0].isVisible()
    marker = graphic._protection_markers[0]
    view = widget.editor_graphics_view
    view.centerOn(marker)
    qt_app.processEvents()
    position: QtCore.QPoint = view.mapFromScene(marker.mapToScene(marker.boundingRect().center()))
    marker_driver: _ProtectionMarkerEditorDriver = _ProtectionMarkerEditorDriver()
    QtCore.QTimer.singleShot(0, marker_driver.apply)
    QtTest.QTest.mouseDClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=position)
    qt_app.processEvents()
    assert relays[0].name == 'renamed relay'
    assert relays[0].terminal_to
    assert graphic._protection_markers[0].device.terminal_to
    assert second_graphic._protection_markers[0].device.terminal_to
    assert 'renamed relay' in second_graphic._protection_markers[0].toolTip()
    relays[0].negative_enabled = True
    graphic.refresh_protection_markers()
    assert graphic._protection_markers[0].toPlainText() == 'renamed relay\n51 / 46'
    relays[0].phase_enabled = False
    graphic.refresh_protection_markers()
    assert graphic._protection_markers[0].toPlainText() == 'renamed relay\n46'
    relays[0].phase_enabled = True
    graphic.refresh_protection_markers()
    fuse_action = next(item for item in menu.actions() if item.text() == 'Add fuse')
    fuse_driver: _FuseEditorDriver = _FuseEditorDriver()
    QtCore.QTimer.singleShot(0, fuse_driver.apply)
    fuse_action.trigger()
    fuses = grid.get_elements_by_type(DeviceType.FuseDevice)
    assert len(fuses) == 1
    assert fuses[0].device is line
    assert fuses[0].curve.to_list() == [[1.0, 3.0]]
    assert any(item.device is fuses[0] and 'Fuse' in item.toPlainText() for item in graphic._protection_markers)
    recloser_action = next(item for item in menu.actions() if item.text() == 'Add recloser')
    recloser_driver: _RecloserEditorDriver = _RecloserEditorDriver()
    QtCore.QTimer.singleShot(0, recloser_driver.apply)
    recloser_action.trigger()
    reclosers = grid.get_elements_by_type(DeviceType.RecloserDevice)
    assert len(reclosers) == 1
    assert reclosers[0].reset_time == 3.25
    assert reclosers[0].phase_delayed_curve.to_list() == [[1.0, 0.6]]
    assert len(graphic._protection_markers) == 3
    assert len(second_graphic._protection_markers) == 3
    assert any(item.device is reclosers[0] and '79' in item.toPlainText() and '67' in item.toPlainText() and '21' in item.toPlainText() for item in graphic._protection_markers)
    reclosers[0].active = False
    gui.database_tab.refresh_schematic_protection()
    assert 'inactive' in next(item for item in graphic._protection_markers if item.device is reclosers[0]).toolTip().lower()
    reclosers[0].active = True
    gui.database_tab.refresh_schematic_protection()
    for device in (relays[0], fuses[0], reclosers[0]):
        assert diagram.query_point(device) is not None
        assert second_diagram.query_point(device) is not None
    second_marker = next(item for item in second_graphic._protection_markers if item.device is relays[0])
    second_view = second_widget.editor_graphics_view
    second_view.centerOn(second_marker)
    qt_app.processEvents()
    drag_start: QtCore.QPoint = second_view.mapFromScene(second_marker.mapToScene(second_marker.boundingRect().center()))
    QtTest.QTest.mousePress(second_view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=drag_start)
    QtTest.QTest.mouseMove(second_view.viewport(), drag_start + QtCore.QPoint(45, 30), delay=20)
    QtTest.QTest.mouseRelease(second_view.viewport(), QtCore.Qt.MouseButton.LeftButton,
                              pos=drag_start + QtCore.QPoint(45, 30))
    qt_app.processEvents()
    assert diagram.query_point(relays[0]).x != second_diagram.query_point(relays[0]).x
    assert second_marker.scenePos().x() % 25 == 0 and second_marker.scenePos().y() % 25 == 0
    output: Path = tmp_path / 'schematic_protection.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    restored_relay = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    assert restored_relay.device.idtag == line.idtag
    assert restored_relay.phase_curve.to_list() == [[1.0, 2.0]]
    assert restored_relay.negative_enabled
    restored_fuse = restored.get_elements_by_type(DeviceType.FuseDevice)[0]
    assert restored_fuse.device.idtag == line.idtag
    assert restored_fuse.curve.to_list() == [[1.0, 3.0]]
    restored_recloser = restored.get_elements_by_type(DeviceType.RecloserDevice)[0]
    assert restored_recloser.device.idtag == line.idtag
    assert restored_recloser.reset_time == 3.25
    assert restored_recloser.phase_delayed_curve.to_list() == [[1.0, 0.6]]
    assert restored_recloser.directional_enabled and restored_recloser.distance_enabled
    for index, original_diagram in enumerate((diagram, second_diagram)):
        for original, loaded in ((relays[0], restored_relay), (fuses[0], restored_fuse),
                                 (reclosers[0], restored_recloser)):
            original_location = original_diagram.query_point(original)
            restored_location = restored.diagrams[index].query_point(loaded)
            assert restored_location is not None
            assert (restored_location.x, restored_location.y) == (original_location.x, original_location.y)
    restored_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(restored), diagram=restored.diagrams[0])
    restored_widget.show()
    qt_app.processEvents()
    restored_graphic = restored_widget.graphics_manager.query(restored_relay.device)
    assert isinstance(restored_graphic, LineGraphicItem)
    assert len(restored_graphic._protection_markers) == 3
    assert any(item.device is restored_recloser and '79' in item.toPlainText() for item in restored_graphic._protection_markers)
    assert any(item.device is restored_fuse and 'Fuse' in item.toPlainText() for item in restored_graphic._protection_markers)
    restored_second: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(restored), diagram=restored.diagrams[1])
    restored_second.show()
    qt_app.processEvents()
    restored_second_graphic = restored_second.graphics_manager.query(restored_relay.device)
    assert isinstance(restored_second_graphic, LineGraphicItem)
    for index, branch_graphic in enumerate((restored_graphic, restored_second_graphic)):
        assert len(branch_graphic._protection_markers) == 3
        for item in branch_graphic._protection_markers:
            restored_location = restored.diagrams[index].query_point(item.device)
            point, segment = branch_graphic.get_route_sample(0.82 if item.device.terminal_to else 0.18)
            assert abs(item.pos().x() - point.x() - restored_location.x) < 0.01
            assert abs(item.pos().y() - point.y() - restored_location.y) < 0.01
    restored_second.close()
    restored_widget.close()
    second_widget.close()
    widget.close()


class _ProtectionDeletionDialogDriver:
    """Respond to the schematic protection deletion dialogs."""

    __slots__ = ('button', 'message')

    def __init__(self, button: QtWidgets.QMessageBox.StandardButton) -> None:
        """Choose the message box response.

        :param button: Response to click.
        :return: None.
        """
        self.button: QtWidgets.QMessageBox.StandardButton = button
        self.message: str = ''

    def respond(self) -> None:
        """Respond to the current modal question or warning.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, QtWidgets.QMessageBox)
        self.message = dialog.text()
        dialog.button(self.button).click()


class _BlockedBranchDeletionDriver:
    """Confirm database deletion and dismiss the expected protection warning."""

    __slots__ = ('response',)

    def __init__(self) -> None:
        """Prepare the warning response.

        :return: None.
        """
        self.response: _ProtectionDeletionDialogDriver = _ProtectionDeletionDialogDriver(
            QtWidgets.QMessageBox.StandardButton.Ok)

    def accept(self) -> None:
        """Request database deletion from the active schematic dialog.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, DeleteDialogue)
        dialog.delete_from_db_check.setChecked(True)
        QtCore.QTimer.singleShot(0, self.response.respond)
        dialog.accept_click()


class _ProtectionSelectionDialogDriver:
    """Choose one protection device and confirm its deletion."""

    __slots__ = ('name', 'response')

    def __init__(self, name: str) -> None:
        """Select a device by its displayed name.

        :param name: Name of the device to delete.
        :return: None.
        """
        self.name: str = name
        self.response: _ProtectionDeletionDialogDriver = _ProtectionDeletionDialogDriver(
            QtWidgets.QMessageBox.StandardButton.Yes)

    def select(self) -> None:
        """Select the intended device before answering the confirmation.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, QtWidgets.QInputDialog)
        combo: QtWidgets.QComboBox | None = dialog.findChild(QtWidgets.QComboBox)
        assert combo is not None
        for index in range(combo.count()):
            if combo.itemText(index).startswith(self.name + ' ('):
                combo.setCurrentIndex(index)
            else:
                pass
        QtCore.QTimer.singleShot(0, self.response.respond)
        dialog.accept()


def test_schematic_delete_protection_respects_pair_and_confirmation(
        qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Protect referenced devices, allow cancellation, and persist deletion.

    :param qt_app: Qt application.
    :param tmp_path: Project output directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_from: Bus = grid.add_bus(Bus(name='from', Vnom=20.0))
    bus_to: Bus = grid.add_bus(Bus(name='to', Vnom=20.0))
    line: Line = grid.add_line(Line(name='feeder', bus_from=bus_from, bus_to=bus_to))
    relay: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, name='feeder relay')
    backup: FuseDevice = FuseDevice(name='backup')
    pair: ProtectionCoordinationPair = ProtectionCoordinationPair(primary=relay, backup=backup, name='grading')
    grid.add_element(relay)
    grid.add_element(backup)
    grid.add_element(pair)
    diagram: SchematicDiagram = SchematicDiagram(name='protection')
    diagram.update_graphic_location(api_object=bus_from, x=0, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=bus_to, x=300, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=line)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic = widget.graphics_manager.query(line)
    assert isinstance(graphic, LineGraphicItem)
    # Deleting a protected branch or its bus must preserve both the model and its graphic.
    grid.delete_line(line)
    grid.delete_branch(line)
    grid.delete_bus(bus_from, delete_associated=True)
    grid.delete_buses([bus_from, bus_to], delete_associated=True)
    assert line in grid.lines and bus_from in grid.buses and bus_to in grid.buses
    response: _ProtectionDeletionDialogDriver = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.Ok)
    QtCore.QTimer.singleShot(0, response.respond)
    assert not widget.remove_element(device=line, graphic_object=graphic, delete_from_db=True)
    assert 'feeder relay' in response.message
    assert widget.graphics_manager.query(line) is graphic
    bus_graphic = widget.graphics_manager.query(bus_from)
    response = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.Ok)
    QtCore.QTimer.singleShot(0, response.respond)
    assert not widget.remove_element(device=bus_from, graphic_object=bus_graphic, delete_from_db=True)
    assert 'feeder relay' in response.message
    assert widget.graphics_manager.query(bus_from) is bus_graphic and line in grid.lines
    deletion: _BlockedBranchDeletionDriver = _BlockedBranchDeletionDriver()
    QtCore.QTimer.singleShot(0, deletion.accept)
    assert widget.delete_with_dialogue(selected=[bus_graphic], delete_from_db=True) == (False, False)
    assert 'feeder relay' in deletion.response.message
    assert bus_from in grid.buses and line in grid.lines
    assert widget.graphics_manager.query(bus_from) is bus_graphic
    assert widget.graphics_manager.query(line) is graphic
    assert grid.convert_line_to_transformer(line) is None
    assert grid.convert_line_to_switch(line) is None
    assert grid.convert_line_to_series_reactance(line) is None
    assert grid.convert_line_to_hvdc(line) is None
    assert grid.convert_line_to_vsc(line) is None
    assert grid.convert_line_to_upfc(line) is None
    assert len(grid.lines) == 1 and not grid.transformers2w and not grid.switch_devices
    assert not grid.series_reactances and not grid.hvdc_lines and not grid.vsc_devices and not grid.upfc_devices
    response = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.Ok)
    QtCore.QTimer.singleShot(0, response.respond)
    widget.convert_line_to_switch(line, graphic)
    assert 'feeder relay' in response.message
    assert widget.graphics_manager.query(line) is graphic and line in grid.lines
    menu: QtWidgets.QMenu = QtWidgets.QMenu()
    graphic.add_protection_menu(menu)
    action = next(item for item in menu.actions() if item.text() == 'Delete protection device')
    response = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.Ok)
    QtCore.QTimer.singleShot(0, response.respond)
    action.trigger()
    assert 'grading' in response.message
    assert relay in grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    grid.delete_element(pair)
    response = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.No)
    QtCore.QTimer.singleShot(0, response.respond)
    action.trigger()
    assert relay in grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    response = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.Yes)
    QtCore.QTimer.singleShot(0, response.respond)
    action.trigger()
    assert not grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    assert not graphic._protection_markers
    output: Path = tmp_path / 'deleted_protection.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    assert not restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    replacement: OvercurrentRelayDevice = OvercurrentRelayDevice(device=line, name='replacement')
    second_fuse: FuseDevice = FuseDevice(device=line, name='feeder fuse')
    grid.add_element(replacement)
    grid.add_element(second_fuse)
    graphic.redraw()
    menu = QtWidgets.QMenu()
    graphic.add_protection_menu(menu)
    action = next(item for item in menu.actions() if item.text() == 'Delete protection device')
    selector: _ProtectionSelectionDialogDriver = _ProtectionSelectionDialogDriver('feeder fuse')
    QtCore.QTimer.singleShot(0, selector.select)
    action.trigger()
    assert second_fuse not in grid.get_elements_by_type(DeviceType.FuseDevice)
    assert replacement in grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    assert len(graphic._protection_markers) == 1
    assert graphic._protection_markers[0].device is replacement
    grid.delete_element(replacement)
    widget.convert_line_to_switch(line, graphic)
    assert line not in grid.lines and len(grid.switch_devices) == 1
    widget.close()


def test_schematic_protection_changes_refresh_database(qt_app: QtWidgets.QApplication) -> None:
    """Create, edit, and delete a relay while its database table is open.

    :param qt_app: Qt application.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus_from: Bus = grid.add_bus(Bus(name='from', Vnom=20.0))
    bus_to: Bus = grid.add_bus(Bus(name='to', Vnom=20.0))
    line: Line = grid.add_line(Line(name='feeder', bus_from=bus_from, bus_to=bus_to))
    diagram: SchematicDiagram = SchematicDiagram(name='protection')
    diagram.update_graphic_location(api_object=bus_from, x=0, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=bus_to, x=300, y=0, w=180, h=40)
    diagram.update_graphic_location(api_object=line)
    grid.add_diagram(diagram)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit = grid
    gui.database_tab.setup_objects_tree()
    tree = gui.database_tab.ui.dataStructuresTreeView
    tree_model = tree.model()
    selected: QtCore.QModelIndex = QtCore.QModelIndex()
    for group_row in range(tree_model.rowCount()):
        group_index: QtCore.QModelIndex = tree_model.index(group_row, 0)
        for device_row in range(tree_model.rowCount(group_index)):
            candidate: QtCore.QModelIndex = tree_model.index(device_row, 0, group_index)
            if candidate.data(QtCore.Qt.ItemDataRole.UserRole) == DeviceType.OvercurrentRelayDevice:
                selected = candidate
            else:
                pass
    assert selected.isValid()
    tree.selectionModel().select(selected, QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect)
    gui.database_tab.view_objects_data()
    assert gui.database_tab.ui.dataStructureTableView.model().rowCount() == 0
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    gui.diagrams_tab.diagram_widgets_list.append(widget)
    widget.show()
    qt_app.processEvents()
    graphic = widget.graphics_manager.query(line)
    assert isinstance(graphic, LineGraphicItem)
    try:
        driver: _RelayEditorDriver = _RelayEditorDriver()
        QtCore.QTimer.singleShot(0, driver.apply)
        graphic.add_overcurrent_relay()
        assert gui.database_tab.ui.dataStructureTableView.model().rowCount() == 1
        marker_driver: _ProtectionMarkerEditorDriver = _ProtectionMarkerEditorDriver()
        QtCore.QTimer.singleShot(0, marker_driver.apply)
        graphic._protection_markers[0].edit_device()
        model = gui.database_tab.ui.dataStructureTableView.model()
        assert model.rowCount() == 1
        assert any(model.index(0, column).data() == 'renamed relay' for column in range(model.columnCount()))
        response: _ProtectionDeletionDialogDriver = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.Yes)
        QtCore.QTimer.singleShot(0, response.respond)
        graphic._protection_markers[0].delete_device()
        assert gui.database_tab.ui.dataStructureTableView.model().rowCount() == 0
        assert not grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    finally:
        gui.diagrams_tab.diagram_widgets_list.remove(widget)
        widget.close()
        gui.circuit = MultiCircuit()
        gui.close()
        gui.deleteLater()


def test_group_selected_buses_and_ungroup(qt_app: QtWidgets.QApplication) -> None:
    """The selection actions create, collapse, expand and remove a group."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='selection')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.set_selected_buses(buses)
    bounds: QtCore.QRectF = widget.graphics_manager.query(buses[0]).sceneBoundingRect()
    bounds = bounds.united(widget.graphics_manager.query(buses[1]).sceneBoundingRect())
    view = widget.editor_graphics_view
    position: QtCore.QPoint = QtCore.QPoint(5, 5)
    assert view.itemAt(position) is None
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=position)
    assert not widget.get_selected_buses()
    widget.set_selected_buses(buses)
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.RightButton, pos=position)
    assert len(widget.get_selected_buses()) == 2
    global_position: QtCore.QPoint = view.viewport().mapToGlobal(position)
    event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                             position, global_position)
    driver: _GroupMenuDriver = _GroupMenuDriver(action_name='Group selected buses')
    driver.timeout.start(2000)
    QtCore.QTimer.singleShot(0, driver.select_action)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)
    driver.timeout.stop()
    assert driver.found
    assert 'Automatically group buses' not in driver.action_names
    assert 'Ungroup all groups' not in driver.action_names
    assert driver.action_icons['Group selected buses']
    assert 'Collapse selected group' not in driver.action_names
    assert 'Ungroup selected buses' not in driver.action_names
    assert len(diagram.groups) == 1
    group: DiagramGroup = diagram.groups[0]
    assert group.name == 'selected area' and group.collapsed
    assert abs(group.diameter - max(80.0, (2.0 * bounds.width() * bounds.height() / 3.141592653589793) ** 0.5)) < 0.01
    widget.expand_diagram_group(group, remove=False)
    widget.set_selected_buses(buses)
    widget.collapse_selected_group()
    assert group.collapsed
    widget.expand_diagram_group(group, remove=False)
    widget.set_selected_buses(buses)
    widget.ungroup_selected_buses()
    assert not diagram.groups
    assert all(widget.graphics_manager.query(bus).isVisible() for bus in buses)
    widget.set_selected_buses(buses)
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=position)
    assert not widget.get_selected_buses()
    widget.close()


def test_small_selection_uses_minimum_group_size(qt_app: QtWidgets.QApplication) -> None:
    """A tightly packed selection still creates a usable circle."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='small selection')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 5, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget.set_selected_buses(buses)
    driver: _GroupNameDialogDriver = _GroupNameDialogDriver()
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.group_selected_buses()
    assert diagram.groups[0].diameter == 80.0
    widget.close()


def test_automatically_group_buses_by_position(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Spatial groups preserve existing groups, branch connections, and project persistence."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(9)]
    line: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[2]))
    diagram: SchematicDiagram = SchematicDiagram(name='automatic groups')
    coordinates: tuple[int, ...] = (100, 180, 1000, 1080, 2000, 2080, 3000, 3080, 8000)
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=coordinates[index], y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=line)
    existing: DiagramGroup = DiagramGroup(name='Group 1', bus_ids=[buses[6].idtag, buses[7].idtag], x=3100, y=100)
    diagram.add_group(existing)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    driver: _GroupingDistanceDialogDriver = _GroupingDistanceDialogDriver()
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.automatically_group_buses()
    assert len(diagram.groups) == 4
    assert diagram.groups[0] is existing
    assert len({group.name for group in diagram.groups}) == 4
    memberships: set[frozenset[str]] = {frozenset(group.bus_ids) for group in diagram.groups[1:]}
    assert memberships == {frozenset((buses[0].idtag, buses[1].idtag)),
                           frozenset((buses[2].idtag, buses[3].idtag)),
                           frozenset((buses[4].idtag, buses[5].idtag))}
    assert widget.graphics_manager.query(buses[8]).isVisible()
    assert all(buses[8].idtag not in group.bus_ids for group in diagram.groups)
    branch = widget.graphics_manager.query(line)
    assert isinstance(branch, LineGraphicItem)
    assert branch.isVisible() and branch.group_from is not branch.group_to
    assert line.bus_from is buses[1] and line.bus_to is buses[2]
    output: Path = tmp_path / 'automatic-groups.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    assert [group.bus_ids for group in loaded.diagrams[0].groups] == [group.bus_ids for group in diagram.groups]
    widget.close()


def test_automatic_grouping_respects_large_spatial_gap(qt_app: QtWidgets.QApplication) -> None:
    """A small isolated cluster is not split merely to balance group sizes."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(10)]
    diagram: SchematicDiagram = SchematicDiagram(name='uneven clusters')
    for index, bus in enumerate(buses):
        x: float = index * 20 if index < 2 else 5000 + index * 20
        diagram.update_graphic_location(api_object=bus, x=x, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    driver: _GroupingDistanceDialogDriver = _GroupingDistanceDialogDriver()
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.automatically_group_buses()
    assert len(diagram.groups) == 2
    assert {frozenset(group.bus_ids) for group in diagram.groups} == {
        frozenset(bus.idtag for bus in buses[:2]), frozenset(bus.idtag for bus in buses[2:])}
    widget.close()


def test_automatic_grouping_uses_density_connectivity(qt_app: QtWidgets.QApplication) -> None:
    """DBSCAN joins a chain even when its endpoints are farther apart than the radius."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    diagram: SchematicDiagram = SchematicDiagram(name='density chain')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 250, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    driver: _GroupingDistanceDialogDriver = _GroupingDistanceDialogDriver()
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.automatically_group_buses()
    assert len(diagram.groups) == 1
    assert set(diagram.groups[0].bus_ids) == {bus.idtag for bus in buses}
    widget.close()


def test_automatic_grouping_leaves_isolated_buses_visible(qt_app: QtWidgets.QApplication) -> None:
    """When every bus is noise, no groups are created and the buses remain visible."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    diagram: SchematicDiagram = SchematicDiagram(name='isolated buses')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 1000, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    driver: _GroupingDistanceDialogDriver = _GroupingDistanceDialogDriver()
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.automatically_group_buses()
    assert not diagram.groups
    assert all(widget.graphics_manager.query(bus).isVisible() for bus in buses)
    widget.close()


def test_grouping_distance_and_cancel(qt_app: QtWidgets.QApplication) -> None:
    """Cancelling changes nothing and the chosen slider distance controls clustering."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    diagram: SchematicDiagram = SchematicDiagram(name='distance')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 200, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    distance_dialog: GroupingDistanceDialog = GroupingDistanceDialog(widget)
    assert distance_dialog.distance.value() == 300
    distance_dialog.distance.setValue(20000)
    assert distance_dialog.slider.value() == 20000
    distance_dialog.close()
    driver: _GroupingDistanceDialogDriver = _GroupingDistanceDialogDriver(distance=250)
    QtCore.QTimer.singleShot(0, driver.reject)
    widget.automatically_group_buses()
    assert not diagram.groups
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.automatically_group_buses()
    assert len(diagram.groups) == 1
    assert set(diagram.groups[0].bus_ids) == {bus.idtag for bus in buses}
    widget.ungroup_all_groups()
    driver = _GroupingDistanceDialogDriver(distance=100)
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.automatically_group_buses()
    assert not diagram.groups
    widget.close()


def test_ungroup_all_restores_moved_groups(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Ungrouping all restores each moved section and preserves electrical connections."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    branch: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[2]))
    diagram: SchematicDiagram = SchematicDiagram(name='ungroup all')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=branch)
    first: DiagramGroup = DiagramGroup(name='first', bus_ids=[buses[0].idtag, buses[1].idtag], x=250, y=100)
    second: DiagramGroup = DiagramGroup(name='second', bus_ids=[buses[2].idtag, buses[3].idtag], x=850, y=100)
    diagram.add_group(first)
    diagram.add_group(second)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget._group_graphics[first.idtag].setPos(300, 120)
    widget._group_graphics[second.idtag].setPos(830, 140)
    widget.ungroup_all_groups()
    qt_app.processEvents()
    assert not diagram.groups
    assert (diagram.query_point(buses[0]).x, diagram.query_point(buses[0]).y) == (150, 120)
    assert (diagram.query_point(buses[2]).x, diagram.query_point(buses[2]).y) == (680, 140)
    assert all(widget.graphics_manager.query(bus).isVisible() for bus in buses)
    assert branch.bus_from is buses[1] and branch.bus_to is buses[2]
    assert widget.graphics_manager.query(branch).isVisible()
    output: Path = tmp_path / 'ungrouped.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    assert not loaded.diagrams[0].groups
    widget.close()


def test_right_click_on_bus_keeps_selection(qt_app: QtWidgets.QApplication) -> None:
    """Right-clicking a selected bus keeps the existing selection."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='bus context')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.set_selected_buses(buses)
    graphic = widget.graphics_manager.query(buses[0])
    assert isinstance(graphic, BusGraphicItem)
    view = widget.editor_graphics_view
    position: QtCore.QPoint = view.mapFromScene(graphic.mapToScene(QtCore.QPointF(60, 10)))
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.RightButton, pos=position)
    assert len(widget.get_selected_buses()) == 2
    event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                             position, view.viewport().mapToGlobal(position))
    driver: _GroupMenuDriver = _GroupMenuDriver(action_name='Group selected buses')
    driver.timeout.start(2000)
    QtCore.QTimer.singleShot(0, driver.select_action)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)
    driver.timeout.stop()
    assert driver.found and len(diagram.groups) == 1
    qt_app.processEvents()
    widget.close()
    qt_app.processEvents()


def test_mouse_selection_on_group(qt_app: QtWidgets.QApplication) -> None:
    """Left-click changes the selection and right-click keeps it."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    diagram: SchematicDiagram = SchematicDiagram(name='selection on group')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[buses[0].idtag, buses[1].idtag], x=300, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes()
    widget.set_selected_buses([buses[2]])
    view = widget.editor_graphics_view
    position: QtCore.QPoint = view.mapFromScene(QtCore.QPointF(group.x, group.y + 35))
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=position)
    assert not widget.get_selected_buses()
    assert widget._group_graphics[group.idtag].isSelected()
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.RightButton, pos=position)
    assert widget._group_graphics[group.idtag].isSelected()
    widget.close()


def test_select_and_drag_virtual_nodes(qt_app: QtWidgets.QApplication) -> None:
    """Select virtual nodes with the marquee and drag them together.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: list[Bus] = [grid.add_bus(Bus(name=f'outside {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='virtual selection')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    for bus in outside:
        grid.add_line(Line(bus_from=inside, bus_to=bus))
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes()
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    viewport: QtWidgets.QWidget = view.viewport()
    start: QtCore.QPoint = QtCore.QPoint(2, 2)
    end: QtCore.QPoint = viewport.rect().bottomRight() - QtCore.QPoint(2, 2)
    QtTest.QTest.mousePress(viewport, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.ControlModifier,
                            pos=start)
    QtTest.QTest.mouseMove(viewport, end, delay=10)
    QtTest.QTest.mouseRelease(viewport, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.ControlModifier,
                              pos=end)
    nodes: list[VirtualNodeGraphic] = [widget._virtual_node_graphics[bus.idtag] for bus in outside]
    assert all(node.isSelected() for node in nodes)
    old_positions: list[QtCore.QPointF] = [node.pos() for node in nodes]
    point: QtCore.QPoint = view.mapFromScene(nodes[0].mapToScene(QtCore.QPointF(0, 15)))
    QtTest.QTest.mousePress(viewport, QtCore.Qt.MouseButton.LeftButton, pos=point)
    QtTest.QTest.mouseMove(viewport, point + QtCore.QPoint(30, 20), delay=10)
    QtTest.QTest.mouseRelease(viewport, QtCore.Qt.MouseButton.LeftButton, pos=point + QtCore.QPoint(30, 20))
    displacement: QtCore.QPointF = nodes[0].pos() - old_positions[0]
    assert displacement.manhattanLength() > 0
    assert (nodes[1].pos() - old_positions[1] - displacement).manhattanLength() < 1e-6
    assert all(node.node.x == node.pos().x() and node.node.y == node.pos().y() for node in nodes)
    widget.close()


def test_ctrl_drag_still_selects_buses(qt_app: QtWidgets.QApplication) -> None:
    """Preserving a plain canvas click does not disable rubber-band selection."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='rubber band')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes()
    view = widget.editor_graphics_view
    viewport: QtWidgets.QWidget = view.viewport()
    start: QtCore.QPoint = QtCore.QPoint(2, 2)
    end: QtCore.QPoint = viewport.rect().bottomRight() - QtCore.QPoint(2, 2)
    QtTest.QTest.mousePress(viewport, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.ControlModifier,
                            pos=start)
    QtTest.QTest.mouseMove(viewport, end, delay=10)
    QtTest.QTest.mouseRelease(viewport, QtCore.Qt.MouseButton.LeftButton, QtCore.Qt.KeyboardModifier.ControlModifier,
                              pos=end)
    assert len(widget.get_selected_buses()) == 2
    widget.close()


def test_group_follows_schematic_theme(qt_app: QtWidgets.QApplication) -> None:
    """A theme change recolours both the circle and its label."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='theme')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[bus.idtag for bus in buses], x=250, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    old_palette: QtGui.QPalette = QtGui.QPalette(widget.palette())
    palette: QtGui.QPalette = QtGui.QPalette(old_palette)
    text_color: QtGui.QColor = QtGui.QColor(15, 35, 55)
    background_color: QtGui.QColor = QtGui.QColor(225, 235, 245)
    palette.setColor(QtGui.QPalette.ColorGroup.Active, QtGui.QPalette.ColorRole.Text, text_color)
    palette.setColor(QtGui.QPalette.ColorGroup.Active, QtGui.QPalette.ColorRole.Window, background_color)
    try:
        widget.setPalette(palette)
        widget.recolour_mode()
        graphic = widget._group_graphics[group.idtag]
        assert graphic.pen().color() == text_color
        assert graphic.label.defaultTextColor() == text_color
        assert graphic.brush().color() == background_color
    finally:
        widget.setPalette(old_palette)
        widget.recolour_mode()
        widget.close()


def test_group_context_menu_ungroups(qt_app: QtWidgets.QApplication) -> None:
    """Dragging and ungrouping the circle restores the translated buses."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='context menu')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[bus.idtag for bus in buses], x=250, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes()
    view = widget.editor_graphics_view
    position: QtCore.QPoint = view.mapFromScene(QtCore.QPointF(group.x, group.y + 40))
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=position)
    QtTest.QTest.mouseMove(view.viewport(), position + QtCore.QPoint(40, 0), delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton,
                              pos=position + QtCore.QPoint(40, 0))
    qt_app.processEvents()
    assert group.x > 250
    displacement: float = group.x - 250
    position = view.mapFromScene(QtCore.QPointF(group.x, group.y))
    global_position: QtCore.QPoint = view.viewport().mapToGlobal(position)
    event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                             position, global_position)
    driver: _GroupMenuDriver = _GroupMenuDriver(action_name='Ungroup')
    driver.timeout.start(2000)
    QtCore.QTimer.singleShot(0, driver.select_action)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)
    driver.timeout.stop()
    assert driver.found
    assert 'Expand' not in driver.action_names
    assert all(driver.action_icons[name] for name in ('Rename', 'Change colour', 'Use theme colour',
                                                       'New diagram from group', 'Ungroup'))
    assert not diagram.groups
    assert all(widget.graphics_manager.query(bus).isVisible() for bus in buses)
    assert abs(diagram.query_point(buses[0]).x - (100 + displacement)) < 0.01
    widget.close()


def test_create_diagram_from_group_menu(qt_app: QtWidgets.QApplication) -> None:
    """A group's menu creates an independent diagram with its internal layout."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    load: Load = grid.add_load(bus=buses[0])
    internal: Line = grid.add_line(Line(bus_from=buses[0], bus_to=buses[1]))
    boundary: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[2]))
    diagram: SchematicDiagram = SchematicDiagram(name='original')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=load, x=120, y=250, w=40, h=40)
    diagram.set_dock(load, {'auto_layout': False, 'nexus_route_points': [(120, 250), (120, 120)]})
    diagram.update_graphic_location(api_object=internal)
    diagram.set_branch_route_points(internal, [(100, 120), (250, 220), (400, 120)],
                                    kind='manual-polyline', locked=True)
    diagram.update_graphic_location(api_object=boundary)
    diagram.set_branch_route_points(boundary, [(400, 120), (550, 200), (700, 120)],
                                    kind='manual-polyline', locked=True)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[buses[0].idtag, buses[1].idtag], x=300, y=100)
    diagram.add_group(group)
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget._group_graphics[group.idtag].setPos(350, 125)
    widget.center_nodes()
    view = widget.editor_graphics_view
    position: QtCore.QPoint = view.mapFromScene(QtCore.QPointF(group.x, group.y))
    event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                             position, view.viewport().mapToGlobal(position))
    driver: _GroupMenuDriver = _GroupMenuDriver(action_name='New diagram from group')
    driver.timeout.start(2000)
    QtCore.QTimer.singleShot(0, driver.select_action)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)
    driver.timeout.stop()
    assert driver.found
    copied: SchematicDiagram | None = gui.new_diagram
    assert copied is not None and copied.name == 'area'
    assert copied.query_point(buses[0]).x == 150
    assert copied.query_point(buses[1]).x == 450
    assert copied.query_point(buses[2]) is None
    assert copied.query_point(load).x == 170
    assert copied.query_point(boundary) is not None
    assert copied.get_branch_route_record(boundary).locked
    assert len(copied.virtual_nodes) == 1
    assert copied.virtual_nodes[0].bus_ids == [buses[2].idtag]
    assert copied.get_branch_route_points(internal) == [(150, 145), (300, 245), (450, 145)]
    assert copied.get_branch_route_record(internal).locked
    assert diagram.query_point(buses[0]).x == 100
    assert diagram.get_branch_route_points(internal) == [(100, 120), (250, 220), (400, 120)]
    assert group in diagram.groups and group.collapsed
    assert gui.new_widget is not None
    assert isinstance(gui.new_widget.graphics_manager.query(boundary), LineGraphicItem)
    gui.new_widget.close()
    widget.close()


def test_partial_schematic_virtual_endpoint_round_trip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Show and persist both directions of a connection to a missing bus.

    :param qt_app: Application used to create the schematic.
    :param tmp_path: Directory for the project round trip.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    forward: Line = grid.add_line(Line(name='forward', bus_from=inside, bus_to=outside))
    reverse: Line = grid.add_line(Line(name='reverse', bus_from=outside, bus_to=inside))
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    node: VirtualNodeGraphic = widget._virtual_node_graphics[outside.idtag]
    assert node.node.name == 'outside'
    assert diagram.query_point(outside) is None
    assert diagram.query_point(forward) is not None and diagram.query_point(reverse) is not None
    assert widget.graphics_manager.query(outside) is None
    assert isinstance(widget.graphics_manager.query(forward), LineGraphicItem)
    assert isinstance(widget.graphics_manager.query(reverse), LineGraphicItem)
    widget.center_nodes()
    viewport: QtWidgets.QWidget = widget.editor_graphics_view.viewport()
    point: QtCore.QPoint = widget.editor_graphics_view.mapFromScene(node.scenePos())
    old_position: QtCore.QPointF = node.pos()
    QtTest.QTest.mousePress(viewport, QtCore.Qt.MouseButton.LeftButton, pos=point)
    QtTest.QTest.mouseMove(viewport, point + QtCore.QPoint(30, 20))
    QtTest.QTest.mouseRelease(viewport, QtCore.Qt.MouseButton.LeftButton, pos=point + QtCore.QPoint(30, 20))
    assert node.pos() != old_position
    node.setPos(525, 325)
    assert node.node.x == 525 and node.node.y == 325
    forward_graphic: LineGraphicItem = widget.graphics_manager.query(forward)
    assert (forward_graphic.pos2 - node.terminal.mapToScene(node.terminal.rect().center())).manhattanLength() < 1e-6
    assert forward.bus_to is outside and reverse.bus_from is outside
    assert diagram.get_attachment(forward, 'to').get('owner_device_id') == outside.idtag
    assert diagram.get_attachment(reverse, 'from').get('owner_device_id') == outside.idtag
    output: Path = tmp_path / 'virtual-node.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    restored: SchematicDiagram = loaded.diagrams[0]
    restored_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=restored)
    restored_node: VirtualNodeGraphic = restored_widget._virtual_node_graphics[outside.idtag]
    assert restored_node.pos() == QtCore.QPointF(525, 325)
    assert restored.query_point(loaded.buses[1]) is None
    assert isinstance(restored_widget.graphics_manager.query(loaded.lines[0]), LineGraphicItem)
    assert isinstance(restored_widget.graphics_manager.query(loaded.lines[1]), LineGraphicItem)
    # Adding the actual bus replaces its virtual endpoint without changing the circuit.
    bus_graphic: BusGraphicItem = restored_widget.add_api_bus(loaded.buses[1], injections_by_tpe=dict())
    assert not restored.virtual_nodes
    assert restored_widget.graphics_manager.query(loaded.lines[0]).get_terminal_to() is bus_graphic.terminal
    assert restored_widget.graphics_manager.query(loaded.lines[1]).get_terminal_from() is bus_graphic.terminal
    assert loaded.lines[0].bus_to is loaded.buses[1] and loaded.lines[1].bus_from is loaded.buses[1]
    restored_widget.close()
    widget.close()


def test_virtual_bus_context_menu_expands_and_navigates(qt_app: QtWidgets.QApplication) -> None:
    """Navigate from a virtual bus or expand it in place with its nearby equipment.

    :param qt_app: Application used to deliver the context-menu events.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    lines: list[Line] = [grid.add_line(Line(bus_from=buses[index], bus_to=buses[index + 1])) for index in range(3)]
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    diagram.update_graphic_location(api_object=buses[0], x=100, y=100, w=180, h=40)
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    node: VirtualNodeGraphic = widget._virtual_node_graphics[buses[1].idtag]
    node.setPos(600, 300)
    widget.center_nodes()
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    for action_name in ('New diagram from here', 'Expand schematic'):
        scene_point: QtCore.QPointF = (node.label.mapToScene(node.label.boundingRect().center())
                                       if action_name == 'New diagram from here' else node.scenePos())
        point: QtCore.QPoint = view.mapFromScene(scene_point)
        QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.RightButton, pos=point)
        event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                                 point, view.viewport().mapToGlobal(point))
        driver: _GroupMenuDriver = _GroupMenuDriver(action_name=action_name)
        driver.timeout.start(2000)
        QtCore.QTimer.singleShot(0, driver.select_action)
        QtWidgets.QApplication.sendEvent(view.viewport(), event)
        driver.timeout.stop()
        assert driver.found
    assert gui.navigation_bus is buses[1]
    root_graphic: BusGraphicItem = widget.graphics_manager.query(buses[1])
    assert isinstance(root_graphic, BusGraphicItem)
    root_center: QtCore.QPointF = root_graphic.mapToScene(root_graphic.rect().center())
    assert (root_center - QtCore.QPointF(600, 300)).manhattanLength() < 1e-6
    assert widget.graphics_manager.query(buses[2]) is not None
    assert widget.graphics_manager.query(lines[1]) is not None
    assert buses[1].idtag not in widget._virtual_node_graphics
    assert buses[3].idtag in widget._virtual_node_graphics
    assert diagram.query_point(buses[0]).x == 100
    assert len(grid.buses) == 4 and len(grid.lines) == 3
    widget.close()


def test_virtual_bus_creates_separate_vicinity_diagram(qt_app: QtWidgets.QApplication) -> None:
    """Use the existing depth dialog to create a separate navigable schematic.

    :param qt_app: Application used to deliver the dialog event.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    for index in range(2):
        grid.add_line(Line(bus_from=buses[index], bus_to=buses[index + 1]))
    diagram: SchematicDiagram = SchematicDiagram(name='original')
    diagram.update_graphic_location(api_object=buses[0], x=100, y=100, w=180, h=40)
    grid.add_diagram(diagram)
    gui: _VirtualNavigationGui = _VirtualNavigationGui(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    widget.show()
    qt_app.processEvents()
    node: VirtualNodeGraphic = widget._virtual_node_graphics[buses[1].idtag]
    driver: _VicinityDialogDriver = _VicinityDialogDriver()
    QtCore.QTimer.singleShot(0, driver.accept)
    node.new_diagram_from_here()
    assert gui.new_diagram is not None and gui.new_diagram is not diagram
    assert gui.new_diagram.query_point(buses[1]) is not None
    assert gui.new_diagram.query_point(buses[2]) is not None
    assert diagram.query_point(buses[1]) is None
    assert buses[1].idtag in widget._virtual_node_graphics
    assert gui.new_widget is not None
    assert gui.active_widget is gui.new_widget
    gui.new_widget.close()
    widget.close()


def test_virtual_navigation_cancels_after_project_replacement(qt_app: QtWidgets.QApplication) -> None:
    """Do not add an old project's vicinity diagram to its replacement.

    :param qt_app: Application used to deliver the dialog event.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name='original'))
    gui: _VirtualNavigationGui = _VirtualNavigationGui(grid)
    driver: _ReplaceCircuitDuringVicinityDialog = _ReplaceCircuitDuringVicinityDialog(gui)
    QtCore.QTimer.singleShot(0, driver.accept)
    gui.diagrams_tab.new_bus_branch_diagram_from_bus(bus)
    assert gui.circuit is not grid
    assert gui.new_diagram is None


def test_virtual_group_is_not_treated_as_a_bus(qt_app: QtWidgets.QApplication) -> None:
    """A group endpoint with one boundary bus does not expose bus navigation.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    grid.add_line(Line(bus_from=inside, bus_to=outside))
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    node_data: DiagramVirtualNode = DiagramVirtualNode(name='other group', bus_ids=[outside.idtag], x=400, y=100,
                                                       target_group_id='group-id')
    assert diagram.add_virtual_node(node_data)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    qt_app.processEvents()
    assert widget._virtual_node_graphics[outside.idtag].get_represented_bus() is None
    widget.close()


def test_virtual_group_context_menu_navigates_to_source(qt_app: QtWidgets.QApplication) -> None:
    """Open a group endpoint's source diagram through its context menu.

    :param qt_app: Application used to deliver the context-menu event.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    grid.add_line(Line(bus_from=inside, bus_to=outside))
    source: SchematicDiagram = SchematicDiagram(name='source')
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    node_data: DiagramVirtualNode = DiagramVirtualNode(name='other group', bus_ids=[outside.idtag], x=400, y=100,
                                                       target_diagram_id=source.idtag, target_group_id='group-id')
    assert diagram.add_virtual_node(node_data)
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    source_widget: SchematicWidget = SchematicWidget(gui=gui, diagram=source)
    gui.diagrams_tab.diagram_widgets_list.append(source_widget)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    widget.center_nodes()
    qt_app.processEvents()
    node: VirtualNodeGraphic = widget._virtual_node_graphics[outside.idtag]
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    point: QtCore.QPoint = view.mapFromScene(node.label.mapToScene(node.label.boundingRect().center()))
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.RightButton, pos=point)
    event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                             point, view.viewport().mapToGlobal(point))
    driver: _GroupMenuDriver = _GroupMenuDriver(action_name='Open source diagram')
    driver.timeout.start(2000)
    QtCore.QTimer.singleShot(0, driver.select_action)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)
    driver.timeout.stop()
    assert driver.found
    assert 'Expand schematic' not in driver.action_names
    assert gui.new_widget is source_widget
    source_widget.close()
    widget.close()


class _DisposeVirtualMenuDriver:
    """Dispose the owning schematic while its virtual-node menu is open."""

    __slots__ = ('widget', 'found')

    def __init__(self, widget: SchematicWidget) -> None:
        """Store the schematic to dispose.

        :param widget: Diagram owning the active menu.
        :return: None.
        """
        self.widget: SchematicWidget = widget
        self.found: bool = False

    def dispose_and_select(self) -> None:
        """Clear the scene before choosing an action from its open menu.

        :return: None.
        """
        menu: QtWidgets.QWidget | None = QtWidgets.QApplication.activePopupWidget()
        if isinstance(menu, QtWidgets.QMenu):
            self.found = True
            self.widget.prepare_to_delete()
            QtTest.QTest.mouseClick(menu, QtCore.Qt.MouseButton.LeftButton,
                                    pos=menu.actionGeometry(menu.actions()[0]).center())
        else:
            pass


def run_virtual_menu_disposal() -> None:
    """Exercise diagram disposal during a virtual-node menu in a subprocess.

    :return: None.
    """
    faulthandler.enable()
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    grid.add_line(Line(bus_from=inside, bus_to=outside))
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    widget.center_nodes()
    app.processEvents()
    node: VirtualNodeGraphic = widget._virtual_node_graphics[outside.idtag]
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    point: QtCore.QPoint = view.mapFromScene(node.scenePos())
    event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                             point, view.viewport().mapToGlobal(point))
    driver: _DisposeVirtualMenuDriver = _DisposeVirtualMenuDriver(widget)
    QtCore.QTimer.singleShot(0, driver.dispose_and_select)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)
    assert gui.navigation_bus is None
    assert diagram.query_point(outside) is None
    widget.close()
    widget.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)


def test_virtual_menu_survives_diagram_disposal() -> None:
    """Detect native crashes and stale actions during nested menu execution.

    :return: None.
    """
    context: multiprocessing.context.BaseContext = multiprocessing.get_context('spawn')
    process: multiprocessing.Process = context.Process(target=run_virtual_menu_disposal)
    process.start()
    process.join(45.0)
    if process.is_alive():
        process.terminate()
        process.join(5.0)
        raise AssertionError('Virtual-node menu lifecycle subprocess timed out')
    else:
        assert process.exitcode == 0, f'Virtual-node menu lifecycle process exited with {process.exitcode}'


class _DisposeGroupRenameDriver:
    """Clear the scene while the group rename dialog is active."""

    __slots__ = ('widget', 'found')

    def __init__(self, widget: SchematicWidget) -> None:
        """Store the diagram whose group is being renamed.

        :param widget: Diagram containing the group.
        :return: None.
        """
        self.widget: SchematicWidget = widget
        self.found: bool = False

    def select_rename(self) -> None:
        """Choose Rename and schedule disposal inside the dialog's event loop.

        :return: None.
        """
        menu: QtWidgets.QWidget | None = QtWidgets.QApplication.activePopupWidget()
        if isinstance(menu, QtWidgets.QMenu):
            QtCore.QTimer.singleShot(0, self.dispose_and_accept)
            QtTest.QTest.mouseClick(menu, QtCore.Qt.MouseButton.LeftButton,
                                    pos=menu.actionGeometry(menu.actions()[0]).center())
        else:
            pass

    def dispose_and_accept(self) -> None:
        """Destroy the group and accept a changed name.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        if isinstance(dialog, QtWidgets.QInputDialog):
            self.found = True
            self.widget.prepare_to_delete()
            dialog.setTextValue('stale name')
            dialog.accept()
        else:
            pass


def run_group_menu_disposal(during_dialog: bool = False) -> None:
    """Discard a group menu action after its scene has been cleared.

    :param during_dialog: Dispose during the rename dialog instead of the menu.
    :return: None.
    """
    faulthandler.enable()
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name='inside'))
    diagram: SchematicDiagram = SchematicDiagram(name='group')
    diagram.update_graphic_location(api_object=bus, x=100, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[bus.idtag], x=250, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    widget.center_nodes()
    app.processEvents()
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    point: QtCore.QPoint = view.mapFromScene(QtCore.QPointF(group.x, group.y))
    event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                             point, view.viewport().mapToGlobal(point))
    if during_dialog:
        rename_driver: _DisposeGroupRenameDriver = _DisposeGroupRenameDriver(widget)
        QtCore.QTimer.singleShot(0, rename_driver.select_rename)
    else:
        menu_driver: _DisposeVirtualMenuDriver = _DisposeVirtualMenuDriver(widget)
        QtCore.QTimer.singleShot(0, menu_driver.dispose_and_select)
    QtWidgets.QApplication.sendEvent(view.viewport(), event)
    if during_dialog:
        assert rename_driver.found
    else:
        assert menu_driver.found
    assert group.name == 'area'
    widget.close()
    widget.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)


def test_group_menu_survives_diagram_disposal() -> None:
    """Detect stale group actions and native crashes in a subprocess.

    :return: None.
    """
    context: multiprocessing.context.BaseContext = multiprocessing.get_context('spawn')
    process: multiprocessing.Process = context.Process(target=run_group_menu_disposal)
    process.start()
    process.join(45.0)
    if process.is_alive():
        process.terminate()
        process.join(5.0)
        raise AssertionError('Group menu lifecycle subprocess timed out')
    else:
        assert process.exitcode == 0, f'Group menu lifecycle process exited with {process.exitcode}'


def test_group_rename_survives_diagram_disposal() -> None:
    """Ignore an accepted rename after the owning scene is destroyed.

    :return: None.
    """
    context: multiprocessing.context.BaseContext = multiprocessing.get_context('spawn')
    process: multiprocessing.Process = context.Process(target=run_group_menu_disposal, args=(True,))
    process.start()
    process.join(45.0)
    if process.is_alive():
        process.terminate()
        process.join(5.0)
        raise AssertionError('Group rename lifecycle subprocess timed out')
    else:
        assert process.exitcode == 0, f'Group rename lifecycle process exited with {process.exitcode}'


def test_group_detail_uses_one_virtual_node_for_external_group(qt_app: QtWidgets.QApplication) -> None:
    """Keep external group connections on a shared diagram-only endpoint.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    lines: list[Line] = [grid.add_line(Line(bus_from=buses[0], bus_to=bus)) for bus in buses[1:]]
    diagram: SchematicDiagram = SchematicDiagram(name='overview')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    for line in lines:
        diagram.update_graphic_location(api_object=line)
    internal: DiagramGroup = DiagramGroup(name='inside', bus_ids=[buses[0].idtag], x=100, y=100)
    external: DiagramGroup = DiagramGroup(name='outside', bus_ids=[bus.idtag for bus in buses[1:]], x=700, y=100)
    assert diagram.add_group(internal) and diagram.add_group(external)
    diagram.grouped_overview = True
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    widget.show()
    qt_app.processEvents()
    detail: SchematicDiagram = widget.create_schematic_from_group(internal)
    assert len(detail.virtual_nodes) == 1
    assert detail.virtual_nodes[0].name == 'outside'
    assert detail.virtual_nodes[0].target_diagram_id == diagram.idtag
    assert detail.virtual_nodes[0].target_group_id == external.idtag
    assert set(detail.virtual_nodes[0].bus_ids) == {bus.idtag for bus in buses[1:]}
    inside_location: GraphicLocation = detail.query_point(buses[0])
    assert QtCore.QLineF(QtCore.QPointF(inside_location.x, inside_location.y),
                         QtCore.QPointF(detail.virtual_nodes[0].x, detail.virtual_nodes[0].y)).length() <= 301.0
    detail_widget: SchematicWidget = SchematicWidget(gui=gui, diagram=detail)
    assert detail_widget._virtual_node_graphics[buses[1].idtag] is detail_widget._virtual_node_graphics[buses[2].idtag]
    assert all(isinstance(detail_widget.graphics_manager.query(line), LineGraphicItem) for line in lines)
    real_bus: BusGraphicItem = detail_widget.add_api_bus(buses[1], injections_by_tpe=dict())
    assert detail_widget.graphics_manager.query(lines[0]).get_terminal_to() is real_bus.terminal
    assert detail_widget.graphics_manager.query(lines[1]).get_terminal_to() is detail_widget._virtual_node_graphics[
        buses[2].idtag].terminal
    assert detail.virtual_nodes[0].bus_ids == [buses[2].idtag]
    detail_widget.close()
    widget.close()


def test_grouped_partial_schematic_keeps_virtual_boundary(qt_app: QtWidgets.QApplication) -> None:
    """Keep an external endpoint visible before and after expanding a group.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    branch: Line = grid.add_line(Line(bus_from=inside, bus_to=outside))
    diagram: SchematicDiagram = SchematicDiagram(name='grouped partial')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=branch)
    group: DiagramGroup = DiagramGroup(name='inside group', bus_ids=[inside.idtag], x=200, y=120)
    assert diagram.add_group(group)
    diagram.grouped_overview = True
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    assert outside.idtag in widget._virtual_node_graphics
    assert len(widget._overview_connections) == 1
    widget.expand_diagram_group(group, remove=True)
    assert isinstance(widget.graphics_manager.query(branch), LineGraphicItem)
    assert outside.idtag in widget._virtual_node_graphics
    widget.close()


def test_selection_schematic_includes_boundary_branch(qt_app: QtWidgets.QApplication) -> None:
    """A schematic made from selected buses keeps connections to unselected buses.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    branch: Line = grid.add_line(Line(bus_from=inside, bus_to=outside))
    diagram: SchematicDiagram = SchematicDiagram(name='original')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=outside, x=500, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=branch)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget.set_selected_buses([inside])
    partial: SchematicDiagram = widget.create_schematic_from_selection()
    assert partial.query_point(inside) is not None
    assert partial.query_point(outside) is None
    assert partial.query_point(branch) is not None
    assert partial.virtual_nodes[0].bus_ids == [outside.idtag]
    partial_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=partial)
    assert isinstance(partial_widget.graphics_manager.query(branch), LineGraphicItem)
    partial_widget.close()
    widget.close()


def test_add_partial_schematic_includes_virtual_endpoint(qt_app: QtWidgets.QApplication) -> None:
    """Add a partial schematic to an existing canvas with its boundary intact.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    branch: Line = grid.add_line(Line(bus_from=inside, bus_to=outside))
    partial: SchematicDiagram = SchematicDiagram(name='partial')
    partial.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    partial.update_graphic_location(api_object=branch)
    diagram: SchematicDiagram = SchematicDiagram(name='destination')
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.draw_additional_diagram(partial)
    qt_app.processEvents()
    assert diagram.query_point(inside) is not None
    assert diagram.query_point(branch) is not None
    assert len(diagram.virtual_nodes) == 1
    assert diagram.virtual_nodes[0].bus_ids == [outside.idtag]
    assert isinstance(widget.graphics_manager.query(branch), LineGraphicItem)
    widget.close()


def test_virtual_nodes_preserve_three_terminal_converter(qt_app: QtWidgets.QApplication) -> None:
    """Connect missing converter terminals and replace one with a real bus.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    positive: Bus = grid.add_bus(Bus(name='positive', is_dc=True))
    negative: Bus = grid.add_bus(Bus(name='negative', is_dc=True))
    ac: Bus = grid.add_bus(Bus(name='ac'))
    converter: VSC = VSC(bus_from=positive, bus_to=ac, bus_dc_n=negative)
    grid.add_vsc(converter)
    diagram: SchematicDiagram = SchematicDiagram(name='partial converter')
    diagram.update_graphic_location(api_object=ac, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=converter, x=300, y=300, w=80, h=80)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic: VscGraphicItem3Term = widget.graphics_manager.query(converter)
    assert isinstance(graphic, VscGraphicItem3Term)
    assert graphic.conn_line_dc_p is not None and graphic.conn_line_dc_n is not None
    assert len(diagram.virtual_nodes) == 2
    bus_graphic: BusGraphicItem = widget.add_api_bus(positive, injections_by_tpe=dict())
    assert graphic.conn_line_dc_p.get_terminal_from() is bus_graphic.terminal
    assert negative.idtag in widget._virtual_node_graphics
    assert converter.bus_from is positive and converter.bus_dc_n is negative
    widget.close()


def test_expand_virtual_third_converter_terminal(qt_app: QtWidgets.QApplication) -> None:
    """Follow a three-terminal converter from its third bus when expanding.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    positive: Bus = grid.add_bus(Bus(name='positive', is_dc=True))
    negative: Bus = grid.add_bus(Bus(name='negative', is_dc=True))
    ac: Bus = grid.add_bus(Bus(name='ac'))
    converter: VSC = VSC(bus_from=positive, bus_to=ac, bus_dc_n=negative)
    grid.add_vsc(converter)
    diagram: SchematicDiagram = SchematicDiagram(name='converter')
    diagram.update_graphic_location(api_object=ac, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=converter, x=300, y=300, w=80, h=80)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget._virtual_node_graphics[negative.idtag].expand_from_here()
    graphic: VscGraphicItem3Term = widget.graphics_manager.query(converter)
    assert isinstance(graphic, VscGraphicItem3Term)
    assert widget.graphics_manager.query(negative) is not None
    assert widget.graphics_manager.query(positive) is not None
    assert graphic.conn_line_ac is not None and graphic.conn_line_dc_p is not None and graphic.conn_line_dc_n is not None
    assert not diagram.virtual_nodes
    assert converter.bus_dc_n is negative
    widget.close()


def test_grouped_partial_converter_preserves_virtual_terminals(qt_app: QtWidgets.QApplication) -> None:
    """Draw all converter terminals when its visible bus is grouped.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    positive: Bus = grid.add_bus(Bus(name='positive', is_dc=True))
    negative: Bus = grid.add_bus(Bus(name='negative', is_dc=True))
    ac: Bus = grid.add_bus(Bus(name='ac'))
    converter: VSC = VSC(bus_from=positive, bus_to=ac, bus_dc_n=negative)
    grid.add_vsc(converter)
    diagram: SchematicDiagram = SchematicDiagram(name='grouped partial converter')
    diagram.update_graphic_location(api_object=ac, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=converter, x=300, y=300, w=80, h=80)
    group: DiagramGroup = DiagramGroup(name='ac group', bus_ids=[ac.idtag], x=100, y=100)
    assert diagram.add_group(group)
    diagram.grouped_overview = True
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic: VscGraphicItem3Term = widget.graphics_manager.query(converter)
    assert isinstance(graphic, VscGraphicItem3Term)
    assert graphic.conn_line_dc_p is not None and graphic.conn_line_dc_n is not None
    assert len(widget._overview_connections) == 1
    widget.expand_diagram_group(group, remove=True)
    assert graphic.conn_line_ac is not None
    assert len(widget._virtual_node_graphics) == 2
    widget.close()


def test_group_detail_preserves_boundary_transformer_windings(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Show missing winding buses through virtual nodes in a group detail.

    :param qt_app: Application used to create the schematic.
    :param tmp_path: Directory for the project round trip.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    transformer: Transformer3W = Transformer3W(bus1=buses[0], bus2=buses[1], bus3=buses[2])
    grid.add_transformer3w(transformer)
    diagram: SchematicDiagram = SchematicDiagram(name='source')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=transformer, x=300, y=300, w=80, h=80)
    group: DiagramGroup = DiagramGroup(name='inside', bus_ids=[buses[0].idtag], x=100, y=100)
    assert diagram.add_group(group)
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    widget.show()
    qt_app.processEvents()
    detail: SchematicDiagram = widget.create_schematic_from_group(group)
    assert detail.query_point(transformer) is not None
    assert {node.bus_ids[0] for node in detail.virtual_nodes} == {buses[1].idtag, buses[2].idtag}
    grid.add_diagram(detail)
    output: Path = tmp_path / 'virtual-transformer.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    restored_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=loaded.diagrams[0])
    restored_graphic: Transformer3WGraphicItem = restored_widget.graphics_manager.query(loaded.get_transformers3w()[0])
    assert isinstance(restored_graphic, Transformer3WGraphicItem)
    assert all(connection is not None for connection in restored_graphic.connection_lines)
    restored_widget.close()
    detail_widget: SchematicWidget = SchematicWidget(gui=gui, diagram=detail)
    graphic: Transformer3WGraphicItem = detail_widget.graphics_manager.query(transformer)
    assert isinstance(graphic, Transformer3WGraphicItem)
    assert all(connection is not None for connection in graphic.connection_lines)
    # A virtual winding endpoint can be replaced by its actual bus later.
    bus_graphic: BusGraphicItem = detail_widget.add_api_bus(buses[1], injections_by_tpe=dict())
    assert graphic.connection_lines[1].get_terminal_to() is bus_graphic.terminal
    assert transformer.bus2 is buses[1]
    detail_widget.close()
    # The same boundary remains visible when the partial diagram is grouped again.
    nested: DiagramGroup = DiagramGroup(name='inside again', bus_ids=[buses[0].idtag], x=100, y=100)
    assert detail.add_group(nested)
    detail.grouped_overview = True
    grouped_widget: SchematicWidget = SchematicWidget(gui=gui, diagram=detail)
    assert len(grouped_widget._overview_connections) >= 1
    assert buses[2].idtag in grouped_widget._virtual_node_graphics
    grouped_widget.close()
    widget.close()


def test_many_boundary_nodes_stay_near_their_bus(qt_app: QtWidgets.QApplication) -> None:
    """Place every new boundary endpoint near the bus it connects to.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    inside: Bus = grid.add_bus(Bus(name='inside'))
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    for index in range(20):
        outside: Bus = grid.add_bus(Bus(name=f'outside {index}'))
        grid.add_line(Line(bus_from=inside, bus_to=outside))
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    assert len(diagram.virtual_nodes) == 20
    for node in diagram.virtual_nodes:
        assert QtCore.QLineF(QtCore.QPointF(100, 100), QtCore.QPointF(node.x, node.y)).length() <= 301.0
    widget.close()


def test_partial_schematic_preserves_multiwinding_boundary(qt_app: QtWidgets.QApplication) -> None:
    """Represent external buses on every winding of a partial transformer.

    :param qt_app: Application used to create the schematic.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    transformer: TransformerNW = TransformerNW(buses=buses)
    grid.add_transformer_nw(transformer)
    diagram: SchematicDiagram = SchematicDiagram(name='partial transformer')
    diagram.update_graphic_location(api_object=buses[0], x=100, y=100, w=180, h=40)
    diagram.add_boundary_branches(grid)
    diagram.ensure_virtual_nodes()
    assert len(diagram.virtual_nodes) == 3
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic: TransformerNWGraphicItem = widget.graphics_manager.query(transformer)
    assert isinstance(graphic, TransformerNWGraphicItem)
    assert all(connection is not None for connection in graphic.connection_lines)
    actual: BusGraphicItem = widget.add_api_bus(buses[1], injections_by_tpe=dict())
    assert graphic.connection_lines[1].get_terminal_to() is actual.terminal
    widget.close()


def test_schematic_toolbar_controls_its_own_canvas(qt_app: QtWidgets.QApplication) -> None:
    """Toolbar actions operate on their schematic without changing another view.

    :param qt_app: Application used to deliver toolbar and keyboard events.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    first: SchematicWidget = SchematicWidget(gui=gui, diagram=SchematicDiagram(name='first'))
    second: SchematicWidget = SchematicWidget(gui=gui, diagram=SchematicDiagram(name='second'))
    first.resize(1000, 600)
    second.resize(1000, 600)
    first.show()
    second.show()
    qt_app.processEvents()
    actions: list[QtGui.QAction] = [action for action in first.schematic_toolbar.actions()
                                    if not action.isSeparator() and not isinstance(action, QtWidgets.QWidgetAction)]
    names: list[str] = [action.text() for action in actions]
    assert 'Schematic settings' in names and 'Automatic grid layout' in names
    assert 'Group selected buses' not in names and 'Delete selected' not in names
    assert all(not action.icon().isNull() for action in actions)
    grouped_buttons: list[QtWidgets.QToolButton] = [first.geometry_menu_button, first.grouping_menu_button,
                                                     first.branches_menu_button, first.tags_menu_button,
                                                     first.colour_select_button, first.export_menu_button]
    assert first.schematic_toolbar.iconSize() == QtCore.QSize(16, 16)
    assert all(button.iconSize() == QtCore.QSize(16, 16) for button in grouped_buttons)
    assert not QtGui.QPixmap(':/Icons/icons/schematic_rotate.png').isNull()
    assert not QtGui.QPixmap(':/Icons/icons/schematic_object_colours.png').isNull()
    rotate_action: QtGui.QAction = first.geometry_menu_button.menu().actions()[0]
    assert rotate_action.text() == 'Rotate' and not rotate_action.icon().isNull()
    assert all(button.popupMode() == QtWidgets.QToolButton.ToolButtonPopupMode.MenuButtonPopup
               for button in grouped_buttons)
    grouped_names: set[str] = {action.text() for button in grouped_buttons for action in button.menu().actions()}
    assert {'Automatically group buses', 'Ungroup all groups', 'Reticular branches', 'Straight branches',
            'Enable all results tags', 'Disable all results tags', 'Take picture', 'Record video'}.issubset(grouped_names)
    color_menu: QtWidgets.QMenu | None = first.colour_select_button.menu()
    assert color_menu is not None
    assert [action.text() for action in color_menu.actions()] == ['Color buses by...', 'Color lines by...', 'Select buses by...']
    modal_parents: list[object] = list()
    modal_driver: _ModalCloseDriver = _ModalCloseDriver(modal_parents)
    QtCore.QTimer.singleShot(0, modal_driver.close)
    QtTest.QTest.mouseClick(first.colour_select_button, QtCore.Qt.MouseButton.LeftButton)
    QtCore.QTimer.singleShot(0, modal_driver.close)
    color_menu.actions()[1].trigger()
    driver: _GroupMenuDriver = _GroupMenuDriver(action_name='Select buses by...', modal_parents=modal_parents)
    driver.timeout.start(2000)
    QtCore.QTimer.singleShot(0, driver.select_action)
    option: QtWidgets.QStyleOptionToolButton = QtWidgets.QStyleOptionToolButton()
    first.colour_select_button.initStyleOption(option)
    arrow: QtCore.QRect = first.colour_select_button.style().subControlRect(
        QtWidgets.QStyle.ComplexControl.CC_ToolButton, option,
        QtWidgets.QStyle.SubControl.SC_ToolButtonMenu, first.colour_select_button)
    QtTest.QTest.mouseClick(first.colour_select_button, QtCore.Qt.MouseButton.LeftButton, pos=arrow.center())
    # The arrow opens the menu as a non-blocking popup, so the click returns
    # before the queued driver runs; deliver it while the popup is open.
    qt_app.processEvents()
    driver.timeout.stop()
    assert driver.found
    assert modal_parents == [first, first]
    assert gui.diagram_commands == [('select', first)]
    menu: QtWidgets.QMenu = QtWidgets.QMenu(first)
    first.populate_diagram_context_menu(menu)
    menu_names: set[str] = {action.text() for action in menu.actions() if not action.isSeparator()}
    assert not menu_names.intersection(names) and not menu_names.intersection(grouped_names)
    assert {'Group selected buses', 'Delete selected', 'New schematic from selection'}.issubset(menu_names)
    assert 'Branches drawing style' not in menu_names
    assert not {'Color buses by...', 'Color lines by...', 'Select buses by...'}.intersection(menu_names)
    assert not first.orthogonal_grid_action.isChecked()
    first.orthogonal_grid_action.trigger()
    assert first.diagram.orthogonal_grid_enabled and first.orthogonal_grid_action.isChecked()
    assert not second.diagram.orthogonal_grid_enabled
    first.object_colours_action.trigger()
    assert first.diagram.use_api_colors and first.object_colours_action.isChecked()
    zoom: QtGui.QAction = next(action for action in actions if action.text() == 'Zoom in')
    button: QtWidgets.QWidget | None = first.schematic_toolbar.widgetForAction(zoom)
    assert isinstance(button, QtWidgets.QToolButton)
    first_scale: float = first.editor_graphics_view.transform().m11()
    second_scale: float = second.editor_graphics_view.transform().m11()
    QtTest.QTest.mouseClick(button, QtCore.Qt.MouseButton.LeftButton)
    assert first.editor_graphics_view.transform().m11() > first_scale
    assert second.editor_graphics_view.transform().m11() == second_scale
    first.activateWindow()
    first.editor_graphics_view.setFocus()
    qt_app.processEvents()
    QtTest.QTest.keyClick(first.editor_graphics_view.viewport(), QtCore.Qt.Key.Key_Minus,
                          QtCore.Qt.KeyboardModifier.ControlModifier)
    assert abs(first.editor_graphics_view.transform().m11() - first_scale) < 1e-9
    settings_action: QtGui.QAction = next(action for action in actions if action.text() == 'Schematic settings')
    settings_action.trigger()
    assert first._settings_window is not None and second._settings_window is None
    assert first._settings_window.findChild(QtWidgets.QComboBox, 'palette_comboBox') is None
    assert first._settings_window.findChild(QtWidgets.QCheckBox, 'orthogonal_grid_checkBox') is None
    assert first._settings_window.findChild(QtWidgets.QCheckBox, 'use_schematic_objects_color_checkBox') is None
    assert first.orthogonal_grid_action.isChecked() and first.diagram.orthogonal_grid_enabled
    assert first.object_colours_action.isChecked() and first.diagram.use_api_colors
    first.orthogonal_grid_action.trigger()
    first.object_colours_action.trigger()
    assert not first.orthogonal_grid_action.isChecked() and not first.diagram.orthogonal_grid_enabled
    assert not first.object_colours_action.isChecked() and not first.diagram.use_api_colors
    first.orthogonal_grid_action.trigger()
    first.object_colours_action.trigger()
    assert first.orthogonal_grid_action.isChecked()
    assert first.object_colours_action.isChecked()
    first._settings_window.deleteLater()
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    settings_action.trigger()
    assert first._settings_window is not None and first._settings_window.isVisible()
    replacement: SchematicDiagram = SchematicDiagram(name='replacement')
    first.set_data(replacement)
    assert not first.orthogonal_grid_action.isChecked() and not first.object_colours_action.isChecked()
    first.close()
    second.close()


def test_orthogonal_grid_settings_drag_and_round_trip(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Configure, use, save, and reopen a schematic's snap grid.

    :param qt_app: Application used to deliver mouse events.
    :param tmp_path: Directory for the saved circuit.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name='grid bus'))
    diagram: SchematicDiagram = SchematicDiagram(name='grid')
    diagram.update_graphic_location(api_object=bus, x=100, y=100, w=180, h=40)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    widget.center_nodes()
    widget.show_settings()
    settings = widget._settings_window
    assert settings is not None
    assert not widget.orthogonal_grid_action.isChecked()
    settings.ui.gridSpacingSpinBox.setValue(25.0)
    widget.orthogonal_grid_action.setChecked(True)
    widget.object_colours_action.trigger()
    settings.hide()
    qt_app.processEvents()
    image: QtGui.QImage = QtGui.QImage(100, 100, QtGui.QImage.Format.Format_ARGB32)
    image.fill(QtCore.Qt.GlobalColor.white)
    painter: QtGui.QPainter = QtGui.QPainter(image)
    widget.diagram_scene.drawBackground(painter, QtCore.QRectF(0, 0, 100, 100))
    painter.end()
    assert image.pixelColor(25, 25) != QtGui.QColor('white')
    assert image.pixelColor(12, 12) == QtGui.QColor('white')
    image.fill(QtCore.Qt.GlobalColor.black)
    painter = QtGui.QPainter(image)
    widget.diagram_scene.drawBackground(painter, QtCore.QRectF(0, 0, 100, 100))
    painter.end()
    assert image.pixelColor(25, 25) != QtGui.QColor('black')
    assert image.pixelColor(12, 12) == QtGui.QColor('black')
    graphic: BusGraphicItem = widget.graphics_manager.query(bus)
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    start: QtCore.QPoint = view.mapFromScene(graphic.mapToScene(graphic.rect().center()))
    end: QtCore.QPoint = start + QtCore.QPoint(43, 33)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    assert graphic.pos() != QtCore.QPointF(100, 100)
    assert graphic.scenePos().x() % 25 == 0 and graphic.scenePos().y() % 25 == 0
    assert diagram.query_point(bus).x == graphic.scenePos().x()
    assert diagram.query_point(bus).y == graphic.scenePos().y()
    output: Path = tmp_path / 'orthogonal-grid.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    restored: SchematicDiagram = loaded.diagrams[0]
    assert restored.orthogonal_grid_enabled and restored.orthogonal_grid_spacing == 25.0
    assert restored.use_api_colors
    restored_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=restored)
    assert restored_widget.orthogonal_grid_action.isChecked() and restored_widget.object_colours_action.isChecked()
    restored_widget.close()
    assert restored.copy().orthogonal_grid_spacing == 25.0
    widget.orthogonal_grid_action.setChecked(False)
    assert not diagram.orthogonal_grid_enabled
    image.fill(QtCore.Qt.GlobalColor.white)
    painter = QtGui.QPainter(image)
    widget.diagram_scene.drawBackground(painter, QtCore.QRectF(0, 0, 100, 100))
    painter.end()
    assert image.pixelColor(25, 25) == QtGui.QColor('white')
    start = view.mapFromScene(graphic.mapToScene(graphic.rect().center()))
    end = start + QtCore.QPoint(13, 17)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    assert graphic.scenePos().x() % 25 != 0 or graphic.scenePos().y() % 25 != 0
    widget.close()


def test_orthogonal_grid_snaps_group_and_virtual_bus(qt_app: QtWidgets.QApplication) -> None:
    """Snap both collapsed groups and external bus endpoints while dragging.

    :param qt_app: Application used to deliver mouse events.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    inside: Bus = grid.add_bus(Bus(name='inside'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    grid.add_line(Line(bus_from=inside, bus_to=outside))
    diagram: SchematicDiagram = SchematicDiagram(name='partial')
    diagram.update_graphic_location(api_object=inside, x=100, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='group', bus_ids=[inside.idtag], x=100, y=100)
    assert diagram.add_group(group)
    diagram.orthogonal_grid_enabled = True
    diagram.orthogonal_grid_spacing = 25.0
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes()
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    node: VirtualNodeGraphic = widget._virtual_node_graphics[outside.idtag]
    for item in (node, widget._group_graphics[group.idtag]):
        original: QtCore.QPointF = item.scenePos()
        start: QtCore.QPoint = view.mapFromScene(original)
        end: QtCore.QPoint = start + QtCore.QPoint(37, 28)
        QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
        QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
        QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
        assert item.scenePos() != original
        assert item.scenePos().x() % 25 == 0 and item.scenePos().y() % 25 == 0
    assert node.node.x == node.scenePos().x() and node.node.y == node.scenePos().y()
    assert group.x % 25 == 0 and group.y % 25 == 0
    widget.close()


def test_orthogonal_grid_snaps_branch_route_markers(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Snap route markers during a real drag and retain the route after saving.

    :param qt_app: Application used to deliver mouse events.
    :param tmp_path: Directory for the saved circuit.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    first: Bus = grid.add_bus(Bus(name='first'))
    second: Bus = grid.add_bus(Bus(name='second'))
    line: Line = grid.add_line(Line(bus_from=first, bus_to=second))
    diagram: SchematicDiagram = SchematicDiagram(name='routes')
    diagram.update_graphic_location(api_object=first, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=second, x=500, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=line)
    diagram.set_branch_route_points(line, [(190, 140), (190, 250), (590, 250), (590, 140)],
                                    kind='manual-polyline', locked=False)
    diagram.orthogonal_grid_enabled = True
    diagram.orthogonal_grid_spacing = 25.0
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    widget.center_nodes()
    qt_app.processEvents()
    branch: LineGraphicItem = widget.graphics_manager.query(line)
    branch.setSelected(True)
    branch.set_route_edit_active(True)
    handle = branch._route_handles[0]
    original_marker: QtCore.QPointF = handle.scenePos()
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    start: QtCore.QPoint = view.mapFromScene(handle.scenePos())
    end: QtCore.QPoint = start + QtCore.QPoint(36, 43)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    marker: QtCore.QPointF = branch._route_handles[0].scenePos()
    assert marker != original_marker
    assert marker.x() % 25 == 0 and marker.y() % 25 == 0
    vertex = branch._vertex_handles[0]
    original_marker = vertex.scenePos()
    start = view.mapFromScene(vertex.scenePos())
    end = start + QtCore.QPoint(37, -28)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    marker = branch._vertex_handles[0].scenePos()
    assert marker != original_marker
    assert marker.x() % 25 == 0 and marker.y() % 25 == 0
    points = diagram.get_branch_route_points(line)
    output: Path = tmp_path / 'grid-route.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    assert loaded.diagrams[0].get_branch_route_points(loaded.lines[0]) == points
    diagram.orthogonal_grid_enabled = False
    vertex = branch._vertex_handles[0]
    start = view.mapFromScene(vertex.scenePos())
    end = start + QtCore.QPoint(13, 17)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    marker = branch._vertex_handles[0].scenePos()
    assert marker.x() % 25 != 0 or marker.y() % 25 != 0
    widget.close()


def test_orthogonal_grid_snaps_shunt(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Snap a bus-connected shunt and retain its manual dock coordinates.

    :param qt_app: Application used to deliver mouse events.
    :param tmp_path: Directory for the saved circuit.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    bus: Bus = grid.add_bus(Bus(name='bus'))
    shunt: Shunt = grid.add_shunt(bus=bus, api_obj=Shunt(name='shunt'))
    diagram: SchematicDiagram = SchematicDiagram(name='shunt')
    diagram.update_graphic_location(api_object=bus, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=shunt, x=150, y=250, w=40, h=40)
    diagram.orthogonal_grid_enabled = True
    diagram.orthogonal_grid_spacing = 25.0
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    widget.center_nodes()
    qt_app.processEvents()
    graphic: ShuntGraphicItem = widget.graphics_manager.query(shunt)
    assert isinstance(graphic, ShuntGraphicItem)
    original: QtCore.QPointF = graphic.scenePos()
    view: QtWidgets.QGraphicsView = widget.editor_graphics_view
    start: QtCore.QPoint = view.mapFromScene(graphic.mapToScene(graphic.boundingRect().center()))
    end: QtCore.QPoint = start + QtCore.QPoint(43, 33)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    assert graphic.scenePos() != original
    assert graphic.scenePos().x() % 25 == 0 and graphic.scenePos().y() % 25 == 0
    location: GraphicLocation = diagram.query_point(shunt)
    assert location.x == graphic.scenePos().x() and location.y == graphic.scenePos().y()
    dock = diagram.get_dock(shunt)
    dock['nexus_route_kind'] = 'manual-polyline'
    dock['nexus_route_points'] = [(200, 250), (200, 350), (350, 350), (350, 140)]
    dock['nexus_route_locked'] = True
    diagram.set_dock(shunt, dock)
    graphic.update_nexus(graphic.scenePos())
    graphic.set_nexus_edit_active(True)
    handle = graphic._nexus_segment_handles[0]
    original_marker: QtCore.QPointF = handle.scenePos()
    start = view.mapFromScene(handle.scenePos())
    end = start + QtCore.QPoint(36, 32)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    marker: QtCore.QPointF = graphic._nexus_segment_handles[0].scenePos()
    assert marker != original_marker
    assert marker.x() % 25 == 0 and marker.y() % 25 == 0
    vertex = graphic._nexus_vertex_handles[0]
    original_marker = vertex.scenePos()
    start = view.mapFromScene(vertex.scenePos())
    end = start + QtCore.QPoint(31, -26)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    marker = graphic._nexus_vertex_handles[0].scenePos()
    assert marker != original_marker
    assert marker.x() % 25 == 0 and marker.y() % 25 == 0
    dock = diagram.get_dock(shunt)
    output: Path = tmp_path / 'grid-shunt.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    saved_points = loaded.diagrams[0].get_dock(loaded.get_shunts()[0])['nexus_route_points']
    assert [tuple(point) for point in saved_points] == [tuple(point) for point in dock['nexus_route_points']]
    widget.close()


def test_resize_group_circle_survives_save(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Dragging the resize handle updates boundary geometry and persists the size."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    line: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[2]))
    diagram: SchematicDiagram = SchematicDiagram(name='resize')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=line)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[buses[0].idtag, buses[1].idtag], x=300, y=100)
    diagram.add_group(group)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes()
    circle = widget._group_graphics[group.idtag]
    original_font_size: float = circle.label.font().pointSizeF()
    circle.setSelected(True)
    assert circle.resize_handle.isVisible()
    view = widget.editor_graphics_view
    start: QtCore.QPoint = view.mapFromScene(circle.resize_handle.scenePos())
    end: QtCore.QPoint = start + QtCore.QPoint(40, 40)
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), end, delay=10)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=end)
    assert group.diameter > 120
    assert circle.label.font().pointSizeF() > original_font_size
    assert (group.x, group.y) == (300, 100)
    assert circle.rect().width() == group.diameter
    branch = widget.graphics_manager.query(line)
    assert isinstance(branch, LineGraphicItem)
    anchor = branch.get_render_points()[0]
    distance: float = ((anchor[0] - group.x) ** 2 + (anchor[1] - group.y) ** 2) ** 0.5
    assert abs(distance - group.diameter * 0.5) < 0.01
    output: Path = tmp_path / 'resized.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    assert loaded.diagrams[0].groups[0].diameter == group.diameter
    loaded_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=loaded.diagrams[0])
    assert loaded_widget._group_graphics[group.idtag].rect().width() == group.diameter
    loaded_widget.close()
    widget.close()


def test_group_rename_and_colour_survive_save(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Group menu changes survive copying and a project save/load."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='properties')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='original', bus_ids=[bus.idtag for bus in buses], x=300, y=100)
    diagram.add_group(group)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes()
    view = widget.editor_graphics_view
    for action_name in ('Rename', 'Change colour'):
        position: QtCore.QPoint = view.mapFromScene(QtCore.QPointF(group.x, group.y))
        event: QtGui.QContextMenuEvent = QtGui.QContextMenuEvent(QtGui.QContextMenuEvent.Reason.Mouse,
                                                                 position, view.viewport().mapToGlobal(position))
        driver: _GroupMenuDriver = _GroupMenuDriver(action_name=action_name)
        driver.timeout.start(3000)
        QtCore.QTimer.singleShot(0, driver.select_action)
        QtWidgets.QApplication.sendEvent(view.viewport(), event)
        driver.timeout.stop()
        assert driver.found
    circle = widget._group_graphics[group.idtag]
    assert group.name == 'selected area'
    assert group.color == '#2468ac'
    assert circle.brush().color() == QtGui.QColor('#2468ac')
    assert diagram.copy().groups[0].color == group.color
    widget.recolour_mode()
    assert circle.brush().color() == QtGui.QColor('#2468ac')
    output: Path = tmp_path / 'group-properties.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    restored: DiagramGroup = loaded.diagrams[0].groups[0]
    assert restored.name == group.name and restored.color == group.color
    restored_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=loaded.diagrams[0])
    assert restored_widget._group_graphics[group.idtag].brush().color() == QtGui.QColor('#2468ac')
    restored_widget.close()
    widget.close()


def test_group_collapse_move_and_expand(qt_app: QtWidgets.QApplication) -> None:
    """Group rendering keeps the circuit and stored branch route intact."""
    grid: MultiCircuit = MultiCircuit()
    first: Bus = grid.add_bus(Bus(name='first'))
    second: Bus = grid.add_bus(Bus(name='second'))
    third: Bus = grid.add_bus(Bus(name='third'))
    load: Load = grid.add_load(bus=first)
    internal: Line = grid.add_line(Line(bus_from=first, bus_to=second))
    boundary: Line = grid.add_line(Line(bus_from=second, bus_to=third))
    diagram: SchematicDiagram = SchematicDiagram(name='groups')
    for index, bus in enumerate((first, second, third)):
        diagram.update_graphic_location(api_object=bus, x=index * 300.0 + 20.0, y=100.0, w=180, h=40)
    diagram.update_graphic_location(api_object=internal)
    diagram.update_graphic_location(api_object=boundary)
    diagram.update_graphic_location(api_object=load, x=30, y=300, w=40, h=40)
    diagram.set_dock(load, {'auto_layout': False, 'nexus_route_kind': 'manual-polyline',
                            'nexus_route_points': [(30, 300), (60, 250), (90, 120)]})
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    first_graphic = widget.graphics_manager.query(first)
    internal_graphic = widget.graphics_manager.query(internal)
    boundary_graphic = widget.graphics_manager.query(boundary)
    assert isinstance(first_graphic, BusGraphicItem)
    assert isinstance(internal_graphic, LineGraphicItem)
    assert isinstance(boundary_graphic, LineGraphicItem)
    original_route = diagram.get_branch_route_points(boundary)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[first.idtag, second.idtag], x=250, y=100)
    diagram.add_group(group)
    widget.refresh_diagram_groups()
    assert not first_graphic.isVisible()
    assert not internal_graphic.isVisible()
    assert boundary_graphic.isVisible()
    assert boundary_graphic.group_from is group or boundary_graphic.group_to is group
    circle = widget._group_graphics[group.idtag]
    circle.setPos(300, 130)
    assert diagram.get_branch_route_points(boundary) == original_route
    widget.expand_diagram_group(group, remove=False)
    qt_app.processEvents()
    assert first_graphic.isVisible()
    assert internal_graphic.isVisible()
    assert diagram.query_point(load).x == 80
    assert diagram.query_point(load).y == 330
    assert diagram.get_dock(load)['nexus_route_points'] == [(80, 330), (110, 280), (140, 150)]
    assert diagram.query_point(first).x == 70
    assert diagram.query_point(first).y == 130
    assert boundary.bus_from is second and boundary.bus_to is third
    assert not group.collapsed
    widget.close()


def test_nested_group_move_save_and_ungroup(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Nested groups preserve inner circles, branch topology, and translated layouts."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    lines: list[Line] = [grid.add_line(Line(bus_from=buses[index], bus_to=buses[index + 1])) for index in range(3)]
    diagram: SchematicDiagram = SchematicDiagram(name='nested')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    for line in lines:
        diagram.update_graphic_location(api_object=line)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget.set_selected_buses(buses[:2])
    driver: _GroupNameDialogDriver = _GroupNameDialogDriver()
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.group_selected_buses()
    child: DiagramGroup = diagram.groups[0]
    child_circle = widget._group_graphics[child.idtag]
    child_circle.setPos(child.x + 20, child.y + 10)
    child_circle.setSelected(True)
    widget.set_selected_buses([buses[2]])
    QtCore.QTimer.singleShot(0, driver.accept)
    widget.group_selected_buses()
    assert len(diagram.groups) == 2
    parent: DiagramGroup = diagram.groups[1]
    assert parent.child_group_ids == [child.idtag] and parent.bus_ids == [buses[2].idtag]
    assert not child_circle.isVisible()
    assert not widget.graphics_manager.query(lines[0]).isVisible()
    assert not widget.graphics_manager.query(lines[1]).isVisible()
    assert widget.graphics_manager.query(lines[2]).isVisible()
    parent_circle = widget._group_graphics[parent.idtag]
    parent_circle.setPos(parent.x + 50, parent.y + 25)
    copied: SchematicDiagram = widget.create_schematic_from_group(parent)
    assert len(copied.groups) == 1 and copied.groups[0].idtag == child.idtag
    assert copied.query_point(buses[2]).x == 750
    copied_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=copied)
    copied_widget.show()
    qt_app.processEvents()
    copied_widget.ungroup_all_groups()
    assert [copied.query_point(bus).x for bus in buses[:3]] == [170, 470, 750]
    assert diagram.query_point(buses[0]).x == 100
    copied_widget.close()
    output: Path = tmp_path / 'nested.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    restored: SchematicDiagram = loaded.diagrams[0]
    assert restored.groups[1].child_group_ids == [restored.groups[0].idtag]
    loaded_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=restored)
    loaded_widget.show()
    qt_app.processEvents()
    restored_child: DiagramGroup = restored.groups[0]
    restored_parent: DiagramGroup = restored.groups[1]
    old_child_x: float = restored_child.x
    loaded_widget.expand_diagram_group(restored_parent, remove=True)
    qt_app.processEvents()
    assert restored_child in restored.groups and restored_child.collapsed
    assert loaded_widget._group_graphics[restored_child.idtag].isVisible()
    assert restored_child.x == old_child_x + 50
    assert restored.query_point(loaded.buses[2]).x == 750
    assert loaded_widget.graphics_manager.query(loaded.lines[1]).isVisible()
    loaded_widget.expand_diagram_group(restored_child, remove=True)
    qt_app.processEvents()
    assert not restored.groups
    assert [restored.query_point(bus).x for bus in loaded.buses] == [170, 470, 750, 1000]
    assert all(loaded_widget.graphics_manager.query(line).isVisible() for line in loaded.lines)
    loaded_widget.close()
    widget.close()


def test_ungroup_all_nested_groups_with_internal_converter(qt_app: QtWidgets.QApplication) -> None:
    """Nested displacements reach internal converter geometry and saved routes once."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}', is_dc=index < 2)) for index in range(5)]
    converter: VSC = VSC(bus_from=buses[0], bus_to=buses[2], bus_dc_n=buses[1])
    grid.add_vsc(converter)
    diagram: SchematicDiagram = SchematicDiagram(name='nested converter')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    location: GraphicLocation = diagram.update_graphic_location(api_object=converter, x=300, y=300, w=80, h=80)
    location.layout_metadata['vsc_terminal_connections'] = {
        'ac': {'points': [(1, 2), (3, 4)], 'kind': 'manual-polyline', 'locked': True}}
    child: DiagramGroup = DiagramGroup(name='child', bus_ids=[bus.idtag for bus in buses[:3]], x=300, y=100)
    parent: DiagramGroup = DiagramGroup(name='parent', bus_ids=[buses[3].idtag], child_group_ids=[child.idtag], x=500, y=100)
    root: DiagramGroup = DiagramGroup(name='root', bus_ids=[buses[4].idtag], child_group_ids=[parent.idtag], x=700, y=100)
    assert diagram.add_group(child) and diagram.add_group(parent) and diagram.add_group(root)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    child.x += 10
    parent.x += 20
    widget._group_graphics[root.idtag].setPos(root.x + 30, root.y)
    widget.ungroup_all_groups()
    assert not diagram.groups
    assert [diagram.query_point(bus).x for bus in buses] == [60, 360, 660, 950, 1230]
    assert location.x == 360
    assert location.layout_metadata['vsc_terminal_connections']['ac']['points'] == [(61, 2), (63, 4)]
    widget.close()


def test_collapse_restores_manual_routes_and_attachments(qt_app: QtWidgets.QApplication) -> None:
    """Collapse and expansion without movement preserve saved manual routing."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    internal: Line = grid.add_line(Line(bus_from=buses[0], bus_to=buses[1]))
    boundary: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[2]))
    diagram: SchematicDiagram = SchematicDiagram(name='manual routes')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300 + 100, y=100, w=180, h=40)
    for line in (internal, boundary):
        diagram.update_graphic_location(api_object=line)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    for index, line in enumerate((internal, boundary)):
        points: list[tuple[float, float]] = [(100 + index * 300, 120), (250 + index * 300, 220),
                                            (400 + index * 300, 120)]
        diagram.set_branch_route_points(line, points, kind='manual-polyline', locked=True)
        graphic = widget.graphics_manager.query(line)
        graphic.load_route_points_from_diagram()
        graphic.redraw()
    original: list[dict] = [deepcopy(diagram.query_point(line).layout_metadata) for line in (internal, boundary)]
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[buses[0].idtag, buses[1].idtag], x=300, y=100)
    diagram.add_group(group)
    widget.refresh_diagram_groups()
    qt_app.processEvents()
    widget.expand_diagram_group(group, remove=True)
    qt_app.processEvents()
    for index, line in enumerate((internal, boundary)):
        assert diagram.query_point(line).layout_metadata == original[index]
    group = DiagramGroup(name='area', bus_ids=[buses[0].idtag, buses[1].idtag], x=300, y=100)
    diagram.add_group(group)
    widget.refresh_diagram_groups()
    widget._group_graphics[group.idtag].setPos(350, 125)
    widget.expand_diagram_group(group, remove=True)
    qt_app.processEvents()
    assert diagram.get_branch_route_points(internal) == [(150, 145), (300, 245), (450, 145)]
    assert diagram.get_branch_route_points(boundary) == [(400, 120), (550, 220), (700, 120)]
    assert diagram.get_branch_route_record(internal).locked
    assert diagram.get_branch_route_record(boundary).locked
    assert diagram.get_attachment(internal, 'from') == original[0]['attachments']['from']
    assert diagram.get_attachment(boundary, 'to') == original[1]['attachments']['to']
    widget.close()


def test_collapsed_groups_survive_project_save_and_load(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """A project reload restores circles and their actual boundary branches."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    lines: list[Line] = [grid.add_line(Line(bus_from=buses[1], bus_to=buses[2])) for _ in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='group persistence')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    for line in lines:
        diagram.update_graphic_location(api_object=line)
    diagram.set_branch_route_points(lines[0], [(450, 120), (600, 230), (750, 120)],
                                    kind='manual-polyline', locked=True)
    first: DiagramGroup = DiagramGroup(name='west', bus_ids=[buses[0].idtag, buses[1].idtag], x=250, y=100)
    second: DiagramGroup = DiagramGroup(name='east', bus_ids=[buses[2].idtag, buses[3].idtag], x=850, y=100)
    diagram.add_group(first)
    diagram.add_group(second)
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget._group_graphics[first.idtag].setPos(300, 140)
    saved_route = diagram.get_branch_route_points(lines[0])
    path: Path = tmp_path / 'groups.veragrid'
    assert not FileSave(circuit=grid, file_name=str(path)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(path)).open()
    loaded_diagram: SchematicDiagram = loaded.diagrams[0]
    assert loaded_diagram.groups[0].get_data_dict() == first.get_data_dict()
    loaded_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(loaded), diagram=loaded_diagram)
    loaded_widget.show()
    qt_app.processEvents()
    assert len(loaded_widget._group_graphics) == 2
    for line in loaded.lines:
        graphic = loaded_widget.graphics_manager.query(line)
        assert isinstance(graphic, LineGraphicItem)
        assert graphic.isVisible()
        assert graphic.group_from is loaded_diagram.groups[0]
        assert graphic.group_to is loaded_diagram.groups[1]
    first_line_graphic = loaded_widget.graphics_manager.query(loaded.lines[0])
    second_line_graphic = loaded_widget.graphics_manager.query(loaded.lines[1])
    assert first_line_graphic.get_render_points() != second_line_graphic.get_render_points()
    assert loaded_diagram.get_branch_route_points(loaded.lines[0]) == saved_route
    assert loaded_diagram.get_branch_route_record(loaded.lines[0]).locked
    loaded_widget.expand_diagram_group(loaded_diagram.groups[0], remove=True)
    qt_app.processEvents()
    assert loaded_diagram.query_point(loaded.buses[0]).x == 150
    assert len(loaded_diagram.groups) == 1
    assert loaded.lines[0].bus_from is loaded.buses[1]
    assert loaded.lines[0].bus_to is loaded.buses[2]
    assert loaded_diagram.get_branch_route_points(loaded.lines[0]) == saved_route
    loaded_widget.close()
    widget.close()


def test_deleting_member_dissolves_moved_group(qt_app: QtWidgets.QApplication) -> None:
    """Deleting a member preserves the remaining bus at the moved group location."""
    grid: MultiCircuit = MultiCircuit()
    first: Bus = grid.add_bus(Bus(name='first'))
    second: Bus = grid.add_bus(Bus(name='second'))
    diagram: SchematicDiagram = SchematicDiagram(name='group deletion')
    diagram.update_graphic_location(api_object=first, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=second, x=400, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[first.idtag, second.idtag], x=300, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget._group_graphics[group.idtag].setPos(350, 120)
    graphic = widget.graphics_manager.query(first)
    assert isinstance(graphic, BusGraphicItem)
    widget.delete_element_utility_function(device=first, propagate=False, graphic_object=graphic)
    assert not diagram.groups
    assert diagram.query_point(second).x == 450
    assert diagram.query_point(second).y == 120
    assert widget.graphics_manager.query(second).isVisible()
    widget.close()


def test_deleting_nested_member_preserves_remaining_layout(qt_app: QtWidgets.QApplication) -> None:
    """Dissolving a nested group promotes its survivor without losing movement."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    diagram: SchematicDiagram = SchematicDiagram(name='nested deletion')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    child: DiagramGroup = DiagramGroup(name='child', bus_ids=[bus.idtag for bus in buses[:2]], x=300, y=100)
    parent: DiagramGroup = DiagramGroup(name='parent', bus_ids=[buses[2].idtag], child_group_ids=[child.idtag], x=500, y=100)
    assert diagram.add_group(child) and diagram.add_group(parent)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    child.x += 20
    widget._group_graphics[parent.idtag].setPos(parent.x + 50, parent.y)
    graphic: BusGraphicItem = widget.graphics_manager.query(buses[0])
    widget.delete_element_utility_function(device=buses[0], propagate=False, graphic_object=graphic)
    assert diagram.groups == (parent,)
    assert buses[1].idtag in parent.bus_ids
    widget.ungroup_all_groups()
    assert diagram.query_point(buses[1]).x == 470
    assert diagram.query_point(buses[2]).x == 750
    widget.close()


def test_deleting_member_keeps_larger_group_collapsed(qt_app: QtWidgets.QApplication) -> None:
    """Removing one member from a larger group preserves its remaining view."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    boundary: Line = grid.add_line(Line(bus_from=buses[1], bus_to=buses[3]))
    diagram: SchematicDiagram = SchematicDiagram(name='group deletion')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=boundary)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[bus.idtag for bus in buses[:3]], x=300, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget._group_graphics[group.idtag].setPos(350, 120)
    first_graphic = widget.graphics_manager.query(buses[0])
    assert isinstance(first_graphic, BusGraphicItem)
    assert widget.remove_element(device=buses[0], graphic_object=first_graphic, delete_from_db=False)
    assert group in diagram.groups and group.collapsed
    assert group.bus_ids == [buses[1].idtag, buses[2].idtag]
    assert diagram.query_point(buses[1]).x == 450
    assert not widget.graphics_manager.query(buses[1]).isVisible()
    branch_graphic = widget.graphics_manager.query(boundary)
    assert isinstance(branch_graphic, LineGraphicItem)
    assert branch_graphic.isVisible() and branch_graphic.group_from is group
    assert '2 buses' in widget._group_graphics[group.idtag].label.toPlainText()
    widget.expand_diagram_group(group, remove=True)
    assert diagram.query_point(buses[1]).x == 450
    widget.close()


def test_group_with_three_winding_transformer(qt_app: QtWidgets.QApplication) -> None:
    """A transformer is hidden only when all of its terminal buses are grouped."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    transformer: Transformer3W = Transformer3W(bus1=buses[0], bus2=buses[1], bus3=buses[2])
    grid.add_transformer3w(transformer)
    diagram: SchematicDiagram = SchematicDiagram(name='three winding group')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=transformer, x=300, y=300, w=80, h=80)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[buses[0].idtag, buses[1].idtag], x=200, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic = widget.graphics_manager.query(transformer)
    assert isinstance(graphic, Transformer3WGraphicItem)
    assert graphic.isVisible()
    assert all(connection.isVisible() for connection in graphic.connection_lines)
    group.bus_ids.append(buses[2].idtag)
    widget.refresh_diagram_groups()
    assert not graphic.isVisible()
    assert all(not connection.isVisible() for connection in graphic.connection_lines)
    widget._group_graphics[group.idtag].setPos(250, 125)
    copied: SchematicDiagram = widget.create_schematic_from_group(group)
    assert copied.query_point(transformer).x == 350
    assert all(copied.query_point(winding) is not None
               for winding in (transformer.winding1, transformer.winding2, transformer.winding3))
    widget.expand_diagram_group(group, remove=False)
    qt_app.processEvents()
    assert graphic.isVisible()
    assert all(connection.isVisible() for connection in graphic.connection_lines)
    assert diagram.query_point(transformer).x == 350
    assert diagram.query_point(transformer).y == 325
    assert transformer.bus1 is buses[0] and transformer.bus3 is buses[2]
    widget.close()


def test_geometry_change_preserves_moved_group(qt_app: QtWidgets.QApplication) -> None:
    """Scaling preserves a collapsed group's pending move and its members."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    load: Load = grid.add_load(bus=buses[0])
    line: Line = grid.add_line(Line(bus_from=buses[0], bus_to=buses[1]))
    diagram: SchematicDiagram = SchematicDiagram(name='group layout')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=load, x=120, y=250, w=40, h=40)
    diagram.set_dock(load, {'auto_layout': False, 'nexus_route_points': [(120, 250), (120, 120)]})
    diagram.update_graphic_location(api_object=line)
    diagram.set_branch_route_points(line, [(100, 120), (250, 220), (400, 120)],
                                    kind='manual-polyline', locked=True)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[bus.idtag for bus in buses], x=200, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    widget._group_graphics[group.idtag].setPos(250, 120)
    widget.apply_expansion_factor(2.0)
    assert group.collapsed
    assert widget._group_graphics[group.idtag].isVisible()
    assert group.x == 500 and group.y == 240
    widget.expand_diagram_group(group, remove=False)
    assert diagram.query_point(buses[0]).x == 300
    assert diagram.query_point(buses[0]).y == 240
    assert diagram.query_point(load).x == 320
    assert diagram.get_dock(load)['nexus_route_points'] == [(320, 390), (320, 260)]
    assert diagram.get_branch_route_points(line) == [(300, 280), (600, 480), (900, 280)]
    widget.close()


def test_expansion_preserves_nested_group_overview_and_virtual_endpoint(qt_app: QtWidgets.QApplication,
                                                                         tmp_path: Path) -> None:
    """Scale nested groups without drawing their hidden buses or losing boundary nodes.

    :param qt_app: Application used to create the schematic.
    :param tmp_path: Directory for the project round trip.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    first: Bus = grid.add_bus(Bus(name='first'))
    second: Bus = grid.add_bus(Bus(name='second'))
    outside: Bus = grid.add_bus(Bus(name='outside'))
    branch: Line = grid.add_line(Line(bus_from=second, bus_to=outside))
    diagram: SchematicDiagram = SchematicDiagram(name='nested overview')
    diagram.update_graphic_location(api_object=first, x=100, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=second, x=400, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=branch)
    child: DiagramGroup = DiagramGroup(name='child', bus_ids=[first.idtag], x=100, y=100)
    parent: DiagramGroup = DiagramGroup(name='parent', bus_ids=[second.idtag], x=300, y=100,
                                        child_group_ids=[child.idtag])
    assert diagram.add_group(child) and diagram.add_group(parent)
    diagram.grouped_overview = True
    grid.add_diagram(diagram)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    virtual: VirtualNodeGraphic = widget._virtual_node_graphics[outside.idtag]
    original_virtual: QtCore.QPointF = virtual.pos()
    widget._group_graphics[parent.idtag].setPos(350, 120)
    widget.expand_and_center_nodes()
    assert parent.collapsed and widget._group_graphics[parent.idtag].isVisible()
    widget.shrink_and_center_nodes()
    assert parent.collapsed and widget._group_graphics[parent.idtag].isVisible()
    widget.apply_expansion_factor(2.0)
    assert parent.collapsed and child.collapsed
    assert widget._group_graphics[parent.idtag].isVisible()
    assert widget.graphics_manager.query(first) is None and widget.graphics_manager.query(second) is None
    assert virtual.pos() == original_virtual * 2.0
    assert np.isclose(diagram.query_point(first).x, 200) and np.isclose(diagram.query_point(second).x, 800)
    output: Path = tmp_path / 'scaled-groups.veragrid'
    assert not FileSave(circuit=grid, file_name=str(output)).save().has_errors()
    loaded: MultiCircuit = FileOpen(str(output)).open()
    loaded_diagram: SchematicDiagram = loaded.diagrams[0]
    assert all(group.collapsed for group in loaded_diagram.groups)
    assert np.isclose(loaded_diagram.groups[-1].x, 700) and np.isclose(loaded_diagram.groups[-1].anchor_x, 600)
    assert loaded_diagram.virtual_nodes[0].x == virtual.node.x
    widget.apply_expansion_factor(0.5)
    assert np.isclose(parent.x, 350) and np.isclose(parent.y, 120)
    assert virtual.pos() == original_virtual
    widget.expand_diagram_group(parent, remove=True)
    assert widget._group_graphics[child.idtag].isVisible()
    assert np.isclose(diagram.query_point(second).x, 450)
    widget.expand_diagram_group(child, remove=True)
    assert np.isclose(diagram.query_point(first).x, 150)
    widget.close()


def test_group_with_three_terminal_converter(qt_app: QtWidgets.QApplication) -> None:
    """Internal converter symbols and their saved routes follow the group."""
    grid: MultiCircuit = MultiCircuit()
    dc_positive: Bus = grid.add_bus(Bus(name='DC+', is_dc=True))
    dc_negative: Bus = grid.add_bus(Bus(name='DC-', is_dc=True))
    ac: Bus = grid.add_bus(Bus(name='AC'))
    converter: VSC = VSC(bus_from=dc_positive, bus_to=ac, bus_dc_n=dc_negative)
    grid.add_vsc(converter)
    diagram: SchematicDiagram = SchematicDiagram(name='converter group')
    for index, bus in enumerate((dc_positive, dc_negative, ac)):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    location = diagram.update_graphic_location(api_object=converter, x=300, y=300, w=80, h=80)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[dc_positive.idtag, dc_negative.idtag, ac.idtag],
                                       x=200, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic = widget.graphics_manager.query(converter)
    assert isinstance(graphic, VscGraphicItem3Term)
    assert not graphic.isVisible()
    assert all(not connection.isVisible() for connection in graphic.get_associated_widgets())
    metadata = location.layout_metadata.setdefault('vsc_terminal_connections', dict())
    metadata['ac'] = {'points': [(1, 2), (3, 4)], 'kind': 'manual-polyline', 'locked': True}
    widget._group_graphics[group.idtag].setPos(250, 125)
    copied: SchematicDiagram = widget.create_schematic_from_group(group)
    assert copied.query_point(converter).layout_metadata['vsc_terminal_connections']['ac']['points'] == [(51, 27), (53, 29)]
    assert metadata['ac']['points'] == [(1, 2), (3, 4)]
    widget.expand_diagram_group(group, remove=False)
    qt_app.processEvents()
    assert graphic.isVisible()
    assert all(connection.isVisible() for connection in graphic.get_associated_widgets())
    assert location.x == 350 and location.y == 325
    assert metadata['ac']['points'] == [(51, 27), (53, 29)]
    assert converter.bus_dc_n is dc_negative
    widget.close()


def test_adding_converter_to_collapsed_group(qt_app: QtWidgets.QApplication) -> None:
    """A newly drawn converter is incorporated into an existing group."""
    grid: MultiCircuit = MultiCircuit()
    positive: Bus = grid.add_bus(Bus(name='DC+', is_dc=True))
    negative: Bus = grid.add_bus(Bus(name='DC-', is_dc=True))
    ac: Bus = grid.add_bus(Bus(name='AC'))
    diagram: SchematicDiagram = SchematicDiagram(name='new converter')
    for index, bus in enumerate((positive, negative, ac)):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[positive.idtag, negative.idtag, ac.idtag],
                                       x=200, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    converter: VSC = VSC(bus_from=positive, bus_to=ac, bus_dc_n=negative)
    grid.add_vsc(converter)
    graphic = widget.add_api_vsc(converter, x=300, y=300)
    assert isinstance(graphic, VscGraphicItem3Term)
    assert not graphic.isVisible()
    assert all(not connection.isVisible() for connection in graphic.get_associated_widgets())
    widget.expand_diagram_group(group, remove=True)
    assert graphic.isVisible()
    widget.close()


def test_adding_injection_to_collapsed_group(qt_app: QtWidgets.QApplication) -> None:
    """A new injection's separate nexus stays hidden until its bus is expanded."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    diagram: SchematicDiagram = SchematicDiagram(name='new injection')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300 + 100, y=100, w=180, h=40)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[bus.idtag for bus in buses], x=300, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    bus_graphic = widget.graphics_manager.query(buses[0])
    assert isinstance(bus_graphic, BusGraphicItem)
    load_graphic = bus_graphic.add_load()
    assert not load_graphic.isVisible()
    assert not load_graphic.nexus.isVisible()
    widget.expand_diagram_group(group, remove=True)
    assert load_graphic.isVisible()
    assert load_graphic.nexus.isVisible()
    widget.close()


def test_branch_route_menu_icons_and_actions(qt_app: QtWidgets.QApplication) -> None:
    """The branch route submenu loads its icons and still changes routing style."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(2)]
    line: Line = grid.add_line(Line(bus_from=buses[0], bus_to=buses[1]))
    diagram: SchematicDiagram = SchematicDiagram(name='route menu')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=100 + index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=line)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic = widget.graphics_manager.query(line)
    assert isinstance(graphic, LineGraphicItem)
    menu: QtWidgets.QMenu = QtWidgets.QMenu()
    graphic.add_auto_route_style_menu(menu)
    menu_action: QtGui.QAction = menu.actions()[0]
    submenu: QtWidgets.QMenu | None = menu_action.menu()
    assert submenu is not None and not submenu.icon().isNull()
    actions = submenu.actions()
    assert [action.text() for action in actions] == ['Reticular', 'Straight']
    assert all(not action.icon().isNull() for action in actions)
    actions[0].trigger()
    assert diagram.get_branch_auto_route_style(line) == SchematicAutoRouteStyle.RETICULAR
    actions[1].trigger()
    assert diagram.get_branch_auto_route_style(line) == SchematicAutoRouteStyle.STRAIGHT
    widget.close()


def test_group_with_multiwinding_transformer(qt_app: QtWidgets.QApplication) -> None:
    """A multiwinding symbol is restored at its translated position."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(4)]
    transformer: TransformerNW = TransformerNW(buses=buses)
    grid.add_transformer_nw(transformer)
    diagram: SchematicDiagram = SchematicDiagram(name='multiwinding group')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=index * 300, y=100, w=180, h=40)
    diagram.update_graphic_location(api_object=transformer, x=300, y=300, w=80, h=80)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[bus.idtag for bus in buses], x=200, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.show()
    qt_app.processEvents()
    graphic = widget.graphics_manager.query(transformer)
    assert isinstance(graphic, TransformerNWGraphicItem)
    assert not graphic.isVisible()
    assert all(not connection.isVisible() for connection in graphic.connection_lines)
    widget._group_graphics[group.idtag].setPos(250, 125)
    widget.expand_diagram_group(group, remove=False)
    qt_app.processEvents()
    assert graphic.isVisible()
    assert all(connection.isVisible() for connection in graphic.connection_lines)
    assert diagram.query_point(transformer).x == 350
    assert diagram.query_point(transformer).y == 325
    widget.close()


def test_group_centering_export_and_new_branch(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Navigation and newly drawn branches use the visible group position."""
    grid: MultiCircuit = MultiCircuit()
    buses: list[Bus] = [grid.add_bus(Bus(name=f'bus {index}')) for index in range(3)]
    load: Load = grid.add_load(bus=buses[0])
    diagram: SchematicDiagram = SchematicDiagram(name='group view')
    for index, bus in enumerate(buses):
        diagram.update_graphic_location(api_object=bus, x=-10000 + index * 100 if index < 2 else 200,
                                        y=100, w=80, h=40)
    diagram.update_graphic_location(api_object=load, x=-10000, y=300)
    group: DiagramGroup = DiagramGroup(name='area', bus_ids=[buses[0].idtag, buses[1].idtag], x=5000, y=100)
    diagram.add_group(group)
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(grid), diagram=diagram)
    widget.resize(800, 600)
    widget.show()
    qt_app.processEvents()
    widget.center_nodes(elements=[buses[0]])
    assert widget.diagram_scene.sceneRect().contains(QtCore.QPointF(5000, 100))
    assert not widget.diagram_scene.sceneRect().contains(QtCore.QPointF(0, 100))
    widget.graphical_search('bus 0')
    center = widget.editor_graphics_view.mapToScene(widget.editor_graphics_view.viewport().rect().center())
    assert abs(center.x() - 5000) < 100
    widget.graphical_search('area')
    center = widget.editor_graphics_view.mapToScene(widget.editor_graphics_view.viewport().rect().center())
    assert abs(center.x() - 5000) < 100
    widget.graphical_search('load@bus 0')
    center = widget.editor_graphics_view.mapToScene(widget.editor_graphics_view.viewport().rect().center())
    assert abs(center.x() - 5000) < 100
    widget.center_nodes()
    assert widget.diagram_scene.sceneRect().left() > -1000
    output: Path = tmp_path / 'group.svg'
    widget.take_picture(str(output))
    assert output.exists() and output.stat().st_size > 0
    svg = ET.parse(output).getroot()
    assert any(element.text == 'area' for element in svg.iter('{http://www.w3.org/2000/svg}text'))
    assert any(element.get('r') == '60' for element in svg.iter('{http://www.w3.org/2000/svg}circle'))
    line: Line = grid.add_line(Line(bus_from=buses[0], bus_to=buses[2]))
    graphic = widget.add_api_line(line)
    assert isinstance(graphic, LineGraphicItem)
    assert graphic.group_from is group
    assert graphic.isVisible()
    assert graphic.get_render_points()[0][0] > 4000
    widget.close()


class _ScenePositionEvent:
    """
    Minimal event wrapper for the schematic branch release handler.
    """

    __slots__ = ("_scene_pos",)

    def __init__(self, scene_pos: QtCore.QPointF) -> None:
        """
        Store the release scene position.

        :param scene_pos: Release point in scene coordinates.
        :return: None.
        """
        self._scene_pos: QtCore.QPointF = scene_pos

    def scenePos(self) -> QtCore.QPointF:
        """
        Return the stored scene position.

        :return: Release point in scene coordinates.
        """
        return self._scene_pos


def get_grid_file(name: str) -> Path:
    """
    Return a test grid path.

    :param name: Test grid file name.
    :return: Absolute test grid path.
    """
    return Path(__file__).resolve().parents[1] / "data" / "grids" / name


def load_grid(name: str) -> MultiCircuit:
    """
    Load one test grid.

    :param name: Test grid file name.
    :return: Loaded grid.
    """
    return FileOpen(str(get_grid_file(name=name))).open()


def find_bus_by_name_prefix(grid: MultiCircuit, name_prefix: str) -> Bus:
    """
    Find a bus by name prefix.

    :param grid: Circuit to search.
    :param name_prefix: Prefix to match.
    :return: Matching bus.
    """
    selected_bus: Bus | None = None
    bus: Bus

    for bus in grid.buses:
        if bus.name.startswith(name_prefix):
            selected_bus = bus
        else:
            pass

    assert selected_bus is not None
    return selected_bus


def find_fluid_node_by_name(grid: MultiCircuit, name: str) -> FluidNode:
    """
    Find one fluid node by exact name.

    :param grid: Circuit to search.
    :param name: Fluid node name.
    :return: Matching fluid node.
    """
    selected_node: FluidNode | None = None
    node: FluidNode

    for node in grid.fluid_nodes:
        if node.name == name:
            selected_node = node
        else:
            pass

    assert selected_node is not None
    return selected_node


def get_fluid_node_electrical_lines(grid: MultiCircuit) -> list[Line]:
    """
    Collect electrical lines connected to a fluid node's associated bus.

    :param grid: Circuit to inspect.
    :return: Matching electrical lines.
    """
    fluid_buses: set[Bus] = set()
    fluid_lines: list[Line] = list()
    node: FluidNode
    line: Line

    for node in grid.fluid_nodes:
        if node.bus is not None:
            fluid_buses.add(node.bus)
        else:
            pass

    for line in grid.lines:
        if line.bus_from in fluid_buses or line.bus_to in fluid_buses:
            fluid_lines.append(line)
        else:
            pass

    return fluid_lines


def test_schematic_fluid_node_bus_line_survives_non_terminal_scene_item(
        qt_app: QtWidgets.QApplication) -> None:
    """
    Creating a schematic line from ``CJN230 FN`` to ``CJN230`` must survive non-terminal scene hits.

    :param qt_app: Shared Qt application fixture.
    :return: None.
    """
    app: QtWidgets.QApplication = qt_app
    grid: MultiCircuit = load_grid(name="cnd_enee_15_bus_hydro.veragrid")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit=grid),
                                              diagram=grid.diagrams[0],
                                              default_bus_voltage=10.0)
    fluid_node: FluidNode = find_fluid_node_by_name(grid=grid, name="CJN230 FN")
    target_bus: Bus = find_bus_by_name_prefix(grid=grid, name_prefix="CJN230")
    fluid_node_graphic: ALL_GRAPHICS | None = widget.graphics_manager.query(elm=fluid_node)
    target_bus_graphic: ALL_GRAPHICS | None = widget.graphics_manager.query(elm=target_bus)

    assert isinstance(fluid_node_graphic, FluidNodeGraphicItem)
    assert isinstance(target_bus_graphic, BusGraphicItem)
    assert fluid_node.bus is not None

    before_lines: int = len(grid.lines)
    release_pos: QtCore.QPointF = target_bus_graphic.get_terminal().sceneBoundingRect().center()
    overlay_rect: QtWidgets.QGraphicsRectItem = QtWidgets.QGraphicsRectItem(-5.0, -5.0, 10.0, 10.0)
    overlay_rect.setPos(release_pos)
    overlay_rect.setZValue(1000000.0)
    widget.add_to_scene(graphic_object=overlay_rect)

    widget.start_connection(port=fluid_node_graphic.get_terminal())
    widget.create_branch_on_mouse_release_event(_ScenePositionEvent(scene_pos=release_pos))
    app.processEvents()

    created_line: Line = grid.lines[-1]
    assert len(grid.lines) == before_lines + 1
    assert created_line.bus_from is fluid_node.bus
    assert created_line.bus_to is target_bus


def test_schematic_draws_existing_fluid_node_to_bus_lines(qt_app: QtWidgets.QApplication) -> None:
    """
    Existing electrical lines from fluid-node buses must draw against the fluid node graphics.

    :param qt_app: Shared Qt application fixture.
    :return: None.
    """
    app: QtWidgets.QApplication = qt_app
    grid: MultiCircuit = load_grid(name="cnd_enee_15_bus_hydro_b.veragrid")
    widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(circuit=grid),
                                              diagram=grid.diagrams[0],
                                              default_bus_voltage=10.0)
    fluid_lines: list[Line] = get_fluid_node_electrical_lines(grid=grid)
    line: Line

    app.processEvents()

    assert len(fluid_lines) == 2
    for line in fluid_lines:
        line_graphic: ALL_GRAPHICS | None = widget.graphics_manager.query(elm=line)
        assert isinstance(line_graphic, LineGraphicItem)


def test_protection_symbols_show_individual_devices_and_follow_breaker(qt_app: QtWidgets.QApplication,
                                                                      tmp_path: Path) -> None:
    """Show distinct devices, their monitored terminal and a moving controlled breaker.

    :param qt_app: Qt application fixture.
    :param tmp_path: Temporary project directory.
    :return: None.
    """
    grid: MultiCircuit = MultiCircuit()
    source: Bus = grid.add_bus(Bus(name='Source', Vnom=20.0))
    middle: Bus = grid.add_bus(Bus(name='Middle', Vnom=20.0))
    end: Bus = grid.add_bus(Bus(name='End', Vnom=20.0))
    feeder: Line = grid.add_line(Line(name='Feeder', bus_from=source, bus_to=middle))
    breaker: Switch = grid.add_switch(Switch(name='Breaker', bus_from=middle, bus_to=end))
    first: OvercurrentRelayDevice = OvercurrentRelayDevice(name='First', device=feeder, breaker=breaker)
    second: OvercurrentRelayDevice = OvercurrentRelayDevice(name='Second', device=feeder, breaker=breaker)
    grid.add_element(first)
    grid.add_element(second)
    diagram: SchematicDiagram = SchematicDiagram(name='Protections')
    diagram.update_graphic_location(api_object=source, x=0, y=0, w=100, h=30)
    diagram.update_graphic_location(api_object=middle, x=300, y=0, w=100, h=30)
    diagram.update_graphic_location(api_object=end, x=600, y=0, w=100, h=30)
    diagram.update_graphic_location(api_object=feeder)
    diagram.update_graphic_location(api_object=breaker)
    grid.add_diagram(diagram)
    gui: _DiagramGuiStub = _DiagramGuiStub(grid)
    widget: SchematicWidget = SchematicWidget(gui=gui, diagram=diagram)
    gui.widgets.append(widget)
    widget.show()
    qt_app.processEvents()
    feeder_graphic = widget.graphics_manager.query(feeder)
    breaker_graphic = widget.graphics_manager.query(breaker)
    assert isinstance(feeder_graphic, LineGraphicItem)
    assert isinstance(breaker_graphic, LineGraphicTemplateItem)
    assert len(feeder_graphic._protection_markers) == 2
    marker = feeder_graphic._protection_markers[0]
    assert marker.device is first
    assert feeder_graphic._protection_markers[1].device is second
    assert marker.pos() != feeder_graphic._protection_markers[1].pos()
    assert marker.target is breaker_graphic and marker.trip_line.isVisible()
    assert 'Feeder' in marker.toolTip() and 'Breaker' in marker.toolTip()
    view = widget.editor_graphics_view
    view.centerOn(marker)
    qt_app.processEvents()
    start: QtCore.QPoint = view.mapFromScene(marker.mapToScene(marker.boundingRect().center()))
    old_position: QtCore.QPointF = marker.pos()
    QtTest.QTest.mousePress(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start)
    QtTest.QTest.mouseMove(view.viewport(), start + QtCore.QPoint(70, 50), delay=20)
    QtTest.QTest.mouseRelease(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=start + QtCore.QPoint(70, 50))
    qt_app.processEvents()
    assert marker.pos() != old_position
    sensed_point, segment = feeder_graphic.get_route_sample(0.18)
    assert (marker.mapToParent(marker.sensing_line.line().p2()) - sensed_point).manhattanLength() < 0.01
    saved_location = diagram.query_point(first)
    assert saved_location is not None
    source_graphic = widget.graphics_manager.query(source)
    assert isinstance(source_graphic, BusGraphicItem)
    source_graphic.setPos(source_graphic.pos() + QtCore.QPointF(30, 20))
    qt_app.processEvents()
    sensed_point, segment = feeder_graphic.get_route_sample(0.18)
    assert abs(marker.pos().x() - sensed_point.x() - saved_location.x) < 0.01
    assert abs(marker.pos().y() - sensed_point.y() - saved_location.y) < 0.01
    moved_position: QtCore.QPointF = marker.pos()
    feeder_graphic.redraw()
    assert marker.pos() == moved_position
    output: Path = tmp_path / 'protection_symbol_position.veragrid'
    assert not FileSave(grid, str(output)).save().has_errors()
    restored: MultiCircuit = FileOpen(str(output)).open()
    restored_first = restored.get_elements_by_type(DeviceType.OvercurrentRelayDevice)[0]
    restored_location = restored.diagrams[0].query_point(restored_first)
    assert restored_location is not None
    assert restored_location.x == saved_location.x and restored_location.y == saved_location.y
    restored_widget: SchematicWidget = SchematicWidget(gui=_DiagramGuiStub(restored), diagram=restored.diagrams[0])
    restored_widget.show()
    qt_app.processEvents()
    restored_graphic = restored_widget.graphics_manager.query(restored.lines[0])
    assert isinstance(restored_graphic, LineGraphicItem)
    restored_marker = next(item for item in restored_graphic._protection_markers if item.device is restored_first)
    restored_point, segment = restored_graphic.get_route_sample(0.18)
    assert abs(restored_marker.pos().x() - restored_point.x() - saved_location.x) < 0.01
    assert abs(restored_marker.pos().y() - restored_point.y() - saved_location.y) < 0.01
    restored_widget.close()
    before: QtCore.QPointF = marker.trip_line.line().p2()
    end_graphic = widget.graphics_manager.query(end)
    assert isinstance(end_graphic, BusGraphicItem)
    end_graphic.setPos(end_graphic.pos() + QtCore.QPointF(0, 100))
    qt_app.processEvents()
    assert marker.trip_line.line().p2() != before
    first.breaker = None
    feeder_graphic.refresh_protection_markers()
    assert marker.target is None and not marker.trip_line.isVisible()
    assert marker not in breaker_graphic._protection_trip_links
    view = widget.editor_graphics_view
    view.centerOn(marker)
    qt_app.processEvents()
    position: QtCore.QPoint = view.mapFromScene(marker.mapToScene(marker.boundingRect().center()))
    QtTest.QTest.mouseClick(view.viewport(), QtCore.Qt.MouseButton.LeftButton, pos=position)
    assert marker.isSelected()
    response: _ProtectionDeletionDialogDriver = _ProtectionDeletionDialogDriver(QtWidgets.QMessageBox.StandardButton.Yes)
    QtCore.QTimer.singleShot(0, response.respond)
    marker.delete_device()
    assert first not in grid.get_elements_by_type(DeviceType.OvercurrentRelayDevice)
    assert diagram.query_point(first) is None
    assert len(feeder_graphic._protection_markers) == 1
    assert feeder_graphic._protection_markers[0].device is second
    widget.close()
