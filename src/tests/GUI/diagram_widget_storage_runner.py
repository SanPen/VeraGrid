# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
import sys
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path
from types import FrameType
import pandas as pd
import numpy as np
import shiboken6

from PySide6 import QtCore, QtDesigner, QtGui, QtTest, QtWidgets

import VeraGridEngine.api as vge
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import (
    SchematicWidget,
    generate_schematic_diagram,
)
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Gui.Main.object_select_window import ListSelectWindow, ObjectSelectWindow
from VeraGrid.Gui.object_proxy_model import ObjectModelFilterProxy
from VeraGridEngine.enumerations import DeviceType, SimulationTypes, DynamicSimulationMode
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_driver import LinearAnalysisDriver
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.vector_tile_renderer import MapLayer
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_infrastructure import PowerFeature, PowerLayer
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_to_circuit import power_features_to_circuit, ConnectionAggressiveness
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_grid_assembly import assemble_osm_transmission
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_circuit_enrichment import active_topology
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_import_worker import PowerImportWorker
from VeraGrid.Gui.Diagrams.PowerInfrastructure.island_repair_dialog import IslandRepairDialog
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_import_dialog import PowerImportDialog, PowerAreaSelector
from VeraGrid.Gui.Diagrams.diagram_colouring import DiagramColouring
from VeraGrid.Gui.general_dialogues import CheckListDialogue, LogsDialogue
from VeraGrid.Gui.Diagrams.MapWidget.Substation.substation_graphic_item import SubstationGraphicItem
from VeraGrid.Gui.Diagrams.MapWidget.Substation.voltage_level_graphic_item import VoltageLevelGraphicItem
from VeraGrid.Gui.DynamicModelEditor.Workspace.Tabs.dynamic_editor_tab import DynamicEditorTab
from VeraGrid.Gui.CompiledArraysWindow.compiled_arrays_window_gui import CompiledArraysWindow


class BlockingImportTask(QtCore.QRunnable):
    """Keep the import pool busy until the lifecycle test releases it."""

    __slots__ = ('started', 'release_task')

    def __init__(self) -> None:
        """Create synchronization gates for the worker.

        :return: None.
        """
        QtCore.QRunnable.__init__(self)
        self.started: QtCore.QSemaphore = QtCore.QSemaphore()
        self.release_task: QtCore.QSemaphore = QtCore.QSemaphore()

    def run(self) -> None:
        """Block until the test permits the worker to finish.

        :return: None.
        """
        self.started.release()
        self.release_task.acquire()


class RejectReplacementQuestion:
    """Reject the unsaved-editor confirmation during project replacement."""

    __slots__ = ()

    def reject(self) -> None:
        """Select No in the active confirmation.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        if isinstance(dialog, QtWidgets.QMessageBox):
            button: QtWidgets.QAbstractButton | None = dialog.button(QtWidgets.QMessageBox.StandardButton.No)
            if button is not None:
                button.click()
            else:
                pass
        else:
            pass


class ReplaceProjectDuringConfirmation:
    """Change the active circuit while a confirmation is open."""

    __slots__ = ('gui', 'replacement')

    def __init__(self, gui: VeraGridMainGUI, replacement: vge.MultiCircuit) -> None:
        """Retain the window and replacement circuit.

        :param gui: Main window displaying the confirmation.
        :param replacement: Circuit to activate before accepting.
        :return: None.
        """
        self.gui: VeraGridMainGUI = gui
        self.replacement: vge.MultiCircuit = replacement

    def accept(self) -> None:
        """Replace the circuit and accept the pending confirmation.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        if isinstance(dialog, QtWidgets.QMessageBox):
            self.gui.circuit = self.replacement
            button: QtWidgets.QAbstractButton | None = dialog.button(QtWidgets.QMessageBox.StandardButton.Yes)
            if button is not None:
                button.click()
            else:
                pass
        else:
            pass


class RejectEditorOnExit:
    """Accept application exit, then keep the unsaved editor open."""

    __slots__ = ('count',)

    def __init__(self) -> None:
        """Initialize the confirmation counter.

        :return: None.
        """
        self.count: int = 0

    def respond(self) -> None:
        """Answer the exit prompt and then reject the editor close prompt.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        if isinstance(dialog, QtWidgets.QMessageBox):
            self.count += 1
            if self.count == 1:
                button: QtWidgets.QAbstractButton | None = dialog.button(QtWidgets.QMessageBox.StandardButton.Yes)
                QtCore.QTimer.singleShot(0, self.respond)
            else:
                button = dialog.button(QtWidgets.QMessageBox.StandardButton.No)
            if button is not None:
                button.click()
            else:
                pass
        else:
            pass


class ColourTrace:
    """Count actual diagram-colouring calls during a simulation callback."""

    def __init__(self) -> None:
        """Initialize the list of diagrams that were coloured.

        :return: None.
        """
        self.diagrams: list[object] = list()

    def __call__(self, frame: FrameType, event: str, argument: object) -> None:
        """Record calls to the diagram colouring entry point.

        :param frame: Python execution frame.
        :param event: Profiler event.
        :param argument: Event-specific value.
        :return: None.
        """
        if event == 'call' and frame.f_code is DiagramColouring.grid_colour_function.__code__:
            self.diagrams.append(frame.f_locals['self'])
        else:
            pass


def _build_grid_with_two_schematic_diagrams() -> tuple[vge.MultiCircuit, vge.Line]:
    """
    Build a small grid with two stored schematic diagrams referencing the same devices.
    """
    grid = vge.MultiCircuit(name="diagram-widget-regression-grid")
    bus_from = grid.add_bus(vge.Bus(name="B1", Vnom=10.0, is_slack=True))
    bus_to = grid.add_bus(vge.Bus(name="B2", Vnom=10.0))
    line = grid.add_line(
        vge.Line(name="L12", bus_from=bus_from, bus_to=bus_to, r=0.1, x=0.2, rate=100.0)
    )

    for name in ("Stored Diagram A", "Stored Diagram B"):
        diagram = generate_schematic_diagram(
            buses=grid.get_buses(),
            lines=grid.get_lines(),
            dc_lines=grid.get_dc_lines(),
            transformers2w=grid.get_transformers2w(),
            transformers3w=grid.get_transformers3w(),
            transformers_nw=grid.get_transformers_nw(),
            windings=grid.get_windings(),
            hvdc_lines=grid.get_hvdc(),
            vsc_devices=grid.get_vsc(),
            upfc_devices=grid.get_upfc(),
            series_reactances=grid.get_series_reactances(),
            switches=grid.get_switches(),
            fluid_nodes=grid.get_fluid_nodes(),
            fluid_paths=grid.get_fluid_paths(),
            name=name,
        )
        grid.add_diagram(diagram)

    return grid, line


def _save_and_reload_grid(grid: vge.MultiCircuit, tmp_path: Path) -> vge.MultiCircuit:
    """
    Persist a grid to `.veragrid` and reopen it through the engine API.
    """
    file_name = tmp_path / "diagram_widget_storage.veragrid"
    vge.save_file(grid=grid, filename=str(file_name))
    return vge.open_file(str(file_name))


def _build_main_gui() -> VeraGridMainGUI:
    """
    Build one real GUI instance and reset it to an empty project.
    """
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    _unused_app = app
    gui = VeraGridMainGUI()
    gui.hide()
    gui.circuit = vge.MultiCircuit()
    gui.diagrams_tab.remove_all_diagrams()
    gui.database_tab.setup_objects_tree()
    QtWidgets.QApplication.processEvents()
    return gui


def _select_view_row(view: QtWidgets.QAbstractItemView, row: int) -> None:
    """
    Select one row in a Qt item view.
    """
    model = view.model()
    assert model is not None

    index = model.index(row, 0)
    assert index.isValid()

    selection_model = view.selectionModel()
    assert selection_model is not None

    selection_model.clearSelection()
    selection_model.select(
        index,
        QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect
        | QtCore.QItemSelectionModel.SelectionFlag.Rows,
    )
    view.setCurrentIndex(index)
    QtWidgets.QApplication.processEvents()


def _accept_next_yes_message_box() -> None:
    """
    Click the next modal `Yes/No` message box on its `Yes` button.
    """

    def _click_yes() -> None:
        for widget in QtWidgets.QApplication.topLevelWidgets():
            if isinstance(widget, QtWidgets.QMessageBox):
                button = widget.button(QtWidgets.QMessageBox.StandardButton.Yes)
                if button is not None:
                    button.click()
                    return
        QtCore.QTimer.singleShot(10, _click_yes)

    QtCore.QTimer.singleShot(0, _click_yes)


def _scenario_create_stored_diagrams(tmp_path: Path) -> None:
    """
    Run the stored-diagram materialization regression scenario.
    """
    grid, _line = _build_grid_with_two_schematic_diagrams()
    loaded_grid = _save_and_reload_grid(grid=grid, tmp_path=tmp_path)
    gui = _build_main_gui()

    gui.circuit = loaded_grid
    gui.diagrams_tab.create_circuit_stored_diagrams()

    assert len(gui.diagrams_tab.diagram_widgets_list) == len(loaded_grid.diagrams) == 2
    assert all(isinstance(widget, SchematicWidget) for widget in gui.diagrams_tab.diagram_widgets_list)
    assert all(widget.diagram is diagram for widget, diagram in zip(gui.diagrams_tab.diagram_widgets_list, loaded_grid.diagrams))


def _scenario_remove_non_active_diagram(tmp_path: Path) -> None:
    """
    Run the non-active diagram removal regression scenario.
    """
    grid, _line = _build_grid_with_two_schematic_diagrams()
    loaded_grid = _save_and_reload_grid(grid=grid, tmp_path=tmp_path)
    gui = _build_main_gui()

    gui.circuit = loaded_grid
    gui.diagrams_tab.create_circuit_stored_diagrams()

    shown_widget = gui.diagrams_tab.get_selected_diagram_widget()
    assert shown_widget is gui.diagrams_tab.diagram_widgets_list[0]
    assert shown_widget is not gui.diagrams_tab.diagram_widgets_list[1]

    _select_view_row(gui.diagrams_tab.ui.diagramsTreeView, 1)
    _accept_next_yes_message_box()
    gui.diagrams_tab.remove_diagram()
    QtWidgets.QApplication.processEvents()

    assert len(gui.diagrams_tab.diagram_widgets_list) == 1
    assert len(gui.circuit.diagrams) == 1
    assert gui.diagrams_tab.diagram_widgets_list[0].diagram is gui.circuit.diagrams[0]
    assert gui.diagrams_tab.get_selected_diagram_widget() is gui.diagrams_tab.diagram_widgets_list[0]


def _scenario_delete_db_object(tmp_path: Path) -> None:
    """
    Run the DB-object deletion regression scenario.
    """
    grid, line = _build_grid_with_two_schematic_diagrams()
    loaded_grid = _save_and_reload_grid(grid=grid, tmp_path=tmp_path)
    gui = _build_main_gui()

    gui.circuit = loaded_grid
    gui.diagrams_tab.create_circuit_stored_diagrams()

    objects_model = gui.database_tab.create_objects_model(elements=gui.circuit.lines, elm_type=DeviceType.LineDevice)
    proxy_model = ObjectModelFilterProxy(mdl=objects_model)
    gui.database_tab.ui.dataStructureTableView.setModel(proxy_model)
    _select_view_row(gui.database_tab.ui.dataStructureTableView, 0)

    line_to_delete = gui.circuit.lines[0]
    assert line_to_delete.idtag == line.idtag
    assert all(widget.diagram.query_point(line_to_delete) is not None for widget in gui.diagrams_tab.diagram_widgets_list)

    _accept_next_yes_message_box()
    gui.database_tab.delete_selected_db_table_objects()
    QtWidgets.QApplication.processEvents()

    assert len(gui.circuit.lines) == 0
    assert all(widget.diagram.query_point(line_to_delete) is None for widget in gui.diagrams_tab.diagram_widgets_list)


def _scenario_diagram_removal_and_compiled_arrays() -> None:
    """Keep circuit devices on diagram removal and invalidate previous arrays.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui: VeraGridMainGUI = _build_main_gui()
    grid: vge.MultiCircuit
    line: vge.Line
    grid, line = _build_grid_with_two_schematic_diagrams()
    gui.circuit = grid
    gui.diagrams_tab.create_circuit_stored_diagrams()
    gui.diagrams_tab.delete_from_all_diagrams([line])
    assert line in grid.lines
    assert all(widget.diagram.query_point(line) is None for widget in gui.diagrams_tab.diagram_widgets_list)
    gui.open_compiled_arrays_window()
    window: CompiledArraysWindow | None = gui.compiled_arrays_window
    assert window is not None
    window.recompile_circuits_for_display()
    assert window.compiled_arrays is not None and window.compiled_arrays.grid is grid
    line.active = False
    second_line: vge.Line = grid.add_line(vge.Line(name='inactive', bus_from=line.bus_from, bus_to=line.bus_to))
    second_line.active = False
    gui.database_tab.delete_shit(min_island=0)
    assert len(grid.lines) == 0
    replacement: vge.MultiCircuit = vge.MultiCircuit()
    gui.circuit = replacement
    assert window.compiled_arrays is None
    assert window.ui.simulationDataStructureTableView.model() is None
    gui.stop_all_threads()
    gui.deleteLater()
    app.processEvents()


