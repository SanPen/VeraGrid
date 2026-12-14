# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import List, Optional, Set, TYPE_CHECKING
import numpy as np
import networkx as nx
from PySide6 import QtWidgets, QtCore, QtGui

from VeraGrid.Gui.Diagrams.MapWidget.Branches.map_line_container import MapLineContainer
from VeraGrid.Gui.Diagrams.MapWidget.Substation.substation_graphic_item import SubstationGraphicItem
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget
from VeraGridEngine.Utils.GeographicalMethods.haversine_distance import haversine_distance
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
import VeraGridEngine.Devices as dev
from VeraGrid.Gui.ProceduralGrid.procedural_grid_ui import Ui_Dialog
from VeraGrid.Gui.gui_functions import ComboModel, get_list_model
from VeraGridEngine.enumerations import ProceduralGridMethods
from VeraGridEngine.Topology.Procedural.procedural_grid_engine import (ProceduralGridComputationEngine,
                                                                      ProceduralGridAlternative,
                                                                      attach_alternative,
                                                                      detach_alternative,
                                                                      procedural_branch_capex)
from VeraGridEngine.basic_structures import Logger
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import make_diagram_from_buses, SchematicWidget
from VeraGrid.Gui.ProceduralGrid.voltage_warning import VoltageWarningDialog
from VeraGrid.Gui.dialog_lifecycle import exec_dialog_safely, is_dialog_available
from VeraGrid.Gui.general_dialogues import LogsDialogue, CheckListDialogue

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
    from VeraGridEngine.Devices.types import ALL_DEV_TYPES
    from VeraGridEngine.Devices.multi_circuit import MultiCircuit


