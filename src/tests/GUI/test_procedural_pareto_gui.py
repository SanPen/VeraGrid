# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import time
from pathlib import Path
from typing import List

import numpy as np
from PySide6 import QtCore, QtWidgets

import VeraGridEngine.Devices as dev
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Gui.ProceduralGrid.procedural_grid import ProceduralGridWindow
from VeraGrid.Gui.dialog_lifecycle import delete_dialog_safely
from VeraGrid.Session.file_handler import FileOpenThread
from VeraGridEngine.enumerations import ProceduralGridMethods, SimulationTypes
from VeraGridEngine.Utils.GeographicalMethods.haversine_distance import haversine_distance


class PromptCloser(QtCore.QObject):
    """
    Close the modal prompts (logs, investment group, message boxes) while keeping the main window
    and the non-modal procedural dialog open.
    """

    def __init__(self, app: QtWidgets.QApplication, protected_widget: QtWidgets.QWidget) -> None:
        """
        :param app: Qt application
        :param protected_widget: main window (never closed)
        """
        QtCore.QObject.__init__(self, protected_widget)
        self._app: QtWidgets.QApplication = app
        self._protected_widget: QtWidgets.QWidget = protected_widget
        self._timer: QtCore.QTimer = QtCore.QTimer(self)
        self._timer.setInterval(25)
        self._timer.timeout.connect(self.close_prompts)

    def start(self) -> None:
        """Start polling."""
        self._timer.start()

    def stop(self) -> None:
        """Stop polling."""
        self._timer.stop()

    def close_prompts(self) -> None:
        """Close every visible modal prompt."""
        for widget in self._app.topLevelWidgets():
            if widget is self._protected_widget or isinstance(widget, ProceduralGridWindow):
                pass
            elif isinstance(widget, QtWidgets.QMessageBox) and widget.isVisible():
                widget.accept()
            elif isinstance(widget, QtWidgets.QDialog) and widget.isVisible():
                widget.reject()
            else:
                pass


GB_GRID: Path = (Path(__file__).resolve().parents[3] / "Grids_and_profiles" / "grids"
                 / "pypsa-eur-great-britain-99-bus.veragrid")


def wait_for_file_open(gui: VeraGridMainGUI, app: QtWidgets.QApplication, timeout_s: float) -> None:
    """
    Process Qt events until the GUI file-open worker has finished.

    :param gui: main GUI
    :param app: Qt application
    :param timeout_s: maximum wait (s)
    """
    deadline_s: float = time.monotonic() + timeout_s
    open_finished: bool = False
    while time.monotonic() < deadline_s and not open_finished:
        app.processEvents()
        open_thread: FileOpenThread | None = gui.open_file_thread_object
        if open_thread is None:
            open_finished = True
        elif open_thread.isRunning():
            time.sleep(0.01)
        elif SimulationTypes.FileOpen in gui.stuff_running_now:
            time.sleep(0.01)
        else:
            open_thread.wait(5000)
            app.processEvents()
            open_finished = True


def get_map_widget(gui: VeraGridMainGUI) -> GridMapWidget:
    """
    :param gui: main GUI
    :return: the first map diagram widget
    """
    found: List[GridMapWidget] = [w for w in gui.diagrams_tab.diagram_widgets_list if isinstance(w, GridMapWidget)]
    assert len(found) > 0
    return found[0]


def add_humber_substations(gui: VeraGridMainGUI, map_widget: GridMapWidget) -> None:
    """
    Add the three demo substations to the grid and the map, and select them on the map.

    :param gui: main GUI
    :param map_widget: map diagram widget
    """
    sites: List[tuple[str, float, float, float, bool]] = [("Creyke Beck", 53.82, -0.43, 1200.0, True),
                                                           ("Killingholme", 53.65, -0.25, 1300.0, True),
                                                           ("Saltend", 53.74, -0.24, 600.0, False)]
    target_substations: List[dev.Substation] = list()
    for name, lat, lon, p, is_gen in sites:
        substation = dev.Substation(name=name, latitude=lat, longitude=lon)
        gui.circuit.add_substation(substation)
        target_substations.append(substation)
        bus = dev.Bus(name=name, Vnom=380.0, substation=substation, latitude=lat, longitude=lon)
        gui.circuit.add_bus(bus)
        if is_gen:
            gui.circuit.add_generator(bus=bus, api_obj=dev.Generator(name=name, P=p, Pmax=p, Snom=p))
        else:
            gui.circuit.add_load(bus=bus, api_obj=dev.Load(name=name, P=p, Q=0.2 * p))
        map_widget.add_api_substation(api_object=substation, lat=lat, lon=lon)

    # The dialog can only choose candidates displayed on the active map. Add
    # the same nearest existing substations used by the engine-level workflow.
    existing_substations: List[dev.Substation] = [
        substation for substation in gui.circuit.substations
        if substation not in target_substations
    ]
    distances: List[float] = list()
    for substation in existing_substations:
        distance: float = min(
            haversine_distance(
                lat1=substation.latitude,
                lon1=substation.longitude,
                lat2=target.latitude,
                lon2=target.longitude,
            )
            for target in target_substations
        )
        distances.append(distance)

    candidate_indices: List[int] = list(np.argsort(np.asarray(distances), kind="stable")[:2])
    for index in candidate_indices:
        candidate: dev.Substation = existing_substations[index]
        if map_widget.graphics_manager.query(elm=candidate) is None:
            map_widget.add_api_substation(
                api_object=candidate,
                lat=candidate.latitude,
                lon=candidate.longitude,
            )
        else:
            pass

    # Finish map updates before making the selection used by the dialog.
    QtWidgets.QApplication.processEvents()
    for substation in target_substations:
        graphic = map_widget.graphics_manager.query(elm=substation)
        assert graphic is not None
        graphic.setSelected(True)