def _scenario_diagram_confirmation_project_change() -> None:
    """Ignore a diagram deletion confirmed after the active circuit changed.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui: VeraGridMainGUI = _build_main_gui()
    grid: vge.MultiCircuit
    line: vge.Line
    grid, line = _build_grid_with_two_schematic_diagrams()
    gui.circuit = grid
    gui.diagrams_tab.create_circuit_stored_diagrams()
    _select_view_row(gui.diagrams_tab.ui.diagramsTreeView, 0)
    replacement: vge.MultiCircuit = vge.MultiCircuit()
    driver: ReplaceProjectDuringConfirmation = ReplaceProjectDuringConfirmation(gui, replacement)
    QtCore.QTimer.singleShot(0, driver.accept)
    gui.diagrams_tab.remove_diagram()
    assert gui.circuit is replacement
    assert len(grid.diagrams) == 2
    assert line in grid.lines
    gui.stop_all_threads()
    gui.deleteLater()
    app.processEvents()


def _scenario_activate_scenario_without_diagrams() -> None:
    """
    Run the scenario-activation regression where no schematic should be auto-created.
    """
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    _unused_app = app

    gui = VeraGridMainGUI()
    gui.hide()
    gui.new_project_now(create_default_diagrams=False)

    base_grid = vge.MultiCircuit(name="base-scenario")
    bus_from = base_grid.add_bus(vge.Bus(name="B1", Vnom=10.0, is_slack=True))
    bus_to = base_grid.add_bus(vge.Bus(name="B2", Vnom=10.0))
    base_grid.add_line(vge.Line(name="L12", bus_from=bus_from, bus_to=bus_to, r=0.1, x=0.2, rate=100.0))

    gui.circuit = base_grid
    gui.diagrams_tab.reload_diagrams_for_active_scenario()

    assert len(gui.circuit.diagrams) == 0
    assert len(gui.diagrams_tab.diagram_widgets_list) == 0
    assert gui.diagrams_tab.ui.diagramsTreeView.model() is None

    root = gui.multiverse.root_nodes[0]
    child = gui.multiverse.create_node(
        data=vge.MultiCircuit(name="child"),
        parent_id=root.node_id,
        position=root.child_count(),
    )
    gui.scenario_tree_model.refresh_data()

    child_index = gui.scenario_tree_model.index_for_node(child)
    assert child_index.isValid()

    gui.diagrams_tab.ui.multiverseTreeView.setCurrentIndex(child_index)
    gui.diagrams_tab.ui.multiverseTreeView.selectionModel().select(
        child_index,
        QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect
        | QtCore.QItemSelectionModel.SelectionFlag.Rows,
    )
    QtWidgets.QApplication.processEvents()

    gui.diagrams_tab.set_as_current_scenario()
    QtWidgets.QApplication.processEvents()

    assert gui.multiverse.current_node is child
    assert gui.circuit.name == "child"
    assert gui.circuit.get_bus_number() == 2
    assert gui.circuit.get_branch_number(add_hvdc=False, add_vsc=False, add_switch=True) == 1
    assert len(gui.circuit.diagrams) == 0
    assert len(gui.diagrams_tab.diagram_widgets_list) == 0
    assert gui.diagrams_tab.ui.diagramsTreeView.model() is None


def _scenario_replacement_and_selection_cleanup() -> None:
    """Keep the old circuit when replacement is blocked and release old models.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui: VeraGridMainGUI = _build_main_gui()
    old_circuit: vge.MultiCircuit = gui.circuit
    first_bus: vge.Bus = old_circuit.add_bus(vge.Bus(name='first'))
    second_bus: vge.Bus = old_circuit.add_bus(vge.Bus(name='second'))
    gui.diagrams_tab.add_complete_bus_branch_diagram()
    diagram: SchematicWidget | GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    assert isinstance(diagram, SchematicWidget)
    diagram.set_editor_model(first_bus)
    previous_model: QtCore.QAbstractItemModel | None = diagram.object_editor_table.model()
    assert previous_model is not None
    diagram.set_editor_model(second_bus)
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    assert not shiboken6.isValid(previous_model)
    gui.stuff_running_now.append(SimulationTypes.FileSave)
    replacement: vge.MultiCircuit = vge.MultiCircuit()
    assert not gui.set_circuit(replacement)
    assert gui.circuit is old_circuit
    gui.stuff_running_now.remove(SimulationTypes.FileSave)
    load: vge.Load = vge.Load(name='editable load')
    old_circuit.add_load(bus=first_bus, api_obj=load)
    page: DynamicEditorTab | None = gui.dynamic_editor_workspace.open_dynamic_editor_for(
        load, old_circuit, preferred_mode=DynamicSimulationMode.RMS)
    assert page is not None and page.editor is not None
    page.editor.has_unapplied_changes = True
    rejection: RejectReplacementQuestion = RejectReplacementQuestion()
    QtCore.QTimer.singleShot(0, rejection.reject)
    assert not gui.set_circuit(replacement)
    assert gui.circuit is old_circuit
    assert page.editor is not None
    exit_rejection: RejectEditorOnExit = RejectEditorOnExit()
    QtCore.QTimer.singleShot(0, exit_rejection.respond)
    assert not gui.close()
    assert exit_rejection.count == 2
    assert page.editor is not None and gui.circuit is old_circuit
    page.editor.has_unapplied_changes = False
    assert gui.set_circuit(replacement)
    assert gui.circuit is replacement
    task: BlockingImportTask = BlockingImportTask()
    gui.diagrams_tab.power_import_pool.start(task)
    try:
        assert task.started.tryAcquire(1, 2000)
        assert not gui.close()
        assert not gui.diagrams_tab.tile_sources[0]._shutdown
        assert not gui.diagrams_tab.stop_all_threads()
    finally:
        task.release_task.release()
    assert gui.stop_all_threads()
    gui.deleteLater()
    app.processEvents()