class ProceduralGridWindow(QtWidgets.QDialog):
    """
    SystemScaler GUI
    """

    def __init__(self, app: VeraGridMainGUI, parent=None):
        """

        :param parent:
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui = Ui_Dialog()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('Procedural grid expansion'))
        self.app = app

        # Setup combobox
        methods_mdl = ComboModel(
            enum_values=[ProceduralGridMethods.SteinerAlone,
                         ProceduralGridMethods.SteinerAndOptimization,
                         ProceduralGridMethods.CatalogueOptimizationOnly,
                         ProceduralGridMethods.Pareto],
            translate=self.tr
        )
        self.ui.methodComboBox.setModel(methods_mdl)
        self.ui.methodComboBox.setCurrentIndex(0)

        # setup candidates

        # setup connection substations
        self.connection_substations_graphics_list: List[SubstationGraphicItem] = list()
        self.candidate_list: List[SubstationGraphicItem] = list()
        self.all_substations_graphics_in_diagram_list: List[SubstationGraphicItem] = list()
        for se_idx, se_api_object, se_graphic in app.diagrams_tab.get_current_diagram_substations():

            self.all_substations_graphics_in_diagram_list.append(se_graphic)

            if se_graphic.isSelected():
                self.connection_substations_graphics_list.append(se_graphic)

        self.ui.targetSubstationListView.setModel(get_list_model(
            [se_graphic.api_object for se_graphic in self.connection_substations_graphics_list]
        ))

        # State of the last successful preview. Accept can only run once these are populated.
        self._engine: Optional[ProceduralGridComputationEngine] = None
        self._expanded_grid: Optional[MultiCircuit] = None
        self._method: Optional[ProceduralGridMethods] = None
        self._logger: Optional[Logger] = None

        # Pareto method state: the generated alternatives, the alternative indices behind each plotted
        # scatter series, and the alternative / schematic currently displayed in the main window
        self._alternatives: List[ProceduralGridAlternative] = list()
        self._series_alternatives: List[List[int]] = list()
        self._shown_alternative: Optional[ProceduralGridAlternative] = None
        self._shown_diagram_widget: Optional[SchematicWidget] = None
        self._pareto_accepted: bool = False

        # Accept stays disabled until the user has previewed a result
        self.ui.acceptButton.setEnabled(False)

        # Clicking a point of the Pareto plot displays that alternative
        self.ui.plotWidget.point_clicked.connect(self._on_point_clicked)

        # Button click
        self.ui.previewButton.clicked.connect(self.preview)
        self.ui.acceptButton.clicked.connect(self.accept_result)
        self.ui.computeCandidatesButton.clicked.connect(self.compute_candidates)

        # Any change to the inputs invalidates the previously previewed result so the user
        # cannot accept a graph that no longer matches the parameters on screen, and also
        # reconfigures which inputs / buttons are enabled to match the new method.
        self.ui.methodComboBox.currentIndexChanged.connect(self._on_method_changed)

        # Initialise the enable/disable state of the inputs and buttons so it matches the
        # method currently shown in the combo box at construction time.
        self._on_method_changed()

    def done(self, result: int) -> None:
        """
        Release plot resources before the modal dialog closes.

        :param result: Qt dialog result code.
        :return: None.
        """
        # A Pareto alternative that was only being explored (not accepted) is removed so the grid is
        # left as it was before opening the dialog
        if not self._pareto_accepted:
            self._hide_shown_alternative()
        else:
            pass
        self.ui.plotWidget.dispose()
        QtWidgets.QDialog.done(self, result)

    def _invalidate_preview(self) -> None:
        """
        Discard the previously computed preview state and disable Accept until the
        user previews again. Called whenever an input that feeds the engine changes.
        """
        self._engine = None
        self._expanded_grid = None
        self._method = None
        self._logger = None
        self.ui.acceptButton.setEnabled(False)

        # Pareto: remove the displayed alternative from the grid / diagrams and forget the set
        self._hide_shown_alternative()
        self._alternatives = list()
        self._series_alternatives = list()

    def _on_method_changed(self) -> None:
        """
        Reconfigure the dialog when the user picks a different method in the combo.

        Two behaviours are needed:

        * For the Steiner methods we keep the existing Preview/Accept flow: the user
          edits target/candidate inputs, clicks Preview to compute and draw a result,
          then clicks Accept to apply it. Accept stays disabled until a successful
          Preview has populated the engine state.
        * For the catalogue-only method there is no preview to draw because the
          optimization runs asynchronously through the application session, and the
          target/candidate widgets do not feed into it (the branches come from the
          active schematic selection). Preview is therefore disabled and Accept is
          enabled directly so the user can launch the optimization in one click.

        :return: ``None``.
        """
        # Always discard any previously previewed state: switching method invalidates it.
        self._invalidate_preview()

        # Resolve the method currently selected in the combo box
        method: ProceduralGridMethods = self.ui.methodComboBox.currentData()

        # The Pareto method generates a set of alternatives instead of previewing a single grid
        if method == ProceduralGridMethods.Pareto:
            self.ui.previewButton.setText(self.tr("Generate"))
        else:
            self.ui.previewButton.setText(self.tr("Preview"))

        if method == ProceduralGridMethods.CatalogueOptimizationOnly:
            # The catalogue optimization does not use target/candidate substations and does not
            # produce a synchronous preview, so grey out the unused inputs to make that obvious
            # and let the user click Accept straight away.
            self.ui.previewButton.setEnabled(False)
            self.ui.previewButton.setToolTip("Not applicable for catalogue optimization")
            self.ui.targetSubstationListView.setEnabled(False)
            self.ui.candidateSubstationListView.setEnabled(False)
            self.ui.topClosestSpinBox.setEnabled(False)
            self.ui.computeCandidatesButton.setEnabled(False)
            self.ui.acceptButton.setEnabled(True)
        else:
            # Steiner methods: restore the standard Preview-then-Accept flow with all inputs
            # available. Accept remains disabled until a Preview succeeds (handled above by
            # _invalidate_preview).
            self.ui.previewButton.setEnabled(True)
            self.ui.previewButton.setToolTip("Preview")
            self.ui.targetSubstationListView.setEnabled(True)
            self.ui.candidateSubstationListView.setEnabled(True)
            self.ui.topClosestSpinBox.setEnabled(True)
            self.ui.computeCandidatesButton.setEnabled(True)
        return None

    def compute_candidates(self):
        """

        :return:
        """
        n_number = len(self.connection_substations_graphics_list)
        mc_number = len(self.all_substations_graphics_in_diagram_list)
        top_n = self.ui.topClosestSpinBox.value()

        distances = np.zeros((mc_number, n_number))

        for j, se_graphic_target in enumerate(self.connection_substations_graphics_list):
            for i, se_graphic_candidate in enumerate(self.all_substations_graphics_in_diagram_list):
                distances[i, j] = haversine_distance(
                    lat1=se_graphic_candidate.lat,
                    lon1=se_graphic_candidate.lon,
                    lat2=se_graphic_target.lat,
                    lon2=se_graphic_target.lon
                )

        if distances.shape[0] > 0:

            distances2 = np.min(distances, axis=1)
            sorted_indices = np.argsort(distances2, axis=0, kind="stable")

            self.candidate_list.clear()
            for i in sorted_indices:
                if len(self.candidate_list) >= top_n:
                    break
                candidate = self.all_substations_graphics_in_diagram_list[i]
                if candidate not in self.connection_substations_graphics_list:
                    self.candidate_list.append(candidate)

            # display the candidates list
            self.ui.candidateSubstationListView.setModel(get_list_model(
                [se_graphic.api_object for se_graphic in self.candidate_list]
            ))

        # Recomputed candidates change the engine inputs, so invalidate any prior preview
        self._invalidate_preview()

    def _check_substation_voltages(self, substations):
        """
        Returns offenders and valid voltages.
        Offenders are (substation_name, voltage) pairs for any bus
        whose Vnom does not appear on any branch in the existing grid.
        """
        known_voltages = set()
        for branch in self.app.circuit.get_branches(add_vsc=True, add_hvdc=True, add_switch=True):
            if branch.bus_from is not None:
                known_voltages.add(branch.bus_from.Vnom)
            else:
                pass
            if branch.bus_to is not None:
                known_voltages.add(branch.bus_to.Vnom)
            else:
                pass

        offenders = []
        for sg in substations:
            for bus in self.app.circuit.get_substation_buses(sg):
                if bus.Vnom not in known_voltages:
                    offenders.append((sg.name, bus.Vnom))

        return offenders, sorted(known_voltages)

    def preview(self) -> None:
        """
        Validate inputs, run the expansion engine and draw the resulting topology
        on the embedded plot. Stores the engine result on the instance so that
        :meth:`accept_result` can apply it without recomputing.

        :return: ``None``.
        """
        # 1. Get the chosen method
        method: ProceduralGridMethods = self.ui.methodComboBox.currentData()

        # 2. Extract the raw API objects from the graphic items
        target_objects = [se.api_object for se in self.connection_substations_graphics_list]
        candidate_objects = [se.api_object for se in self.candidate_list]

        # 3. Validate that all substation voltages exist in the grid
        offenders, valid_voltages = self._check_substation_voltages(target_objects + candidate_objects)
        if offenders:
            dlg = VoltageWarningDialog(offenders=offenders, valid_voltages=valid_voltages, parent=self)
            dlg.setModal(True)
            exec_dialog_safely(dialog=dlg)
            # Voltage mismatch: do not enable Accept; user must fix inputs first
            self._invalidate_preview()
            return None
        else:
            pass

        # The Pareto method has its own flow: generate the set and let the user pick a point
        if method == ProceduralGridMethods.Pareto:
            self._generate_pareto(target_objects=target_objects, candidate_objects=candidate_objects)
            return None
        else:
            pass

        # 4. Instantiate the engine and run the selected method
        logger = Logger()
        engine = ProceduralGridComputationEngine(
            grid=self.app.circuit,
            method=method,
            targets=target_objects,
            candidates=candidate_objects,
            logger=logger
        )

        # The Steiner + NSGA-3 catalogue path can take many seconds; show a busy cursor
        # while the engine runs so the user has visible feedback that the dialog is working.
        QtGui.QGuiApplication.setOverrideCursor(QtGui.QCursor(QtCore.Qt.CursorShape.WaitCursor))
        try:
            if method == ProceduralGridMethods.SteinerAlone:
                expanded_grid = engine.run_steiner_alone()

            elif method == ProceduralGridMethods.SteinerAndOptimization:
                # Reuse the same widgets the standalone catalogue feature uses so users get a
                # single, consistent place to control pf options and the evaluation budget.
                pf_options = self.app.get_selected_power_flow_options()
                _, _, max_eval_per_var, _ = self.app.settings_window.get_investments_params()
                expanded_grid = engine.run_steiner_tree_and_optimization(
                    pf_options=pf_options,
                    max_eval_per_var=max_eval_per_var,
                )

            else:
                raise NotImplementedError(f"Method {method} not implemented")
        finally:
            # Always restore the cursor, even if the engine raises.
            QtGui.QGuiApplication.restoreOverrideCursor()

        # 5. Persist the computed state so that Accept can apply it without recomputing,
        # then draw the topology on the embedded plot and enable Accept
        self._engine = engine
        self._expanded_grid = expanded_grid
        self._method = method
        self._logger = logger

        self._update_summary(engine=engine)
        self._draw_graph(engine=engine)
        self.ui.acceptButton.setEnabled(True)
        return None

    def accept_result(self) -> None:
        """
        Apply the previously previewed result to the application. Does nothing if
        no successful preview is currently held on the instance (Accept should be
        disabled in that case, but we guard against accidental double-clicks).

        For the ``CatalogueOptimizationOnly`` method there is no synchronous preview:
        we close the dialog and delegate straight to the existing application handler
        which launches the optimization through the session and reports its own
        warnings / progress.

        :return: ``None``.
        """
        # Branch on method: the catalogue-only method does not go through the engine
        # preview path; it reuses the application's catalogue optimization handler.
        method: ProceduralGridMethods = self.ui.methodComboBox.currentData()
        if method == ProceduralGridMethods.CatalogueOptimizationOnly:
            # Close first so that any warning popup raised by the handler (no selection,
            # no schematic, already running, etc.) appears cleanly over the main window.
            self.close()
            self.app.catalogue_element_optimization()
            return None
        elif method == ProceduralGridMethods.Pareto:
            self._accept_pareto()
            return None
        else:
            pass

        if self._engine is None or self._expanded_grid is None or self._method is None or self._logger is None:
            return None
        else:
            pass

        self._apply_to_app(engine=self._engine,
                           expanded_grid=self._expanded_grid,
                           method=self._method,
                           logger=self._logger)
        return None

    def _update_summary(self, engine: ProceduralGridComputationEngine) -> None:
        """
        Update the summary label above the plot with the count of new buses,
        lines and transformers that the previewed expansion would create.

        :param engine: The engine whose result is being summarised.
        """
        n_new_buses: int = len(engine.get_new_buses())
        n_new_lines: int = len(engine.get_new_lines())
        n_new_transformers: int = len(engine.get_new_transformers())
        self.ui.summaryLabel.setText(
            f'{n_new_buses} new bus(es), {n_new_lines} new line(s) and '
            f'{n_new_transformers} new transformer(s) will be added to the grid.'
        )

    def _draw_graph(self, engine: ProceduralGridComputationEngine) -> None:
        """
        Build a NetworkX graph from the engine result and render it on the
        Qt Graphs view. Existing buses (targets and candidates) are
        drawn in light blue; newly created buses are drawn in light green.

        :param engine: The engine whose buses and lines are used to build the graph.
        """
        all_buses: List[dev.Bus] = engine.get_buses()
        new_buses: List[dev.Bus] = engine.get_new_buses()
        new_lines: List[dev.Line] = engine.get_new_lines()
        new_transformers: List[dev.Transformer2W] = engine.get_new_transformers()

        # Build a set of new-bus names for O(1) membership checks
        new_bus_names: Set[str] = set()
        for bus in new_buses:
            new_bus_names.add(bus.name)

        G: nx.Graph = nx.Graph()
        pos: dict = dict()
        existing_node_names: List[str] = list()
        new_node_names: List[str] = list()

        # Add all buses as nodes, recording which colour group they belong to
        for bus in all_buses:
            G.add_node(bus.name)
            pos[bus.name] = (bus.longitude, bus.latitude)
            if bus.name in new_bus_names:
                new_node_names.append(bus.name)
            else:
                existing_node_names.append(bus.name)

        # Add new lines as edges
        for line in new_lines:
            G.add_edge(line.bus_from.name, line.bus_to.name)

        # Add new transformers as edges
        for transformer in new_transformers:
            G.add_edge(transformer.bus_from.name, transformer.bus_to.name)

        # Preserve renderer-owned series when the preview topology keeps its series count.
        series_data: List[tuple[np.ndarray, np.ndarray, str | None]] = list()
        edge: tuple[str, str]
        for edge in G.edges:
            edge_x: np.ndarray = np.asarray([pos[edge[0]][0], pos[edge[1]][0]], dtype=float)
            edge_y: np.ndarray = np.asarray([pos[edge[0]][1], pos[edge[1]][1]], dtype=float)
            series_data.append((edge_x, edge_y, "#8b9dad"))

        existing_x: np.ndarray = np.asarray([pos[node][0] for node in existing_node_names], dtype=float)
        existing_y: np.ndarray = np.asarray([pos[node][1] for node in existing_node_names], dtype=float)
        new_x: np.ndarray = np.asarray([pos[node][0] for node in new_node_names], dtype=float)
        new_y: np.ndarray = np.asarray([pos[node][1] for node in new_node_names], dtype=float)
        series_data.append((existing_x, existing_y, "#8ac6e8"))
        series_data.append((new_x, new_y, "#69c681"))
        updated: bool = self.ui.plotWidget.replace_xy_series_data(series_data=series_data)
        if not updated:
            self.ui.plotWidget.clear()
            edge_index: int
            for edge_index in range(len(G.edges)):
                edge_data: tuple[np.ndarray, np.ndarray, str | None] = series_data[edge_index]
                self.ui.plotWidget.add_line_series(name="",
                                                   x_values=edge_data[0],
                                                   y_values=edge_data[1],
                                                   color=edge_data[2])
            self.ui.plotWidget.add_scatter_series(name=self.tr("Existing buses"),
                                                  x_values=existing_x,
                                                  y_values=existing_y,
                                                  color="#8ac6e8")
            self.ui.plotWidget.add_scatter_series(name=self.tr("New buses"),
                                                  x_values=new_x,
                                                  y_values=new_y,
                                                  color="#69c681")
        else:
            pass
        self.ui.plotWidget.setTitle(self.tr("Procedural grid preview"))
        self.ui.plotWidget.set_axis_titles(self.tr("Longitude"), self.tr("Latitude"))

        self.ui.plotWidget.redraw()

    def _apply_to_app(self,
                      engine: ProceduralGridComputationEngine,
                      expanded_grid,
                      method: ProceduralGridMethods,
                      logger: Logger) -> None:
        """
        Apply the confirmed expansion result to the running application: create
        substations for new buses, update all open map widgets, build the schematic
        diagram, display the logger, and prompt for investment group assignment.

        :param engine: The engine whose results are being applied.
        :param expanded_grid: The expanded MultiCircuit returned by the engine.
        :param method: The method that was used (used for diagram naming).
        :param logger: The logger accumulating messages during the run.
        """
        # Create substations for new buses so map lines can reference them
        for bus in engine.get_new_buses():
            if bus.substation is None:
                substation = dev.Substation(
                    name=bus.name,
                    latitude=bus.latitude,
                    longitude=bus.longitude,
                )
                bus.substation = substation
                self.app.circuit.add_substation(substation)
            else:
                pass

        # Draw new elements on all open map widgets
        for map_widget in self.app.diagrams_tab.diagram_widgets_list:
            if isinstance(map_widget, GridMapWidget):
                for bus in engine.get_new_buses():
                    if bus.substation is not None and map_widget.graphics_manager.query(elm=bus.substation) is None:
                        map_widget.add_api_substation(api_object=bus.substation,
                                                      lat=bus.latitude,
                                                      lon=bus.longitude)
                    else:
                        pass
                for line in engine.get_new_lines():
                    if map_widget.graphics_manager.query(elm=line) is None:
                        map_widget.diagram.set_point(device=line, location=MapLocation())
                        map_widget.add_api_line(api_object=line)
                    else:
                        pass
            else:
                pass

        # Map geographic coordinates to schematic canvas coordinates
        _SCALE: float = 1000.0
        for bus in expanded_grid.buses:
            bus.x = bus.longitude * _SCALE
            bus.y = -bus.latitude * _SCALE

        # Create the schematic diagram from the expanded grid
        expanded_grid_schematic = make_diagram_from_buses(circuit=expanded_grid,
                                                          buses=engine.get_buses(),
                                                          name=f'Diagram {method.value}')

        # Create the schematic widget and add it to the main GUI
        diagram_widget = SchematicWidget(
            gui=self.app,
            diagram=expanded_grid_schematic,
            default_bus_voltage=self.app.diagrams_tab.get_default_voltage(),
            time_index=self.app.get_diagram_slider_index()
        )

        self.app.diagrams_tab.add_diagram_widget_and_diagram(diagram_widget=diagram_widget,
                                                diagram=expanded_grid_schematic)
        self.app.diagrams_tab.set_diagrams_list_view()

        # Show logger if there are any entries
        if logger.has_logs():
            logs_dlg = LogsDialogue(self.tr('Procedural grid expansion log'), logger, parent=self)
            exec_dialog_safely(dialog=logs_dlg)
        else:
            pass

        # Ask whether to assign generated objects to an investment group
        new_devices: List[ALL_DEV_TYPES] = (engine.get_new_buses()
                                                 + engine.get_new_lines()
                                                 + engine.get_new_transformers())
        self._ask_investment_group(new_devices=new_devices, capex_values=[0.0] * len(new_devices))

        # Exit
        self.close()

    def _ask_investment_group(self, new_devices: List[ALL_DEV_TYPES], capex_values: List[float]) -> None:
        """
        Ask the user whether to register the generated devices as an investment group.

        :param new_devices: devices created by the expansion.
        :param capex_values: CAPEX of each device (same order as new_devices).
        """
        group_name: str = "Investment " + str(len(self.app.circuit.investments_groups))
        names: List[str] = [d.type_name + ": " + d.name for d in new_devices]
        inv_dlg: CheckListDialogue = CheckListDialogue(objects_list=names,
                                                       title="Add investment",
                                                       ask_for_group_name=True,
                                                       group_label="Investment name",
                                                       group_text=group_name)
        inv_dlg.setModal(True)
        exec_dialog_safely(dialog=inv_dlg)

        if inv_dlg.is_accepted:
            group: dev.InvestmentsGroup = dev.InvestmentsGroup(
                idtag=None,
                name=inv_dlg.get_group_text(),
                category="single" if len(new_devices) == 1 else "multiple"
            )
            self.app.circuit.add_investments_group(group)

            for i in inv_dlg.selected_indices:
                d: ALL_DEV_TYPES = new_devices[i]
                self.app.circuit.add_investment(dev.Investment(device=d,
                                                               code=d.code,
                                                               name=d.type_name + ": " + d.name,
                                                               CAPEX=capex_values[i],
                                                               group=group))
        else:
            pass

    def _generate_pareto(self,
                         target_objects: List[dev.Substation],
                         candidate_objects: List[dev.Substation]) -> None:
        """
        Run the Pareto method: generate the topology alternatives, evaluate them and plot the
        CAPEX vs losses Pareto set. Nothing is added to the grid until the user clicks a point.

        :param target_objects: substations to connect.
        :param candidate_objects: existing substations they may connect to (nearest first).
        """
        # Remove any previously displayed alternative so the new run starts from the original grid
        self._invalidate_preview()

        logger: Logger = Logger()
        engine: ProceduralGridComputationEngine = ProceduralGridComputationEngine(
            grid=self.app.circuit,
            method=ProceduralGridMethods.Pareto,
            targets=target_objects,
            candidates=candidate_objects,
            logger=logger
        )
        pf_options = self.app.get_selected_power_flow_options()

        # The generation runs one Steiner tree and one power flow per alternative: show a busy cursor
        QtGui.QGuiApplication.setOverrideCursor(QtGui.QCursor(QtCore.Qt.CursorShape.WaitCursor))
        try:
            alternatives: List[ProceduralGridAlternative] = engine.run_pareto(pf_options=pf_options, n_seeds=2)
        finally:
            QtGui.QGuiApplication.restoreOverrideCursor()

        self._engine = engine
        self._method = ProceduralGridMethods.Pareto
        self._logger = logger
        self._alternatives = alternatives

        self._draw_pareto()

        n_pareto: int = 0
        for alternative in alternatives:
            if alternative.get_is_pareto():
                n_pareto += 1
            else:
                pass

        if len(alternatives) > 0:
            self.ui.summaryLabel.setText(self.tr(
                f'{len(alternatives)} alternative(s), {n_pareto} on the Pareto front. '
                f'Click a point to show it on the map and in the Diagrams panel.'
            ))
        else:
            self.ui.summaryLabel.setText(self.tr('No alternative could be generated.'))
            if logger.has_logs():
                logs_dlg = LogsDialogue(self.tr('Procedural grid expansion log'), logger, parent=self)
                exec_dialog_safely(dialog=logs_dlg)
            else:
                pass

    @staticmethod
    def _alternative_tooltip(alternative: ProceduralGridAlternative) -> str:
        """
        Text shown when hovering an alternative in the Pareto plot.

        :param alternative: ProceduralGridAlternative
        :return: tooltip text
        """
        return (f"Alternative {alternative.get_index()}\n"
                f"CAPEX: {alternative.get_capex() / 1e6:.1f} M€\n"
                f"Losses: {alternative.get_losses_mw():.1f} MW\n"
                f"Max loading: {alternative.get_max_loading() * 100.0:.1f} %\n"
                f"New lines: {len(alternative.get_new_lines())} ({alternative.get_length_km():.1f} km)\n"
                f"Candidates connected: {alternative.get_n_candidates()}")

    def _draw_pareto(self) -> None:
        """
        Plot the alternatives as CAPEX (M€) vs losses (MW): Pareto front members in colour and
        dominated alternatives in grey. The alternative indices behind each series are stored so a
        clicked (series, point) can be mapped back to its alternative.
        """
        pareto_idx: List[int] = list()
        dominated_idx: List[int] = list()
        for i, alternative in enumerate(self._alternatives):
            # only finite objectives can be drawn (the chart drops non-finite points, which would
            # break the point -> alternative mapping)
            if np.isfinite(alternative.get_capex()) and np.isfinite(alternative.get_losses_mw()):
                if alternative.get_is_pareto():
                    pareto_idx.append(i)
                else:
                    dominated_idx.append(i)
            else:
                pass

        self.ui.plotWidget.clear()
        self._series_alternatives = list()
        groups: List[tuple[str, str, List[int]]] = [(self.tr("Dominated"), "#a8a8a8", dominated_idx),
                                                    (self.tr("Pareto front"), "#e8743b", pareto_idx)]
        for name, color, idx_list in groups:
            if len(idx_list) > 0:
                x: np.ndarray = np.array([self._alternatives[i].get_capex() / 1e6 for i in idx_list], dtype=float)
                y: np.ndarray = np.array([self._alternatives[i].get_losses_mw() for i in idx_list], dtype=float)
                tooltips: List[str] = [self._alternative_tooltip(self._alternatives[i]) for i in idx_list]
                self.ui.plotWidget.add_scatter_series(name=name,
                                                      x_values=x,
                                                      y_values=y,
                                                      color=color,
                                                      point_tooltips=tooltips)
                # the series index in the chart is the position in this list
                self._series_alternatives.append(idx_list)
            else:
                pass

        self.ui.plotWidget.setTitle(self.tr("Pareto set"))
        self.ui.plotWidget.set_axis_titles(self.tr("CAPEX (M€)"), self.tr("Losses (MW)"))
        self.ui.plotWidget.redraw()

    def _on_point_clicked(self, series_index: int, point_index: int) -> None:
        """
        Display the alternative behind a clicked point of the Pareto plot.

        :param series_index: index of the clicked scatter series.
        :param point_index: index of the clicked point within the series.
        """
        if 0 <= series_index < len(self._series_alternatives):
            idx_list: List[int] = self._series_alternatives[series_index]
            if 0 <= point_index < len(idx_list):
                self._show_alternative(alternative=self._alternatives[idx_list[point_index]])
            else:
                pass
        else:
            pass

    def _show_alternative(self, alternative: ProceduralGridAlternative) -> None:
        """
        Replace the displayed alternative: add the new one to the grid, draw it on the open maps and
        show its schematic in the main window Diagrams panel.

        :param alternative: alternative to display.
        """
        self._hide_shown_alternative()

        # The new buses need a substation to be drawn on the map; create them once per alternative
        if len(alternative.get_substations()) == 0 and len(alternative.get_new_buses()) > 0:
            substations: List[dev.Substation] = list()
            for bus in alternative.get_new_buses():
                substation = dev.Substation(name=bus.name, latitude=bus.latitude, longitude=bus.longitude)
                bus.substation = substation
                substations.append(substation)
            alternative.set_substations(substations)
        else:
            pass

        attach_alternative(grid=self.app.circuit, alternative=alternative)
        self._shown_alternative = alternative
        self._draw_alternative_on_maps(alternative=alternative)
        self._show_alternative_schematic(alternative=alternative)

        self.ui.summaryLabel.setText(self.tr(
            f'Showing alternative {alternative.get_index()}: '
            f'CAPEX {alternative.get_capex() / 1e6:.1f} M€, losses {alternative.get_losses_mw():.1f} MW, '
            f'{len(alternative.get_new_lines())} new line(s). Accept to keep it.'
        ))
        self.ui.acceptButton.setEnabled(True)

    def _draw_alternative_on_maps(self, alternative: ProceduralGridAlternative) -> None:
        """
        Draw the substations and lines of an alternative on every open map.

        :param alternative: alternative being displayed.
        """
        for map_widget in self.app.diagrams_tab.diagram_widgets_list:
            if isinstance(map_widget, GridMapWidget):
                for substation in alternative.get_substations():
                    if map_widget.graphics_manager.query(elm=substation) is None:
                        map_widget.add_api_substation(api_object=substation,
                                                      lat=substation.latitude,
                                                      lon=substation.longitude)
                    else:
                        pass
                for line in alternative.get_new_lines():
                    if map_widget.graphics_manager.query(elm=line) is None:
                        map_widget.diagram.set_point(device=line, location=MapLocation())
                        map_widget.add_api_line(api_object=line)
                    else:
                        pass
            else:
                pass

    def _remove_alternative_from_maps(self, alternative: ProceduralGridAlternative) -> None:
        """
        Remove the graphics of an alternative from every open map (the devices are not deleted).

        :param alternative: alternative being hidden.
        """
        for map_widget in self.app.diagrams_tab.diagram_widgets_list:
            if isinstance(map_widget, GridMapWidget):
                # lines first, since they are attached to the substations graphics
                for line in alternative.get_new_lines():
                    graphic = map_widget.graphics_manager.query(elm=line)
                    if isinstance(graphic, MapLineContainer):
                        map_widget.remove_element(device=line, graphic_object=graphic, delete_from_db=False)
                    else:
                        pass
                for substation in alternative.get_substations():
                    graphic = map_widget.graphics_manager.query(elm=substation)
                    if isinstance(graphic, SubstationGraphicItem):
                        map_widget.remove_element(device=substation, graphic_object=graphic, delete_from_db=False)
                    else:
                        pass
            else:
                pass

    def _show_alternative_schematic(self, alternative: ProceduralGridAlternative) -> None:
        """
        Build the schematic of an alternative and add it to the main window Diagrams panel
        (without switching the displayed diagram).

        :param alternative: alternative being displayed.
        """
        # The schematic generator places the buses at (bus.x, bus.y). Use the geographic layout
        # (same scaling as the other procedural methods) only while the diagram is built, and restore
        # the original coordinates afterwards so the grid data is not modified.
        scale: float = 1000.0
        buses: List[dev.Bus] = list(self.app.circuit.buses)
        original_x: np.ndarray = np.array([bus.x for bus in buses], dtype=float)
        original_y: np.ndarray = np.array([bus.y for bus in buses], dtype=float)
        for bus in buses:
            bus.x = bus.longitude * scale
            bus.y = -bus.latitude * scale
        try:
            diagram = make_diagram_from_buses(circuit=self.app.circuit,
                                              buses=alternative.get_buses(),
                                              name=f'Procedural Pareto alternative {alternative.get_index()}')
        finally:
            for i, bus in enumerate(buses):
                bus.x = float(original_x[i])
                bus.y = float(original_y[i])

        diagram_widget = SchematicWidget(
            gui=self.app,
            diagram=diagram,
            default_bus_voltage=self.app.diagrams_tab.get_default_voltage(),
            time_index=self.app.get_diagram_slider_index()
        )
        # only register it in the Diagrams panel: the current view (usually the map) stays on screen,
        # so the user can keep clicking Pareto points and compare them on the map. Rebuilding the
        # Diagrams list clears its selection, so the displayed diagram is selected again afterwards
        # (the rest of the GUI reads the active diagram from that selection).
        displayed_widget = self.app.diagrams_tab.get_selected_diagram_widget()
        self.app.diagrams_tab.add_diagram_widget_and_diagram(diagram_widget=diagram_widget, diagram=diagram)
        self.app.diagrams_tab.set_diagrams_list_view()
        if displayed_widget is not None:
            self.app.diagrams_tab.set_diagram_widget(widget=displayed_widget)
        else:
            pass
        self._shown_diagram_widget = diagram_widget

    def _hide_shown_alternative(self) -> None:
        """
        Remove the displayed alternative from the maps, the grid and the Diagrams panel, leaving the
        grid as it was before it was displayed.
        """
        if self._shown_alternative is not None:
            self._remove_alternative_from_maps(alternative=self._shown_alternative)
            detach_alternative(grid=self.app.circuit, alternative=self._shown_alternative)
            self._shown_alternative = None
        else:
            pass

        if is_dialog_available(self._shown_diagram_widget) and is_dialog_available(self.app.diagrams_tab):
            # Keep the diagram on screen displayed (and selected in the rebuilt Diagrams list). If it
            # was the schematic being removed, fall back to the first map (where the user started).
            displayed_widget = self.app.diagrams_tab.get_selected_diagram_widget()
            if displayed_widget is self._shown_diagram_widget:
                displayed_widget = None
                for widget in self.app.diagrams_tab.diagram_widgets_list:
                    if displayed_widget is None and isinstance(widget, GridMapWidget):
                        displayed_widget = widget
                    else:
                        pass
            else:
                pass
            if self._shown_diagram_widget is not None:
                self.app.diagrams_tab.remove_diagram_widget_and_diagram(diagram_widget=self._shown_diagram_widget)
            else:
                pass
            self._shown_diagram_widget = None
            if displayed_widget is not None and is_dialog_available(displayed_widget):
                self.app.diagrams_tab.set_diagram_widget(widget=displayed_widget)
            else:
                pass
        else:
            self._shown_diagram_widget = None

        self.ui.acceptButton.setEnabled(False)

    def _accept_pareto(self) -> None:
        """
        Keep the displayed Pareto alternative in the grid (with its map graphics and schematic),
        optionally register it as an investment group, and close the dialog.
        """
        if self._shown_alternative is None:
            self.app.show_warning_toast("Click a point of the Pareto set first")
        else:
            alternative: ProceduralGridAlternative = self._shown_alternative
            self._pareto_accepted = True

            if self._logger is not None and self._logger.has_logs():
                logs_dlg = LogsDialogue(self.tr('Procedural grid expansion log'), self._logger, parent=self)
                exec_dialog_safely(dialog=logs_dlg)
            else:
                pass

            # investments carry the branch CAPEX (M€); the new buses have no cost of their own
            new_devices: List[ALL_DEV_TYPES] = list()
            capex_values: List[float] = list()
            for bus in alternative.get_new_buses():
                new_devices.append(bus)
                capex_values.append(0.0)
            for branch_list in (alternative.get_new_lines(), alternative.get_new_transformers()):
                for branch in branch_list:
                    new_devices.append(branch)
                    capex_values.append(procedural_branch_capex(branch=branch) / 1e6)

            self._ask_investment_group(new_devices=new_devices, capex_values=capex_values)
            self.close()
