# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
from time import perf_counter
from typing import Any, Dict, Iterable, List, TYPE_CHECKING, Tuple, Union

import networkx as nx
import numpy as np
from PySide6 import QtGui, QtWidgets, QtCore

import VeraGridEngine.Devices.Diagrams.palettes as palettes
from VeraGridEngine import ContingencyOperationTypes
from VeraGridEngine.Devices.Diagrams.map_diagram import MapDiagram
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice
from VeraGridEngine.Devices.Parents.injection_parent import InjectionParent
from VeraGridEngine.IO.file_system import tiles_path
from VeraGridEngine.Devices.types import ALL_DEV_TYPES
from VeraGridEngine.Utils.progress_bar import print_progress_bar
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import (SimulationTypes, DeviceType, SchematicAutoRouteStyle, DynamicSimulationMode)
from VeraGridEngine.Devices.Diagrams.schematic_diagram import SchematicDiagram
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.Diagrams.diagram_group import DiagramGroup
from VeraGridEngine.Devices.Diagrams.grouped_schematic_graph import (create_schematic_groups,
                                                                   get_bus_group_association)

import VeraGridEngine.Devices as dev
import VeraGridEngine.Simulations as sim
import VeraGrid.Gui.gui_functions as gf
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import (SchematicWidget,
                                                                    BusGraphicItem,
                                                                    generate_schematic_diagram,
                                                                    make_vicinity_diagram,
                                                                    make_diagram_from_buses)
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_auto_layout import (should_auto_layout_before_first_draw,
                                                                         apply_initial_auto_layout_to_diagram)
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget, generate_map_diagram
from VeraGrid.Gui.Diagrams.base_diagram_widget import BaseDiagramWidget
from VeraGrid.Gui.Diagrams.graphics_manager import ALL_GRAPHICS
from VeraGrid.Gui.Diagrams.SchematicWidget.diagram_bus_selection_dialogue import DiagramBusSelectorDialogue
from VeraGrid.Gui.Diagrams.diagrams_model import DiagramsTreeModel
from VeraGrid.Gui.messages import yes_no_question, error_msg, info_msg, warning_msg
from VeraGrid.Gui.Main.object_select_window import ObjectSelectWindow, ListSelectWindow
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.TileProviders.openfreemap import create_map_tile_sources
from VeraGrid.Gui.Diagrams.MapWidget.Tiles.tiles import Tiles
from VeraGrid.Gui.object_proxy_model import ObjectModelFilterProxy
from VeraGrid.Gui.Diagrams.MapWidget.Substation.substation_graphic_item import SubstationGraphicItem
from VeraGrid.Gui.ShortCircuitEditor.short_circuit_selector import ShortCircuitSelector
from VeraGrid.Gui.general_dialogues import (CheckListDialogue, StartEndSelectionDialogue,
                                            InputNumberDialogue)
from VeraGrid.Gui.dialog_lifecycle import (delete_dialog_safely, exec_dialog_safely, is_dialog_available,
                                           is_qt_object_available)
from VeraGrid.Gui.i18n import translate_tree_label
from VeraGrid.Gui.Icons.icon_associations import DEV_ICONS_DICT, SIMULATION_ICONS_DICT
from VeraGrid.Gui.Diagrams.diagrams_tab_ui import Ui_DiagramsTabWidget
from VeraGrid.Gui.scenario_tree_model import ScenarioTreeModel
from VeraGridEngine.Devices.multiverse import MultiVerse, ScenarioNode
from PySide6.QtCore import QItemSelectionModel, QModelIndex, QObject, QPoint, Qt

ALL_EDITORS = Union[SchematicWidget, GridMapWidget, BaseDiagramWidget]
ALL_EDITORS_NONE = Union[None, SchematicWidget, GridMapWidget]
DIAGRAM_WIDGETS = Union[SchematicWidget, GridMapWidget]


if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class VideoExportWorker(QtCore.QObject):
    """
    VideoExportWorker
    """
    progress_signal = QtCore.Signal(float)
    progress_text = QtCore.Signal(str)
    done_signal = QtCore.Signal()

    def __init__(self, filename, diagram: ALL_EDITORS,
                 fps: int, start_idx: int, end_idx: int, current_study: SimulationTypes | str):
        """

        :param filename:
        :param diagram:
        :param fps:
        :param start_idx:
        :param end_idx:
        :param current_study:
        """
        QtCore.QObject.__init__(self)

        self.filename = filename
        self.diagram = diagram
        self.fps: int = fps
        self.start_idx: int = start_idx
        self.end_idx: int = end_idx
        self.current_study: SimulationTypes | str = current_study

        self.logger: Logger = Logger()

    def run(self):
        """
        Run function
        :return:
        """
        total_start_time: float = perf_counter()
        colour_elapsed_time: float = 0.0
        capture_elapsed_time: float = 0.0
        write_elapsed_time: float = 0.0
        frame_count: int = max(self.end_idx - self.start_idx, 0)

        # Mark export mode explicitly so the diagram can skip non-visual work.
        self.diagram.set_video_export_active(True)

        try:
            # Start the encoder only once before the frame loop begins.
            w, h = self.diagram.start_video_recording(fname=self.filename, fps=self.fps, logger=self.logger)

            # Recolour the diagram for each simulation step and then capture it.
            for t_idx in range(self.start_idx, self.end_idx):
                colour_start_time: float = perf_counter()
                self.diagram.grid_colour_function(
                    self.current_study,
                    t_idx,
                    False
                )
                self.diagram.set_video_time_index(time_index=t_idx)
                colour_end_time: float = perf_counter()
                colour_elapsed_time += colour_end_time - colour_start_time

                frame_capture_elapsed_time: float
                frame_write_elapsed_time: float
                frame_capture_elapsed_time, frame_write_elapsed_time = self.diagram.capture_video_frame_timed(
                    w=w,
                    h=h,
                    logger=self.logger
                )
                capture_elapsed_time += frame_capture_elapsed_time
                write_elapsed_time += frame_write_elapsed_time

                self.progress_text.emit(f"Saving frame {t_idx} / {self.end_idx}")
                self.progress_signal.emit(t_idx / self.end_idx)

                print_progress_bar(t_idx + 1, self.end_idx)

            # Finalize the encoder after all frames have been flushed.
            self.diagram.end_video_recording()

            self.logger.add_info(f"Video saved to {self.filename}")
            total_end_time: float = perf_counter()
            total_elapsed_time: float = total_end_time - total_start_time
            other_elapsed_time: float = total_elapsed_time - colour_elapsed_time - capture_elapsed_time - write_elapsed_time

            self.logger.add_info(
                "Video export timing "
                f"frames={frame_count}, "
                f"total={total_elapsed_time * 1000.0:.1f} ms, "
                f"colour={colour_elapsed_time * 1000.0:.1f} ms, "
                f"capture={capture_elapsed_time * 1000.0:.1f} ms, "
                f"write={write_elapsed_time * 1000.0:.1f} ms, "
                f"other={other_elapsed_time * 1000.0:.1f} ms"
            )

            if frame_count > 0:
                self.logger.add_info(
                    "Video export timing per frame "
                    f"colour={colour_elapsed_time * 1000.0 / frame_count:.1f} ms, "
                    f"capture={capture_elapsed_time * 1000.0 / frame_count:.1f} ms, "
                    f"write={write_elapsed_time * 1000.0 / frame_count:.1f} ms"
                )
            else:
                pass

        finally:
            # Always restore the interactive colouring mode even after export failures.
            self.diagram.set_video_export_active(False)

        self.done_signal.emit()