def _scenario_map_sources_survive_project_replacement() -> None:
    """Reuse live tile sources after removing maps and replacing the project.

    :return: None.
    """
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui = VeraGridMainGUI()
    gui.hide()
    gui.new_project_now()
    source = gui.diagrams_tab.tile_sources[0]
    assert not source._shutdown
    gui.new_project_now()
    assert not source._shutdown
    assert any(widget.map.tile_src.tile_set_name == source.tile_set_name and not widget.map.tile_src._shutdown
               for widget in gui.diagrams_tab.diagram_widgets_list
               if isinstance(widget, GridMapWidget))
    gui.stop_all_threads()
    app.processEvents()


class _SelectAreaDriver:
    """Choose an area while switching the active diagram between dialogs."""

    __slots__ = ('gui', 'other')

    def __init__(self, gui: VeraGridMainGUI, other: SchematicWidget) -> None:
        """Store the main window and the diagram to activate.

        :param gui: Main window owning the selection dialogs.
        :param other: Diagram to activate while the dialog is open.
        :return: None.
        """
        self.gui: VeraGridMainGUI = gui
        self.other: SchematicWidget = other

    def choose_category(self) -> None:
        """Switch diagrams and choose the area category.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, ListSelectWindow)
        self.gui.diagrams_tab.set_diagram_widget(self.other)
        dialog.list_widget.setCurrentRow(0)
        QtCore.QTimer.singleShot(0, self.choose_area)
        dialog.dbl_clicked(dialog.list_widget.currentIndex())

    def choose_area(self) -> None:
        """Choose the first available area.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, ObjectSelectWindow)
        dialog.list_widget.setCurrentRow(0)
        dialog.dbl_clicked(dialog.list_widget.currentIndex())


class _ColorAreaDriver:
    """Choose area colors while activating a different diagram."""

    __slots__ = ('gui', 'other')

    def __init__(self, gui: VeraGridMainGUI, other: SchematicWidget | GridMapWidget) -> None:
        """Store the window and the diagram to activate.

        :param gui: Main window owning the color dialog.
        :param other: Diagram to activate while the dialog is open.
        :return: None.
        """
        self.gui: VeraGridMainGUI = gui
        self.other: SchematicWidget | GridMapWidget = other

    def choose_category(self) -> None:
        """Switch diagrams and choose colors by area.

        :return: None.
        """
        dialog = QtWidgets.QApplication.activeModalWidget()
        assert isinstance(dialog, ListSelectWindow)
        self.gui.diagrams_tab.set_diagram_widget(self.other)
        dialog.list_widget.setCurrentRow(0)
        dialog.dbl_clicked(dialog.list_widget.currentIndex())


def _scenario_toolbar_selects_original_diagram() -> None:
    """Keep a grouped toolbar command bound to its original schematic.

    :return: None.
    """
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    grid: vge.MultiCircuit = vge.MultiCircuit()
    area: vge.Area = vge.Area(name='Area')
    grid.add_area(area)
    bus: vge.Bus = grid.add_bus(vge.Bus(name='Bus', area=area))
    other_bus: vge.Bus = grid.add_bus(vge.Bus(name='Other', area=area))
    line: vge.Line = grid.add_line(vge.Line(name='Line', bus_from=bus, bus_to=other_bus))
    for name in ('first', 'second'):
        diagram = vge.SchematicDiagram(name=name)
        diagram.update_graphic_location(api_object=bus, x=100, y=100, w=180, h=40)
        diagram.update_graphic_location(api_object=other_bus, x=400, y=100, w=180, h=40)
        diagram.update_graphic_location(api_object=line)
        grid.add_diagram(diagram)
    gui.circuit = grid
    gui.diagrams_tab.create_circuit_stored_diagrams()
    first: SchematicWidget = gui.diagrams_tab.diagram_widgets_list[0]
    second: SchematicWidget = gui.diagrams_tab.diagram_widgets_list[1]
    gui.diagrams_tab.set_diagram_widget(first)
    gui.show()
    app.processEvents()
    driver: _SelectAreaDriver = _SelectAreaDriver(gui, second)
    QtCore.QTimer.singleShot(0, driver.choose_category)
    first.colour_select_button.menu().actions()[2].trigger()
    assert first.graphics_manager.query(bus).isSelected()
    assert not second.graphics_manager.query(bus).isSelected()
    area.color = '#ef1357'
    gui.diagrams_tab.set_diagram_widget(first)
    color_driver: _ColorAreaDriver = _ColorAreaDriver(gui, second)
    QtCore.QTimer.singleShot(0, color_driver.choose_category)
    first.colour_select_button.menu().actions()[0].trigger()
    assert first.graphics_manager.query(bus).tile.brush().color().name() == '#ef1357'
    assert second.graphics_manager.query(bus).tile.brush().color().name() != '#ef1357'
    gui.diagrams_tab.set_diagram_widget(first)
    QtCore.QTimer.singleShot(0, color_driver.choose_category)
    first.colour_select_button.menu().actions()[1].trigger()
    assert first.graphics_manager.query(line)._route_item.pen().color().name() == '#ff0000'
    assert second.graphics_manager.query(line)._route_item.pen().color().name() != '#ff0000'
    gui.stop_all_threads()