def open_dialog_and_generate(gui: VeraGridMainGUI, app: QtWidgets.QApplication) -> ProceduralGridWindow:
    """
    Open the procedural dialog (with the selected substations), pick Pareto and generate.

    :param gui: main GUI
    :param app: Qt application
    :return: the dialog
    """
    gui.procedural_grid_expansion()
    app.processEvents()
    dialog: ProceduralGridWindow = gui.procedural_grid_window
    assert len(dialog.connection_substations_graphics_list) == 3

    index: int = dialog.ui.methodComboBox.findData(ProceduralGridMethods.Pareto)
    assert index >= 0
    dialog.ui.methodComboBox.setCurrentIndex(index)
    assert dialog.ui.previewButton.text() == "Generate"

    dialog.ui.topClosestSpinBox.setValue(2)
    dialog.compute_candidates()
    dialog.preview()
    app.processEvents()
    assert len(dialog._alternatives) > 0
    return dialog


def procedural_diagrams(gui: VeraGridMainGUI) -> List[SchematicWidget | GridMapWidget]:
    """
    :param gui: main GUI
    :return: the schematic widgets created by the Pareto method
    """
    return [w for w in gui.diagrams_tab.diagram_widgets_list
            if isinstance(w, SchematicWidget) and w.diagram.name.startswith("Procedural Pareto alternative")]


def test_pareto_click_shows_alternative_and_cancel_restores(qt_app: QtWidgets.QApplication) -> None:
    """
    Generate the Pareto set on the GB grid, click points (grid, map and Diagrams panel follow the
    click), cancel (everything restored), then generate again and accept (alternative kept).

    :param qt_app: shared Qt application
    """
    gui: VeraGridMainGUI = VeraGridMainGUI()
    gui.show()
    qt_app.processEvents()
    modal_closer: PromptCloser = PromptCloser(app=qt_app, protected_widget=gui)
    modal_closer.start()

    gui.open_file_now(filenames=str(GB_GRID))
    wait_for_file_open(gui=gui, app=qt_app, timeout_s=120.0)

    map_widget: GridMapWidget = get_map_widget(gui=gui)
    gui.diagrams_tab.set_diagram_widget(widget=map_widget)
    add_humber_substations(gui=gui, map_widget=map_widget)
    qt_app.processEvents()

    n_buses: int = len(gui.circuit.buses)
    n_lines: int = len(gui.circuit.lines)
    n_diagrams: int = len(gui.diagrams_tab.diagram_widgets_list)

    # --- generate, click two points, cancel ---------------------------------------------------
    dialog: ProceduralGridWindow = open_dialog_and_generate(gui=gui, app=qt_app)
    assert len(gui.circuit.lines) == n_lines  # generating does not modify the grid

    for series_index in range(len(dialog._series_alternatives)):
        for point_index in range(len(dialog._series_alternatives[series_index])):
            dialog._on_point_clicked(series_index, point_index)
            qt_app.processEvents()
            alternative = dialog._shown_alternative
            assert alternative is not None

            # the grid holds exactly the clicked alternative
            assert len(gui.circuit.lines) == n_lines + len(alternative.get_new_lines())
            assert len(gui.circuit.buses) == n_buses + len(alternative.get_new_buses())

            # the map draws its lines
            for line in alternative.get_new_lines():
                assert map_widget.graphics_manager.query(elm=line) is not None

            # one schematic in the Diagrams panel, while the map stays displayed
            schematics: List[SchematicWidget] = procedural_diagrams(gui=gui)
            assert len(schematics) == 1
            assert gui.diagrams_tab.ui.schematic_layout.indexOf(map_widget) >= 0
            assert gui.diagrams_tab.ui.schematic_layout.indexOf(schematics[0]) < 0
            assert gui.diagrams_tab.get_selected_diagram_widget() is map_widget

    dialog.close()
    # the dialog is WA_DeleteOnClose: run its deferred deletion like the GUI event loop would,
    # so the next open creates a fresh dialog
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    qt_app.processEvents()
    assert len(gui.circuit.lines) == n_lines
    assert len(gui.circuit.buses) == n_buses
    assert len(procedural_diagrams(gui=gui)) == 0
    assert len(gui.diagrams_tab.diagram_widgets_list) == n_diagrams
    assert gui.diagrams_tab.ui.schematic_layout.indexOf(map_widget) >= 0

    # --- generate, click, accept --------------------------------------------------------------
    dialog = open_dialog_and_generate(gui=gui, app=qt_app)
    dialog._on_point_clicked(len(dialog._series_alternatives) - 1, 0)
    qt_app.processEvents()
    accepted = dialog._shown_alternative
    assert accepted is not None
    dialog._accept_pareto()
    qt_app.processEvents()

    assert len(gui.circuit.lines) == n_lines + len(accepted.get_new_lines())
    assert len(procedural_diagrams(gui=gui)) == 1
    for line in accepted.get_new_lines():
        assert line.capex > 0.0

    modal_closer.stop()
    gui.hide()
    gui.stop_all_threads()
    delete_dialog_safely(dialog=gui)
    QtCore.QCoreApplication.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
    qt_app.processEvents()