class DiagramsTabWidget(QtWidgets.QWidget):
    """
    Independent widget hosting the Grid / Diagrams workspace, scenarios, and diagram controllers.
    """

    def __init__(self,
                 main_gui: VeraGridMainGUI,
                 parent: QtWidgets.QWidget | None = None) -> None:
        """
        Initialize the Diagrams tab widget.

        :param main_gui: Main VeraGrid window instance.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QWidget.__init__(self, parent)
        self.main_gui: VeraGridMainGUI = main_gui
        self.ui: Ui_DiagramsTabWidget = Ui_DiagramsTabWidget()
        self.ui.setupUi(self)
        self.ui.diagram_selection_splitter.setStretchFactor(0, 10)
        self.ui.diagram_selection_splitter.setStretchFactor(1, 2)


        # list of diagrams
        self.diagram_widgets_list: List[DIAGRAM_WIDGETS] = list()

        # flag to avoid circular updating of the display settings when changing diagrams
        self._enable_setting_auto_upgrade = True

        # Declare the map
        palettes_list = [palettes.Colormaps.VeraGrid,
                         palettes.Colormaps.Green2Red,
                         palettes.Colormaps.Heatmap,
                         palettes.Colormaps.TSO]
        self.cmap_index_dict = {pal: i for i, pal in enumerate(palettes_list)}

        # map tile sources
        self.tile_sources: List[Tiles] = create_map_tile_sources(cache_dir=tiles_path())
        self._retired_tile_sources: List[Tiles] = list()
        self.power_import_pool: QtCore.QThreadPool = QtCore.QThreadPool(self)
        self.tile_index_dict = {tile.tile_set_name: i for i, tile in enumerate(self.tile_sources)}
        self.tile_name_dict = {tile.tile_set_name: tile for tile in self.tile_sources}
        # Restore the corresponding keyless palette for diagrams saved with CARTO.
        self.tile_name_dict['Carto voyager'] = self.tile_sources[0]
        self.tile_name_dict['Carto positron'] = self.tile_sources[1]
        self.tile_name_dict['Carto dark matter'] = self.tile_sources[2]

        # Automatic layout modes
        self.layout_algorithms_dict = dict()
        self.layout_algorithms_dict['power_system_layout'] = nx.spring_layout
        self.layout_algorithms_dict['voltage_hierarchical_layout'] = nx.spring_layout
        self.layout_algorithms_dict['circular_layout'] = nx.circular_layout
        self.layout_algorithms_dict['random_layout'] = nx.random_layout
        self.layout_algorithms_dict['shell_layout'] = nx.shell_layout
        self.layout_algorithms_dict['spring_layout'] = nx.spring_layout
        self.layout_algorithms_dict['spectral_layout'] = nx.spectral_layout
        self.layout_algorithms_dict['fruchterman_reingold_layout'] = nx.fruchterman_reingold_layout
        self.layout_algorithms_dict['kamada_kawai'] = nx.kamada_kawai_layout
        self.layout_algorithms_dict['arf'] = nx.arf_layout
        self.layout_algorithms_dict['planar'] = nx.planar_layout
        self.layout_algorithms_dict['bipartite'] = nx.bipartite_layout
        self.layout_algorithms_dict['multipartite'] = nx.multipartite_layout


        # list of steps in the schematic
        self.schematic_list_steps = list()

        self.available_results_steps_dict: dict[SimulationTypes, list[str]] | None = None

        self.ui.diagramSearchLineEdit.setPlaceholderText(self.tr("Type to search in the current diagram"))

        # task watcher for video export
        self.video_thread: VideoExportWorker | None = None

        # --------------------------------------------------------------------------------------------------------------

        self.main_gui.ui.actionSetSelectedBusCountry.triggered.connect(lambda: self.set_selected_bus_property('country'))
        self.main_gui.ui.actionSetSelectedBusArea.triggered.connect(lambda: self.set_selected_bus_property('area'))
        self.main_gui.ui.actionSetSelectedBusZone.triggered.connect(lambda: self.set_selected_bus_property('zone'))


        self.main_gui.ui.actionAdd_selected_to_contingency.triggered.connect(self.add_selected_to_contingency)
        self.main_gui.ui.actionAdd_selected_as_remedial_action.triggered.connect(self.add_selected_to_remedial_action)
        self.main_gui.ui.actionAdd_selected_as_new_investment.triggered.connect(self.add_selected_to_investment)
        self.main_gui.ui.actionAdd_rms_event_to_selected.triggered.connect(self.add_rms_event_to_selected)
        self.main_gui.ui.actionAdd_emt_event_to_selected.triggered.connect(self.add_emt_event_to_selected)
        self.main_gui.ui.actionAdd_short_circuit_events.triggered.connect(self.add_short_circuit_events)


        self.main_gui.ui.actionEdit_simulation_time_limits.triggered.connect(self.edit_time_interval)


        # Buttons
        self.ui.diagramSearchButton.clicked.connect(self.search_diagram)


        # list / tree clicks
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
        diagrams_view.clicked.connect(self.set_selected_diagram_on_click)
        diagrams_view.doubleClicked.connect(self.set_selected_diagram_on_click)

        # sliders
        self.main_gui.database_tab.ui.db_step_slider.valueChanged.connect(self.objects_time_slider_change)

        # spinbox change

        # TreeView
        self.ui.combinationsTreeView.clicked.connect(self.combinations_tree_clicked)

        # context menu and drag-and-drop
        if diagrams_view is not None:
            diagrams_view.customContextMenuRequested.connect(self.show_diagrams_context_menu)
            diagrams_view.setContextMenuPolicy(QtGui.Qt.ContextMenuPolicy.CustomContextMenu)
            diagrams_view.setSelectionMode(QtWidgets.QAbstractItemView.SelectionMode.ExtendedSelection)
            diagrams_view.setDragEnabled(True)
            diagrams_view.setAcceptDrops(True)
            diagrams_view.setDropIndicatorShown(True)
            diagrams_view.setDragDropMode(QtWidgets.QAbstractItemView.DragDropMode.DragDrop)
            diagrams_view.setDefaultDropAction(QtCore.Qt.DropAction.MoveAction)




        self.ui.multiverseTreeView.setModel(self.main_gui.scenario_tree_model)

        # Disable editing on double-click, only allow editing via the rename menu option
        self.ui.multiverseTreeView.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)

        # Set context menu policy to CustomContextMenu
        self.ui.multiverseTreeView.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        # Connect context menu signal
        self.ui.multiverseTreeView.customContextMenuRequested.connect(self.show_scenario_tree_context_menu)

        # Show the initially active scenario (root) in the label
        self.ui.activeScenarioLabel.setText(f"Current: {self.main_gui.multiverse.current_model.name}")

    def retranslate_ui(self) -> None:
        """
        Reapply Qt translations to the Diagrams tab UI.

        :return: None.
        """
        self.ui.retranslateUi(self)
        diagram_widget: SchematicWidget | GridMapWidget
        for diagram_widget in self.diagram_widgets_list:
            diagram_widget.refresh_runtime_translations()

    def shutdown_tile_sources(self) -> bool:
        """
        Stop the map tile provider workers owned by the diagrams layer.

        :return: ``True`` when every tile worker has stopped.
        """
        all_stopped: bool = True
        diagram_widget: SchematicWidget | GridMapWidget
        for diagram_widget in self.diagram_widgets_list:
            if isinstance(diagram_widget, GridMapWidget):
                stopped: bool = diagram_widget.map.tile_src.shutdown()
                if stopped:
                    pass
                else:
                    all_stopped = False
            else:
                pass

        tile_source: Tiles
        for tile_source in self.tile_sources:
            stopped = tile_source.shutdown()
            if stopped:
                pass
            else:
                all_stopped = False

        remaining: List[Tiles] = list()
        for tile_source in self._retired_tile_sources:
            if tile_source.shutdown():
                pass
            else:
                remaining.append(tile_source)
                all_stopped = False
        self._retired_tile_sources = remaining

        return all_stopped

    def retain_stopping_tile_source(self, tile_source: Tiles) -> None:
        """Keep a tile source alive until its network workers have stopped.

        :param tile_source: Source whose shutdown timed out.
        :return: None.
        """
        if tile_source not in self._retired_tile_sources:
            self._retired_tile_sources.append(tile_source)
        else:
            pass

    def stop_all_threads(self) -> bool:
        """
        Stop diagram-owned worker threads, including tile workers.

        :return: ``True`` when every diagram worker has stopped.
        """
        imports_stopped: bool = self.power_import_pool.waitForDone(5000)
        if imports_stopped:
            return self.shutdown_tile_sources()
        else:
            return False

    def get_current_objects_model_view(self) -> ObjectModelFilterProxy | None:
        """
        Get the current ObjectModelFilterProxy from the GUI
        :return: ObjectModelFilterProxy
        """
        return self.main_gui.database_tab.ui.dataStructureTableView.model()

    def get_selected_db_table_objects(self) -> List[ALL_DEV_TYPES]:
        """
        Get the list of selected objects
        :return: List[ALL_DEV_TYPES]
        """
        model: ObjectModelFilterProxy | None = self.get_current_objects_model_view()

        if model is not None:
            sel_idx = self.main_gui.database_tab.ui.dataStructureTableView.selectedIndexes()
            if len(sel_idx) > 0:

                # get the unique rows
                unique = set()
                for idx in sel_idx:
                    unique.add(idx.row())

                return model.get_objects_at_proxy_rows(proxy_rows=sorted(unique))
            else:
                info_msg(self.tr('Select some cells'))
                return list()
        else:
            return list()

    def get_default_voltage(self) -> float:
        """
        Get the default marked voltage
        :return:
        """
        diagram_widget = self.get_selected_diagram_widget()

        if isinstance(diagram_widget, SchematicWidget):
            return diagram_widget.default_bus_voltage
        elif isinstance(diagram_widget, GridMapWidget):
            return diagram_widget.diagram.default_bus_voltage
        else:
            return 10.0

    def auto_layout(self):
        """
        Automatic layout of the nodes
        """

        diagram_widget = self.get_selected_diagram_widget()

        if isinstance(diagram_widget, SchematicWidget):
            diagram_widget.run_automatic_layout()
        elif diagram_widget is not None:
            info_msg(self.tr("The current diagram cannot be automatically layed out"))
        else:
            pass

    def bigger_nodes(self):
        """
        Move the nodes more separated
        """
        diagram = self.get_selected_diagram_widget()
        if diagram is not None:
            if isinstance(diagram, SchematicWidget):
                diagram.expand_node_distances()
                diagram.center_nodes()

    def smaller_nodes(self):
        """
        Move the nodes closer
        """
        diagram = self.get_selected_diagram_widget()
        if diagram is not None:
            if isinstance(diagram, SchematicWidget):
                diagram.shrink_node_distances()
                diagram.center_nodes()

    def center_nodes(self):
        """
        Center the nodes in the screen
        """

        widget = self.get_selected_diagram_widget()
        if widget is not None:
            if isinstance(widget, SchematicWidget):
                selected = self.get_diagram_selected_buses()

                if len(selected) == 0:
                    widget.center_nodes(elements=None)
                else:
                    buses = [bus for i, bus, graphic in selected]
                    widget.center_nodes(elements=buses)

            elif isinstance(widget, GridMapWidget):
                widget.center()

    def get_diagram_selected_buses(self) -> List[Tuple[int, dev.Bus, BusGraphicItem | None]]:
        """
        Get the selected buses
        :return: list of (bus position, bus object, bus_graphics object)
        """
        diagram_widget = self.get_selected_diagram_widget()
        if isinstance(diagram_widget, SchematicWidget):
            return diagram_widget.get_selected_buses()
        elif isinstance(diagram_widget, GridMapWidget):
            return diagram_widget.get_selected_buses()
        else:
            return list()

    def get_current_diagram_buses(self) -> List[Tuple[int, dev.Bus, BusGraphicItem]]:
        """
        Get the selected buses
        :return: list of (bus position, bus object, bus_graphics object)
        """
        diagram_widget = self.get_selected_diagram_widget()
        if isinstance(diagram_widget, SchematicWidget):
            return diagram_widget.get_buses()
        else:
            return list()

    def get_current_diagram_substations(self) -> List[Tuple[int, dev.Substation, SubstationGraphicItem]]:
        """
        Get the selected buses
        :return: list of (bus position, bus object, bus_graphics object)
        """
        diagram_widget = self.get_selected_diagram_widget()
        if isinstance(diagram_widget, GridMapWidget):
            return diagram_widget.get_substations()
        else:
            return list()

    def zoom_in(self):
        """
        Zoom the diagram in
        """
        diagram = self.get_selected_diagram_widget()
        if diagram is not None:
            if isinstance(diagram, SchematicWidget):
                diagram.zoom_in()
            elif isinstance(diagram, GridMapWidget):
                diagram.zoom_in()
            else:
                print("zoom_in: Unsupported diagram type")

    def zoom_out(self):
        """
        Zoom the diagram out
        """
        diagram = self.get_selected_diagram_widget()
        if diagram is not None:
            if isinstance(diagram, Union[SchematicWidget, GridMapWidget]):
                diagram.zoom_out()
            else:
                print("zoom_out: Unsupported diagram type")

    def edit_time_interval(self):
        """
        Run the simulation limits adjust window
        """

        if self.main_gui.circuit.has_time_series:
            if self.main_gui.circuit.get_time_number() > 0:
                start_end_dialogue_window: StartEndSelectionDialogue = StartEndSelectionDialogue(
                    min_value=self.main_gui.simulation_start_index,
                    max_value=self.main_gui.simulation_end_index,
                    time_array=self.main_gui.circuit.time_profile)

                start_end_dialogue_window.setModal(True)
                try:
                    exec_dialog_safely(dialog=start_end_dialogue_window)
                    is_accepted: bool = start_end_dialogue_window.is_accepted
                    start_value: int = start_end_dialogue_window.start_value
                    end_value: int = start_end_dialogue_window.end_value
                finally:
                    delete_dialog_safely(dialog=start_end_dialogue_window)

                if is_accepted:
                    self.main_gui.setup_sim_indices(st=start_value, en=end_value)
                else:
                    pass
            else:
                self.main_gui.show_error_toast("Empty time series :/")
        else:
            self.main_gui.show_error_toast("There are no time series :/")

    def _on_diagram_study_changed(self, diagram: BaseDiagramWidget) -> None:
        """Update the selected study and colour only its diagram.

        :param diagram: Diagram whose study changed.
        :return: None.
        """
        self.changed_study(diagram)
        diagram.colour_diagram(allow_popups=False)

    def update_diagram_results(self, diagram: BaseDiagramWidget, selected_study: SimulationTypes | None = None) -> None:
        """Refresh one diagram's study list while preserving its selection.

        :param diagram: Diagram whose selector should be refreshed.
        :param selected_study: Study to select, or None to retain the current selection.
        :return: None.
        """
        selected: SimulationTypes | None = diagram.results_combo.currentData()
        studies: List[SimulationTypes] = [SimulationTypes.DesignView]
        for driver in self.main_gui.get_available_drivers():
            studies.append(driver.tpe)
        studies.reverse()
        # Use the same simulation icons as the results trees and operator view.

        icon_studies: list[tuple[SimulationTypes, str]] = [
            (study, SIMULATION_ICONS_DICT.get(study, ':/Icons/icons/grid_icon.png')) for study in studies
        ]
        blocker: QtCore.QSignalBlocker = QtCore.QSignalBlocker(diagram.results_combo)
        diagram.results_combo.setModel(gf.ComboModel(icon_enum_values=icon_studies, translate=translate_tree_label))
        diagram.results_combo.view().setMinimumWidth(diagram.results_combo.view().sizeHintForColumn(0) + 30)
        index: int = diagram.results_combo.findData(selected_study if selected_study is not None else selected)
        if index < 0:
            index = diagram.results_combo.findData(selected)
        else:
            pass
        if index >= 0:
            diagram.results_combo.setCurrentIndex(index)
        else:
            pass
        del blocker
        self.changed_study(diagram, reset_time=selected != diagram.results_combo.currentData())

    def changed_study(self, diagram: BaseDiagramWidget | None = None, reset_time: bool = True) -> None:
        """Update a diagram's time range and the selected study's cases.

        :param diagram: Diagram whose study changed, or the selected diagram.
        :param reset_time: Whether to reset the diagram's time selection.
        :return: None.
        """
        if diagram is None:
            diagram = self.get_selected_diagram_widget()
        else:
            pass
        if diagram is None:
            self.main_gui.fill_combinations_tree(drv=None)
            return
        else:
            pass
        current_study = diagram.results_combo.currentData()
        drv_dict: Dict[SimulationTypes, Any] = {driver.tpe: driver for driver in self.main_gui.get_available_drivers()}
        if isinstance(current_study, SimulationTypes):
            drv = drv_dict.get(current_study, None)
        else:
            drv = None
        if drv is not None and drv.results is not None and drv.results.time_indices is not None and len(drv.results.time_indices):
            first: int = int(drv.results.time_indices[0])
            last: int = int(drv.results.time_indices[-1])
        else:
            first = -1
            last = self.main_gui.circuit.get_time_number() - 1 if self.main_gui.circuit.has_time_series else -1
        blocker: QtCore.QSignalBlocker = QtCore.QSignalBlocker(diagram.time_slider)
        diagram.time_slider.setRange(first, last)
        if reset_time:
            diagram.time_slider.setValue(first)
        else:
            pass
        del blocker
        diagram._time_slider_changed(diagram.time_slider.value(), recolour=False)

        if diagram is self.get_selected_diagram_widget():
            self.main_gui.fill_combinations_tree(drv=drv)
        else:
            pass

    def colour_diagrams(self, allow_popups: bool = True) -> None:
        """
        Color the grid now
        :param allow_popups:
        """
        for diagram in self.diagram_widgets_list:
            diagram.colour_diagram(allow_popups=allow_popups)

    def re_colour_schematic(self):
        """
        Recolour a schematic
        """
        diagram_widget = self.get_selected_diagram_widget()

        if diagram_widget:

            if isinstance(diagram_widget, SchematicWidget):
                diagram_widget.recolour(use_api_color=diagram_widget.diagram.use_api_colors)

    def set_diagrams_tree_view(self) -> None:
        """
        Create the diagrams' tree view
        """
        mdl: DiagramsTreeModel = DiagramsTreeModel(self.main_gui.circuit.diagrams, self.diagram_widgets_list)
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
        diagrams_view.setModel(mdl)
        diagrams_view.expandAll()
        mdl.item_dropped.connect(self._on_diagram_tree_item_dropped)

    def _on_diagram_tree_item_dropped(self, item: Any) -> None:
        """
        Handle post-drop UI updates: expand ancestors and select moved item.
        """
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
        model = diagrams_view.model()
        if not isinstance(model, DiagramsTreeModel):
            return

        index = model.index_for_item(item)
        if index.isValid():
            p_idx = index.parent()
            while p_idx.isValid():
                diagrams_view.expand(p_idx)
                p_idx = p_idx.parent()
            diagrams_view.setCurrentIndex(index)
            diagrams_view.scrollTo(index)

    def set_diagrams_list_view(self) -> None:
        """
        Backward-compatible alias for set_diagrams_tree_view
        """
        self.set_diagrams_tree_view()

    def get_selected_diagram_folder(self) -> dev.DiagramFolder | None:
        """
        Get the currently selected diagram folder, or the parent folder of the selected diagram,
        or None if at root.
        """
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
        model = diagrams_view.model()
        if not isinstance(model, DiagramsTreeModel):
            return None

        indices = diagrams_view.selectedIndexes()
        selected_index = indices[0] if len(indices) else diagrams_view.currentIndex()
        if not selected_index.isValid():
            return None

        item = model.get_item(selected_index)
        if isinstance(item, dev.DiagramFolder):
            return item
        elif isinstance(item, dev.BaseDiagram):
            return item.group
        return None

    def add_diagram_folder(self,
                           parent_folder: dev.DiagramFolder | bool | None = False,
                           folder_name: str | None = None) -> dev.DiagramFolder | None:
        """
        Prompt user for a folder name and create a new DiagramFolder.
        """
        if parent_folder is False:
            parent_folder = self.get_selected_diagram_folder()
        elif not isinstance(parent_folder, dev.DiagramFolder):
            parent_folder = None

        if folder_name is None:
            parent_widget = self.main_gui
            name, ok = QtWidgets.QInputDialog.getText(
                parent_widget,
                self.tr("New Folder"),
                self.tr("Folder name:"),
                QtWidgets.QLineEdit.EchoMode.Normal,
                self.tr("New Folder")
            )
            if not ok or not name.strip():
                return None
            folder_name = name.strip()

        new_folder = self.main_gui.circuit.diagrams.add_folder(folder_or_name=folder_name, parent=parent_folder)
        self.set_diagrams_list_view()

        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
        model = diagrams_view.model()
        if isinstance(model, DiagramsTreeModel):
            idx = model.index_for_item(new_folder)
            if idx.isValid():
                p_idx = idx.parent()
                while p_idx.isValid():
                    diagrams_view.expand(p_idx)
                    p_idx = p_idx.parent()
                diagrams_view.setCurrentIndex(idx)
                diagrams_view.scrollTo(idx)

        return new_folder

    def rename_diagram_or_folder(self) -> None:
        """
        Trigger inline rename of the selected diagram or folder in the tree view.
        """
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView

        indices = diagrams_view.selectedIndexes()
        selected_index = indices[0] if len(indices) else diagrams_view.currentIndex()
        if selected_index.isValid():
            diagrams_view.edit(selected_index)

    @staticmethod
    def _validate_diagram_widget_entry(diagram_widget: object) -> DIAGRAM_WIDGETS:
        """
        Ensure the diagram widgets list only stores GUI widgets.

        :param diagram_widget: candidate list entry
        :return: validated widget
        """
        if isinstance(diagram_widget, (SchematicWidget, GridMapWidget)):
            return diagram_widget
        else:
            raise TypeError(
                "diagram_widgets_list only accepts SchematicWidget or GridMapWidget entries, "
                f"got {type(diagram_widget).__name__}"
            )

    def _append_diagram_widget(self, diagram_widget: object) -> DIAGRAM_WIDGETS:
        """
        Append a validated diagram widget to the tracked widgets list.

        :param diagram_widget: candidate list entry
        :return: validated widget
        """
        widget = self._validate_diagram_widget_entry(diagram_widget=diagram_widget)
        self.diagram_widgets_list.append(widget)
        self.configure_diagram_controls(widget)
        return widget

    def configure_diagram_controls(self, diagram: BaseDiagramWidget) -> None:
        """Connect a diagram's controls to its result data and colouring.

        :param diagram: Diagram whose controls should be configured.
        :return: None.
        """
        diagram.study_changed.connect(self._on_diagram_study_changed)
        diagram.colour_requested.connect(diagram.colour_diagram)
        self.update_diagram_results(diagram)

    def dispose_diagram_widget(self, widget: DIAGRAM_WIDGETS) -> None:
        """
        Clear and queue one diagram widget for Qt-side destruction.
        """
        widget.prepare_to_delete()

        # Queue Qt-side destruction on the main thread after clearing scene items now.
        # This avoids orphaned QGraphics objects surviving until later GC/finalization.
        self.ui.schematic_layout.removeWidget(widget)
        widget.setParent(None)
        widget.deleteLater()

    def _create_widget_from_diagram(self, diagram: dev.SchematicDiagram | dev.MapDiagram) -> ALL_EDITORS:
        """
        Create a diagram widget from a stored diagram object.

        :param diagram: stored diagram
        :return: materialized diagram widget
        """
        if isinstance(diagram, dev.SchematicDiagram):
            diagram_widget = SchematicWidget(
                gui=self.main_gui,
                diagram=diagram,
                default_bus_voltage=self.get_default_voltage(),
                time_index=self.main_gui.get_diagram_slider_index()
            )
            diagram_widget.setStretchFactor(1, 10)
            diagram_widget.center_nodes()
            return diagram_widget
        elif isinstance(diagram, dev.MapDiagram):
            default_tile_source = self.tile_sources[0]
            tile_source = self.tile_name_dict.get(diagram.tile_source, default_tile_source)
            return GridMapWidget(
                gui=self.main_gui,
                tile_src=tile_source,
                start_level=diagram.start_level,
                longitude=diagram.longitude,
                latitude=diagram.latitude,
                name=diagram.name,
                diagram=diagram
            )
        else:
            raise Exception("Unknown diagram type")

    def _ensure_diagram_widget_at_index(self, index: int) -> ALL_EDITORS_NONE:
        """
        Return the diagram widget stored at the requested index.

        :param index: diagram row index
        :return: diagram widget or None
        """
        if index < 0 or index >= len(self.diagram_widgets_list):
            return None
        else:
            pass

        entry = self.diagram_widgets_list[index]
        if isinstance(entry, (SchematicWidget, GridMapWidget)):
            return entry
        else:
            return None

    def get_selected_diagram_widget(self) -> ALL_EDITORS_NONE:
        """
        Get the currently selected diagram
        :return: None, DiagramEditorWidget, GridMapWidget, BusViewerGUI
        """
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
        indices = diagrams_view.selectedIndexes()
        selected_index = indices[0] if len(indices) else diagrams_view.currentIndex()

        if selected_index.isValid():
            model = diagrams_view.model()
            if isinstance(model, DiagramsTreeModel):
                item = model.get_item(selected_index)
                if isinstance(item, dev.BaseDiagram):
                    w = model.get_widget_for_diagram(item)
                    if w is not None:
                        return w
                    for w in self.diagram_widgets_list:
                        if w.diagram is item:
                            return w
                elif isinstance(item, dev.DiagramFolder):
                    return None

            idx = selected_index.row()
            return self._ensure_diagram_widget_at_index(index=idx)
        else:
            return None

    def create_blank_schematic_diagram(self, name: str = "") -> SchematicWidget:
        """
        Create a new schematic widget
        :param name: name of the new schematic
        :return:
        """
        diagram = SchematicDiagram(name=name)

        diagram_widget = SchematicWidget(
            gui=self.main_gui,
            diagram=diagram,
            default_bus_voltage=self.get_default_voltage(),
            time_index=self.main_gui.get_diagram_slider_index()
        )

        diagram_widget.setStretchFactor(1, 10)
        diagram_widget.center_nodes()
        self.add_diagram_widget_and_diagram(diagram_widget=diagram_widget, diagram=diagram)
        self.set_diagrams_list_view()
        self.set_diagram_widget(diagram_widget)

        return diagram_widget

    def redraw_current_diagram(self):
        """
        Redraw the currently selected diagram
        """
        diagram_widget = self.get_selected_diagram_widget()

        if diagram_widget:

            if isinstance(diagram_widget, SchematicWidget):
                # set pointer to the circuit
                diagram = generate_schematic_diagram(buses=self.main_gui.circuit.get_buses(),
                                                     lines=self.main_gui.circuit.get_lines(),
                                                     dc_lines=self.main_gui.circuit.get_dc_lines(),
                                                     transformers2w=self.main_gui.circuit.get_transformers2w(),
                                                     transformers3w=self.main_gui.circuit.get_transformers3w(),
                                                     transformers_nw=self.main_gui.circuit.get_transformers_nw(),
                                                     windings=self.main_gui.circuit.get_windings(),
                                                     hvdc_lines=self.main_gui.circuit.get_hvdc(),
                                                     vsc_devices=self.main_gui.circuit.get_vsc(),
                                                     upfc_devices=self.main_gui.circuit.get_upfc(),
                                                     tcsc_devices=self.main_gui.circuit.get_tcsc(),
                                                     sssc_devices=self.main_gui.circuit.get_sssc(),
                                                     ipfc_devices=self.main_gui.circuit.get_ipfc(),
                                                     series_reactances=self.main_gui.circuit.get_series_reactances(),
                                                     switches=self.main_gui.circuit.get_switches(),
                                                     fluid_nodes=self.main_gui.circuit.get_fluid_nodes(),
                                                     fluid_paths=self.main_gui.circuit.get_fluid_paths(),
                                                     explode_factor=1.0,
                                                     prog_func=None,
                                                     text_func=None)

                diagram_widget.set_data(diagram=diagram)

            elif isinstance(diagram_widget, GridMapWidget):
                diagram_widget.update_device_sizes(asynchronously=False)

    def set_selected_diagram_on_click(self, index: QtCore.QModelIndex | None = None):
        """
        on list/tree-view click, set the currently selected diagram widget
        """
        if index is not None and isinstance(index, QtCore.QModelIndex) and index.isValid():
            diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
            model = diagrams_view.model()
            if isinstance(model, DiagramsTreeModel):
                item = model.get_item(index)
                if isinstance(item, dev.DiagramFolder):
                    # Folder clicked, do not switch current diagram view
                    return
                elif isinstance(item, dev.BaseDiagram):
                    widget = model.get_widget_for_diagram(item)
                    if widget is None:
                        for w in self.diagram_widgets_list:
                            if w.diagram is item:
                                widget = w
                                break
                    if widget is not None:
                        self.set_diagram_widget(widget)
                    return

        diagram = self.get_selected_diagram_widget()

        if diagram:
            self.set_diagram_widget(diagram)

    def add_complete_bus_branch_diagram_now(self, name: str = 'All bus branches',
                                            group_by: DeviceType | None = None,
                                            subgroup_by: DeviceType | None = None) -> SchematicWidget:
        """
        Add a general bus-branch diagram
        :param name: Name of the diagram
        :param group_by: Association used to create groups before drawing, or None.
        :param subgroup_by: Optional association for nested groups.
        :return: DiagramEditorWidget.
        """
        diagram = generate_schematic_diagram(buses=self.main_gui.circuit.get_buses(),
                                             lines=self.main_gui.circuit.get_lines(),
                                             dc_lines=self.main_gui.circuit.get_dc_lines(),
                                             transformers2w=self.main_gui.circuit.get_transformers2w(),
                                             transformers3w=self.main_gui.circuit.get_transformers3w(),
                                             transformers_nw=self.main_gui.circuit.get_transformers_nw(),
                                             windings=self.main_gui.circuit.get_windings(),
                                             hvdc_lines=self.main_gui.circuit.get_hvdc(),
                                             vsc_devices=self.main_gui.circuit.get_vsc(),
                                             upfc_devices=self.main_gui.circuit.get_upfc(),
                                             tcsc_devices=self.main_gui.circuit.get_tcsc(),
                                             sssc_devices=self.main_gui.circuit.get_sssc(),
                                             ipfc_devices=self.main_gui.circuit.get_ipfc(),
                                             series_reactances=self.main_gui.circuit.get_series_reactances(),
                                             switches=self.main_gui.circuit.get_switches(),
                                             fluid_nodes=self.main_gui.circuit.get_fluid_nodes(),
                                             fluid_paths=self.main_gui.circuit.get_fluid_paths(),
                                             explode_factor=1.0,
                                             prog_func=None,
                                             text_func=None,
                                             name=name)

        # Lay out the stored network before calculating group positions and creating graphics.
        if group_by is not None:
            if should_auto_layout_before_first_draw(diagram=diagram):
                apply_initial_auto_layout_to_diagram(diagram=diagram, layout_name='power_system_layout')
            else:
                pass
            created_groups: list[DiagramGroup] = create_schematic_groups(diagram=diagram, group_by=group_by,
                                                                         subgroup_by=subgroup_by)
            if not created_groups:
                self.main_gui.show_warning_toast(self.tr('No buses have the selected grouping association.'))
            else:
                pass
            diagram.grouped_overview = True
        else:
            pass

        diagram_widget = SchematicWidget(
            gui=self.main_gui,
            diagram=diagram,
            default_bus_voltage=self.get_default_voltage(),
            time_index=self.main_gui.get_diagram_slider_index()
        )

        diagram_widget.setStretchFactor(1, 10)
        diagram_widget.center_nodes()
        self.add_diagram_widget_and_diagram(diagram_widget=diagram_widget, diagram=diagram)
        self.set_diagrams_list_view()
        self.set_diagram_widget(diagram_widget)

        return diagram_widget

    def add_complete_bus_branch_diagram(self) -> None:
        """
        Add a general bus-branch diagram
        """
        self.add_complete_bus_branch_diagram_now(name='All bus-branch')

    def create_schematic_with_options(self) -> None:
        """Choose grouping options and create a schematic.

        :return: None.
        """
        circuit: dev.MultiCircuit = self.main_gui.circuit
        # The choice is made before building the scene to avoid drawing group members.
        available_types: list[DeviceType] = [DeviceType.AreaDevice, DeviceType.ZoneDevice,
                                             DeviceType.CountryDevice, DeviceType.RegionDevice,
                                             DeviceType.SubstationDevice, DeviceType.VoltageLevelDevice]
        choices: list[DeviceType | None] = [None]
        labels: list[str] = [self.tr('No grouping')]
        for choice in available_types:
            if len(self.main_gui.circuit.get_elements_by_type(device_type=choice)) > 0:
                choices.append(choice)
                labels.append(self.tr(choice.value))
            else:
                pass
        selected: str
        accepted: bool
        dialog: QtWidgets.QInputDialog = QtWidgets.QInputDialog(self.main_gui)
        dialog.setWindowTitle(self.tr('New schematic'))
        dialog.setLabelText(self.tr('Group buses by:'))
        dialog.setComboBoxItems(labels)
        dialog.setComboBoxEditable(False)
        # Reuse the database icons so the same categories are recognizable here.
        combo: QtWidgets.QComboBox | None = dialog.findChild(QtWidgets.QComboBox)
        if combo is not None:
            for index, choice in enumerate(choices):
                if choice is not None:
                    icon_path: str | None = DEV_ICONS_DICT.get(choice, None)
                    if icon_path is not None:
                        combo.setItemIcon(index, QtGui.QIcon(icon_path))
                    else:
                        pass
                else:
                    pass
        else:
            pass
        try:
            accepted = bool(exec_dialog_safely(dialog=dialog))
            if is_dialog_available(dialog) and is_dialog_available(self.main_gui):
                selected = dialog.textValue()
            else:
                accepted = False
                selected = ''
        finally:
            delete_dialog_safely(dialog=dialog)
        if accepted and is_dialog_available(self.main_gui) and self.main_gui.circuit is circuit and selected in labels:
            group_by: DeviceType | None = choices[labels.index(selected)]
            if group_by is None:
                self.add_complete_bus_branch_diagram()
            else:
                # Check the database before constructing a diagram or any graphics.
                entries: List[ALL_DEV_TYPES] = list(self.main_gui.circuit.get_elements_by_type(device_type=group_by))
                if not entries:
                    self.main_gui.show_warning_toast(self.tr('Cannot group: the selected category has no database entries.'))
                elif not any(get_bus_group_association(bus, group_by) is not None for bus in self.main_gui.circuit.get_buses()):
                    self.main_gui.show_warning_toast(self.tr('Cannot group: no buses have the selected association.'))
                else:
                    self.add_complete_bus_branch_diagram_now(name=self.tr('Grouped schematic'), group_by=group_by)
        else:
            pass

    def add_bus_vicinity_diagram_from_model(self):
        """
        Add a bus vicinity diagram
        :return:
        """
        sel = self.get_selected_db_table_objects()

        if len(sel) > 0:

            sel_obj = sel[0]

            if isinstance(sel_obj, dev.Bus):
                root_bus = sel_obj

            elif isinstance(sel_obj, InjectionParent):
                root_bus = sel_obj.bus

            elif isinstance(sel_obj, BranchParent):
                root_bus = sel_obj.bus_from

            elif isinstance(sel_obj, dev.Transformer3W):
                root_bus = sel_obj.bus0

            elif isinstance(sel_obj, dev.TransformerNW):
                root_bus = sel_obj.bus0

            elif isinstance(sel_obj, dev.VoltageLevel):
                root_bus = None
                buses = self.main_gui.circuit.get_voltage_level_buses(vl=sel_obj)
                if len(buses) > 0:
                    root_bus = buses[0]

            elif isinstance(sel_obj, dev.Substation):
                root_bus = None
                buses = self.main_gui.circuit.get_substation_buses(substation=sel_obj)
                if len(buses) > 0:
                    root_bus = buses[0]

            else:
                root_bus = None

            if root_bus is not None:

                dlg = InputNumberDialogue(min_value=1, max_value=99,
                                          default_value=1, is_int=True,
                                          title=self.tr('Vicinity diagram'),
                                          text=self.tr('Select the expansion level'))

                if exec_dialog_safely(dialog=dlg):
                    diagram = make_vicinity_diagram(circuit=self.main_gui.circuit,
                                                    root_bus=root_bus,
                                                    max_level=dlg.value)

                    diagram_widget = SchematicWidget(
                        gui=self.main_gui,
                        diagram=diagram,
                        default_bus_voltage=self.get_default_voltage(),
                        time_index=self.main_gui.get_diagram_slider_index()
                    )

                    diagram_widget.center_nodes()
                    self.add_diagram_widget_and_diagram(diagram_widget=diagram_widget,
                                                        diagram=diagram)
                    self.set_diagrams_list_view()

                    self.main_gui.show_info_toast(f"{diagram.name} added")
            else:
                self.main_gui.show_error_toast(f"Could not find any bus")
        else:
            self.main_gui.show_warning_toast(f"Select a bus")

    def new_bus_branch_diagram_from_bus(self, root_bus: dev.Bus):
        """
        Add a bus-branch diagram of a particular selection of objects
        """
        circuit: dev.MultiCircuit = self.main_gui.circuit
        dlg = InputNumberDialogue(min_value=1, max_value=99,
                                  default_value=1, is_int=True,
                                  title=self.tr('Vicinity diagram'),
                                  text=self.tr("Set the expansion level from {bus_name}").format(
                                      bus_name=root_bus.name,
                                  ))

        if (exec_dialog_safely(dialog=dlg) and is_dialog_available(self.main_gui) and is_dialog_available(dlg)
                and self.main_gui.circuit is circuit and root_bus in circuit.get_buses()):
            diagram = make_vicinity_diagram(circuit=circuit,
                                            root_bus=root_bus,
                                            max_level=dlg.value)

            diagram_widget = SchematicWidget(
                gui=self.main_gui,
                diagram=diagram,
                default_bus_voltage=self.get_default_voltage(),
                time_index=self.main_gui.get_diagram_slider_index()
            )

            diagram_widget.center_nodes()
            self.add_diagram_widget_and_diagram(diagram_widget=diagram_widget, diagram=diagram)
            self.set_diagrams_list_view()
            self.set_diagram_widget(diagram_widget)
            self.main_gui.show_info_toast(f"{diagram.name} added")

    def new_bus_branch_diagram_from_substation(self, substations: List[dev.Substation]):
        """
        Add a bus-branch diagram of a particular selection of objects
        """

        if len(substations) == 0:
            info_msg(text=self.tr("No substations selected. Please select some substations"),
                     title=self.tr("Substations schematic"))
            return

        selected_buses = self.main_gui.circuit.get_buses_from_objects(elements=substations,
                                                             dtype=DeviceType.SubstationDevice)

        if len(selected_buses):
            diagram = make_diagram_from_buses(circuit=self.main_gui.circuit,
                                              buses=selected_buses,
                                              name=substations[0].name + " diagram")

            diagram_widget = SchematicWidget(
                gui=self.main_gui,
                diagram=diagram,
                default_bus_voltage=self.get_default_voltage(),
                time_index=self.main_gui.get_diagram_slider_index()
            )

            diagram_widget.center_nodes()
            self.add_diagram_widget_and_diagram(diagram_widget=diagram_widget,
                                                diagram=diagram)
            self.set_diagrams_list_view()

            self.main_gui.show_info_toast(f"{diagram.name} added")
        else:
            if len(substations) == 1:
                info_msg(text=self.tr(
                    "No buses were found associated with the substation {substation_name}"
                ).format(substation_name=substations[0].name),
                         title=self.tr("New schematic from substation"))
            else:
                info_msg(text=self.tr("No buses were found associated with the substations"),
                         title=self.tr("New schematic from substation"))

    def add_substation_to_current_diagram(self, substations: List[dev.Substation]):
        """
        Add a bus-branch diagram of a particular selection of objects
        """

        if len(substations) == 0:
            info_msg(text=self.tr("No substations selected. Please select some substations"),
                     title=self.tr("Substations schematic"))
            return

        diagram_widget = self.get_selected_diagram_widget()
        if not isinstance(diagram_widget, SchematicWidget):
            self.main_gui.show_error_toast("The current diagram is not a schematic :(")
            return

        selected_buses = self.main_gui.circuit.get_buses_from_objects(elements=substations,
                                                             dtype=DeviceType.SubstationDevice)

        if len(selected_buses):
            diagram_widget.add_buses(selected_buses)

            self.main_gui.show_info_toast(f"Substation added")
        else:
            if len(substations) == 1:
                info_msg(text=self.tr(
                    "No buses were found associated with the substation {substation_name}"
                ).format(substation_name=substations[0].name),
                         title=self.tr("New schematic from substation"))
            else:
                info_msg(text=self.tr("No buses were found associated with the substations"),
                         title=self.tr("New schematic from substation"))

    def create_circuit_stored_diagrams(self):
        """
        Create as Widgets the diagrams stored in the circuit
        :return:
        """
        for widget in self.diagram_widgets_list:
            self.dispose_diagram_widget(widget)

        self.diagram_widgets_list.clear()
        self.remove_all_diagram_widgets()

        for diagram in self.main_gui.circuit.diagrams:
            self._append_diagram_widget(self._create_widget_from_diagram(diagram=diagram))

        self.set_diagrams_list_view()

        if len(self.diagram_widgets_list) > 0:
            first_diagram = self._ensure_diagram_widget_at_index(index=0)
            if first_diagram is not None:
                self.set_diagram_widget(first_diagram)

    def add_map_diagram(self) -> None:
        """
        Adds a Map diagram
        """

        tpes = [
            DeviceType.SubstationDevice,
            DeviceType.LineDevice,
            DeviceType.DCLineDevice,
            DeviceType.HVDCLineDevice,
            DeviceType.GeneratorDevice,
            DeviceType.BatteryDevice,
            DeviceType.LoadDevice,
            DeviceType.StaticGeneratorDevice,
            DeviceType.ExternalGridDevice
        ]

        cmap = palettes.Colormaps.VeraGrid

        if self.main_gui.circuit.get_substation_number() > 0:
            # showing this menu only makes sense if there is anything there

            new_se_dlg: CheckListDialogue = CheckListDialogue(
                objects_list=[e.value for e in tpes]
            )

            try:
                exec_dialog_safely(dialog=new_se_dlg)
                show_substations: bool = new_se_dlg.selected(DeviceType.SubstationDevice.value)
                show_lines: bool = new_se_dlg.selected(DeviceType.LineDevice.value)
                show_dc_lines: bool = new_se_dlg.selected(DeviceType.DCLineDevice.value)
                show_hvdc_lines: bool = new_se_dlg.selected(DeviceType.HVDCLineDevice.value)
                show_external_grids: bool = new_se_dlg.selected(DeviceType.ExternalGridDevice.value)
                show_static_generators: bool = new_se_dlg.selected(DeviceType.StaticGeneratorDevice.value)
                show_loads: bool = new_se_dlg.selected(DeviceType.LoadDevice.value)
                show_batteries: bool = new_se_dlg.selected(DeviceType.BatteryDevice.value)
                show_generators: bool = new_se_dlg.selected(DeviceType.GeneratorDevice.value)
            finally:
                delete_dialog_safely(dialog=new_se_dlg)

            diagram = generate_map_diagram(
                substations=self.main_gui.circuit.get_substations() if show_substations else list(),
                voltage_levels=self.main_gui.circuit.get_voltage_levels() if show_substations else list(),
                lines=self.main_gui.circuit.get_lines() if show_lines else list(),
                dc_lines=self.main_gui.circuit.get_dc_lines() if show_dc_lines else list(),
                hvdc_lines=self.main_gui.circuit.get_hvdc() if show_hvdc_lines else list(),
                fluid_nodes=self.main_gui.circuit.get_fluid_nodes(),
                fluid_paths=self.main_gui.circuit.get_fluid_paths(),
                external_grids=self.main_gui.circuit.external_grids if show_external_grids else list(),
                static_generators=self.main_gui.circuit.static_generators if show_static_generators else list(),
                loads=self.main_gui.circuit.loads if show_loads else list(),
                batteries=self.main_gui.circuit.batteries if show_batteries else list(),
                generators=self.main_gui.circuit.generators if show_generators else list(),
                prog_func=None,
                text_func=None,
                name='Map diagram',
                use_flow_based_width=False,
                min_branch_width=1.0,
                max_branch_width=20.0,
                min_bus_width=1.0,
                max_bus_width=40.0,
                arrow_size=1.0,
                palette=cmap,
                default_bus_voltage=self.get_default_voltage()
            )
        else:
            # self.show_warning_toast("No substations to draw...")
            diagram = MapDiagram(name='Map diagram')

        # set other default properties of the diagram
        diagram.tile_source = self.tile_sources[0].tile_set_name
        diagram.start_level = 5

        # select the tile source
        tile_source = self.tile_sources[0]

        # create the map widget
        map_widget = GridMapWidget(gui=self.main_gui,
                                   tile_src=tile_source,
                                   start_level=diagram.start_level,
                                   longitude=diagram.longitude,
                                   latitude=diagram.latitude,
                                   name=diagram.name,
                                   diagram=diagram)

        self.add_diagram_widget_and_diagram(diagram_widget=map_widget, diagram=diagram)
        self.set_diagrams_list_view()
        self.set_diagram_widget(widget=map_widget)
        self.main_gui.show_info_toast(f"{diagram.name} added")

    def add_diagram_widget_and_diagram(self,
                                       diagram_widget: DIAGRAM_WIDGETS,
                                       diagram: Union[dev.SchematicDiagram, dev.MapDiagram],
                                       folder: dev.DiagramFolder | None = None):
        """
        Add diagram widget, it also adds the diagram to the circuit for later
        :param diagram_widget: Diagram widget object
        :param diagram: SchematicDiagram or MapDiagram
        :param folder: Optional parent DiagramFolder
        """
        if folder is None and diagram.group is not None:
            folder = diagram.group

        # add the widget pointer
        self._append_diagram_widget(diagram_widget)

        # add the diagram to the circuit
        self.main_gui.circuit.add_diagram(diagram, folder=folder)

    def remove_diagram_widget_and_diagram(self, diagram_widget: DIAGRAM_WIDGETS) -> None:
        """
        Remove one diagram widget and its diagram without asking the user (counterpart of
        add_diagram_widget_and_diagram, used by tools that manage their own temporary diagrams)
        :param diagram_widget: Diagram widget previously added with add_diagram_widget_and_diagram
        """
        if diagram_widget in self.diagram_widgets_list:
            # release the widget resources and drop the pointer
            self.dispose_diagram_widget(diagram_widget)
            self.diagram_widgets_list.remove(diagram_widget)

            # remove the diagram from the circuit and refresh the diagrams panel;
            # the caller decides which diagram is displayed next
            self.main_gui.circuit.remove_diagram(diagram_widget.diagram)
            self.set_diagrams_list_view()
        else:
            pass

    def remove_diagram(self):
        """
        Remove one or more selected diagrams or folders
        """
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView

        model = diagrams_view.model()
        if model is None:
            return

        selected_indexes = diagrams_view.selectedIndexes()
        if not selected_indexes:
            return

        # Gather unique selected items
        selected_items = []
        if isinstance(model, DiagramsTreeModel):
            seen_idtags = set()
            for idx in selected_indexes:
                if idx.isValid():
                    item = model.get_item(idx)
                    if item is not None and item.idtag not in seen_idtags:
                        seen_idtags.add(item.idtag)
                        selected_items.append(item)
        else:
            selected_rows = sorted({idx.row() for idx in selected_indexes})
            for r in selected_rows:
                if 0 <= r < len(self.diagram_widgets_list):
                    selected_items.append(self.diagram_widgets_list[r].diagram)

        if not selected_items:
            return

        if len(selected_items) == 1:
            item = selected_items[0]
            if isinstance(item, dev.DiagramFolder):
                question = self.tr("Are you sure that you want to delete folder '{0}' and all its contents?").format(item.name)
            else:
                question = "Are you sure that you want to delete " + str(item.name) + "?"
        else:
            question = f"Are you sure that you want to delete {len(selected_items)} selected items?"

        original_circuit: MultiCircuit = self.main_gui.circuit
        original_diagrams: set[dev.BaseDiagram] = set(original_circuit.diagrams.get_all_diagrams())
        original_folders: set[dev.DiagramFolder] = set(original_circuit.diagrams.get_all_folders())
        selected_folder_contents: list[tuple[dev.DiagramFolder, set[dev.BaseDiagram], set[dev.DiagramFolder]]] = list()
        for item in selected_items:
            if isinstance(item, dev.DiagramFolder):
                selected_folder_contents.append((item, set(item.get_all_diagrams()), set(item.get_all_folders())))
            else:
                pass
        ok = yes_no_question(question, self.tr("Remove diagram"))
        if not ok:
            return
        elif (self.main_gui.circuit is not original_circuit
              or set(original_circuit.diagrams.get_all_diagrams()) != original_diagrams
              or set(original_circuit.diagrams.get_all_folders()) != original_folders):
            return
        else:
            pass
        for folder, diagrams, folders in selected_folder_contents:
            if set(folder.get_all_diagrams()) != diagrams or set(folder.get_all_folders()) != folders:
                return
            else:
                pass

        diagrams_to_delete = set()
        folders_to_delete = set()

        for item in selected_items:
            if isinstance(item, dev.DiagramFolder):
                folders_to_delete.add(item)
                for d in item.get_all_diagrams():
                    diagrams_to_delete.add(d)
            elif isinstance(item, dev.BaseDiagram):
                diagrams_to_delete.add(item)

        remaining_widgets = []
        for widget in self.diagram_widgets_list:
            if widget.diagram in diagrams_to_delete:
                self.dispose_diagram_widget(widget)
            else:
                remaining_widgets.append(widget)
        self.diagram_widgets_list = remaining_widgets

        for folder in folders_to_delete:
            self.main_gui.circuit.diagrams.remove_folder(folder)
        for d in diagrams_to_delete:
            self.main_gui.circuit.remove_diagram(d)

        self.remove_all_diagram_widgets()
        self.set_diagrams_list_view()

        if len(self.diagram_widgets_list) > 0:
            target_widget = self.diagram_widgets_list[0]
            self.set_diagram_widget(target_widget)

    def duplicate_diagram(self):
        """
        Duplicate the selected diagram
        """
        diagram_widget = self.get_selected_diagram_widget()
        if diagram_widget is not None:
            parent_folder = diagram_widget.diagram.group
            new_diagram_widget = diagram_widget.copy()

            self.add_diagram_widget_and_diagram(diagram_widget=new_diagram_widget,
                                                diagram=new_diagram_widget.diagram,
                                                folder=parent_folder)

            # refresh the list view
            self.set_diagrams_list_view()
            self.set_diagram_widget(widget=new_diagram_widget)
        else:
            info_msg(text=self.tr("Select a valid diagram"), title=self.tr("Duplicate diagram"))

    def remove_all_diagrams(self) -> None:
        """
        Remove all diagrams and their widgets
        """
        for widget in self.diagram_widgets_list:
            self.dispose_diagram_widget(widget)

        self.diagram_widgets_list.clear()
        self.remove_all_diagram_widgets()
        self.ui.diagramsTreeView.setModel(None)

    def remove_all_diagram_widgets(self) -> None:
        """
        Remove all diagram widgets from the container
        """
        # delete all widgets from the layout
        for i in reversed(range(self.ui.schematic_layout.count())):
            # get the widget
            widget_to_remove = self.ui.schematic_layout.itemAt(i).widget()

            # delete it from the layout list
            self.ui.schematic_layout.removeWidget(widget_to_remove)

            # Hide the widget before detaching it so Qt does not expose it as a top-level window.
            widget_to_remove.hide()

            # detach it from the gui
            widget_to_remove.setParent(None)

    def set_diagram_widget(self, widget: ALL_EDITORS):
        """
        Set the current diagram in the container
        :param widget: DiagramEditorWidget, GridMapWidget, BusViewerGUI
        """
        self.remove_all_diagram_widgets()

        # add the new diagram
        self.ui.schematic_layout.addWidget(widget)
        widget.show()

        # set the alignment
        self.ui.diagram_selection_splitter.setStretchFactor(0, 10)
        self.ui.diagram_selection_splitter.setStretchFactor(1, 1)

        # set the selected index
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView
        model = diagrams_view.model()
        if model is not None:
            if isinstance(model, DiagramsTreeModel) and isinstance(widget, (SchematicWidget, GridMapWidget, BaseDiagramWidget)):
                index = model.index_for_item(widget.diagram)
            else:
                try:
                    row = self.diagram_widgets_list.index(widget)
                    index = model.index(row, 0)
                except (ValueError, Exception):
                    index = QtCore.QModelIndex()
            if index.isValid():
                selection_model = diagrams_view.selectionModel()
                if selection_model is not None:
                    selection_model.setCurrentIndex(
                        index,
                        QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect
                        | QtCore.QItemSelectionModel.SelectionFlag.Rows,
                    )
                else:
                    diagrams_view.setCurrentIndex(index)
                diagrams_view.scrollTo(index)
            else:
                pass

        if isinstance(widget, (SchematicWidget, GridMapWidget)):
            self.changed_study(widget, reset_time=False)
        else:
            pass

    def objects_time_slider_change(self) -> None:
        """
        After releasing the time slider, do something
        """
        self.objects_diagram_time_slider_texts()

        idx = self.main_gui.database_tab.ui.db_step_slider.value()

        # correct to interpret -1 as None
        idx2 = idx if idx > -1 else None

        # modify the time index in the current DB objects model
        mdl: ObjectModelFilterProxy | None = self.get_current_objects_model_view()
        if isinstance(mdl, ObjectModelFilterProxy):
            mdl.set_time_index(time_index=idx2)

    def objects_diagram_time_slider_texts(self):
        """
        Update the slider text label as it is moved
        :return:
        """
        idx = self.main_gui.database_tab.ui.db_step_slider.value()

        if idx > -1:
            val = f"[{idx}] {self.main_gui.circuit.time_profile[idx]}"
            self.main_gui.database_tab.ui.db_step_label.setText(val)
        else:
            self.main_gui.database_tab.ui.db_step_label.setText(f"Snapshot [{self.main_gui.circuit.get_snapshot_time_str()}]")

    def take_picture(self):
        """
        Save the schematic
        :return:
        """
        diagram = self.get_selected_diagram_widget()
        if diagram is not None:
            if isinstance(diagram, (SchematicWidget, GridMapWidget)):

                # declare the allowed file types
                files_types = ("Scalable Vector Graphics (*.svg);;"
                               "Portable Network Graphics (*.png)")

                f_name = str(os.path.join(self.main_gui.project_directory, self.main_gui.settings_window.get_grid_name()))

                # call dialog to select the file
                filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(
                    self.main_gui,
                    self.tr('Save image file'),
                    f_name,
                    self.tr(files_types),
                )

                if filename != "":
                    if 'svg' in type_selected:
                        if not filename.endswith('.svg'):
                            filename += ".svg"

                    elif 'png' in type_selected:
                        if not filename.endswith('.png'):
                            filename += ".png"

                    # save
                    diagram.take_picture(filename)

    def has_selected_time_series_results(self) -> bool:
        """Check whether the selected colouring study contains time-series results.

        :return: True when the selected result can provide video frames.
        """
        selected_study: SimulationTypes | None = self.main_gui.get_current_diagram_study()
        has_time_series_results: bool = False

        if isinstance(selected_study, SimulationTypes):
            driver: Any
            for driver in self.main_gui.get_available_drivers():
                if driver.tpe == selected_study and driver.results is not None:
                    time_indices: Any = driver.results.time_indices
                    has_time_series_results = time_indices is not None and len(time_indices) > 0
                else:
                    pass
        else:
            pass

        return has_time_series_results

    def record_video(self) -> None:
        """Open video export after validating time-series input and results.

        :return: None.
        """
        if not self.main_gui.circuit.has_time_series or self.main_gui.circuit.get_time_number() == 0:
            self.main_gui.show_warning_toast(self.tr("There are no time series."))
        elif not self.has_selected_time_series_results():
            self.main_gui.show_warning_toast(self.tr("Select a time series simulation to record a video."))
        else:
            diagram = self.get_selected_diagram_widget()
            if diagram is not None:
                if isinstance(diagram, (SchematicWidget, GridMapWidget)):

                    # declare the allowed file types
                    files_types = "MP4 (*.mp4);;AVI (*.avi);;"

                    f_name = str(os.path.join(self.main_gui.project_directory, self.main_gui.settings_window.get_grid_name()))

                    # call dialog to select the file
                    filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(
                        self.main_gui,
                        self.tr('Save video file'),
                        f_name,
                        self.tr(files_types),
                    )

                    if filename != "":
                        if type_selected == "MP4 (*.mp4)" and not filename.endswith('.mp4'):
                            filename += ".mp4"

                        if type_selected == "AVI (*.avi)" and not filename.endswith('.avi'):
                            filename += ".avi"

                        # self.thread_pool.start(lambda: self.record_video_now(filename, diagram))
                        self.video_thread = VideoExportWorker(
                            filename=filename,
                            diagram=diagram,
                            fps=diagram.get_video_settings_window().ui.fps_spinBox.value(),
                            start_idx=self.main_gui.get_simulation_start(),
                            end_idx=self.main_gui.get_simulation_end(),
                            current_study=self.main_gui.get_current_diagram_study()
                        )
                        self.video_thread.progress_signal.connect(self.main_gui.ui.progressBar.setValue)
                        self.video_thread.progress_text.connect(self.main_gui.ui.progress_label.setText)
                        self.video_thread.done_signal.connect(self.post_video_export)
                        self.video_thread.run()  # we cannot run another thread accessing the main thread objects...
            else:
                self.main_gui.show_error_toast("There is no diagram selected")

    def post_video_export(self):
        """

        :return:
        """
        self.video_thread.diagram.remove_video_time_label()
        if self.video_thread.logger.has_logs():
            self.main_gui.show_logs(self.video_thread.logger, "Video export")

    def set_xy_from_lat_lon(self):
        """
        Get the x, y coordinates of the buses from their latitude and longitude
        """
        if self.main_gui.circuit.valid_for_simulation():

            diagram = self.get_selected_diagram_widget()
            if diagram is not None:
                if isinstance(diagram, SchematicWidget):

                    if yes_no_question(self.tr("All buses will be positioned to a 2D plane projection of their "
                                       "latitude and longitude. This updates the current diagram and the "
                                       "stored bus x, y, so diagrams created afterwards use the new positions. "
                                       "Are you sure of this?")):
                        diagram.fill_xy_from_lat_lon(destructive=True)
                        diagram.center_nodes()
                else:
                    self.main_gui.show_warning_toast("No schematic diagram selected!")
            else:
                self.main_gui.show_warning_toast("No diagram selected!")

    def set_big_bus_marker(self, buses: List[dev.Bus], color: QtGui.QColor):
        """
        Set a big marker at the selected buses
        :param buses: list of Bus objects
        :param color: colour to use
        """

        for diagram in self.diagram_widgets_list:

            if isinstance(diagram, SchematicWidget):
                diagram.set_big_bus_marker(buses=buses, color=color)

    def set_big_bus_marker_colours(self,
                                   buses: List[dev.Bus],
                                   colors: Iterable[QtGui.QColor],
                                   tool_tips: Union[None, List[str]] = None):
        """
        Set a big marker at the selected buses with the matching colours
        :param buses: list of Bus objects
        :param colors: list of colour to use
        :param tool_tips: list of tool tips (optional)
        """

        for diagram in self.diagram_widgets_list:

            if isinstance(diagram, SchematicWidget):
                diagram.set_big_bus_marker_colours(buses=buses,
                                                   colors=colors,
                                                   tool_tips=tool_tips)

    def clear_big_bus_markers(self):
        """
        Clear big markers at the selected buses
        """

        for diagram in self.diagram_widgets_list:
            if isinstance(diagram, SchematicWidget):
                diagram.clear_big_bus_markers()

    def delete_selected_from_the_diagram(self):
        """
        Prompt to delete_with_dialogue the selected buses from the current diagram
        """

        diagram_widget = self.get_selected_diagram_widget()
        if isinstance(diagram_widget, SchematicWidget):
            diagram_widget.delete_selected_from_widget(delete_from_db=False)

        elif isinstance(diagram_widget, GridMapWidget):
            diagram_widget.delete_selected_from_widget(delete_from_db=False)

    def delete_selected_diagram_widgets(self):
        """
        Prompt to delete the selected elements from the current diagram and (optionally) the database
        """
        diagram_widget = self.get_selected_diagram_widget()
        if isinstance(diagram_widget, SchematicWidget):
            diagram_widget.delete_selected_from_widget(delete_from_db=True)

        elif isinstance(diagram_widget, GridMapWidget):
            diagram_widget.delete_selected_from_widget(delete_from_db=True)

        else:
            self.main_gui.show_error_toast("delete_selected_diagram_widgets: Unsupported widget :(")

    def try_to_fix_buses_location(self):
        """
        Try to fix the location of the buses
        """
        diagram_widget = self.get_selected_diagram_widget()
        if isinstance(diagram_widget, SchematicWidget):
            selected_buses = diagram_widget.get_selected_buses()
            if len(selected_buses) > 0:
                diagram_widget.try_to_fix_buses_location(buses_selection=selected_buses)
            else:
                info_msg(self.tr('Choose some elements from the schematic'), self.tr('Fix buses locations'))

    def get_selected_devices(self) -> List[ALL_DEV_TYPES]:
        """
        Get the selected investment devices
        :return: list of selected devices
        """

        diagram = self.get_selected_diagram_widget()

        if isinstance(diagram, SchematicWidget):
            lst = diagram._get_selection_api_objects()
        elif isinstance(diagram, GridMapWidget):
            lst = list()
        else:
            lst = list()

        return lst

    def add_selected_to_contingency(self):
        """
        Add contingencies from the schematic selection
        """
        if self.main_gui.circuit.valid_for_simulation():

            # get the selected buses
            selected = self.get_selected_devices()

            if len(selected) > 0:
                names = [elm.type_name + ": " + elm.name for elm in selected]
                group_text = "Contingency " + selected[0].name
                contingency_checks_diag: CheckListDialogue = CheckListDialogue(objects_list=names,
                                                                               title="Add contingency",
                                                                               ask_for_group_name=True,
                                                                               group_label="Contingency name",
                                                                               group_text=group_text)
                contingency_checks_diag.setModal(True)
                try:
                    exec_dialog_safely(dialog=contingency_checks_diag)
                    is_accepted: bool = contingency_checks_diag.is_accepted
                    selected_indices: list[int] = list(contingency_checks_diag.selected_indices)
                    selected_group_text: str = contingency_checks_diag.get_group_text()
                finally:
                    delete_dialog_safely(dialog=contingency_checks_diag)

                if is_accepted:

                    group = dev.ContingencyGroup(idtag=None,
                                                 name=selected_group_text,
                                                 category="single" if len(selected) == 1 else "multiple")
                    self.main_gui.circuit.add_contingency_group(group)

                    for i in selected_indices:
                        elm = selected[i]
                        con = dev.Contingency(device=elm,
                                              code=elm.code,
                                              name="Contingency " + elm.name,
                                              prop=ContingencyOperationTypes.Active,
                                              value=0,
                                              group=group)
                        self.main_gui.circuit.add_contingency(con)
                else:
                    pass
            else:
                info_msg(self.tr("Select some elements in the schematic first"), self.tr("Add selected to contingency"))

    def add_selected_to_remedial_action(self):
        """
        Add contingencies from the schematic selection
        """
        if self.main_gui.circuit.valid_for_simulation():

            # get the selected buses
            selected = self.get_selected_devices()

            if len(selected) > 0:
                names = [elm.type_name + ": " + elm.name for elm in selected]
                group_text = "RA " + selected[0].name
                ra_checks_diag: CheckListDialogue = CheckListDialogue(objects_list=names,
                                                                      title="Add remedial action",
                                                                      ask_for_group_name=True,
                                                                      group_label="Remedial action name",
                                                                      group_text=group_text)
                ra_checks_diag.setModal(True)
                try:
                    exec_dialog_safely(dialog=ra_checks_diag)
                    is_accepted: bool = ra_checks_diag.is_accepted
                    selected_indices: list[int] = list(ra_checks_diag.selected_indices)
                    selected_group_text: str = ra_checks_diag.get_group_text()
                finally:
                    delete_dialog_safely(dialog=ra_checks_diag)

                if is_accepted:

                    ra_group = dev.RemedialActionGroup(idtag=None,
                                                       name=selected_group_text,
                                                       category="single" if len(selected) == 1 else "multiple")
                    self.main_gui.circuit.add_remedial_action_group(ra_group)

                    for i in selected_indices:
                        elm = selected[i]
                        ra = dev.RemedialAction(device=elm,
                                                code=elm.code,
                                                name="RA " + elm.name,
                                                prop=ContingencyOperationTypes.Active,
                                                value=0,
                                                group=ra_group)
                        self.main_gui.circuit.add_remedial_action(ra)
                else:
                    pass
            else:
                info_msg(self.tr("Select some elements in the schematic first"), self.tr("Add selected to remedial action"))

    def add_selected_to_investment(self) -> None:
        """
        Add contingencies from the schematic selection
        """
        if self.main_gui.circuit.valid_for_simulation():

            # get the selected investment devices
            selected = self.get_selected_devices()

            if len(selected) > 0:

                group_name = "Investment " + str(len(self.main_gui.circuit.get_contingency_groups()))

                # launch selection dialogue to add/delete from the selection
                names = [elm.type_name + ": " + elm.name for elm in selected]
                investment_checks_diag: CheckListDialogue = CheckListDialogue(objects_list=names,
                                                                              title="Add investment",
                                                                              ask_for_group_name=True,
                                                                              group_label="Investment name",
                                                                              group_text=group_name)
                investment_checks_diag.setModal(True)
                try:
                    exec_dialog_safely(dialog=investment_checks_diag)
                    is_accepted: bool = investment_checks_diag.is_accepted
                    selected_indices: list[int] = list(investment_checks_diag.selected_indices)
                    selected_group_text: str = investment_checks_diag.get_group_text()
                finally:
                    delete_dialog_safely(dialog=investment_checks_diag)

                if is_accepted:

                    # create a new investments group
                    group = dev.InvestmentsGroup(idtag=None,
                                                 name=selected_group_text,
                                                 category="single" if len(selected) == 1 else "multiple")
                    self.main_gui.circuit.add_investments_group(group)

                    # add the selection as investments to the group
                    for i in selected_indices:
                        elm = selected[i]
                        con = dev.Investment(device=elm,
                                             code=elm.code,
                                             name=elm.type_name + ": " + elm.name,
                                             CAPEX=0.0,
                                             group=group)
                        self.main_gui.circuit.add_investment(con)
                else:
                    pass
            else:
                info_msg(self.tr("Select some elements in the schematic first"), self.tr("Add selected to investment"))

    def add_rms_event_to_selected(self) -> None:
        """Open the general dynamic-events workspace preferring RMS events.

        :return: None.
        """
        self._open_dynamic_events_editor(DynamicSimulationMode.RMS)

    def add_emt_event_to_selected(self) -> None:
        """Open the general dynamic-events workspace preferring EMT events.

        :return: None.
        """
        self._open_dynamic_events_editor(DynamicSimulationMode.EMT)

    def _open_dynamic_events_editor(self, mode: DynamicSimulationMode) -> None:
        """Open the requested events content in the unified dynamic workspace.

        Events are circuit-wide assets, so the selected diagram elements do not
        constrain the editor contents or determine its tab identity.

        :param mode: RMS or EMT family preferred by the triggering action.
        :return: None.
        """
        if not self.main_gui.circuit.valid_for_simulation():
            return
        else:
            self.main_gui.open_dynamic_events(
                circuit=self.main_gui.circuit,
                mode=mode,
                show_tree=False,
            )

    def add_short_circuit_events(self):
        """

        :return:
        """
        if self.main_gui.circuit.valid_for_simulation():

            # get the selected investment devices
            selected: List[Tuple[int, dev.Bus, BusGraphicItem | None]] = self.get_diagram_selected_buses()

            if len(selected) > 0:

                sc_selector_dialogue: ShortCircuitSelector = ShortCircuitSelector()
                try:
                    exec_dialog_safely(dialog=sc_selector_dialogue)

                    if sc_selector_dialogue.was_accepted:

                        for _, bus, _ in selected:
                            z_pu: complex = sc_selector_dialogue.get_impedance_pu(Sbase=self.main_gui.circuit.Sbase,
                                                                                  Vbase=bus.Vnom)
                            sc = dev.ShortCircuitEvent(
                                name=f"{bus.name} {sc_selector_dialogue.fault.value}",
                                device=bus,
                                fault_type=sc_selector_dialogue.fault,
                                method=sc_selector_dialogue.method,
                                phases=sc_selector_dialogue.phases,
                                r_fault=z_pu.real,
                                x_fault=z_pu.imag
                            )

                            self.main_gui.circuit.add_short_circuit_event(sc)

                        self.main_gui.show_info_toast(f"{len(selected)} short circuit events added!")
                    else:
                        pass
                finally:
                    delete_dialog_safely(dialog=sc_selector_dialogue)
            else:
                self.main_gui.show_warning_toast("Select some buses in the diagram!")

    def select_buses_by_property(self, prop: str, diagram_widget: SchematicWidget | None = None) -> None:
        """
        Select the current diagram buses by prop
        :param prop: area, zone, country
        :param diagram_widget: Schematic to select in, or None for the active schematic.
        :return: None.
        """
        circuit: MultiCircuit = self.main_gui.circuit
        diagram: SchematicDiagram | None = diagram_widget.diagram if diagram_widget is not None else None
        if prop == 'area':
            object_select_window: ObjectSelectWindow = ObjectSelectWindow(title='Area',
                                                                          object_list=self.main_gui.circuit.areas,
                                                                          parent=self.main_gui)
            object_select_window.setModal(True)
            try:
                exec_dialog_safely(dialog=object_select_window)
                selected_object: object | None = object_select_window.selected_object if is_dialog_available(object_select_window) else None
            finally:
                delete_dialog_safely(dialog=object_select_window)

            if not is_dialog_available(self.main_gui) or self.main_gui.circuit is not circuit:
                return
            else:
                pass

            if (selected_object is not None and (diagram_widget is None or
                    (is_dialog_available(diagram_widget) and diagram_widget.diagram is diagram))):

                for k, bus, graphic_obj in (diagram_widget.get_buses() if diagram_widget is not None else self.get_current_diagram_buses()):
                    if bus.area == selected_object:
                        graphic_obj.setSelected(True)
                    else:
                        pass
            else:
                pass

        elif prop == 'country':
            object_select_window = ObjectSelectWindow(title='country',
                                                      object_list=self.main_gui.circuit.countries,
                                                      parent=self.main_gui)
            object_select_window.setModal(True)
            try:
                exec_dialog_safely(dialog=object_select_window)
                selected_object = object_select_window.selected_object if is_dialog_available(object_select_window) else None
            finally:
                delete_dialog_safely(dialog=object_select_window)

            if not is_dialog_available(self.main_gui) or self.main_gui.circuit is not circuit:
                return
            else:
                pass

            if (selected_object is not None and (diagram_widget is None or
                    (is_dialog_available(diagram_widget) and diagram_widget.diagram is diagram))):
                for k, bus, graphic_obj in (diagram_widget.get_buses() if diagram_widget is not None else self.get_current_diagram_buses()):
                    if bus.country == selected_object:
                        graphic_obj.setSelected(True)
                    else:
                        pass
            else:
                pass

        elif prop == 'zone':
            object_select_window = ObjectSelectWindow(title='Zones',
                                                      object_list=self.main_gui.circuit.zones,
                                                      parent=self.main_gui)
            object_select_window.setModal(True)
            try:
                exec_dialog_safely(dialog=object_select_window)
                selected_object = object_select_window.selected_object if is_dialog_available(object_select_window) else None
            finally:
                delete_dialog_safely(dialog=object_select_window)

            if not is_dialog_available(self.main_gui) or self.main_gui.circuit is not circuit:
                return
            else:
                pass

            if (selected_object is not None and (diagram_widget is None or
                    (is_dialog_available(diagram_widget) and diagram_widget.diagram is diagram))):
                for k, bus, graphic_obj in (diagram_widget.get_buses() if diagram_widget is not None else self.get_current_diagram_buses()):
                    if bus.zone == selected_object:
                        graphic_obj.setSelected(True)
                    else:
                        pass
            else:
                pass
        else:
            error_msg(self.tr("Unrecognized option {option_name}").format(option_name=str(prop)))
            return

    def select_buses_by(self, diagram_widget: SchematicWidget | None = None) -> None:
        """
        Select buses by...
        launched a dialogue to select the category, and then another to select the element

        :param diagram_widget: Schematic to select in, or None for the active schematic.
        :return: None.
        """
        circuit: MultiCircuit = self.main_gui.circuit
        diagram: SchematicDiagram | None = diagram_widget.diagram if diagram_widget is not None else None
        object_select_window: ListSelectWindow = ListSelectWindow(title='Area',
                                                                  elements=["area", "zone", "country"],
                                                                  parent=self.main_gui)
        object_select_window.setModal(True)
        try:
            exec_dialog_safely(dialog=object_select_window)
            selected_object: object | None = object_select_window.selected_object if is_dialog_available(object_select_window) else None
        finally:
            delete_dialog_safely(dialog=object_select_window)

        if (is_dialog_available(self.main_gui) and self.main_gui.circuit is circuit and selected_object is not None and (diagram_widget is None or
                (is_dialog_available(diagram_widget) and diagram_widget.diagram is diagram))):
            self.select_buses_by_property(str(selected_object), diagram_widget=diagram_widget)
        else:
            pass

    def set_selected_bus_property(self, prop: str):
        """

        :param prop:
        :return:
        """
        if prop == 'area':
            object_select_window = ObjectSelectWindow(title='Area',
                                                      object_list=self.main_gui.circuit.areas,
                                                      parent=self.main_gui)
            object_select_window.setModal(True)
            try:
                exec_dialog_safely(dialog=object_select_window)
                selected_object = object_select_window.selected_object
            finally:
                delete_dialog_safely(dialog=object_select_window)

            if selected_object is not None:
                for k, bus, graphic_obj in self.get_diagram_selected_buses():
                    bus.area = selected_object
                    print('Set {0} into bus {1}'.format(selected_object.name, bus.name))
            else:
                pass

        elif prop == 'country':
            object_select_window = ObjectSelectWindow(title='country',
                                                      object_list=self.main_gui.circuit.countries,
                                                      parent=self.main_gui)
            object_select_window.setModal(True)
            try:
                exec_dialog_safely(dialog=object_select_window)
                selected_object = object_select_window.selected_object
            finally:
                delete_dialog_safely(dialog=object_select_window)

            if selected_object is not None:
                for k, bus, graphic_obj in self.get_diagram_selected_buses():
                    bus.country = selected_object
                    print('Set {0} into bus {1}'.format(selected_object.name, bus.name))
            else:
                pass

        elif prop == 'zone':
            object_select_window = ObjectSelectWindow(title='Zones',
                                                      object_list=self.main_gui.circuit.zones,
                                                      parent=self.main_gui)
            object_select_window.setModal(True)
            try:
                exec_dialog_safely(dialog=object_select_window)
                selected_object = object_select_window.selected_object
            finally:
                delete_dialog_safely(dialog=object_select_window)

            if selected_object is not None:
                for k, bus, graphic_pbj in self.get_diagram_selected_buses():
                    bus.zone = selected_object
                    print('Set {0} into bus {1}'.format(selected_object.name, bus.name))
            else:
                pass
        else:
            error_msg(self.tr("Unrecognized option {option_name}").format(option_name=str(prop)))
            return

    def delete_from_all_diagrams(self, elements: List[ALL_DEV_TYPES]) -> None:
        """
        Delete elements from all editors
        :param elements: list of devices to delete_with_dialogue from the graphics editors
        :return:
        """
        for diagram_widget in self.diagram_widgets_list:
            if isinstance(diagram_widget, (SchematicWidget, GridMapWidget)):
                diagram_widget.delete_diagram_elements(elements)
            else:
                pass

    def remove_dead_graphics_from_all_diagrams(self) -> None:
        """
        Remove diagram graphics whose API object no longer exists in the active circuit.

        :return: None.
        """
        for diagram_widget in self.diagram_widgets_list:
            if isinstance(diagram_widget, (SchematicWidget, GridMapWidget)):
                self.remove_dead_graphics_from_diagram(diagram_widget=diagram_widget)
            else:
                pass

    def remove_dead_graphics_from_diagram(self, diagram_widget: SchematicWidget | GridMapWidget) -> None:
        """
        Remove stale graphics from one diagram after an in-place database mutation.

        :param diagram_widget: Diagram to synchronize with the active circuit.
        :return: None.
        """
        for device_tpe, graphics_dict in list(diagram_widget.graphics_manager.graphic_dict.items()):
            try:
                live_elements: List[ALL_DEV_TYPES] = list(self.main_gui.circuit.get_elements_by_type(device_type=device_tpe))
            except Exception:
                live_idtags: set[str] | None = None
            else:
                live_idtags = {element.idtag for element in live_elements}

            if live_idtags is None:
                stale_idtags: List[str] = list()
            else:
                stale_idtags = [idtag for idtag in list(graphics_dict.keys()) if idtag not in live_idtags]

            for idtag in stale_idtags:
                graphic_object: ALL_GRAPHICS | None = graphics_dict.get(idtag, None)

                if graphic_object is None:
                    del graphics_dict[idtag]
                elif is_qt_object_available(graphic_object):
                    del graphics_dict[idtag]
                    try:
                        diagram_widget._remove_from_scene(graphic_object=graphic_object)
                    except Exception:
                        pass
                    else:
                        pass
                else:
                    del graphics_dict[idtag]

    def search_diagram(self):
        """
        Search elements by name, code or idtag and center them in the screen
        """
        diagram = self.get_selected_diagram_widget()
        search_text = self.ui.diagramSearchLineEdit.text().lower()
        if diagram is not None:
            if isinstance(diagram, SchematicWidget):
                diagram.graphical_search(search_text=search_text)
            elif isinstance(diagram, GridMapWidget):
                diagram.graphical_search(search_text=search_text)

    def show_diagrams_context_menu(self, pos: QtCore.QPoint):
        """
        Show diagrams tree view context menu
        :param pos: Relative click position
        """
        diagrams_view: QtWidgets.QTreeView = self.ui.diagramsTreeView

        context_menu = QtWidgets.QMenu(parent=diagrams_view)
        index = diagrams_view.indexAt(pos)
        model = diagrams_view.model()
        item = model.get_item(index) if isinstance(model, DiagramsTreeModel) else None

        target_folder = None
        if index.isValid() and item is not None:
            if isinstance(item, dev.DiagramFolder):
                target_folder = item
            elif isinstance(item, dev.BaseDiagram):
                target_folder = item.group

        gf.add_menu_entry(menu=context_menu,
                          text=self.tr("New schematic"),
                          icon_path=":/Icons/icons/schematic.png",
                          function_ptr=self.create_schematic_with_options)

        diagram_widget: SchematicWidget | GridMapWidget | None = self.get_selected_diagram_widget()
        if isinstance(diagram_widget, SchematicWidget) or isinstance(diagram_widget, GridMapWidget):
            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("New schematic from selection"),
                              icon_path=":/Icons/icons/schematic.png",
                              function_ptr=diagram_widget.new_schematic_from_selection)
        else:
            pass

        gf.add_menu_entry(menu=context_menu,
                          text=self.tr("New map"),
                          icon_path=":/Icons/icons/map (add).png",
                          function_ptr=self.add_map_diagram)

        context_menu.addSeparator()

        gf.add_menu_entry(menu=context_menu,
                          text=self.tr("New folder"),
                          icon_path=":/Icons/icons/tree.png",
                          function_ptr=lambda checked=False, p=target_folder: self.add_diagram_folder(parent_folder=p))

        if index.isValid() and item is not None:
            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Rename"),
                              icon_path=":/Icons/icons/edit.png",
                              function_ptr=self.rename_diagram_or_folder)

            if isinstance(item, dev.BaseDiagram):
                gf.add_menu_entry(menu=context_menu,
                                  text=self.tr("Duplicate"),
                                  icon_path=":/Icons/icons/copy.png",
                                  function_ptr=self.duplicate_diagram)

            context_menu.addSeparator()
            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Remove"),
                              icon_path=":/Icons/icons/delete3.png",
                              function_ptr=self.remove_diagram)
        else:
            if len(diagrams_view.selectedIndexes()) > 0:
                gf.add_menu_entry(menu=context_menu,
                                  text=self.tr("Duplicate"),
                                  icon_path=":/Icons/icons/copy.png",
                                  function_ptr=self.duplicate_diagram)
                context_menu.addSeparator()
                gf.add_menu_entry(menu=context_menu,
                                  text=self.tr("Remove"),
                                  icon_path=":/Icons/icons/delete3.png",
                                  function_ptr=self.remove_diagram)

        # Convert local position of the view viewport to global screen position
        mapped_pos = diagrams_view.viewport().mapToGlobal(pos)
        context_menu.exec(mapped_pos)

    def disable_all_results_tags(self):
        """
        Disable all tags for the selected diagram
        """
        diagram = self.get_selected_diagram_widget()

        if isinstance(diagram, SchematicWidget):
            diagram.disable_all_results_tags()

    def enable_all_results_tags(self):
        """
        Enable all tags for the selected diagram
        """
        diagram = self.get_selected_diagram_widget()

        if isinstance(diagram, SchematicWidget):
            diagram.enable_all_results_tags()

    def call_delete_db_element(self, caller: SchematicWidget | GridMapWidget | BaseDiagramWidget,
                               api_obj: ALL_DEV_TYPES):
        """
        This function is meant to be a master delete_with_dialogue function that is passed to each diagram
        so that when a diagram deletes an element, the element is deleted in all other diagrams
        :param caller:
        :param api_obj:
        :return:
        """
        for diagram in self.diagram_widgets_list:
            if diagram != caller:
                if isinstance(diagram, (SchematicWidget, GridMapWidget)):
                    diagram.delete_element_utility_function(device=api_obj, propagate=False)
                else:
                    pass

        try:
            self.main_gui.circuit.delete_element(obj=api_obj)
        except ValueError as e:
            print(e)

    def consolidate_diagram_coordinates(self, diagram_widget: ALL_EDITORS | None = None) -> None:
        """
        Consolidate the diagram coordinates into the DB
        :param diagram_widget: Diagram to update, or None for the active diagram.
        :return: None.
        """
        if not isinstance(diagram_widget, (SchematicWidget, GridMapWidget, BaseDiagramWidget)):
            diagram_widget = self.get_selected_diagram_widget()
        else:
            pass

        if diagram_widget is not None:
            circuit: MultiCircuit = self.main_gui.circuit
            diagram: dev.BaseDiagram = diagram_widget.diagram
            ok = yes_no_question(text=self.tr("The diagram coordinates will be saved into the corresponding properties "
                                      "of the database, overwriting the existing ones. Do you want to do this?"),
                                 title=self.tr("Consolidate diagram coordinates into the DB"), parent=self.main_gui)
            if (ok and is_dialog_available(self.main_gui) and is_dialog_available(diagram_widget)
                    and self.main_gui.circuit is circuit and diagram_widget.diagram is diagram):
                diagram_widget.consolidate_coordinates()
            else:
                pass
        else:
            pass

    def select_buses_from_substation(self, substation: dev.Substation) -> List[dev.Bus]:
        """

        :param substation:
        :return:
        """
        select_bus_dlg: DiagramBusSelectorDialogue = DiagramBusSelectorDialogue(
            gui=self.main_gui,
            grid=self.main_gui.circuit,
            substation=substation
        )

        try:
            exec_dialog_safely(dialog=select_bus_dlg)
            selected_buses: List[dev.Bus] = select_bus_dlg.get_selected_buses()
        finally:
            delete_dialog_safely(dialog=select_bus_dlg)

        return selected_buses

    def combinations_tree_clicked(self):
        """
        On combinations tree click. Dispatches by the active study type:
        - ShortCircuit: re-colours the diagram for the clicked short-circuit case.
        - InvestmentsEvaluation: applies the clicked Pareto combination to the
          live MultiCircuit (sticky behaviour) and refreshes the diagram.
        - CatalogueOptimization: applies the clicked Pareto combination's
          templates to the live MultiCircuit and refreshes the diagram.
        """
        indices = self.ui.combinationsTreeView.selectedIndexes()

        if len(indices) > 0:

            diagram_widget = self.get_selected_diagram_widget()
            if diagram_widget is None:
                return
            else:
                pass
            use_flow_based_width = diagram_widget.diagram.use_flow_based_width
            min_branch_width = diagram_widget.diagram.min_branch_width
            max_branch_width = diagram_widget.diagram.max_branch_width
            min_bus_width = diagram_widget.diagram.min_bus_width
            max_bus_width = diagram_widget.diagram.max_bus_width
            cmap = diagram_widget.diagram.palette

            text = indices[0].data(role=QtCore.Qt.ItemDataRole.DisplayRole)
            sel_idx = indices[0].row()
            if diagram_widget.results_combo.currentIndex() > -1 and sel_idx > -1:
                current_study = diagram_widget.results_combo.currentData()

                if current_study == sim.ShortCircuitDriver.tpe:
                    results: sim.ShortCircuitResults = self.main_gui.session.get_results(SimulationTypes.ShortCircuit_run)
                    diagram_widget.sc_colouring(
                                      results=results,
                                      cmap=cmap,
                                      use_flow_based_width=use_flow_based_width,
                                      min_branch_width=min_branch_width,
                                      max_branch_width=max_branch_width,
                                      min_bus_width=min_bus_width,
                                      max_bus_width=max_bus_width,
                                      sc_index=sel_idx)

                elif current_study == SimulationTypes.ProtectionSequence_run:
                    self.colour_diagrams()

                elif current_study == sim.InvestmentsEvaluationDriver.tpe:
                    # delegate to the dedicated handler so this dispatcher stays small
                    self.apply_investments_combination(clicked_index=indices[0])

                elif current_study == sim.CatalogueOptimizationDriver.tpe:
                    # delegate to the dedicated catalogue handler
                    self.apply_catalogue_combination(clicked_index=indices[0])

                else:
                    # the active study has no per-combination behaviour - nothing to do
                    pass
            else:
                # no study selected or invalid row - nothing to dispatch
                pass

        else:
            #  no indices selected
            pass

    def apply_investments_combination(self, clicked_index: QtCore.QModelIndex) -> None:
        """
        Apply the Pareto combination tagged on the clicked tree item to the live
        MultiCircuit and refresh the active diagram.

        The clicked index may be either a top-level combination row or one of its
        investment-name children; we walk up to the top-level item to recover the
        combination index that was stamped via Qt.UserRole when the model was built.

        Behaviour is sticky: every click first deactivates every investment-touched
        device in the live grid, then activates only the investments belonging to
        the clicked combination. This matches the convention the optimizer used
        for each evaluation (an x of all zeros = every investment off), so the
        diagram exactly reproduces the state the optimizer scored for that combo
        and a click on a different row cleanly replaces the previous selection.

        WARNING: every click overwrites the active *profile* (time-series) of
        each touched device via set_investments_status. Any pre-existing
        time-series active profile is lost permanently after the first click and
        cannot be recovered. Tell users to save the project before exploring
        combinations if their grid has a meaningful active profile.

        :param clicked_index: QModelIndex of the row (or child row) the user clicked
        """
        # walk up to the top-level row, since the tree shows investment names as
        # children of each combination row and clicks may land on a child item
        top_index: QtCore.QModelIndex = clicked_index
        while top_index.parent().isValid():
            top_index = top_index.parent()

        # the original combination index was stamped on column 0 at model-build
        # time; read it from the column-0 sibling so we get the tagged item even
        # if the user clicked a different column of the same row
        column_zero_index: QtCore.QModelIndex = top_index.sibling(top_index.row(), 0)
        user_data = column_zero_index.data(QtCore.Qt.ItemDataRole.UserRole)

        if user_data is None:
            # row was not tagged with a combination index (defensive guard)
            return None
        else:
            i: int = int(user_data)

        driver, results = self.main_gui.session.investments_evaluation
        if driver is None or results is None:
            # results were cleared between panel build and click
            self.main_gui.show_warning_toast("Investments evaluation results are no longer available")
            return None
        else:
            pass

        # build the list of Investment objects activated by this combination
        x_vec: np.ndarray = results.x[i, :]
        inv_list = driver.problem.get_investments_for_combination(x=x_vec)

        # Force a clean baseline before applying the combo: deactivate every
        # device touched by any investment in the grid. Without this step,
        # branches that were switched on by a previous click would stay on,
        # compounding selections instead of replacing them. We use the cached
        # _investments_all list (snapshot at evaluation finish) rather than the
        # current self.circuit.investments so the deactivation set is stable
        # across clicks and identical to what post_investments_evaluation
        # used when seeding the diagram.
        all_elements_dict, _ = self.main_gui.circuit.get_all_elements_dict()
        self.main_gui.circuit.set_investments_status(investments_list=self.main_gui._investments_all,
                                            apply_investment=False,
                                            all_elements_dict=all_elements_dict)

        # apply the selected combination on top of the now-deactivated state
        self.main_gui.circuit.set_investments_status(investments_list=inv_list,
                                            apply_investment=True,
                                            all_elements_dict=all_elements_dict)

        # Refresh active/inactive pen styles on every open schematic so toggled
        # branches go from dashed (inactive) to solid (active) and vice versa.
        # This is separate from result-based colouring done by colour_diagrams() —
        # the dashed/solid pen style is set by recolour_mode(), which reads
        # api_object.active. colour_diagrams() only paints results-based colours
        # and does not refresh active-state styling on its own.
        for diagram_widget in self.diagram_widgets_list:
            if isinstance(diagram_widget, SchematicWidget):
                diagram_widget.recolour_mode()
            else:
                # map widgets and other diagram types do not encode active state
                # via dashed/solid pen styling, so they have nothing to refresh
                pass

        # re-apply result-based colouring on top of the active-state styling
        self.colour_diagrams()
        self.main_gui.show_info_toast(f"Applied Pareto combination {i}: "
                             f"{len(inv_list)} investments active")
        return None

    def apply_catalogue_combination(self, clicked_index: QtCore.QModelIndex) -> None:
        """
        Apply the Pareto combination tagged on the clicked tree item to the live
        MultiCircuit by swapping each selected branch's electrical parameters to
        those of the chosen template, then refresh the diagrams.

        The clicked index may be either a top-level combination row or one of
        its decision-variable children; we walk up to the top-level item to
        recover the combination index that was stamped via Qt.UserRole when
        the model was built.

        Behaviour is sticky: every click first restores every problem-tracked
        branch to its baseline state captured at problem-construction time
        (in CatalogueOptimizationProblem.snapshots), then applies the templates
        for the selected combination's x vector. This matches the convention
        the optimizer used per evaluation, so the diagram exactly reproduces
        the state NSGA-3 scored for that combination, and a click on a
        different row cleanly replaces the previous selection.

        WARNING: every click overwrites each branch's electrical parameters
        (R, X, B, rate, ...) and template pointers via apply_template. If the
        user has unsaved manual edits to those branches, they will be lost
        after the first click. Tell users to save the project before exploring
        combinations.

        :param clicked_index: QModelIndex of the row (or child row) the user clicked
        """
        # Walk up to the top-level row, since the tree shows decision-variable
        # entries as children of each combination row and clicks may land on
        # a child item.
        top_index: QtCore.QModelIndex = clicked_index
        while top_index.parent().isValid():
            top_index = top_index.parent()

        # The combination index was stamped on column 0 at model-build time;
        # read it from the column-0 sibling so we get the tagged item even if
        # the user clicked a different column of the same row.
        column_zero_index: QtCore.QModelIndex = top_index.sibling(top_index.row(), 0)
        user_data = column_zero_index.data(QtCore.Qt.ItemDataRole.UserRole)

        if user_data is None:
            # row was not tagged with a combination index (defensive guard)
            return None
        else:
            i: int = int(user_data)

        driver, results = self.main_gui.session.catalogue_optimization
        if driver is None or results is None:
            # results were cleared between panel build and click
            self.main_gui.show_warning_toast("Catalogue optimization results are no longer available")
            return None
        else:
            pass

        # Recover the integer x vector for this Pareto member.
        x_vec: np.ndarray = results.x[i, :]

        # Force a clean baseline before applying the combo: revert every branch
        # tracked by the problem to its pre-evaluation snapshot. Without this
        # step, parameter changes from a previous click would compound, and a
        # branch whose chosen template differs between two combos would end
        # up with the most recently-applied template both times.
        driver.problem.restore_baseline()

        # Apply the templates for the selected combination on top of the
        # restored baseline. apply_combination performs branch.apply_template
        # for every decision slot using x_vec[i] as the pool index.
        driver.problem.apply_combination(x=x_vec)

        # Refresh active/inactive pen styles on every open schematic. Catalogue
        # optimization does not toggle device.active itself, but apply_template
        # may indirectly affect rendering (rate-based widths, etc.), so we run
        # the same recolour pass we use for Investments to keep the diagrams
        # consistent with the live state.
        for diagram_widget in self.diagram_widgets_list:
            if isinstance(diagram_widget, SchematicWidget):
                diagram_widget.recolour_mode()
            else:
                # non-schematic widgets do not encode branch state via pen
                # styling, so they have nothing to refresh here
                pass

        # Re-apply result-based colouring on top of the refreshed pen styling.
        self.colour_diagrams()
        self.main_gui.show_info_toast(f"Applied catalogue combination {i}: "
                             f"{len(x_vec)} branches updated")
        return None

    def reset_diagram_coordinates(self, diagram_widget: ALL_EDITORS | None = None) -> None:
        """
        Reset the diagram coordinates using the DB
        :param diagram_widget: Diagram to reset, or None for the active diagram.
        :return: None.
        """
        if not isinstance(diagram_widget, (SchematicWidget, GridMapWidget, BaseDiagramWidget)):
            diagram_widget = self.get_selected_diagram_widget()
        else:
            pass

        if diagram_widget is not None:
            circuit: MultiCircuit = self.main_gui.circuit
            diagram: dev.BaseDiagram = diagram_widget.diagram
            ok = yes_no_question(text=self.tr("The diagram coordinates will be reset to its database values. "
                                      "Do you want to do this?"),
                                 title=self.tr("Reset diagram coordinates using the DB"), parent=self.main_gui)
            if (ok and is_dialog_available(self.main_gui) and is_dialog_available(diagram_widget)
                    and self.main_gui.circuit is circuit and diagram_widget.diagram is diagram):
                diagram_widget.reset_coordinates()
                self.main_gui.show_info_toast(message='Coordinates of substations and line '
                                             'locations set to its database values.')
            else:
                pass
        else:
            pass

    def rotate(self):
        """
        Rotate the selected diagram
        :return:
        """
        diagram_widget = self.get_selected_diagram_widget()

        if diagram_widget is not None:
            dlg = InputNumberDialogue(min_value=-180, max_value=180,
                                      default_value=-90, is_int=False,
                                      title=self.tr('Rotate diagram'),
                                      text=self.tr('Rotation angle (degrees)'))

            if exec_dialog_safely(dialog=dlg):
                diagram_widget.rotate(dlg.value)

    def set_diagram_branches_reticular_style(self):
        """
        Set all branches drawing mode to reticular
        """
        diagram = self.get_selected_diagram_widget()

        if isinstance(diagram, SchematicWidget):
            diagram.set_all_branch_drawing_styles(SchematicAutoRouteStyle.RETICULAR)

    def set_diagram_branches_straight_style(self):
        """
        Set all branches drawing mode to straight
        """
        diagram = self.get_selected_diagram_widget()

        if isinstance(diagram, SchematicWidget):
            diagram.set_all_branch_drawing_styles(SchematicAutoRouteStyle.STRAIGHT)

    def repair_selected_schematic_diagram(self):
        """
        Repair suspicious legacy manual injection positions in the selected schematic.
        """
        diagram = self.get_selected_diagram_widget()

        if isinstance(diagram, SchematicWidget):
            repaired_count = diagram.repair_suspicious_injection_positions()
            self.main_gui.show_info_toast(f"Repaired {repaired_count} suspicious injection positions")
        else:
            self.main_gui.show_warning_toast("The current diagram is not a schematic :(")

    def get_selected_scn_idx(self) -> QModelIndex | None:
        """
        Get the currently selected QModelIndex from the tree view.

        :return: QModelIndex if a node is selected, None otherwise
        """
        selection_model = self.ui.multiverseTreeView.selectionModel()
        if selection_model is None:
            return None

        selected_indexes = selection_model.selectedIndexes()
        if len(selected_indexes) > 0:
            return selected_indexes[0]
        else:
            return None

    def get_selected_scenario_node(self) -> ScenarioNode | None:
        """
        Get the currently selected ScenarioNode from the tree view.

        :return: ScenarioNode if a node is selected, None otherwise
        """
        index: QModelIndex | None = self.get_selected_scn_idx()
        if index is not None:
            return self.main_gui.scenario_tree_model.get_node(index)
        else:
            return None

    def prompt_scenario_name(self, title: str = "Scenario Name", default_name: str = "New Scenario") -> str | None:
        """
        Prompt the user to enter a scenario name using a dialog.

        :param title: Dialog title
        :param default_name: Default name to display in the input field
        :return: Entered name if accepted, None if cancelled
        """
        text: str = ""
        ok: bool = False

        text, ok = QtWidgets.QInputDialog.getText(
            self.main_gui,
            title,
            self.tr("Enter scenario name:"),
            QtWidgets.QLineEdit.EchoMode.Normal,
            default_name
        )

        if ok:
            if text.strip() != "":
                return text.strip()
            else:
                warning_msg(self.tr("Scenario name cannot be empty"), title)
                return None
        else:
            return None

    def show_scenario_tree_context_menu(self, pos: QPoint) -> None:
        """
        Display context menu for scenario tree operations.

        :param pos: Relative click position
        """
        context_menu: QtWidgets.QMenu = QtWidgets.QMenu(parent=self.ui.multiverseTreeView)

        # Get the selected index to determine which actions to enable
        selected_index: QModelIndex | None = self.get_selected_scn_idx()
        has_selection: bool = selected_index is not None and selected_index.isValid()

        # Add child scenario - only available if a node is selected
        if has_selection:
            # Set as the current scenario - only available if a node is selected
            gf.add_menu_entry(
                menu=context_menu,
                text=self.tr("Set as current scenario"),
                icon_path=":/Icons/icons/schematic.png",
                function_ptr=self.set_as_current_scenario
            )

            # Rename scenario - only available if a node is selected
            gf.add_menu_entry(
                menu=context_menu,
                text=self.tr("Rename scenario"),
                icon_path=":/Icons/icons/edit.png",
                function_ptr=self.rename_scenario
            )

            gf.add_menu_entry(
                menu=context_menu,
                text=self.tr("Commit scenario"),
                icon_path=":/Icons/icons/save.png",
                function_ptr=self.commit_scenario
            )

            # Separator
            context_menu.addSeparator()

            gf.add_menu_entry(
                menu=context_menu,
                text=self.tr("Add child scenario"),
                icon_path=":/Icons/icons/plus.png",
                function_ptr=self.add_child_scenario
            )

            gf.add_menu_entry(
                menu=context_menu,
                text=self.tr("Merge children into scenario"),
                icon_path=":/Icons/icons/fusion.png",
                function_ptr=self.merge_children_into_scenario
            )

            # Separator before delete
            context_menu.addSeparator()

            # Remove scenario - only available if a node is selected
            gf.add_menu_entry(
                menu=context_menu,
                text=self.tr("Remove scenario"),
                icon_path=":/Icons/icons/minus.png",
                function_ptr=self.remove_scenario
            )

            # Convert the global position to the local position of the tree view
            mapped_pos: QPoint = self.ui.multiverseTreeView.viewport().mapToGlobal(pos)
            context_menu.exec(mapped_pos)
        else:
            self.main_gui.show_warning_toast("Select a scenario...")

    def add_child_scenario(self) -> None:
        """
        Add a child scenario to the selected scenario node.
        The child starts as a copy of the parent's composed circuit (delta chain applied).
        """
        parent_index: QModelIndex | None = self.get_selected_scn_idx()

        if parent_index is None or not parent_index.isValid():
            warning_msg(self.tr("Please select a parent scenario first"), self.tr("Add Child Scenario"))
            return

        parent_node: ScenarioNode | None = self.main_gui.scenario_tree_model.get_node(parent_index)

        if parent_node is None:
            warning_msg(self.tr("Invalid parent scenario selected"), self.tr("Add Child Scenario"))
            return

        # Count existing children for default naming
        child_count: int = parent_node.child_count()
        scenario_name: str | None = self.prompt_scenario_name(
            title="Add Child Scenario",
            default_name=f"{parent_node.circuit.name} - Child {child_count + 1}"
        )

        if scenario_name is not None:
            # The child must inherit the latest parent state, including diagrams.
            # Commit first so parent-owned node storage reflects any pending edits.
            self.main_gui.multiverse.commit_current()

            # Non-root nodes store a delta, not a full circuit.
            # A brand-new child starts with an empty delta (no changes from parent yet).
            initial_delta: MultiCircuit = MultiCircuit(name=scenario_name)

            # Add the child node through the model
            node: ScenarioNode = self.main_gui.scenario_tree_model.append_child(
                parent_index=parent_index,
                data=initial_delta
            )

            # Activate the new child immediately
            circuit: MultiCircuit = self.main_gui.multiverse.activate_scenario(node.node_id)
            self.main_gui.invalidate_compiled_arrays()
            self.main_gui.scenario_tree_model.refresh_data()
            self.ui.activeScenarioLabel.setText(f"Current: {circuit.name}")
            self.reload_diagrams_for_active_scenario()
            self.main_gui.update_date_dependent_combos()
            self.main_gui.database_tab.update_time_series_scenario_combo_box()
            self.main_gui.database_tab.view_objects_data()
            self.main_gui.update_available_results()

            # Expand the parent node to show the new child
            self.ui.multiverseTreeView.expand(parent_index)

            # Select the newly created child in the tree
            child_index: QModelIndex = self.main_gui.scenario_tree_model.index(
                row=node.row(),
                column=0,
                parent=parent_index,
            )
            if child_index.isValid():
                self.ui.multiverseTreeView.setCurrentIndex(child_index)
                self.ui.multiverseTreeView.selectionModel().select(
                    child_index,
                    QItemSelectionModel.SelectionFlag.ClearAndSelect
                    | QItemSelectionModel.SelectionFlag.Rows,
                )
                self.ui.multiverseTreeView.scrollTo(child_index)

            self.main_gui.show_info_toast(f"Child scenario '{scenario_name}' added and activated")
        else:
            # User cancelled the operation
            pass

    def remove_scenario(self) -> None:
        """
        Remove the selected scenario node and its subtree.
        Asks for confirmation before removing.
        """
        selected_index: QModelIndex | None = self.get_selected_scn_idx()

        if selected_index is None or not selected_index.isValid():
            warning_msg(self.tr("Please select a scenario to remove"), self.tr("Remove Scenario"))
            return

        node: ScenarioNode | None = self.main_gui.scenario_tree_model.get_node(selected_index)

        if node is None:
            warning_msg(self.tr("Invalid scenario selected"), self.tr("Remove Scenario"))
            return

        circuit: MultiCircuit = node.circuit
        child_count: int = node.child_count()

        # Build confirmation message
        message: str = f"Are you sure you want to remove scenario '{circuit.name}'?"
        if child_count > 0:
            message += f"\n\nThis will also remove {child_count} child scenario(s)."

        ok: bool = yes_no_question(message, self.tr("Remove Scenario"))

        if ok:
            # Deletion always falls back to the parent node, or to the first remaining root
            # when a non-last root is deleted. Capture that target before mutating the tree.
            fallback_node: ScenarioNode | None = node.parent
            if fallback_node is None:
                remaining_roots = [root for root in self.main_gui.multiverse.root_nodes if root is not node]
                fallback_node = remaining_roots[0] if remaining_roots else None

            # Remove the node through the model
            try:
                success: bool = self.main_gui.scenario_tree_model.remove_node(selected_index)
            except ValueError as exc:
                warning_msg(str(exc), self.tr("Remove Scenario"))
                return

            if success:
                # Keep the tree selection and the active circuit views aligned with the
                # scenario that survived the deletion.
                if fallback_node is not None:
                    fallback_index = self.main_gui.scenario_tree_model.index_for_node(fallback_node)
                    if fallback_index.isValid():
                        self.ui.multiverseTreeView.setCurrentIndex(fallback_index)
                        self.ui.multiverseTreeView.selectionModel().select(
                            fallback_index,
                            QItemSelectionModel.SelectionFlag.ClearAndSelect
                            | QItemSelectionModel.SelectionFlag.Rows,
                        )
                        self.ui.multiverseTreeView.scrollTo(fallback_index)

                self.ui.activeScenarioLabel.setText(f"Current: {self.main_gui.multiverse.current_model.name}")
                self.reload_diagrams_for_active_scenario()
                self.main_gui.update_date_dependent_combos()
                self.main_gui.database_tab.update_time_series_scenario_combo_box()
                self.main_gui.database_tab.view_objects_data()
                self.main_gui.update_available_results()
                self.main_gui.show_info_toast(f"Scenario '{circuit.name}' removed")
            else:
                warning_msg(self.tr("Failed to remove scenario"), self.tr("Remove Scenario"))
        else:
            # User cancelled the operation
            pass

    def merge_children_into_scenario(self) -> None:
        """
        Merge all direct child scenarios into the selected scenario.
        The selected node keeps the merged result and any grandchildren are
        rebased directly under it.
        """
        selected_index: QModelIndex | None = self.get_selected_scn_idx()

        if selected_index is None or not selected_index.isValid():
            warning_msg(self.tr("Please select a scenario to merge into"), self.tr("Merge Children"))
            return

        node: ScenarioNode | None = self.main_gui.scenario_tree_model.get_node(selected_index)

        if node is None:
            warning_msg(self.tr("Invalid scenario selected"), self.tr("Merge Children"))
            return

        child_count: int = node.child_count()
        if child_count == 0:
            self.main_gui.show_warning_toast(f"Scenario '{node.circuit.name}' has no child scenarios")
            return

        ok: bool = yes_no_question(
            self.tr(
                "Merge {child_count} child scenario(s) into '{scenario_name}'?\n\n"
                "This will remove the direct child scenarios after their changes are applied."
            ).format(child_count=child_count, scenario_name=node.circuit.name),
            self.tr("Merge Children")
        )

        if not ok:
            return

        success: bool = self.main_gui.scenario_tree_model.merge_children_into_parent(selected_index)

        if not success:
            warning_msg(self.tr("Failed to merge child scenarios"), self.tr("Merge Children"))
            return

        merged_circuit: MultiCircuit = self.main_gui.multiverse.current_model

        # The merge target becomes the active scenario after the children disappear.
        self.ui.activeScenarioLabel.setText(f"Current: {merged_circuit.name}")
        self.reload_diagrams_for_active_scenario()
        self.main_gui.update_date_dependent_combos()
        self.main_gui.database_tab.update_time_series_scenario_combo_box()
        self.main_gui.database_tab.view_objects_data()
        self.main_gui.update_available_results()
        parent_index = self.main_gui.scenario_tree_model.index_for_node(self.main_gui.multiverse.current_node)
        if parent_index.isValid():
            self.ui.multiverseTreeView.expand(parent_index)
            self.ui.multiverseTreeView.setCurrentIndex(parent_index)
            self.ui.multiverseTreeView.selectionModel().select(
                parent_index,
                QItemSelectionModel.SelectionFlag.ClearAndSelect
                | QItemSelectionModel.SelectionFlag.Rows,
            )
            self.ui.multiverseTreeView.scrollTo(parent_index)

        self.main_gui.show_info_toast(f"Merged {child_count} child scenario(s) into '{node.circuit.name}'")

    def reload_diagrams_for_active_scenario(self) -> None:
        """
        Rebuild the diagram widgets from the currently active scenario circuit.

        This intentionally avoids assigning through ``self.circuit`` because that setter
        rebuilds the whole MultiVerse.
        """
        self.remove_all_diagrams()

        if self.main_gui.circuit.has_diagrams():
            self.create_circuit_stored_diagrams()
        else:
            pass

    def rename_scenario(self) -> None:
        """
        Rename the selected scenario node.
        Opens the tree view's inline editor for the selected item.
        """
        selected_index: QModelIndex | None = self.get_selected_scn_idx()

        if selected_index is None or not selected_index.isValid():
            warning_msg(self.tr("Please select a scenario to rename"), self.tr("Rename Scenario"))
            return

        # Use the tree view's built-in editing capability
        self.ui.multiverseTreeView.edit(selected_index)

    def commit_scenario(self) -> None:
        """
        Commit the currently active scenario node, persisting its edits into the stored
        node representation.
        """
        selected_index: QModelIndex | None = self.get_selected_scn_idx()

        if selected_index is None or not selected_index.isValid():
            warning_msg(self.tr("Please select a scenario to commit"), self.tr("Commit Scenario"))
            return

        node: ScenarioNode | None = self.main_gui.scenario_tree_model.get_node(selected_index)

        if node is None:
            warning_msg(self.tr("Invalid scenario selected"), self.tr("Commit Scenario"))
            return

        if node is not self.main_gui.multiverse.current_node:
            warning_msg(self.tr("Only the current scenario can be committed. Activate it first."), self.tr("Commit Scenario"))
            return

        self.main_gui.multiverse.commit_current()
        self.main_gui.scenario_tree_model.refresh_data()
        self.main_gui.show_info_toast(f"Scenario '{node.circuit.name}' committed")

    def set_as_current_scenario(self) -> None:
        """
        Set the selected scenario as the current working scenario.
        Commits any unsaved edits on the current scenario first, then activates the selected one.
        """
        selected_index: QModelIndex | None = self.get_selected_scn_idx()

        if selected_index is None or not selected_index.isValid():
            warning_msg(self.tr("Please select a scenario to set as current"), self.tr("Set Current Scenario"))
            return

        node: ScenarioNode | None = self.main_gui.scenario_tree_model.get_node(selected_index)

        if node is None:
            warning_msg(self.tr("Invalid scenario selected"), self.tr("Set Current Scenario"))
            return

        if node is self.main_gui.multiverse.current_node:
            self.main_gui.show_warning_toast(f"'{node.circuit.name}' is already the active scenario")
            return

        if self.main_gui.session.is_anything_running() or self.main_gui.any_thread_running():
            self.main_gui.show_warning_toast(self.tr("Wait until the running operations finish before changing scenario."))
            return
        else:
            pass

        circuit: MultiCircuit = self.main_gui.multiverse.activate_scenario(node.node_id)
        self.main_gui.invalidate_compiled_arrays()

        # set the session drivers
        self.main_gui.session.drivers = node.drivers

        # Refresh counts: commit_current() may have updated the previous node's delta
        self.main_gui.scenario_tree_model.refresh_data()

        # Update the UI label
        self.ui.activeScenarioLabel.setText(f"Current: {circuit.name}")

        self.reload_diagrams_for_active_scenario()

        # Update other UI elements that depend on the circuit
        self.main_gui.update_date_dependent_combos()
        self.main_gui.database_tab.update_time_series_scenario_combo_box()
        self.main_gui.database_tab.view_objects_data()
        self.main_gui.update_available_results()

        self.main_gui.show_info_toast(f"Current scenario set to '{circuit.name}'")