def _scenario_map_toolbar(tmp_path: Path) -> None:
    """Exercise map toolbar state and its diagram ownership.

    :param tmp_path: Temporary workspace for the saved project.
    :return: None.
    """
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    grid: vge.MultiCircuit = vge.MultiCircuit()
    area: vge.Area = vge.Area(name='Area')
    area.color = '#ef1357'
    grid.add_area(area)
    substation: vge.Substation = vge.Substation(name='North', latitude=28.0, longitude=-15.0, area=area)
    grid.add_substation(substation)
    for name in ('first', 'second'):
        diagram: MapDiagram = MapDiagram(name=name, tile_source=gui.diagrams_tab.tile_sources[0].tile_set_name,
                                         start_level=6, latitude=28.0, longitude=-15.0)
        diagram.set_point(substation, MapLocation(latitude=28.0, longitude=-15.0, api_object=substation))
        grid.add_diagram(diagram)
    gui.circuit = grid
    gui.diagrams_tab.create_circuit_stored_diagrams()
    first: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    second: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[1]
    gui.diagrams_tab.set_diagram_widget(first)
    gui.show()
    app.processEvents()

    assert first.map_toolbar.iconSize() == QtCore.QSize(16, 16)
    assert first.coordinates_menu_button.popupMode() == QtWidgets.QToolButton.ToolButtonPopupMode.MenuButtonPopup
    assert first.export_menu_button.popupMode() == QtWidgets.QToolButton.ToolButtonPopupMode.MenuButtonPopup
    assert first.presets_menu_button.popupMode() == QtWidgets.QToolButton.ToolButtonPopupMode.MenuButtonPopup
    assert len(first.presets_menu_button.menu().actions()) == 4
    assert first.automatic_scaling_action.isChecked()
    assert not first.automatic_scaling_action.icon().isNull()
    assert not first.presets_menu_button.isEnabled()
    graphic = first.graphics_manager.query(substation)
    assert first.map.apply_zoom_level(10)
    QtTest.QTest.qWait(150)
    assert abs(graphic.size - 1.0) < 0.00001
    assert abs(first.get_branch_width() - 0.1) < 0.00001
    assert abs(first.get_arrow_scale() - 0.15) < 0.00001
    first.zoom_in()
    QtTest.QTest.qWait(150)
    assert abs(graphic.size - 0.1 ** 0.25) < 0.00001
    assert first.map.apply_fractional_zoom_steps(0.5)
    QtTest.QTest.qWait(150)
    assert abs(graphic.size - 0.1 ** 0.375) < 0.00001
    assert first.map.apply_zoom_level(14)
    QtTest.QTest.qWait(150)
    assert abs(graphic.size - 0.1) < 0.00001
    assert abs(first.get_branch_width() - 0.01) < 0.00001
    assert abs(first.get_arrow_scale() - 0.015) < 0.00001
    first.automatic_scaling_action.setChecked(False)
    assert first.presets_menu_button.isEnabled()
    assert graphic.size == first.diagram.min_bus_width
    manual_size: float = graphic.size
    first.zoom_in()
    assert graphic.size == manual_size
    first.tile_provider_combo.setCurrentIndex(1)
    assert first.diagram.tile_source == first.tile_provider_combo.currentText()
    assert first.map.tile_src.tile_set_name == first.diagram.tile_source
    assert second.diagram.tile_source != first.diagram.tile_source
    first.presets_menu_button.menu().actions()[3].trigger()
    assert first.diagram.min_branch_width == 0.001
    assert first.diagram.arrow_size == 0.0015
    assert second.diagram.min_branch_width != first.diagram.min_branch_width
    settings = first.get_settings_window()
    assert settings.findChild(QtWidgets.QComboBox, 'tile_provider_comboBox') is None
    assert settings.findChild(QtWidgets.QComboBox, 'palette_comboBox') is None
    assert settings.findChild(QtWidgets.QPushButton, 'preset1_pushButton') is None
    assert not first.automatic_scaling_action.isChecked()
    assert settings.ui.min_node_size_spinBox.isEnabled()
    first.automatic_scaling_action.setChecked(True)
    assert first.automatic_scaling_action.isChecked()
    assert not settings.ui.min_node_size_spinBox.isEnabled()
    assert not first.presets_menu_button.isEnabled()
    first.automatic_scaling_action.setChecked(False)
    assert graphic.size == first.diagram.min_bus_width
    assert settings.layers_group.isEnabled()
    roads_checkbox: QtWidgets.QCheckBox = next(box for layer, box in settings.layer_checkboxes if layer == MapLayer.Roads)
    old_cache: str = first.map.tile_src.tiles_dir
    roads_checkbox.setChecked(False)
    assert not MapLayer(first.diagram.map_layers) & MapLayer.Roads
    assert first.map.tile_src.tiles_dir != old_cache
    assert MapLayer(second.diagram.map_layers) & MapLayer.Roads
    power_checkbox: QtWidgets.QCheckBox = next(box for layer, box in settings.layer_checkboxes if layer == MapLayer.PowerLines)
    power_checkbox.setChecked(True)
    assert MapLayer(first.diagram.map_layers) & MapLayer.PowerLines
    assert not MapLayer(second.diagram.map_layers) & MapLayer.PowerLines
    assert not first.substation_names_action.isChecked()
    first.substation_names_action.trigger()
    assert first.diagram.show_substation_names
    assert not second.diagram.show_substation_names
    first.set_substation_names_visible(False)
    assert not first.substation_names_action.isChecked()
    first.substation_names_action.trigger()

    color_driver: _ColorAreaDriver = _ColorAreaDriver(gui, second)
    QtCore.QTimer.singleShot(0, color_driver.choose_category)
    color_action = next(action for action in first.map_toolbar.actions() if action.text() == 'Color map by association or voltage...')
    color_action.trigger()
    assert first.graphics_manager.query(substation).color.name() == '#ef1357'
    assert second.graphics_manager.query(substation).color.name() != '#ef1357'
    reloaded: vge.MultiCircuit = _save_and_reload_grid(grid, tmp_path)
    assert reloaded.diagrams[0].show_substation_names
    assert not reloaded.diagrams[1].show_substation_names
    assert reloaded.diagrams[0].tile_source == first.diagram.tile_source
    assert not MapLayer(reloaded.diagrams[0].map_layers) & MapLayer.Roads
    assert MapLayer(reloaded.diagrams[0].map_layers) & MapLayer.PowerLines
    assert not reloaded.diagrams[0].automatic_device_scaling
    assert reloaded.diagrams[1].automatic_device_scaling
    gui.diagrams_tab.remove_all_diagrams()
    gui.circuit = reloaded
    gui.diagrams_tab.create_circuit_stored_diagrams()
    restored: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    restored_settings = restored.get_settings_window()
    restored_roads: QtWidgets.QCheckBox = next(box for layer, box in restored_settings.layer_checkboxes
                                               if layer == MapLayer.Roads)
    assert not restored_roads.isChecked()
    assert not restored.map.tile_src.layers & MapLayer.Roads
    assert restored.map.tile_src.layers & MapLayer.PowerLines
    assert not restored.automatic_scaling_action.isChecked()
    assert restored.presets_menu_button.isEnabled()
    gui.stop_all_threads()


def _scenario_independent_diagram_controls() -> None:
    """Keep time and study controls independent across schematic and map.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    grid, _line = _build_grid_with_two_schematic_diagrams()
    grid.time_profile = pd.date_range('2026-01-01', periods=3, freq='h')
    grid.ensure_profiles_exist()
    grid.add_diagram(MapDiagram(name='Map', tile_source=gui.diagrams_tab.tile_sources[0].tile_set_name))
    gui.circuit = grid
    gui.diagrams_tab.create_circuit_stored_diagrams()
    schematic: SchematicWidget = gui.diagrams_tab.diagram_widgets_list[0]
    other: SchematicWidget = gui.diagrams_tab.diagram_widgets_list[1]
    mapping: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[2]
    assert schematic.widget(0) is schematic.ui.left_panel_toolbox
    assert schematic.widget(1) is schematic.ui.canvas
    assert schematic.editor_graphics_view.parentWidget() is schematic.ui.view_host
    assert mapping.widget(0) is mapping.ui.left_panel_toolbox
    assert mapping.widget(1) is mapping.ui.canvas
    assert mapping.map.parentWidget() is mapping.ui.view_host
    assert schematic.ui.time_frame is schematic.time_frame
    assert mapping.ui.time_frame is mapping.time_frame
    driver: vge.PowerFlowDriver = vge.PowerFlowDriver(grid)
    driver.run()
    gui.session.register(driver)
    linear_driver: LinearAnalysisDriver = LinearAnalysisDriver(grid)
    linear_driver.run()
    gui.session.register(linear_driver)
    gui.update_available_results()
    for diagram in (schematic, mapping):
        for study in (SimulationTypes.DesignView, SimulationTypes.PowerFlow_run, SimulationTypes.LinearAnalysis_run):
            index: int = diagram.results_combo.findData(study)
            assert index >= 0
            assert not diagram.results_combo.itemIcon(index).isNull()
        model_index: QtCore.QModelIndex = diagram.results_combo.model().index(0, 0)
        closed_option: QtWidgets.QStyleOptionViewItem = QtWidgets.QStyleOptionViewItem()
        closed_option.widget = diagram.results_combo
        diagram.results_combo.itemDelegate().initStyleOption(closed_option, model_index)
        assert closed_option.text == ''
        popup_option: QtWidgets.QStyleOptionViewItem = QtWidgets.QStyleOptionViewItem()
        popup_option.widget = diagram.results_combo.view()
        diagram.results_combo.itemDelegate().initStyleOption(popup_option, model_index)
        assert popup_option.text == diagram.results_combo.itemText(0)
        assert diagram.results_combo.view().minimumWidth() >= diagram.results_combo.view().sizeHintForColumn(0)
        combo_option: QtWidgets.QStyleOptionComboBox = QtWidgets.QStyleOptionComboBox()
        diagram.results_combo.initStyleOption(combo_option)
        icon_rect: QtCore.QRect = diagram.results_combo.style().subControlRect(
            QtWidgets.QStyle.ComplexControl.CC_ComboBox, combo_option,
            QtWidgets.QStyle.SubControl.SC_ComboBoxEditField, diagram.results_combo)
        assert icon_rect.width() >= diagram.results_combo.iconSize().width()
    schematic.results_combo.setCurrentIndex(schematic.results_combo.findData(SimulationTypes.DesignView))
    mapping.results_combo.setCurrentIndex(mapping.results_combo.findData(SimulationTypes.DesignView))
    other.results_combo.setCurrentIndex(other.results_combo.findData(SimulationTypes.LinearAnalysis_run))
    schematic_requests: QtTest.QSignalSpy = QtTest.QSignalSpy(schematic.colour_requested)
    map_requests: QtTest.QSignalSpy = QtTest.QSignalSpy(mapping.colour_requested)
    schematic.time_slider.setValue(0)
    assert schematic_requests.count() == 1
    assert map_requests.count() == 0
    mapping.time_slider.setValue(2)
    assert schematic_requests.count() == 1
    assert map_requests.count() == 1
    gui.diagrams_tab.set_diagram_widget(schematic)
    app.processEvents()
    assert schematic.time_frame.height() >= schematic.results_combo.sizeHint().height()
    assert schematic.results_combo.font().pointSizeF() == schematic.time_frame.font().pointSizeF() - 2
    assert schematic.time_frame.layout().indexOf(schematic.time_slider) < schematic.time_frame.layout().indexOf(schematic.time_label)
    assert schematic.get_time_index() == 0
    assert mapping.get_time_index() == 2
    assert other.get_time_index() is None
    assert schematic.results_combo.currentData() == SimulationTypes.DesignView
    assert other.results_combo.currentData() == SimulationTypes.LinearAnalysis_run
    gui.diagrams_tab.set_diagram_widget(mapping)
    app.processEvents()
    assert mapping.time_frame.height() >= mapping.results_combo.sizeHint().height()
    assert gui.get_diagram_slider_index() == 2
    assert schematic.get_time_index() == 0
    assert gui.get_current_diagram_study() == SimulationTypes.DesignView
    gui.diagrams_tab.set_diagram_widget(schematic)
    trace: ColourTrace = ColourTrace()
    sys.setprofile(trace)
    try:
        schematic.results_combo.setCurrentIndex(schematic.results_combo.findData(SimulationTypes.PowerFlow_run))
    finally:
        sys.setprofile(None)
    assert trace.diagrams == [schematic]
    schematic.results_combo.setCurrentIndex(schematic.results_combo.findData(SimulationTypes.DesignView))
    schematic.time_slider.setValue(0)
    trace = ColourTrace()
    sys.setprofile(trace)
    try:
        gui.post_power_flow()
    finally:
        sys.setprofile(None)
    assert trace.diagrams == [schematic]
    assert schematic.results_combo.currentData() == SimulationTypes.PowerFlow_run
    assert other.results_combo.currentData() == SimulationTypes.LinearAnalysis_run
    assert mapping.results_combo.currentData() == SimulationTypes.DesignView
    assert mapping.get_time_index() == 2
    gui.stop_all_threads()


def _scenario_designer_action_roundtrip(tmp_path: Path) -> None:
    """Keep toolbar actions when Qt loads and saves both editable forms.

    :param tmp_path: Directory for the saved forms.
    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    builder: QtDesigner.QFormBuilder = QtDesigner.QFormBuilder()
    diagrams: Path = Path(__file__).resolve().parents[2] / 'VeraGrid' / 'Gui' / 'Diagrams'
    for folder, name in (('MapWidget', 'grid_map_widget'), ('SchematicWidget', 'schematic_widget')):
        source: Path = diagrams / folder / (name + '.ui')
        source_tree: ET.ElementTree = ET.parse(source)
        expected: set[str] = set(element.get('name') for element in source_tree.findall('.//addaction')
                                 if element.get('name') != 'separator')
        declared: set[str] = set(element.get('name') for element in source_tree.findall('.//action'))
        assert expected and expected.issubset(declared)
        source_file: QtCore.QFile = QtCore.QFile(str(source))
        assert source_file.open(QtCore.QIODevice.OpenModeFlag.ReadOnly)
        form: QtWidgets.QWidget = builder.load(source_file)
        source_file.close()
        assert form is not None
        saved_path: Path = tmp_path / (name + '.ui')
        saved_file: QtCore.QFile = QtCore.QFile(str(saved_path))
        assert saved_file.open(QtCore.QIODevice.OpenModeFlag.WriteOnly)
        builder.save(saved_file, form)
        saved_file.close()
        actual: set[str] = set(element.get('name') for element in ET.parse(saved_path).findall('.//action'))
        assert expected.issubset(actual)
        form.deleteLater()
    assert app is not None


def _find_visible_power_import_dialog() -> PowerImportDialog:
    """Return the visible non-modal OSM power import dialog.

    :return: Active PowerImportDialog instance.
    """
    widgets: list[QtWidgets.QWidget] = QtWidgets.QApplication.allWidgets()
    dialogs: list[PowerImportDialog] = [widget for widget in widgets
                                        if isinstance(widget, PowerImportDialog) and widget.isVisible()]
    assert len(dialogs) == 1
    assert not dialogs[0].isModal()
    assert QtWidgets.QApplication.activeModalWidget() is None
    return dialogs[0]


def _find_visible_power_area_selector() -> PowerAreaSelector:
    """Return the visible map area selection overlay.

    :return: Active PowerAreaSelector instance.
    """
    widgets: list[QtWidgets.QWidget] = QtWidgets.QApplication.allWidgets()
    selectors: list[PowerAreaSelector] = [widget for widget in widgets
                                          if isinstance(widget, PowerAreaSelector) and widget.isVisible()]
    assert len(selectors) == 1
    return selectors[0]


def _accept_power_import_dialog() -> None:
    """Set import options and accept the active dialog.

    :return: None.
    """
    dialog: PowerImportDialog = QtWidgets.QApplication.activeModalWidget()
    assert isinstance(dialog, PowerImportDialog)
    dialog.ui.zoom_spinBox.setValue(14)
    dialog.ui.waypoint_skip_spinBox.setValue(60)
    dialog.ui.snap_distance_spinBox.setValue(75)
    dialog.ui.aggressiveness_comboBox.setCurrentIndex(2)
    dialog.ui.accept_button.click()


def _select_initial_power_area(pos1: QtCore.QPoint, pos2: QtCore.QPoint) -> None:
    """Drag a rectangle on the initial map area selection overlay.

    :param pos1: Drag start point.
    :param pos2: Drag end point.
    :return: None.
    """
    selector: PowerAreaSelector = _find_visible_power_area_selector()
    QtTest.QTest.mousePress(selector, QtCore.Qt.MouseButton.LeftButton, pos=pos1)
    QtTest.QTest.mouseMove(selector, pos2)
    QtTest.QTest.mouseRelease(selector, QtCore.Qt.MouseButton.LeftButton, pos=pos2)


def _cancel_initial_power_area() -> None:
    """Cancel the initial map area selection with Escape.

    :return: None.
    """
    selector: PowerAreaSelector = _find_visible_power_area_selector()
    QtTest.QTest.keyClick(selector, QtCore.Qt.Key.Key_Escape)


def _accept_osm_import_error_log() -> None:
    """Verify that an import failure is displayed in a log dialogue.

    :return: None.
    """
    dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    assert isinstance(dialog, LogsDialogue)
    assert dialog.logger.has_errors()
    dialog.accept()


def _dismiss_unexpected_import_log() -> None:
    """Close and print any unexpected import failure during the GUI scenario.

    :return: None.
    """
    dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    if isinstance(dialog, LogsDialogue):
        print([(entry.msg, entry.value) for entry in dialog.logger.entries], flush=True)
        dialog.accept()
    else:
        pass


def _scenario_imported_power_map() -> None:
    """Draw an imported circuit and its reduced line geometry on the map.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    points: list[list[float]] = [[-3.0, 40.0], [-2.99, 40.01], [-2.98, 40.02], [-2.97, 40.0]]
    feature: PowerFeature = PowerFeature(PowerLayer.Line, 1, 'LineString', points,
                                         dict(osm_id=30, voltage=220.0, circuits=2), 12, 2000, 1500)
    hvdc_feature: PowerFeature = PowerFeature(PowerLayer.Line, 2, 'LineString', points,
                                              dict(osm_id=31, voltage=320.0, frequency=0), 12, 2000, 1500)
    station: PowerFeature = PowerFeature(PowerLayer.SubstationPoint, 3, 'Point', [-3.0, 40.0],
                                         dict(osm_id=32, voltage=220.0, voltage_2=110.0), 12, 2000, 1500)
    generator: PowerFeature = PowerFeature(PowerLayer.Generator, 4, 'Point', [-2.95, 40.01],
                                           dict(osm_id=33, source='solar', output=10.0), 12, 2000, 1500)
    circuit: vge.MultiCircuit
    logger: vge.Logger
    circuit, logger = power_features_to_circuit([station, feature, hvdc_feature, generator], waypoint_skip_percent=50.0)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit = circuit
    gui.diagrams_tab.create_circuit_stored_diagrams()
    assert len(gui.diagrams_tab.diagram_widgets_list) == 1
    editor: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    dialog: PowerImportDialog = PowerImportDialog(zoom=25, parent=editor)
    assert dialog.ui.zoom_spinBox.value() == 17
    assert dialog.ui.snap_distance_spinBox.value() == 50
    assert dialog.ui.aggressiveness_comboBox.currentData() == ConnectionAggressiveness.Conservative
    assert dialog.ui.assemble_check.isChecked() and dialog.ui.minimum_voltage.value() == 60.0
    assert dialog.ui.maximum_gap.value() == 5.0
    QtCore.QTimer.singleShot(0, _accept_power_import_dialog)
    assert dialog.exec() == QtWidgets.QDialog.DialogCode.Accepted
    assert dialog.ui.zoom_spinBox.value() == 14
    assert dialog.ui.waypoint_skip_spinBox.value() == 60
    assert dialog.ui.snap_distance_spinBox.value() == 75
    assert dialog.ui.aggressiveness_comboBox.currentData() == ConnectionAggressiveness.Nearest
    gui.show()
    app.processEvents()
    # Launching from the map starts area selection first; cancelling it does not open the dialog.
    editor.import_osm_power()
    app.processEvents()
    assert editor._power_import_dialog is None
    _cancel_initial_power_area()
    app.processEvents()
    assert editor._power_import_dialog is None
    # Selecting an area opens the non-modal dialog; editing the area updates it without blocking the UI.
    editor.import_osm_power()
    app.processEvents()
    assert editor._power_import_dialog is None
    _select_initial_power_area(QtCore.QPoint(20, 20), QtCore.QPoint(80, 70))
    app.processEvents()
    non_modal_dialog: PowerImportDialog = _find_visible_power_import_dialog()
    initial_area_text: str = non_modal_dialog.ui.area_label.text()
    non_modal_dialog.ui.edit_area_button.click()
    app.processEvents()
    assert not non_modal_dialog.isVisible()
    _select_initial_power_area(QtCore.QPoint(40, 40), QtCore.QPoint(120, 100))
    app.processEvents()
    non_modal_dialog = _find_visible_power_import_dialog()
    assert non_modal_dialog.ui.area_label.text() != initial_area_text
    non_modal_dialog.close()
    app.processEvents()
    assert editor._power_import_dialog is None
    assert editor._power_import_worker is None
    assert editor.graphics_manager.query(circuit.generators[0]) is not None
    mapped_station = next(site for site in circuit.substations if site.code == '32')
    mapped_levels = [level for level in circuit.voltage_levels if level.substation is mapped_station]
    assert {110.0, 220.0}.issubset({level.Vnom for level in mapped_levels})
    assert all(editor.graphics_manager.query(level) is not None for level in mapped_levels)
    assert circuit.lines[0].bus_from.substation is mapped_station
    assert circuit.lines[0].bus_from.voltage_level.Vnom == 220.0
    graphic = editor.graphics_manager.query(circuit.lines[0])
    assert graphic is not None
    assert len(graphic.nodes_list) == 3
    assert len(graphic.segments_list) >= 2
    hvdc_graphic = editor.graphics_manager.query(circuit.get_hvdc()[0])
    assert hvdc_graphic is not None
    assert len(hvdc_graphic.nodes_list) == 3
    assert len(hvdc_graphic.segments_list) >= 2
    assert logger.entries
    menu: QtWidgets.QMenu = QtWidgets.QMenu()
    editor.populate_diagram_context_menu(menu)
    actions = [action for action in menu.actions() if action.text() == 'Import OSM power infrastructure']
    assert len(actions) == 1
    assert not actions[0].icon().isNull()
    transformer = PowerFeature(PowerLayer.Transformer, 5, 'Point', [-3.0, 40.0],
                               dict(osm_id=34, voltage_primary=220.0, voltage_secondary=110.0,
                                    voltage_tertiary=20.0), 12, 2000, 1500)
    switch = PowerFeature(PowerLayer.Switch, 6, 'Point', [-3.0, 40.0],
                          dict(osm_id=35, type='disconnector'), 12, 2000, 1500)
    new_line = PowerFeature(PowerLayer.Line, 7, 'LineString', [[-3.0, 40.0], [-3.05, 40.05]],
                            dict(osm_id=36, voltage=220.0, circuits=2), 12, 2000, 1500)
    existing_line = circuit.get_lines()[0]
    existing_generator = circuit.get_generators()[0]
    circuit.create_profiles(steps=2, step_length=1, step_unit='h')
    existing_line.active_prof.set(np.array([True, False]))
    existing_generator.P_prof.set(np.array([10.0, 20.0]))
    existing_line_profile = existing_line.active_prof
    existing_generator_profile = existing_generator.P_prof
    existing_line.name = 'Edited line'
    existing_line.code = 'custom code'
    existing_line.comment = 'User-edited line comment'
    existing_line.R = 0.123
    existing_generator.name = 'Edited generator'
    mapped_station.name = 'Edited substation'
    mapped_station.code = 'custom station code'
    mapped_station.comment = 'User-edited station comment'
    station_location = editor.diagram.query_point(mapped_station)
    station_location.label_offset_x = 12.0
    second, second_log = power_features_to_circuit([station, feature, hvdc_feature, generator, transformer, switch, new_line])
    line_template: vge.SequenceLineType = vge.SequenceLineType(name='220 kV double', Vnom=220.0,
                                                               n_circuits=2, Imax=1.0, R=0.1, X=0.2)
    circuit.add_sequence_line(line_template)
    editor._power_import_circuit = circuit
    editor._power_import_diagram = editor.diagram
    editor.finish_osm_power_import(second, second_log)
    assert len(circuit.get_lines()) == 2
    assert circuit.get_lines()[0] is existing_line and existing_line.name == 'Edited line'
    assert existing_line.code == 'custom code' and existing_line.comment == 'User-edited line comment'
    assert existing_line.R == 0.123 and existing_line.template is None
    assert circuit.get_lines()[1].template is line_template and circuit.get_lines()[1].rate > 0.0
    assert circuit.get_lines()[1].bus_from.substation is mapped_station
    assert len(circuit.get_hvdc()) == 1
    assert len(circuit.get_generators()) == 1 and circuit.get_generators()[0] is existing_generator
    assert existing_generator.name == 'Edited generator'
    assert existing_line.active_prof is existing_line_profile
    assert existing_generator.P_prof is existing_generator_profile
    np.testing.assert_array_equal(existing_line.active_prof.toarray(), [True, False])
    np.testing.assert_array_equal(existing_generator.P_prof.toarray(), [10.0, 20.0])
    assert mapped_station.name == 'Edited substation' and mapped_station.code == 'custom station code'
    assert mapped_station.comment == 'User-edited station comment'
    assert editor.diagram.query_point(mapped_station) is station_location and station_location.label_offset_x == 12.0
    assert len(circuit.get_transformers3w()) == 1
    assert len(circuit.get_transformers2w()) == 0
    assert circuit.buses.count(second.get_transformers3w()[0].bus0) == 1
    assert len(circuit.get_windings()) == 3
    assert len(circuit.get_switches()) == 1
    assert editor.graphics_manager.query(circuit.get_lines()[1]) is not None
    assert editor.graphics_manager.query(existing_generator) is not None
    before: tuple[int, int, int, int, int] = (len(circuit.substations), len(circuit.buses),
                                               len(circuit.voltage_levels), len(circuit.lines), len(circuit.generators))
    third, third_log = power_features_to_circuit([station, feature, hvdc_feature, generator, transformer, switch, new_line])
    editor._power_import_circuit = circuit
    editor._power_import_diagram = editor.diagram
    editor.finish_osm_power_import(third, third_log)
    assert before == (len(circuit.substations), len(circuit.buses), len(circuit.voltage_levels),
                      len(circuit.lines), len(circuit.generators))
    assert existing_line.name == 'Edited line' and existing_line.R == 0.123
    assert editor.diagram.query_point(mapped_station) is station_location and station_location.label_offset_x == 12.0
    other_diagram: MapDiagram = MapDiagram(name='Second map', tile_source=editor.diagram.tile_source)
    circuit.add_diagram(other_diagram)
    other_editor: GridMapWidget = gui.diagrams_tab._create_widget_from_diagram(other_diagram)
    gui.diagrams_tab._append_diagram_widget(other_editor)
    fourth, fourth_log = power_features_to_circuit([station, feature, hvdc_feature, generator, transformer, switch, new_line])
    other_editor._power_import_circuit = circuit
    other_editor._power_import_diagram = other_diagram
    other_editor.finish_osm_power_import(fourth, fourth_log)
    assert before == (len(circuit.substations), len(circuit.buses), len(circuit.voltage_levels),
                      len(circuit.lines), len(circuit.generators))
    assert other_editor.graphics_manager.query(mapped_station) is not None
    assert other_editor.graphics_manager.query(existing_line) is not None
    assert other_editor.graphics_manager.query(existing_generator) is not None
    assert other_diagram.query_point(mapped_station).label_offset_x == 12.0
    assert editor.diagram.query_point(mapped_station) is station_location
    editor._power_import_circuit = circuit
    QtCore.QTimer.singleShot(0, _accept_osm_import_error_log)
    editor.fail_osm_power_import('Tile download failed')
    assert any('Tile download failed' in entry.value for entry in editor._power_import_log.entries)
    gui.stop_all_threads()
    app.processEvents()


def _scenario_assembled_power_import() -> None:
    """Transfer an assembled 20 kV network through the map import path.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    grid: vge.MultiCircuit = vge.MultiCircuit()
    diagram: MapDiagram = MapDiagram(name='Map', tile_source=gui.diagrams_tab.tile_sources[0].tile_set_name)
    grid.add_diagram(diagram)
    gui.circuit = grid
    gui.diagrams_tab.create_circuit_stored_diagrams()
    editor: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    features: list[PowerFeature] = [
        PowerFeature(PowerLayer.Line, 1, 'LineString', [[1.0, 2.0], [1.01, 2.0]],
                     dict(osm_id=1, voltage=20.0), 12, 1, 1),
        PowerFeature(PowerLayer.Line, 2, 'LineString', [[1.011, 2.0], [1.02, 2.0]],
                     dict(osm_id=2, voltage=20.0), 12, 1, 1),
    ]
    imported, logger = assemble_osm_transmission(features, 11.0, 0.2, 50.0, endpoint_snap_m=0.0)
    editor._power_import_circuit = grid
    editor._power_import_diagram = editor.diagram
    editor._power_import_worker = PowerImportWorker(0, 0, 1, 1, 12, '/tmp', 0, assemble=True)
    QtCore.QTimer.singleShot(0, _dismiss_unexpected_import_log)
    editor.finish_osm_power_import(imported, logger)
    roots = active_topology(grid, False, False)
    assert len(grid.lines) == 3 and all(line.active for line in grid.lines)
    assert len({roots[bus.idtag] for bus in grid.buses}) == 1
    assert len(grid.overhead_line_types) == 1 and len(grid.wire_types) == 1
    assert all(line.template is grid.overhead_line_types[0] for line in grid.lines)
    grid.add_bus(vge.Bus(name='Existing isolated bus', Vnom=20.0))
    repeated, repeated_log = assemble_osm_transmission(features, 11.0, 0.2, 50.0, endpoint_snap_m=0.0)
    editor._power_import_circuit = grid
    editor._power_import_diagram = editor.diagram
    editor._power_import_worker = PowerImportWorker(0, 0, 1, 1, 12, '/tmp', 0, assemble=True)
    QtCore.QTimer.singleShot(0, _accept_osm_import_error_log)
    editor.finish_osm_power_import(repeated, repeated_log)
    assert any('active electrical islands' in entry.value for entry in editor._power_import_log.entries)
    assert len(grid.lines) == 3
    gui.stop_all_threads()
    app.processEvents()


class MergeVoltageDriver:
    """Respond to the real merge dialogs in an isolated GUI scenario."""

    def __init__(self, cancel_second_voltage: bool) -> None:
        """Choose whether to cancel after the first voltage.

        :param cancel_second_voltage: Cancel the second voltage input.
        :return: None.
        """
        self.cancel_second_voltage: bool = cancel_second_voltage
        self.voltage_count: int = 0

    def respond(self) -> None:
        """Drive one visible dialog and schedule the next response.

        :return: None.
        """
        dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
        if isinstance(dialog, CheckListDialogue):
            if dialog.windowTitle().startswith('Merge into'):
                QtCore.QTimer.singleShot(20, self.respond)
                dialog.accept_btn.click()
            else:
                dialog.reject()
        elif isinstance(dialog, QtWidgets.QInputDialog):
            self.voltage_count += 1
            if self.cancel_second_voltage and self.voltage_count == 2:
                dialog.reject()
            else:
                dialog.setDoubleValue(110.0 if self.voltage_count == 1 else 220.0)
                QtCore.QTimer.singleShot(20, self.respond)
                dialog.accept()
        else:
            QtCore.QTimer.singleShot(20, self.respond)


def _choose_voltage_colour() -> None:
    """Choose the voltage option in the map colour dialog.

    :return: None.
    """
    dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    assert isinstance(dialog, ListSelectWindow)
    matches = dialog.list_widget.findItems('voltage level', QtCore.Qt.MatchFlag.MatchExactly)
    assert len(matches) == 1
    dialog.list_widget.setCurrentItem(matches[0])
    dialog.dbl_clicked(dialog.list_widget.currentIndex())


def _scenario_map_voltage_colouring() -> None:
    """Colour substations, voltage levels and lines in a real map editor.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    features: list[PowerFeature] = [
        PowerFeature(PowerLayer.SubstationPoint, 1, 'Point', [-3.0, 40.0],
                     dict(osm_id=1, voltage=220.0, voltage_2=110.0, voltage_3=66.0, voltage_4=33.0), 12, 2000, 1500),
        PowerFeature(PowerLayer.Line, 2, 'LineString', [[-3.0, 40.0], [-2.9, 40.0]],
                     dict(osm_id=2, voltage=220.0), 12, 2000, 1500),
        PowerFeature(PowerLayer.Line, 3, 'LineString', [[-3.0, 40.0], [-2.8, 40.0]],
                     dict(osm_id=3, voltage=320.0, frequency=0), 12, 2000, 1500),
        PowerFeature(PowerLayer.Line, 4, 'LineString', [[-2.0, 40.0], [-1.9, 40.0]],
                     dict(osm_id=4), 12, 2000, 1500),
    ]
    circuit, _ = power_features_to_circuit(features)
    dc_from: vge.Bus = circuit.add_bus(vge.Bus(name='DC from', Vnom=220.0, is_dc=True,
                                               substation=circuit.lines[0].bus_from.substation))
    dc_to: vge.Bus = circuit.add_bus(vge.Bus(name='DC to', Vnom=220.0, is_dc=True,
                                             substation=circuit.lines[0].bus_to.substation))
    dc_line: vge.DcLine = vge.DcLine(bus_from=dc_from, bus_to=dc_to, name='DC line')
    dc_line.locations.add_location(lat=40.0, long=-3.0)
    dc_line.locations.add_location(lat=40.0, long=-2.9)
    circuit.add_dc_line(dc_line)
    circuit.diagrams[0].set_point(dc_line, MapLocation(api_object=dc_line))
    for point in dc_line.locations.data:
        circuit.diagrams[0].set_point(point, MapLocation(latitude=point.lat, longitude=point.long, api_object=point))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit = circuit
    gui.diagrams_tab.create_circuit_stored_diagrams()
    editor: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    station = next(site for site in circuit.substations if site.code == '1')
    station_graphic: SubstationGraphicItem = editor.graphics_manager.query(station)
    line_graphic = editor.graphics_manager.query(circuit.lines[0])
    hvdc_graphic = editor.graphics_manager.query(circuit.get_hvdc()[0])
    dc_graphic = editor.graphics_manager.query(dc_line)
    unknown_graphic = editor.graphics_manager.query(circuit.lines[1])
    previous_unknown = QtGui.QColor(unknown_graphic.color)
    previous_style = line_graphic.style
    line_graphic.set_colour(line_graphic.color, line_graphic.style, tool_tip='Keep this tooltip')
    QtCore.QTimer.singleShot(0, _choose_voltage_colour)
    editor.ui.action_color.trigger()
    level_colours: dict[float, str] = dict()
    for level in circuit.voltage_levels:
        if level.substation is station and level.Vnom > 0.0:
            level_graphic: VoltageLevelGraphicItem = editor.graphics_manager.query(level)
            level_colours[level.Vnom] = level_graphic.colorBorder.name()
            assert level_graphic.pen().color().name() == level_graphic.colorBorder.name()
        else:
            pass
    assert len(set(level_colours.values())) == 4
    assert station_graphic.border_color.name() == level_colours[220.0] == line_graphic.color.name()
    assert dc_graphic.color.name() == level_colours[220.0]
    assert hvdc_graphic.color.name() not in set(level_colours.values())
    assert unknown_graphic.color == previous_unknown
    assert line_graphic.style == previous_style
    assert line_graphic.polyline.toolTip() == 'Keep this tooltip'
    station_graphic.border_color = QtGui.QColor('#123456')
    station_graphic.set_default_color()
    line_graphic.set_colour(QtGui.QColor('#123456'), line_graphic.style, tool_tip='Keep this tooltip')
    editor.ui.action_color_lines.trigger()
    assert station_graphic.border_color.name() == '#123456'
    assert line_graphic.color.name() == level_colours[220.0]
    assert line_graphic.polyline.toolTip() == 'Keep this tooltip'
    gui.stop_all_threads()
    app.processEvents()


def _check_island_log() -> None:
    """Verify the repair log was displayed and close it.

    :return: None.
    """
    dialog: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    assert isinstance(dialog, LogsDialogue)
    assert any('Added inactive inferred island connection' in entry.msg for entry in dialog.logger.entries)
    assert any('Raised line rating' in entry.msg for entry in dialog.logger.entries)
    dialog.accept_btn.click()


def _scenario_connect_islands() -> None:
    """Run the Utils island-repair window and verify created equipment, graphics and log.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    features: list[PowerFeature] = [
        PowerFeature(PowerLayer.SubstationPoint, 1, 'Point', [-3.0, 40.0],
                     dict(osm_id=1, voltage=220.0), 12, 2000, 1500),
        PowerFeature(PowerLayer.SubstationPoint, 2, 'Point', [-2.99, 40.0],
                     dict(osm_id=2, voltage=110.0), 12, 2000, 1500),
    ]
    circuit, _ = power_features_to_circuit(features)
    generator: vge.Generator = vge.Generator(name='Plant', Snom=80.0, Pmax=70.0)
    circuit.add_generator(bus=circuit.buses[0], api_obj=generator)
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit = circuit
    gui.diagrams_tab.create_circuit_stored_diagrams()
    editor: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    gui.show()
    app.processEvents()
    gui.ui.actionConnect_islands.trigger()
    app.processEvents()
    repair_dialogs: list[IslandRepairDialog] = [
        widget for widget in QtWidgets.QApplication.allWidgets()
        if isinstance(widget, IslandRepairDialog) and widget.isVisible()
    ]
    assert len(repair_dialogs) == 1
    repair_dialog: IslandRepairDialog = repair_dialogs[0]
    assert not repair_dialog.isModal()
    assert QtWidgets.QApplication.activeModalWidget() is None
    repair_dialog.ui.distance_spinBox.setValue(2.0)
    assert repair_dialog.ui.include_inactive_checkBox.isChecked()
    assert repair_dialog.ui.include_links_checkBox.isChecked()
    QtCore.QTimer.singleShot(100, _check_island_log)
    repair_dialog.ui.accept_button.click()
    app.processEvents()
    assert gui.database_tab._island_repair_dialog is None
    assert len(circuit.lines) == 1 and len(circuit.transformers2w) == 1
    line: vge.Line = circuit.lines[0]
    assert not line.active and not circuit.transformers2w[0].active
    assert line.rate == 80.0 and circuit.transformers2w[0].rate == 80.0
    assert editor.graphics_manager.query(line) is not None
    assert editor.diagram.query_point(line) is not None
    assert len(line.locations.data) == 2
    assert editor.graphics_manager.query(line.bus_to.voltage_level) is not None
    gui.stop_all_threads()
    app.processEvents()


def _scenario_merge_zero_voltage() -> None:
    """Check cancelled and completed merges of zero-voltage map objects.

    :return: None.
    """
    app: QtWidgets.QApplication = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    features: list[PowerFeature] = [
        PowerFeature(PowerLayer.SubstationPoint, 1, 'Point', [-3.0, 40.0], dict(osm_id=1), 12, 2000, 1500),
        PowerFeature(PowerLayer.SubstationPoint, 2, 'Point', [-2.9, 40.0], dict(osm_id=2), 12, 2000, 1500),
    ]
    circuit, _ = power_features_to_circuit(features)
    orphan_bus: vge.Bus = circuit.add_bus(vge.Bus(name='Unassigned voltage level', Vnom=0.0,
                                                 substation=circuit.substations[1]))
    known_level: vge.VoltageLevel = vge.VoltageLevel(name='Known level', Vnom=33.0,
                                                      substation=circuit.substations[0])
    circuit.add_voltage_level(known_level)
    known_level_bus: vge.Bus = circuit.add_bus(vge.Bus(name='Bus with known level', Vnom=0.0,
                                                      substation=circuit.substations[0], voltage_level=known_level))
    inconsistent_bus: vge.Bus = circuit.add_bus(vge.Bus(name='Bus with unknown level voltage', Vnom=330.0,
                                                        substation=circuit.substations[1],
                                                        voltage_level=circuit.voltage_levels[1]))
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.circuit = circuit
    gui.diagrams_tab.create_circuit_stored_diagrams()
    editor: GridMapWidget = gui.diagrams_tab.diagram_widgets_list[0]
    recipient: SubstationGraphicItem = editor.graphics_manager.query(circuit.substations[0])
    source: SubstationGraphicItem = editor.graphics_manager.query(circuit.substations[1])
    source_level = circuit.voltage_levels[1]
    source_bus = circuit.buses[1]
    source.setSelected(True)
    cancelled: MergeVoltageDriver = MergeVoltageDriver(cancel_second_voltage=True)
    QtCore.QTimer.singleShot(0, cancelled.respond)
    recipient.merge_selected_substations()
    assert cancelled.voltage_count == 2
    assert len(circuit.substations) == 2
    assert [level.Vnom for level in circuit.voltage_levels] == [0.0, 0.0, 33.0]
    assert [bus.Vnom for bus in circuit.buses] == [0.0, 0.0, 0.0, 0.0, 330.0]
    assert editor.graphics_manager.query(source_level) in source.voltage_level_graphics
    accepted: MergeVoltageDriver = MergeVoltageDriver(cancel_second_voltage=False)
    QtCore.QTimer.singleShot(0, accepted.respond)
    recipient.merge_selected_substations()
    assert accepted.voltage_count == 3
    assert len(circuit.substations) == 1
    assert [level.Vnom for level in circuit.voltage_levels] == [110.0, 220.0, 33.0]
    assert [bus.Vnom for bus in circuit.buses] == [110.0, 220.0, 220.0, 33.0, 220.0]
    assert source_bus.substation is recipient.api_object and source_level.substation is recipient.api_object
    assert orphan_bus.substation is recipient.api_object
    assert known_level_bus.Vnom == known_level.Vnom
    assert inconsistent_bus.Vnom == source_level.Vnom
    moved: VoltageLevelGraphicItem = editor.graphics_manager.query(source_level)
    assert isinstance(moved, VoltageLevelGraphicItem)
    assert moved in recipient.voltage_level_graphics and moved.parentItem() is recipient
    assert len(recipient.voltage_level_graphics) == 2
    assert moved.radius > 0.0
    gui.stop_all_threads()
    app.processEvents()


def main() -> None:
    """
    Dispatch one regression scenario in an isolated child process.
    """
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    if len(sys.argv) != 3:
        raise ValueError("Usage: diagram_widget_storage_runner.py <scenario> <tmp_path>")

    scenario = sys.argv[1]
    tmp_path = Path(sys.argv[2])

    if scenario == "create_stored_diagrams":
        _scenario_create_stored_diagrams(tmp_path=tmp_path)
    elif scenario == "remove_non_active_diagram":
        _scenario_remove_non_active_diagram(tmp_path=tmp_path)
    elif scenario == "delete_db_object":
        _scenario_delete_db_object(tmp_path=tmp_path)
    elif scenario == "diagram_removal_and_compiled_arrays":
        _scenario_diagram_removal_and_compiled_arrays()
    elif scenario == "diagram_confirmation_project_change":
        _scenario_diagram_confirmation_project_change()
    elif scenario == "activate_scenario_without_diagrams":
        _scenario_activate_scenario_without_diagrams()
    elif scenario == "map_sources_survive_project_replacement":
        _scenario_map_sources_survive_project_replacement()
    elif scenario == "replacement_and_selection_cleanup":
        _scenario_replacement_and_selection_cleanup()
    elif scenario == "toolbar_selects_original_diagram":
        _scenario_toolbar_selects_original_diagram()
    elif scenario == "map_toolbar":
        _scenario_map_toolbar(tmp_path)
    elif scenario == "independent_diagram_controls":
        _scenario_independent_diagram_controls()
    elif scenario == "designer_action_roundtrip":
        _scenario_designer_action_roundtrip(tmp_path)
    elif scenario == "imported_power_map":
        _scenario_imported_power_map()
    elif scenario == "assembled_power_import":
        _scenario_assembled_power_import()
    elif scenario == "merge_zero_voltage":
        _scenario_merge_zero_voltage()
    elif scenario == "map_voltage_colouring":
        _scenario_map_voltage_colouring()
    elif scenario == "connect_islands":
        _scenario_connect_islands()
    else:
        raise ValueError(f"Unknown scenario: {scenario}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        os._exit(1)
    else:
        os._exit(0)
