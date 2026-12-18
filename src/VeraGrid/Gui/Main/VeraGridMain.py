"""
This file is part of VeraGrid.

VeraGrid is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

VeraGrid is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with VeraGrid.  If not, see <http://www.gnu.org/licenses/>.
"""

from __future__ import annotations

import faulthandler
import json
import os
import os.path
import pathlib
import sys
import tempfile
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Callable, Dict, List, Mapping, Sequence, TextIO, Tuple, TypeAlias, Union

import numpy as np
import pandas as pd
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtCore import QDirIterator, QResource, Qt
from PySide6.QtGui import QIcon
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QDialog

import VeraGrid.Gui.gui_functions as gf
import VeraGrid.Session.export_results_driver as exprtdrv
import VeraGrid.Session.file_handler as filedrv
import VeraGrid.Session.synchronization_driver as syncdrv
import VeraGrid.ThirdParty.qdarktheme as qdarktheme
import VeraGridEngine.Simulations as sim
from VeraGrid.Gui.AboutDialogue.about_dialogue import AboutDialogueGuiGUI
from VeraGrid.Gui.Analysis.AnalysisDialogue import GridAnalysisGUI
from VeraGrid.Gui.CatalogueElementsDialogue.catalogue_elements_dialogue import CatalogueElementsSelectionDialogue
from VeraGrid.Gui.CompiledArraysWindow.compiled_arrays_window_gui import CompiledArraysWindow
from VeraGrid.Gui.ContingencyPlanner.contingency_planner_dialogue import ContingencyPlannerGUI
from VeraGrid.Gui.DataBase.database_tab import DataBaseTabWidget
from VeraGrid.Gui.Diagrams.diagrams_tab import DiagramsTabWidget
from VeraGrid.Gui.Diagrams.generic_graphics import is_dark_mode
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget
from VeraGrid.Gui.DynamicModelEditor.Editor.dynamic_block_editor import DynamicBlockEditorGUI
from VeraGrid.Gui.DynamicModelEditor.Events.dynamic_events_page import DynamicEventsPage
from VeraGrid.Gui.DynamicModelEditor.Workspace.dynamic_editor_workspace_session import DynamicEditorWorkspaceSession
from VeraGrid.Gui.DynamicModelEditor.Workspace.dynamic_editor_workspace_window import DynamicEditorWorkspaceWindow
from VeraGrid.Gui.DynamicModelEditor.Workspace.Tabs.dynamic_editor_tab import DynamicEditorTab
from VeraGrid.Gui.FileDialogues import ExportShell, ImportShell
from VeraGrid.Gui.FileDialogues.CGMESDialogue.cgmes_export import CgmesExportDialogue
from VeraGrid.Gui.FileDialogues.CGMESDialogue.cgmes_import import CgmesImportDialogue
from VeraGrid.Gui.FileDialogues.CoordinatesInput.coordinates_dialogue import CoordinatesInputGUI
from VeraGrid.Gui.FileDialogues.ProfilesInput.models_dialogue import ModelsProcessThread
from VeraGrid.Gui.FileDialogues.DgsDialogue.dgs_export import DgsExportDialogue
from VeraGrid.Gui.FileDialogues.DgsDialogue.dgs_import import DgsImportDialogue
from VeraGrid.Gui.FileDialogues.MatpowerDialogue.matpower_export import MatpowerExportDialogue
from VeraGrid.Gui.FileDialogues.PsseDialogue.psse_export import PsseExportDialogue
from VeraGrid.Gui.FileDialogues.PsseDialogue.psse_import import PsseImportDialogue
from VeraGrid.Gui.FileDialogues.RosetaExplorer.RosetaExplorer import RosetaExplorerGUI
from VeraGrid.Gui.FileDialogues.ServerFileDialog import ServerFileDialogue
from VeraGrid.Gui.FileDialogues.UcteDialogue.ucte_export import UcteExportDialogue
from VeraGrid.Gui.FmuTemplateEditor.fmu_template_editor import FmuTemplateEditorDialog
from VeraGrid.Gui.GridGenerator.grid_generator_dialogue import GridGeneratorGUI
from VeraGrid.Gui.GridMerge.grid_diff import GridDiffDialogue
from VeraGrid.Gui.GridMerge.grid_merge import GridMergeDialogue
from VeraGrid.Gui.Icons.icon_associations import SIMULATION_ICONS_DICT
from VeraGrid.Gui.Main.MainWindow import QApplication, QMainWindow, Ui_mainWindow
from VeraGrid.Gui.Main.window_manager import WindowManager
from VeraGrid.Gui.ManufacturerNativeImporter.manufacturer_native_importer import ManufacturerNativeImporterDialog
from VeraGrid.Gui.OperatorsView.operator_view import OperatorView
from VeraGrid.Gui.PlotDialogue.plot_dialogue import PlotDialogue
from VeraGrid.Gui.Results.results_tab import ResultsTabWidget
from VeraGrid.Gui.Scripting.scripting import ScriptingWindow
from VeraGrid.AI.live_mcp_bridge import LiveMcpBridge
from VeraGrid.Gui.Server.server_main import ServerMain
from VeraGrid.Gui.Server.server_window import ServerWindow
from VeraGrid.Gui.Settings.configuration import ConfigurationMain
from VeraGrid.Gui.CandidateInvestments.candidate_investments import CandidateInvestmentsWindow
from VeraGrid.Gui.DeviceEditors.ProtectionCoordination.protection_coordination_dialog import ProtectionCoordinationDialog
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import MapWidget
from VeraGrid.Gui.Diagrams.base_diagram_widget import BaseDiagramWidget
from VeraGrid.Gui.ProceduralGrid.map_warning import MapWarningDialog
from VeraGrid.Gui.ProceduralGrid.procedural_grid import ProceduralGridWindow
from VeraGrid.Gui.Settings.settings_window import SettingsWindow, get_valid_controls_start_tolerance_index
from VeraGrid.Gui.SigmaAnalysis.sigma_analysis_dialogue import SigmaAnalysisGUI
from VeraGrid.Gui.Visualization.visualization import NativeColorMap
from VeraGrid.Gui.SymbolicBlockTemplateEditor.symbolic_block_template_editor import SymbolicBlockTemplateEditorDialog
from VeraGrid.Gui.dialog_lifecycle import delete_dialog_safely, exec_dialog_safely, is_dialog_available
from VeraGrid.Gui.general_dialogues import CustomQuestionDialogue, FileTypeSelector, LogsDialogue
from VeraGrid.Gui.i18n import (
    ActionShortcutState,
    ApplicationTranslator,
    collect_action_shortcut_states,
    read_saved_language,
    restore_action_shortcut_states,
    translate_tree_label,
)
from VeraGrid.Gui.messages import error_msg, info_msg, warning_msg, yes_no_question
from VeraGrid.Gui.scenario_tree_model import ScenarioTreeModel
from VeraGrid.Gui.toast_widget import ToastManager
from VeraGrid.Gui.update_gui_all import update_all_icons
from VeraGrid.Session.server_driver import RemoteJobDriver, ServerDriver
from VeraGrid.Session.session import GcThread, SimulationSession
from VeraGrid.__version__ import __VeraGrid_VERSION__
from VeraGrid.plugins import get_plugin_info, install_plugin
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE, install_gslv_license
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Compilers.circuit_to_pgm import PGM_AVAILABLE, PGM_UNAVAILABLE_REASON
from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit
from VeraGridEngine.Devices.Dynamic.fmu_template import FmuTemplate
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.multiverse import MultiVerse, ScenarioNode
import VeraGridEngine.Devices as dev
import VeraGridEngine.Simulations.PowerFlow.grid_analysis as grid_analysis
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice
from VeraGridEngine.Devices.Protection.coordination_pair import ProtectionCoordinationPair
from VeraGridEngine.Devices.Protection.sequence_case import ProtectionSequenceCase
from VeraGridEngine.Devices.types import ALL_DEV_TYPES, AREA_TYPES
from VeraGridEngine.IO.veragrid.remote import RemoteInstruction
from VeraGridEngine.Simulations.ProtectionCoordination.protection_sequence_driver import ProtectionSequenceResults
from VeraGridEngine.Simulations.results_template import ResultsTemplate
from VeraGridEngine.Simulations.types import DRIVER_OBJECTS
from VeraGridEngine.Utils.MIP.selected_interface import get_available_mip_frameworks, get_available_mip_solvers
from VeraGridEngine.IO.file_open import FileOpen, determine_file_type
from VeraGridEngine.IO.file_save import FileSavingOptions
from VeraGridEngine.IO.file_system import get_create_veragrid_folder
from VeraGridEngine.IO.manufacturer_native.worker_artifact import ManufacturerNativeWorkerArtifact
from VeraGridEngine.IO.veragrid.catalogue import load_catalogue, save_catalogue
from VeraGridEngine.IO.veragrid.contingency_parser import export_contingencies_json_file, import_contingencies_from_json
from VeraGridEngine.Simulations.Clustering.clustering_results import ClusteringResults
from VeraGridEngine.Utils.cache import clean_pycache_folders
from VeraGridEngine.basic_structures import CxVec, IntVec, Logger, Vec
from VeraGridEngine.enumerations import (
    AvailableTransferMode,
    BranchImpedanceMode,
    ContingencyFilteringMethods,
    ContingencyMethod,
    DeviceType,
    DynamicIntegrationMethod,
    DynamicSimulationMode,
    EmtInitializationMethod,
    EmtProblemTypes,
    EmtSolverTypes,
    EngineType,
    FileType,
    InvestmentEvaluationMethod,
    InvestmentsEvaluationObjectives,
    MIPFramework,
    MIPSolvers,
    MethodShortCircuit,
    NodalCapacityMethod,
    OpfDispatchMode,
    ReliabilityMode,
    ResultTypes,
    RmsInitializationMethod,
    RmsProblemTypes,
    SimulationTypes,
    SmallSignalEmtBuildTypes,
    SolutionState,
    SolverType,
    TimeGrouping,
    ZonalGrouping,
)

__author__ = "Santiago Peñate Vera"

ResultTreeValue: TypeAlias = (
    Mapping[ResultTypes, Union["ResultTreeValue", List[ResultTypes]]]
    | Mapping[str, "ResultTreeValue"]
    | Sequence[ResultTypes]
)

def get_splitter_section_hint(splitter: QtWidgets.QSplitter, section_index: int) -> int:
    """Return the current size hint for one splitter section.

    :param splitter: Splitter to inspect.
    :param section_index: Section index inside the splitter.
    :returns: Preferred section size along the splitter orientation.
    """
    section_widget: QtWidgets.QWidget | None = splitter.widget(section_index)
    if section_widget is None:
        return 0
    else:
        section_widget.updateGeometry()
        if splitter.orientation() == QtCore.Qt.Orientation.Horizontal:
            return max(section_widget.minimumSizeHint().width(), section_widget.minimumWidth())
        else:
            return max(section_widget.minimumSizeHint().height(), section_widget.minimumHeight())


def refresh_translated_splitter_layouts(root_widget: QtWidgets.QWidget) -> None:
    """Refresh splitter allocations after translated labels change their hints.

    :param root_widget: Top-level widget owning the splitters.
    :returns: None.
    """
    splitter: QtWidgets.QSplitter
    for splitter in root_widget.findChildren(QtWidgets.QSplitter):
        current_sizes: list[int] = splitter.sizes()
        desired_sizes: list[int] = list(current_sizes)
        section_index: int
        for section_index in range(splitter.count()):
            section_hint: int = get_splitter_section_hint(splitter=splitter, section_index=section_index)
            if desired_sizes[section_index] < section_hint:
                desired_sizes[section_index] = section_hint
            else:
                pass
        if len(current_sizes) > 0:
            splitter.setSizes(desired_sizes)
        else:
            pass

def get_session_tree_icon_map(session_data_dict: Dict[str, Dict[str, List[str]]]) -> Dict[str, str]:
    """
    Build an icon map for persisted session trees without polluting runtime icon keys.

    Persisted session metadata stores study names as strings because they are file-format
    identifiers used again when loading results from disk. The GUI converts those strings
    to enums only for icon lookup.

    :param session_data_dict: Persisted session tree data.
    :return: Icon map keyed by persisted study name strings.
    """
    icon_map: Dict[str, str] = dict()
    studies: Dict[str, List[str]]
    study_name: str
    simulation_type: SimulationTypes

    for studies in session_data_dict.values():
        for study_name in studies.keys():
            try:
                simulation_type = SimulationTypes(study_name)
            except ValueError:
                pass
            else:
                icon_path: str | None = SIMULATION_ICONS_DICT.get(simulation_type, None)
                if icon_path is not None:
                    icon_map[study_name] = icon_path
                else:
                    pass

    return icon_map


def open_logger_requires_dialog(logger: Logger) -> bool:
    """Report whether a file-open log contains entries to show.

    :param logger: File-open diagnostic logger.
    :return: Whether the log contains entries.
    """
    return len(logger) > 0


def get_crash_log_path() -> str:
    """
    Return the persistent GUI crash log path.

    :return: Crash log path.
    """
    return os.path.join(get_create_veragrid_folder(), "veragrid_crash.log")


def get_qt_log_path() -> str:
    """
    Return the persistent Qt message log path.

    :return: Qt message log path.
    """
    return os.path.join(get_create_veragrid_folder(), "veragrid_qt.log")


def write_log_header(file_path: str, title: str) -> None:
    """
    Append one process-start header to a diagnostic log.

    :param file_path: Log file path.
    :param title: Header title.
    :return: None.
    """
    timestamp: str = datetime.now().isoformat(timespec="seconds")
    with open(file_path, "a", encoding="utf-8") as file_pointer:
        file_pointer.write(f"\n[{timestamp}] {title} VeraGrid {__VeraGrid_VERSION__}\n")


def qt_message_handler(mode: QtCore.QtMsgType,
                       context: QtCore.QMessageLogContext,
                       message: str) -> None:
    """
    Persist Qt warnings and fatal messages that desktop launchers hide.

    :param mode: Qt message severity.
    :param context: Qt message context.
    :param message: Message text.
    :return: None.
    """
    try:
        timestamp: str = datetime.now().isoformat(timespec="seconds")
        mode_name: str = mode.name
        source_file: str = context.file if context.file is not None else ""
        function_name: str = context.function if context.function is not None else ""
        line_number: int = context.line
        with open(get_qt_log_path(), "a", encoding="utf-8") as file_pointer:
            file_pointer.write(f"[{timestamp}] {mode_name} {source_file}:{line_number} {function_name}: {message}\n")
    except Exception:
        pass


def exception_hook(exception_type: type[BaseException],
                   exception_value: BaseException,
                   exception_traceback: TracebackType | None) -> None:
    """
    Persist uncaught Python exceptions before delegating to Python's default hook.

    :param exception_type: Exception class.
    :param exception_value: Exception instance.
    :param exception_traceback: Traceback object.
    :return: None.
    """
    try:
        with open(get_crash_log_path(), "a", encoding="utf-8") as file_pointer:
            timestamp: str = datetime.now().isoformat(timespec="seconds")
            file_pointer.write(f"[{timestamp}] Uncaught Python exception\n")
            traceback.print_exception(exception_type, exception_value, exception_traceback, file=file_pointer)
    except Exception:
        pass
    sys.__excepthook__(exception_type, exception_value, exception_traceback)


def write_runtime_state_log(window: "VeraGridMainGUI", title: str) -> None:
    """
    Persist the GUI worker/session state around risky lifecycle transitions.

    :param window: Main VeraGrid window.
    :param title: Log section title.
    :return: None.
    """
    try:
        timestamp: str = datetime.now().isoformat(timespec="seconds")
        with open(get_crash_log_path(), "a", encoding="utf-8") as file_pointer:
            file_pointer.write(f"[{timestamp}] {title}\n")
            file_pointer.write(f"stuff_running_now={list(window.stuff_running_now)}\n")
            file_pointer.write(f"session_drivers={list(window.session.drivers.keys())}\n")
            file_pointer.write(f"session_threads={list(window.session.threads.keys())}\n")

            threads: list[Any] = window.get_all_threads()
            thread_index: int
            thread: Any
            for thread_index, thread in enumerate(threads):
                if thread is None:
                    file_pointer.write(f"thread[{thread_index}]=None\n")
                else:
                    file_pointer.write(
                        f"thread[{thread_index}]={type(thread).__name__} running={thread.isRunning()}\n"
                    )
    except Exception:
        pass

class VeraGridMainGUI(QMainWindow):
    """
    MainGUI
    """

    def __init__(
        self,
        parent: QtWidgets.QWidget | None = None,
        translation_controller: ApplicationTranslator | None = None,
    ) -> None:
        """
        Main constructor for the VeraGrid GUI window.

        :param parent: Optional Qt parent widget.
        :param translation_controller: Optional runtime translation controller.
        :return: None.
        """
        QMainWindow.__init__(self, parent=parent)
        self._init_base_gui()
        self._init_simulations()

        self.rosetta_gui: Union[RosetaExplorerGUI, None] = None
        self.compiled_arrays_window: CompiledArraysWindow | None = None

        self.accepted_extensions = ['.veragrid', '.dveragrid',
                                    '.gridcal', '.dgridcal',
                                    '.xlsx', '.xls', '.sqlite', '.gch5',
                                    '.dgs', '.m', '.matpower', '.raw', '.RAW', '.json', '.uct', '.ucte',
                                    '.iidm', '.xiidm', '.xiidm.bz2',
                                    '.ejson2', '.ejson3', '.p', '.nc', '.hdf5',
                                    '.xml', '.rawx', '.zip', '.dpx', '.pwf', '.epc', '.EPC',
                                    '.ech', '.dta', '.dss',
                                    '.vgplugin', '.gslv']

        # window pointers
        self.cgmes_dialogue: CgmesExportDialogue | None = None
        self.psse_export_dialogue: PsseExportDialogue | None = None
        self.dgs_export_dialogue: DgsExportDialogue | None = None
        self.matpower_export_dialogue: MatpowerExportDialogue | None = None
        self.ucte_export_dialogue: UcteExportDialogue | None = None
        self.remote_database_file_idtag: str = ""
        self.remote_database_model_idtag: str = ""
        self.remote_database_file_name: str = ""
        self.remote_database_baseline_multiverse: MultiVerse | None = None
        self._pending_remote_database_context: dict[str, object] | None = None
        self._temporary_remote_download_paths: list[str] = list()
        self._file_open_finishing: bool = False
        self._file_open_callback: Callable[[], None] | None = None

        # actions
        self.ui.actionNew_project.triggered.connect(self.new_project)
        self.ui.actionOpen_file.triggered.connect(self.open_file)
        self.ui.actionAdd_circuit.triggered.connect(self.import_circuit)
        self.ui.actionImport_symbolic_blocks.triggered.connect(self.import_symbolic_blocks)
        self.ui.actionImport_FMU.triggered.connect(self.import_oem_fmu_model)
        self.ui.actionImport_IEEE_CIGRE_DLL.triggered.connect(self.import_oem_manufacturer_native_model)
        self.ui.actionExport_circuit_differential.triggered.connect(self.export_circuit_differential)
        self.ui.actionSave.triggered.connect(self.save_file)
        self.ui.actionSave_as.triggered.connect(self.save_file_as)
        self.ui.actionExport_all_the_device_s_profiles.triggered.connect(self.export_object_profiles)
        self.ui.actionExport_all_results.triggered.connect(self.export_all)
        self.ui.actiongrid_Generator.triggered.connect(self.grid_generator)
        self.ui.actionImport_bus_coordinates.triggered.connect(self.import_bus_coordinates)
        self.ui.actionImport_contingencies.triggered.connect(self.import_contingencies)
        self.ui.actionExport_contingencies.triggered.connect(self.export_contingencies)
        self.ui.actionAdd_default_catalogue.triggered.connect(self.add_default_catalogue)
        self.ui.actionAdd_custom_catalogue.triggered.connect(self.load_custom_catalogue)
        self.ui.actionExportCatalogue.triggered.connect(self.save_custom_catalogue)

        self.ui.actionExport_grid.triggered.connect(self.open_export_grid_shell)
        self.ui.actionImport_grid.triggered.connect(self.open_import_grid_shell)
        self.ui.actionCompiled_arrays.triggered.connect(self.open_compiled_arrays_window)

        # Buttons
        self.results_tab.ui.diskSessionsTreeView.customContextMenuRequested.connect(self.show_disk_sessions_context_menu)
        self.results_tab.ui.diskSessionsTreeView.setContextMenuPolicy(QtGui.Qt.ContextMenuPolicy.CustomContextMenu)
        if translation_controller is not None:
            self.configuration_main.set_translation_controller(translation_controller)
        else:
            pass
        self._update_window_title()
        self.setAcceptDrops(True)

        self.ui.mainTabWidget.setCurrentIndex(0)

        ################################################################################################################
        # Other actions
        ################################################################################################################

        self.diagrams_tab.ui.grid_colouring_frame.setVisible(True)

        self.ui.actionSync.setVisible(False)

        self.modify_ui_options_according_to_the_engine()

        self.clear_results()

        self.load_all_config()

        self.diagrams_tab.add_complete_bus_branch_diagram()
        # self.add_map_diagram(ask=False)
        self.diagrams_tab.set_diagram_widget(self.diagrams_tab.diagram_widgets_list[0])
        self.update_available_results()

        self.ui.actionRun_Dynamic_RMS_Simulation.setVisible(True)
        self.ui.actionRun_Small_Signal_RMS_Simulation.setVisible(True)

        # global delete function
        self.ui.actionClear_cache.triggered.connect(self.clear_cache)
        self.ui.actionOperator_View.toggled.connect(self.set_operator_view_visible)
        self.ui.actionServer.toggled.connect(self.set_server_window_visible)
        self.live_mcp_bridge: LiveMcpBridge | None = None
        self.settings_window.ai_connection_ui.connect_button.clicked.connect(self.connect_ai_agent)
        self.settings_window.ai_connection_ui.copy_button.clicked.connect(self.copy_ai_connection_instructions)
        self.settings_window.ai_connection_ui.disconnect_button.clicked.connect(self.disconnect_ai_agent)
        QtWidgets.QApplication.instance().aboutToQuit.connect(self.disconnect_ai_agent)

    def connect_ai_agent(self) -> None:
        """Enable local agent access for this session.

        :returns: Nothing.
        """
        if self.live_mcp_bridge is None:
            answer: QtWidgets.QMessageBox.StandardButton = QtWidgets.QMessageBox.question(
                self,
                self.tr("Connect AI agent"),
                self.tr("Allow a local AI agent to run Python in this VeraGrid session? "
                        "It will have your user permissions and can change the open project and files."),
            )
            if answer == QtWidgets.QMessageBox.StandardButton.Yes:
                try:
                    self.live_mcp_bridge = LiveMcpBridge(self)
                except OSError as error:
                    QtWidgets.QMessageBox.warning(self, self.tr("AI connection"), str(error))
            else:
                return
        else:
            pass
        if self.live_mcp_bridge is not None:
            session_id: str = self.live_mcp_bridge.get_session_id()
            instructions: str = (
                "First read the live VeraGrid session instructions by running "
                f"{sys.executable!r} -m VeraGrid.AI.mcp_cli info --session {session_id}. "
                "Then control the session using "
                f"{sys.executable!r} -m VeraGrid.AI.mcp_cli execute --session {session_id}. "
                "Send Python code on stdin; app, circuit, vg, np and pd are available. "
                "Use print() to return results."
            )
            self.settings_window.ai_connection_ui.instructions_edit.setPlainText(instructions)
            self.settings_window.ai_connection_ui.status_label.setText(self.tr("Connected"))
            self.settings_window.ai_connection_ui.connect_button.setEnabled(False)
            self.settings_window.ai_connection_ui.copy_button.setEnabled(True)
            self.settings_window.ai_connection_ui.disconnect_button.setEnabled(True)
        else:
            pass

    def copy_ai_connection_instructions(self) -> None:
        """Copy the current session instructions for a coding agent.

        :returns: Nothing.
        """
        QtWidgets.QApplication.clipboard().setText(
            self.settings_window.ai_connection_ui.instructions_edit.toPlainText()
        )

    def disconnect_ai_agent(self) -> None:
        """Stop the local agent bridge for this window.

        :returns: Nothing.
        """
        if self.live_mcp_bridge is not None:
            self.live_mcp_bridge.stop()
            self.live_mcp_bridge = None
            self.settings_window.ai_connection_ui.status_label.setText(self.tr("Disconnected"))
            self.settings_window.ai_connection_ui.instructions_edit.clear()
            self.settings_window.ai_connection_ui.connect_button.setEnabled(True)
            self.settings_window.ai_connection_ui.copy_button.setEnabled(False)
            self.settings_window.ai_connection_ui.disconnect_button.setEnabled(False)
        else:
            pass

    def _init_simulations(self) -> None:
        """
        Initialize simulation state, result dictionaries, and simulation actions.

        Called by ``ServerMain.__init__`` after ``_init_base_gui``.

        :return: None.
        """
        self._remote_jobs: Dict[str, RemoteJobDriver] = dict()

        # Snapshot of every Investment in the live circuit at the moment an
        # Investments-evaluation run finishes. The Variations-panel click handler
        # uses it to deactivate every investment-touched device first, and then
        # activate only the investments belonging to the clicked Pareto
        # combination — matching the convention the optimizer used internally
        # (an x vector of zeros = every investment off).
        # WARNING: snapshot semantic only. set_investments_status overwrites each
        # touched device's active *profile* (per-timestep) on every click. Any
        # pre-existing time-series active profile on these devices is lost
        # permanently after the first click. Save the project before exploring
        # combinations if the original profile shape matters.
        self._investments_all: List[dev.Investment] = list()

        # Non-modal procedural grid expansion dialog (single instance, deleted on close)
        self.procedural_grid_window: ProceduralGridWindow | None = None

        # dictionaries for available results
        self.available_results_dict: Union[Dict[SimulationTypes, Dict[ResultTypes, ResultTypes]], None] = dict()

        self.buses_for_storage: List[dev.Bus] = list()

        # --------------------------------------------------------------------------------------------------------------

        self.ui.actionPower_flow.triggered.connect(self.power_flow_dispatcher)
        self.ui.actionPower_flow_3ph.triggered.connect(self.power_flow_3ph_dispatcher)
        self.harmonics_3ph_action.triggered.connect(self.run_harmonics_3ph)
        self.ui.actionShort_Circuit.triggered.connect(self.run_short_circuit)
        self.protection_coordination_action: QtGui.QAction = QtGui.QAction(self.tr('Protection coordination'), self)
        self.protection_coordination_action.setIcon(QtGui.QIcon(':/Icons/icons/protection.png'))
        self.protection_coordination_action.triggered.connect(self.run_protection_coordination)
        self.ui.menuSimulations.insertAction(self.ui.actionShort_Circuit, self.protection_coordination_action)
        self.protection_sequence_action: QtGui.QAction = QtGui.QAction(self.tr('Protection operation sequence'), self)
        self.protection_sequence_action.setIcon(QtGui.QIcon(':/Icons/icons/protection_sequence.png'))
        self.protection_sequence_action.triggered.connect(self.run_protection_sequence)
        self.ui.menuSimulations.insertAction(self.ui.actionShort_Circuit, self.protection_sequence_action)
        self.short_circuit_menu_button: QtWidgets.QToolButton = gf.create_menu_button(
            parent=self, toolbar=self.ui.toolBar, position=self.ui.actionShort_Circuit,
            actions=[self.ui.actionShort_Circuit, self.protection_coordination_action,
                     self.protection_sequence_action], remove_actions=True)
        self.ui.actionVoltage_stability.triggered.connect(self.run_continuation_power_flow)
        self.ui.actionPower_Flow_Time_series.triggered.connect(self.run_power_flow_time_series)
        self.ui.actionPower_flow_Stochastic.triggered.connect(self.run_stochastic)
        self.ui.actionState_estimation.triggered.connect(self.run_state_estimation)
        self.ui.actionOPF.triggered.connect(self.optimal_power_flow_dispatcher)
        self.ui.actionOPF_time_series.triggered.connect(self.run_opf_time_series)
        self.ui.actionSDDP.triggered.connect(self.sddp_dispatcher)
        self.ui.actionOptimal_Net_Transfer_Capacity.triggered.connect(self.optimal_ntc_opf_dispatcher)
        self.ui.actionOptimal_Net_Transfer_Capacity_Time_Series.triggered.connect(self.run_opf_ntc_ts)
        self.ui.actionInputs_analysis.triggered.connect(self.run_inputs_analysis)
        self.ui.actionStorage_location_suggestion.triggered.connect(self.storage_location)
        self.ui.actionLinearAnalysis.triggered.connect(self.linear_pf_dispatcher)
        self.ui.actionContingency_analysis.triggered.connect(self.contingencies_dispatcher)
        self.ui.actionOTDF_time_series.triggered.connect(self.run_contingency_analysis_ts)
        self.ui.actionATC.triggered.connect(self.atc_dispatcher)
        self.ui.actionATC_Time_Series.triggered.connect(self.run_available_transfer_capacity_ts)
        self.ui.actionPTDF_time_series.triggered.connect(self.run_linear_analysis_ts)
        self.ui.actionClustering.triggered.connect(self.run_clustering)
        self.ui.actionSigma_analysis.triggered.connect(self.run_sigma_analysis)
        self.ui.actionFind_node_groups.triggered.connect(self.run_find_node_groups)
        self.ui.actionFuse_devices.triggered.connect(self.fuse_devices)
        self.ui.actionInvestments_evaluation.triggered.connect(self.run_investments_evaluation)
        self.ui.actionReliability.triggered.connect(self.reliability_dispatcher)
        self.ui.actionRun_Dynamic_RMS_Simulation.triggered.connect(self.rms_dispatcher)
        self.ui.actionRun_Small_Signal_RMS_Simulation.triggered.connect(self.rms_small_signal_dispatcher)
        self.ui.actionRun_Dynamic_EMT_Simulation.triggered.connect(self.emt_dispatcher)
        self.ui.actionRun_Small_Signal_EMT_Simulation.triggered.connect(self.emt_small_signal_dispatcher)
        self.ui.actionCandidate_investment_generator.triggered.connect(self.candidate_investment_generator)
        self.ui.actionProcedural_grid_expansion.triggered.connect(self.procedural_grid_expansion)
        self.ui.actionCatalogue_element_optimization.triggered.connect(self.catalogue_element_optimization)

        self.ui.actionUse_clustering.triggered.connect(self.activate_clustering)
        self.ui.actionNodal_capacity.triggered.connect(self.nodal_capacity_dispatcher)
        self.ui.actionLaunch_data_analysis_tool.triggered.connect(self.display_grid_analysis)

        # Settings window signal connections
        self.settings_window.contingencies_ui.contingency_filter_by_comboBox.currentTextChanged.connect(
            self.modify_contingency_filter_mode
        )
        self.settings_window.power_flow_ui.find_automatic_precission_Button.clicked.connect(
            self.automatic_pf_precision
        )

    def _init_base_gui(self) -> None:
        """
        Initialize core main-window UI widgets, models, and sub-windows.

        Called by ``ServerMain.__init__`` before mixin constructors run.

        :return: None.
        """
        self.ui = Ui_mainWindow()
        self.ui.setupUi(self)
        # Cache the source-language shortcuts once so language changes do not overwrite them
        # with translated shortcut strings that Qt may parse differently or drop entirely.
        self._action_shortcut_states: list[ActionShortcutState] = collect_action_shortcut_states(self)

        # Declare circuit
        # self.circuit: MultiCircuit = MultiCircuit()
        self._multiverse: MultiVerse = MultiVerse(current_model=MultiCircuit())
        self.scenario_tree_model: ScenarioTreeModel = ScenarioTreeModel(multiverse=self._multiverse)

        self.ui.progress_frame.setVisible(False)

        self.stuff_running_now: List[SimulationTypes] = list()

        self.session: SimulationSession = SimulationSession(name='GUI session')

        self.dynamic_editor_workspace_session: DynamicEditorWorkspaceSession = DynamicEditorWorkspaceSession()

        self._file_name = ''

        self.project_directory = os.path.expanduser("~")

        self.current_boundary_set: str = ""

        # toast manager
        self.toast_manager = ToastManager(parent=self, position_top=False)
        self._open_plot_dialogs: List[QtWidgets.QDialog | QtWidgets.QMainWindow] = list()

        # threads ------------------------------------------------------------------------------------------------------
        self.open_file_thread_object = None
        self.save_file_thread_object = None
        self.last_file_driver: filedrv.FileOpenThread | filedrv.FileSaveThread | None = None
        self.delete_and_reduce_driver = None
        self.export_all_thread_object = None
        self.topology_reduction = None
        self.find_node_groups_driver: Union[sim.NodeGroupsDriver, None] = None
        self.file_sync_thread = syncdrv.FileSyncThread(self.circuit, None, None)

        self.task_pool = QtCore.QThreadPool()

        # simulation start end
        self.simulation_start_index: int = -1
        self.simulation_end_index: int = -1
        # Menu buttons -------------------------------------------------------------------------------------------------

        self.harmonics_3ph_action: QtGui.QAction = QtGui.QAction(self.tr('Harmonics 3ph'), self)
        self.harmonics_3ph_action.setIcon(QtGui.QIcon(':/Icons/icons/harmonics_3ph.png'))
        self.ui.menuSimulations.insertAction(self.ui.actionShort_Circuit, self.harmonics_3ph_action)

        self.pf_menu_button = gf.create_menu_button(
            parent=self,
            toolbar=self.ui.toolBar,
            actions=[self.ui.actionPower_flow,
                     self.ui.actionPower_flow_3ph,
                     self.harmonics_3ph_action,
                     self.ui.actionLinearAnalysis,
                     self.ui.actionSigma_analysis],
            position=self.ui.actionPower_flow,
            remove_actions=True
        )

        self.rms_menu_button = gf.create_menu_button(
            parent=self,
            toolbar=self.ui.toolBar,
            actions=[self.ui.actionRun_Dynamic_RMS_Simulation,
                     self.ui.actionRun_Dynamic_EMT_Simulation,
                     self.ui.actionRun_Small_Signal_RMS_Simulation,
                     self.ui.actionRun_Small_Signal_EMT_Simulation],
            position=self.ui.actionRun_Dynamic_RMS_Simulation,
            remove_actions=True
        )

        self.opf_menu_button = gf.create_menu_button(
            parent=self,
            toolbar=self.ui.toolBar,
            actions=[self.ui.actionOPF,
                     self.ui.actionSDDP,
                     self.ui.actionNodal_capacity,
                     self.ui.actionOptimal_Net_Transfer_Capacity,
                     self.ui.actionATC],
            position=self.ui.actionNodal_capacity,
            remove_actions=True
        )

        self.stochastic_menu_button = gf.create_menu_button(
            parent=self,
            toolbar=self.ui.toolBar,
            actions=[self.ui.actionPower_flow_Stochastic,
                     self.ui.actionBlackout_cascade,
                     self.ui.actionReliability,
                     self.ui.actionFind_node_groups],
            position=self.ui.actionPower_flow_Stochastic,
            remove_actions=True
        )

        # window pointers ----------------------------------------------------------------------------------------------
        self.window_manager = WindowManager(main_window=self)
        self.window_manager.bind_tab_widget(self.ui.mainTabWidget)

        # Assemble the independent main workspace tabs into mainTabWidget.
        self.database_tab: DataBaseTabWidget = DataBaseTabWidget(main_gui=self, parent=self)
        self.diagrams_tab: DiagramsTabWidget = DiagramsTabWidget(main_gui=self, parent=self)
        self.results_tab: ResultsTabWidget = ResultsTabWidget(main_gui=self, parent=self)
        self.settings_window: SettingsWindow = SettingsWindow(main_gui=self, parent=self)
        self.scripting_window: ScriptingWindow = ScriptingWindow(app=self, parent=self)
        self.scripting_window.setFont(self.font())
        self.settings_window.general_ui.dark_mode_checkBox.toggled.connect(
            self.scripting_window.recolour_script_editors
        )
        self.scripting_window.recolour_script_editors(self.settings_window.is_dark_mode_checked())
        self.dynamic_editor_workspace: DynamicEditorWorkspaceWindow = DynamicEditorWorkspaceWindow(
            session=self.dynamic_editor_workspace_session,
            parent=self,
            persistent_tab=True,
        )
        self.dynamic_editor_workspace.set_tree_visible(True)
        self.dynamic_editor_workspace._set_workspace_circuit(self.circuit)

        self.window_manager.register_tab(
            widget=self.diagrams_tab,
            title=self.tr("Grid"),
            icon=QtGui.QIcon(":/Icons/icons/schematic.png"),
        )
        self.window_manager.register_tab(
            widget=self.database_tab,
            title=self.tr("Data"),
            icon=QtGui.QIcon(":/Icons/icons/data.png"),
        )
        self.window_manager.register_tab(
            widget=self.dynamic_editor_workspace,
            title=self.tr("Dynamic Editor"),
            icon=QtGui.QIcon(":/Icons/icons/dyn_edit.png"),
        )
        self.window_manager.register_tab(
            widget=self.scripting_window,
            title=self.tr("Scripting"),
            icon=QtGui.QIcon(":/Icons/icons/console.png"),
        )
        self.window_manager.register_tab(
            widget=self.results_tab,
            title=self.tr("Results"),
            icon=QtGui.QIcon(":/Icons/icons/plot.png"),
        )
        self.window_manager.register_tab(
            widget=self.settings_window,
            title=self.tr("Settings"),
            icon=QtGui.QIcon(":/Icons/icons/settings.png"),
        )

        # Pre-load the standalone Server window (kept hidden until toggled).
        self.server_window: ServerWindow = ServerWindow(main_gui=self, parent=self)
        self.server_main: ServerMain = ServerMain(main=self)
        self.configuration_main: ConfigurationMain = ConfigurationMain(main=self)



        self.calculation_inputs_to_display = None

        # --------------------------------------------------------------------------------------------------------------
        self.ui.actionClear_stuff_running_right_now.triggered.connect(self.clear_stuff_running)
        self.ui.actionAbout.triggered.connect(self.about_box)
        self.ui.actionAuto_rate_branches.triggered.connect(self.auto_rate_branches)
        self.ui.actionDetect_transformers.triggered.connect(self.detect_transformers)
        self.ui.mainTabWidget.currentChanged.connect(self._on_main_tab_changed)

        self.ui.actionOnline_documentation.triggered.connect(self.show_online_docs)
        self.ui.actionCommunity_chat.triggered.connect(self.show_online_chat)
        self.ui.actionReport_a_bug.triggered.connect(self.report_a_bug)

        self.ui.actionFix_generators_active_based_on_the_power.triggered.connect(
            self.fix_generators_active_based_on_the_power
        )
        self.ui.actionFix_loads_active_based_on_the_power.triggered.connect(self.fix_loads_active_based_on_the_power)
        self.ui.actionInitialize_contingencies.triggered.connect(self.initialize_contingencies)

        # Buttons
        self.ui.cancelButton.clicked.connect(self.set_cancel_state)
        self.ui.unlockButton.clicked.connect(self.lock_ui_toggle)

        # Settings window signals
        self.settings_window.general_ui.fbase_doubleSpinBox.valueChanged.connect(self.change_circuit_base)
        self.settings_window.general_ui.sbase_doubleSpinBox.valueChanged.connect(self.change_circuit_base)

        self.settings_window.general_ui.grid_name_line_edit.textChanged.connect(self.change_circuit_name)

        self.settings_window.transfer_ui.fromComboBox.currentIndexChanged.connect(self.update_from_to_list_views)
        self.settings_window.transfer_ui.toComboBox.currentIndexChanged.connect(self.update_from_to_list_views)

    def _on_main_tab_changed(self, _index: int) -> None:
        """
        Keep the Dynamic Editor workspace tree synced with the active circuit when selected.

        :param _index: Newly selected main tab index.
        :return: None.
        """
        if self.ui.mainTabWidget.currentWidget() is self.dynamic_editor_workspace:
            if self.dynamic_editor_workspace._current_circuit is self.circuit:
                # The circuit is edited in place (devices added from the grid
                # or the database), so rebinding it would be a no-op: rebuild
                # the tree from the circuit's current devices instead.
                self.dynamic_editor_workspace._rebuild_tree()
            else:
                self.dynamic_editor_workspace._set_workspace_circuit(self.circuit)
        else:
            pass

    def set_server_window_action_checked(self, is_checked: bool) -> None:
        """
        Synchronize the Server menu action with the ServerWindow visibility.

        :param is_checked: Whether the ServerWindow is visible.
        :return: None.
        """
        action = self.ui.actionServer
        signals_were_blocked: bool = action.blockSignals(True)
        action.setChecked(is_checked)
        action.blockSignals(signals_were_blocked)

    def show_dialogue(self,
                      win: QMainWindow | QDialog,
                      key: str | None = None,
                      delete_on_close: bool = True) -> QMainWindow | QDialog:
        """
        Safely display a managed window or dialogue.

        :param win: Window instance.
        :param key: Unique key to refer to the window.
        :param delete_on_close: Whether the window is deleted upon close.
        :return: Displayed window.
        """
        return self.window_manager.show(
            win=win,
            key=key,
            delete_on_close=delete_on_close,
        )

    def _retranslate_secondary_window(self, win: QtWidgets.QWidget) -> None:
        """
        Reapply Qt translations to one secondary window or dialogue owned by the main window.

        :param win: Secondary window or dialogue instance.
        :returns: None.
        """
        if not is_dialog_available(win):
            return
        else:
            pass

        if isinstance(
            win,
            (
                DiagramsTabWidget,
                DataBaseTabWidget,
                ResultsTabWidget,
                SettingsWindow,
                ServerWindow,
                ScriptingWindow,
                DynamicEditorWorkspaceWindow,
            ),
        ):
            win.retranslate_ui()
        elif isinstance(win, SigmaAnalysisGUI):
            win.ui.retranslateUi(win)
            win.update_time_label()
        elif isinstance(
            win,
            (
                AboutDialogueGuiGUI,
                GridAnalysisGUI,
                RosetaExplorerGUI,
                OperatorView,
                CompiledArraysWindow,
                ProceduralGridWindow,
                CgmesExportDialogue,
                PsseExportDialogue,
                DgsExportDialogue,
                MatpowerExportDialogue,
                UcteExportDialogue,
                PlotDialogue,
            ),
        ):
            win.ui.retranslateUi(win)
        else:
            pass

    def retranslate_ui(self) -> None:
        """
        Reapply Qt translations to the main window and every window managed or referenced by it.

        :returns: None.
        """
        self.ui.retranslateUi(self)
        self.diagrams_tab.retranslate_ui()
        self.database_tab.retranslate_ui()
        self.results_tab.retranslate_ui()
        self.scripting_window.retranslate_ui()
        self.dynamic_editor_workspace.retranslate_ui()

        # Retranslate any additional detached/secondary dynamic editor workspaces in the session.
        workspace: DynamicEditorWorkspaceWindow
        for workspace in self.dynamic_editor_workspace_session.get_open_workspaces():
            if workspace is not self.dynamic_editor_workspace and is_dialog_available(workspace):
                workspace.retranslate_ui()
            else:
                pass

        self.window_manager.update_tab_title(self.diagrams_tab, self.tr("Grid"))
        self.window_manager.update_tab_title(self.database_tab, self.tr("Data"))
        self.window_manager.update_tab_title(self.dynamic_editor_workspace, self.tr("Dynamic Editor"))
        self.window_manager.update_tab_title(self.scripting_window, self.tr("Scripting"))
        self.window_manager.update_tab_title(self.results_tab, self.tr("Results"))
        self.window_manager.update_tab_title(self.settings_window, self.tr("Settings"))
        self.settings_window.retranslate_ui()
        self.server_window.retranslate_ui()

        # Retranslate all secondary windows managed by WindowManager and direct window references.
        managed_window: QtWidgets.QMainWindow | QtWidgets.QDialog
        for managed_window in self.window_manager.get_all_windows():
            self._retranslate_secondary_window(managed_window)

        plot_dialog: QtWidgets.QDialog | QtWidgets.QMainWindow
        for plot_dialog in list(self._open_plot_dialogs):
            self._retranslate_secondary_window(plot_dialog)

        direct_windows: list[QtWidgets.QWidget | None] = [
            self.compiled_arrays_window,
            self.procedural_grid_window,
            self.cgmes_dialogue,
            self.psse_export_dialogue,
            self.dgs_export_dialogue,
            self.matpower_export_dialogue,
            self.ucte_export_dialogue,
        ]
        direct_window: QtWidgets.QWidget | None
        for direct_window in direct_windows:
            if direct_window is not None:
                self._retranslate_secondary_window(direct_window)
            else:
                pass

        restore_action_shortcut_states(self, self._action_shortcut_states)
        self.refresh_runtime_translations()
        QtCore.QTimer.singleShot(0, self.refresh_translated_layouts)

    def changeEvent(self, event: QtCore.QEvent) -> None:
        """
        Refresh the generated UI text after one Qt language change event.

        Qt only emits the language-change notification. The main window must
        re-run the generated ``retranslateUi()`` function explicitly so every
        Designer-owned label, menu and tab title is rebuilt in the new language.

        :param event: Incoming Qt change event.
        :returns: None.
        """
        QtWidgets.QMainWindow.changeEvent(self, event)

        if event.type() == QtCore.QEvent.Type.LanguageChange:
            self.retranslate_ui()
        else:
            pass

    def refresh_translated_layouts(self) -> None:
        """Refresh splitter geometry after translated text updates.

        :returns: None.
        """
        refresh_translated_splitter_layouts(root_widget=self)

    def LOCK_UI(self, val: bool = True) -> None:
        """
        Simple locking of the UI
        :param val: True : Locks the UI / False: Unlocks the UI
        """
        self.ui.mainTabWidget.setEnabled(not val)
        self.ui.menuBar.setEnabled(not val)
        self.ui.toolBar.setEnabled(not val)
        operator_view_window: QtWidgets.QMainWindow | QtWidgets.QDialog | None = self.window_manager.get(
            key='operator_view',
        )
        if isinstance(operator_view_window, QtWidgets.QWidget):
            # The operator window reads the circuit while the simulation owns its state.
            operator_view_window.setEnabled(not val)
        else:
            pass
        for detached_win in self.window_manager.get_detached_tab_windows():
            detached_win.setEnabled(not val)

    def lock_ui_toggle(self):
        """
        Locking UI Toggle
        :return:
        """
        if self.ui.mainTabWidget.isEnabled():
            self.LOCK_UI(True)
        else:
            ok = yes_no_question(self.tr("Unlocking the UI may cause crash depending on the conditions. Are you sure?"))
            if ok:
                if self.circuit is not None:
                    self.circuit.force_unlock()
                else:
                    pass
                self.LOCK_UI(False)
            else:
                pass

    def LOCK(self, val: bool = True) -> None:
        """
        Mark the interface as busy while a worker owns the grid state.

        :param val: Whether the main interface must show running-job controls.
        :returns: None.
        """

        # Show the running-job controls while leaving the GUI available for
        # inspection and normal interaction.
        self.ui.progress_frame.setVisible(val)
        self.ui.progress_frame.setEnabled(True)
        self.ui.cancelButton.setEnabled(val)

        self.LOCK_UI(val)

    def UNLOCK(self) -> None:
        """
        Unlock the interface when no worker is still active.

        :returns: None.
        """
        if not self.any_thread_running():
            if self.circuit is not None and self.circuit.is_simulation_locked():
                self.circuit.force_unlock()
            else:
                pass
            self.LOCK(False)
        else:
            pass

    def is_qt_child_window(self, window: QtWidgets.QWidget) -> bool:
        """
        Check whether a top-level widget belongs to this main window through Qt parenting.

        :param window: Candidate top-level widget.
        :returns: True if the widget has this main GUI in its parent chain.
        """
        is_child_window: bool = False
        parent_widget: QtWidgets.QWidget | None = window.parentWidget()

        while parent_widget is not None and not is_child_window:
            if parent_widget is self:
                is_child_window = True
            else:
                parent_widget = parent_widget.parentWidget()

        return is_child_window

    @property
    def multiverse(self) -> MultiVerse:
        return self._multiverse

    @multiverse.setter
    def multiverse(self, val: MultiVerse):
        self._multiverse = val
        self.invalidate_compiled_arrays()
        self.scenario_tree_model = ScenarioTreeModel(multiverse=val)
        self.diagrams_tab.ui.multiverseTreeView.setModel(self.scenario_tree_model)
        selection_model = self.diagrams_tab.ui.multiverseTreeView.selectionModel()

        # A loaded multiverse should present the whole scenario tree immediately.
        self.diagrams_tab.ui.multiverseTreeView.expandAll()

        # Restore the saved active scenario visually so the tree selection matches the
        # multiverse current_node/current_model pair as soon as the model is assigned.
        current_index = self.scenario_tree_model.index_for_node(val.current_node)
        if current_index.isValid():
            self.diagrams_tab.ui.multiverseTreeView.setCurrentIndex(current_index)
            if selection_model is not None:
                selection_model.select(
                    current_index,
                    QtCore.QItemSelectionModel.SelectionFlag.ClearAndSelect
                    | QtCore.QItemSelectionModel.SelectionFlag.Rows,
                )
            self.diagrams_tab.ui.multiverseTreeView.scrollTo(current_index)

    @property
    def circuit(self) -> MultiCircuit:
        return self.multiverse.current_model

    @circuit.setter
    def circuit(self, val: MultiCircuit):
        if isinstance(val, MultiCircuit):
            self.multiverse = MultiVerse(current_model=val)
            self.diagrams_tab.ui.activeScenarioLabel.setText(f"Current: {val.name}")
        else:
            print("Setting circuit with None...")

    @property
    def file_name(self) -> str:
        """
        Get the current file name
        :return: str
        """
        return self._file_name

    def _update_window_title(self) -> None:
        """
        Update the main window title using the latest loaded or saved file name.

        :return: None.
        """
        # Display the clipped file name when a file is active; otherwise fall back to the version title.
        if isinstance(self._file_name, str) and len(self._file_name.strip()) > 0:
            base_name: str = os.path.basename(self._file_name.strip())
            if len(base_name) > 80:
                clipped_name: str = base_name[:80]
            else:
                clipped_name = base_name
            self.setWindowTitle(
                self.tr("VeraGrid {version} - {file_name}").format(
                    version=__VeraGrid_VERSION__,
                    file_name=clipped_name,
                )
            )
        else:
            self.setWindowTitle(self.tr("VeraGrid {version}").format(version=__VeraGrid_VERSION__))

    @file_name.setter
    def file_name(self, val: str):
        """
        Set the current file name
        :param val: file name
        """
        self._file_name = val
        if not isinstance(self._file_name, list):
            self.settings_window.set_file_info_text(self._file_name)
        else:
            self.settings_window.set_file_info_text("")
        self._update_window_title()

    def register_open_plot_dialog(self, dialog: QtWidgets.QDialog | QtWidgets.QMainWindow) -> None:
        """
        Track one open plot dialog and clean up its reference upon destruction.

        :param dialog: Plot dialog instance.
        :return: None.
        """
        # Ensure that dialog is only tracked once to prevent duplicate listeners
        if dialog not in self._open_plot_dialogs:
            self._open_plot_dialogs.append(dialog)
            # Connect the destroyed signal directly to the slot without lambdas
            dialog.destroyed.connect(self._unregister_open_plot_dialog)

    def _unregister_open_plot_dialog(self, dialog_obj: QtCore.QObject | None = None) -> None:
        """
        Remove a destroyed plot dialog from active tracking.

        :param dialog_obj: Qt object being destroyed, or None.
        :return: None.
        """
        # Rebuild tracked dialogs list, pruning the destroyed instance and any invalid widgets
        cleaned_dialogs: list[QtWidgets.QDialog | QtWidgets.QMainWindow] = list()
        dialog_item: QtWidgets.QDialog | QtWidgets.QMainWindow
        for dialog_item in self._open_plot_dialogs:
            if dialog_item is not dialog_obj and is_dialog_available(dialog_item):
                cleaned_dialogs.append(dialog_item)
        self._open_plot_dialogs = cleaned_dialogs

    def _focus_main_tab(self, widget: QtWidgets.QWidget) -> None:
        """
        Focus a registered main tab, raising its floating window when detached.

        :param widget: Registered tab widget.
        :return: None.
        """
        if self.window_manager.is_tab_detached(widget):
            self.window_manager.detach_tab(widget)
        else:
            tab_index: int = self.ui.mainTabWidget.indexOf(widget)
            if tab_index >= 0:
                self.ui.mainTabWidget.setCurrentIndex(tab_index)
            else:
                pass

    def create_dynamic_editor_workspace(self, show_tree: bool = False) -> DynamicEditorWorkspaceWindow:
        """
        Create one dynamic-editor workspace owned by this main GUI.

        :param show_tree: Whether the workspace should show its device tree.
        :return: Newly created workspace window.
        """
        workspace: DynamicEditorWorkspaceWindow = DynamicEditorWorkspaceWindow(
            session=self.dynamic_editor_workspace_session,
        )
        workspace.set_tree_visible(show_tree)
        workspace.show()
        workspace.raise_()
        workspace.activateWindow()
        return workspace

    def open_dynamic_editor(
            self,
            api_object: ALL_DEV_TYPES,
            circuit: MultiCircuit,
            preferred_mode: DynamicSimulationMode | None = None,
            target_workspace: DynamicEditorWorkspaceWindow | None = None,
            show_tree: bool = False,
    ) -> DynamicEditorTab | None:
        """
        Open one dynamic editor in this main GUI workspace session.

        :param api_object: Device or template to edit.
        :param circuit: Circuit that owns the device.
        :param preferred_mode: Explicit requested mode, if any.
        :param target_workspace: Preferred destination workspace.
        :param show_tree: Whether the destination workspace should show its tree panel.
        :return: Open editor page or ``None`` when no dynamic editor exists.
        """
        workspace: DynamicEditorWorkspaceWindow | None = (
            target_workspace
            if target_workspace is not None
            else self.dynamic_editor_workspace_session.get_last_active_workspace()
        )
        if workspace is None:
            workspace = self.dynamic_editor_workspace
        else:
            pass

        workspace.set_tree_visible(show_tree)
        if workspace is self.dynamic_editor_workspace:
            self._focus_main_tab(workspace)
        else:
            workspace.show()
            workspace.raise_()
            workspace.activateWindow()

        return workspace.open_dynamic_editor_for(
            api_object=api_object,
            circuit=circuit,
            preferred_mode=preferred_mode,
            target_workspace=workspace,
        )

    def open_dynamic_events(
            self,
            circuit: MultiCircuit,
            mode: DynamicSimulationMode,
            target_workspace: DynamicEditorWorkspaceWindow | None = None,
            show_tree: bool = False,
    ) -> DynamicEventsPage:
        """Open a circuit-wide events page in the shared dynamic workspace.

        :param circuit: Circuit that owns the device and event assets.
        :param mode: RMS or EMT event family requested by the caller.
        :param target_workspace: Preferred destination workspace.
        :param show_tree: Whether the destination workspace must expose its device tree.
        :return: Open global events page.
        """
        workspace: DynamicEditorWorkspaceWindow | None = target_workspace
        if workspace is None:
            workspace = self.dynamic_editor_workspace_session.get_last_active_workspace()
        else:
            pass
        if workspace is None:
            workspace = self.dynamic_editor_workspace
        else:
            pass

        workspace.set_tree_visible(visible=show_tree)
        if workspace is self.dynamic_editor_workspace:
            self._focus_main_tab(workspace)
        else:
            workspace.show()
            workspace.raise_()
            workspace.activateWindow()
        return workspace.open_dynamic_events_for(
            circuit=circuit,
            mode=mode,
            target_workspace=workspace,
        )

    def get_simulation_threads(self) -> List[GcThread]:
        """
        Get all threads that has to do with simulation
        :return: list of simulation threads
        """

        all_threads = list(self.session.threads.values())

        return all_threads

    def get_process_threads(self) -> List[QtCore.QThread | None]:
        """
        Get all threads that has to do with processing
        :return: list of process threads
        """
        # NodeGroupsDriver is a synchronous SimulationDriverTemplate, not a QThread.
        all_threads: List[QtCore.QThread | None] = [self.open_file_thread_object,
                                                    self.save_file_thread_object,
                                                    self.delete_and_reduce_driver,
                                                    self.export_all_thread_object,
                                                    self.file_sync_thread,
                                                    self.server_driver,
                                                    ]
        all_threads += list(self._remote_jobs.values())
        models_dialogue = self.database_tab.models_input_dialogue
        if models_dialogue is not None and models_dialogue.process_thread is not None:
            all_threads.append(models_dialogue.process_thread)
        else:
            pass
        return all_threads

    def get_all_threads(self) -> List[QtCore.QThread | None]:
        """
        Get all threads
        :return: list of all threads
        """
        all_threads: List[QtCore.QThread | None] = self.get_simulation_threads() + self.get_process_threads()
        return all_threads

    def stop_project_threads(self) -> bool:
        """
        Request all known GUI worker threads to stop without killing Python threads.

        :return: ``True`` when every known worker has stopped.
        """
        all_stopped: bool = True
        thread: GcThread | QtCore.QThread | None
        for thread in self.get_all_threads():
            if thread is not None:
                if thread.isRunning():
                    if isinstance(thread, (GcThread, RemoteJobDriver, ServerDriver, syncdrv.FileSyncThread,
                                           filedrv.FileOpenThread, ModelsProcessThread)):
                        thread.cancel()
                    else:
                        pass
                    thread.quit()
                    stopped: bool = thread.wait(5000)
                else:
                    stopped = thread.wait(5000)

                if stopped:
                    pass
                else:
                    all_stopped = False
            else:
                pass

        return all_stopped

    def stop_all_threads(self) -> bool:
        """Stop the application workers before shutdown.

        :return: Whether every worker stopped.
        """
        return self.diagrams_tab.stop_all_threads() and self.stop_project_threads()

    def any_thread_running(self) -> bool:
        """
        Checks if any thread is running
        :return: True/False
        """
        val = False

        # this list cannot be created only once, because the None will be copied
        # instead of being a pointer to the future value like it would in a typed language
        all_threads = self.get_all_threads()

        for thr in all_threads:
            if thr is not None:
                if thr.isRunning():
                    return True
        return val

    def clear_stuff_running(self) -> None:
        """
        This clears the list of stuff running right now
        this list blocks new executions of the same threads.
        Cleaning is useful if a particular thread crashes and you want to retry.
        """
        self.stuff_running_now.clear()

    def get_simulation_start(self) -> int:
        """
        Get the start simulation index
        """
        return self.simulation_start_index

    def get_simulation_end(self) -> int:
        """
        Get the end simulation index
        """
        return self.simulation_end_index

    def setup_sim_indices(self, st: int, en: int):
        """
        Set the simulation indices
        :param st: start index
        :param en: end index
        """
        self.simulation_start_index = st
        self.simulation_end_index = en

    def get_diagram_slider_index(self) -> Union[int, None]:
        """
        Get the diagram slider value
        :return: [None, int]
        """
        diagram = self.diagrams_tab.get_selected_diagram_widget()
        if diagram is not None:
            return diagram.get_time_index()
        else:
            return None

    def get_current_diagram_study(self) -> SimulationTypes | None:
        """Return the selected diagram's result study.

        :return: Study type, or None when no diagram is selected.
        """
        diagram = self.diagrams_tab.get_selected_diagram_widget()
        if diagram is not None:
            return diagram.results_combo.currentData()
        else:
            return None

    def get_db_slider_index(self) -> Union[int, None]:
        """
        Get the db slider value
        :return: [None, int]
        """
        idx = self.database_tab.ui.db_step_slider.value()
        return idx if idx > -1 else None

    def setup_time_sliders(self):
        """
        Setup the time sliders
        """
        if self.circuit.has_time_series:
            self.database_tab.ui.db_step_slider.setRange(-1, self.circuit.get_time_number() - 1)
        else:
            self.database_tab.ui.db_step_slider.setRange(-1, -1)
        self.database_tab.ui.db_step_slider.setValue(-1)
        for diagram in self.diagrams_tab.diagram_widgets_list:
            self.diagrams_tab.changed_study(diagram)

    def update_date_dependent_combos(self):
        """
        update the drop down menus that display dates
        """
        if self.circuit.time_profile is not None:
            mdl = gf.get_list_model([str(e) for e in self.circuit.time_profile])
            # setup profile sliders
            t = len(self.circuit.time_profile) - 1
            self.setup_sim_indices(0, t)

        else:
            mdl = QtGui.QStandardItemModel()
            self.setup_sim_indices(-1, -1)
        self.settings_window.set_vs_departure_target_model(mdl)
        self.setup_time_sliders()

    def update_from_to_list_views(self):
        """
        Update the exchange area, countries, etc... dependent combos
        """
        from_type, to_type = self.settings_window.get_from_to_exchange_types()
        same_type = from_type == to_type

        devs_from = self.circuit.get_elements_by_type(from_type)
        mdl1 = gf.get_list_model([str(elm) for elm in devs_from], checks=True)

        devs_to = self.circuit.get_elements_by_type(to_type)
        mdl2 = gf.get_list_model([str(elm) for elm in devs_to], checks=True)

        if len(devs_from) > 1 and same_type:
            mdl1.item(0).setCheckState(QtCore.Qt.CheckState.Checked)
            mdl2.item(1).setCheckState(QtCore.Qt.CheckState.Checked)

        self.settings_window.set_from_to_list_models(from_model=mdl1, to_model=mdl2)

    def fix_generators_active_based_on_the_power(self, ask_before=True):
        """
        set the generators active based on the active power values
        :return:
        """

        if ask_before:
            ok = yes_no_question("This action sets the generation active profile based on the active power profile "
                                 "such that ig a generator active power is zero, the active value is false",
                                 "Set generation active profile")
        else:
            ok = True

        if ok:
            self.circuit.set_generators_active_profile_from_their_active_power()
            self.circuit.set_batteries_active_profile_from_their_active_power()

    def fix_loads_active_based_on_the_power(self, ask_before=True):
        """
        set the loads active based on the active power values
        :return:
        """

        if ask_before:
            ok = yes_no_question("This action sets the generation active profile based on the active power profile "
                                 "such that ig a generator active power is zero, the active value is false",
                                 "Set generation active profile")
        else:
            ok = True

        if ok:
            self.circuit.set_loads_active_profile_from_their_active_power()

    def get_preferred_engine(self) -> EngineType:
        """
        Get the currently selected engine
        :return: EngineType
        """
        return self.settings_window.get_selected_engine()

    def about_box(self):
        """
        Display about box
        :return:
        """
        self.show_dialogue(win=AboutDialogueGuiGUI(parent=self), key="about")

    @property
    def analysis_dialogue(self) -> GridAnalysisGUI | None:
        """
        Grid analysis dialogue managed via WindowManager.

        :return: Active GridAnalysisGUI instance or None.
        """
        dialog: QtWidgets.QMainWindow | QtWidgets.QDialog | None = self.window_manager.get("analysis_dialogue")
        if isinstance(dialog, GridAnalysisGUI) and is_dialog_available(dialog):
            return dialog
        return None

    @staticmethod
    def show_online_docs():
        """
        Open the online documentation in a web browser
        """
        webbrowser.open('https://veragrid.readthedocs.io/en/latest/', new=2)

    @staticmethod
    def show_online_chat():
        """
        Open the online chat in a web browser
        """
        webbrowser.open('https://matrix.to/#/#veragrid:matrix.org', new=2)

    @staticmethod
    def report_a_bug():
        """
        Open the online github issues in a web browser
        """
        webbrowser.open('https://github.com/SanPen/VeraGrid/issues', new=2)

    def auto_rate_branches(self):
        """
        Rate the Branches that do not have rate
        """

        branches = self.circuit.get_branches()

        if len(branches) > 0:
            _, pf_results = self.session.power_flow

            if pf_results is not None:
                factor, override_values = self.settings_window.get_branch_rating_info()

                for i, branch in enumerate(branches):

                    S = pf_results.Sf[i]

                    if branch.rate < 1e-3 or override_values:
                        r = np.round(abs(S) * factor, 1)
                        branch.rate = r if r > 0.0 else 1.0
                    else:
                        pass  # the rate is ok

            else:
                info_msg('Run a power flow simulation first.\nThe results are needed in this function.')

        else:
            warning_msg('There are no Branches!')

    def detect_transformers(self):
        """
        Detect which Branches are transformers
        """
        if len(self.circuit.lines) > 0:

            blocked: list[str] = list()
            for elm in list(self.circuit.lines):

                v1 = elm.bus_from.Vnom
                v2 = elm.bus_to.Vnom

                if abs(v1 - v2) > 1.0:
                    if self.circuit.convert_line_to_transformer(elm) is None:
                        blocked.append(elm.name)
                    else:
                        pass
                else:

                    pass  # is a line
            if blocked:
                warning_msg(self.tr('Could not convert referenced lines: {names}').format(names=', '.join(blocked)))
            else:
                pass

        else:
            warning_msg('There are no Branches!')

    def set_cancel_state(self) -> None:
        """
        Cancel whatever's going on that can be canceled
        @return:
        """

        reply: bool = yes_no_question(
            text=self.tr('Are you sure that you want to cancel the simulation?'),
            title='Message',
            parent=self,
        )

        if reply:
            # send the cancel state to whatever it is being executed

            for drv in self.get_all_threads():
                if drv is not None:
                    if isinstance(drv, GcThread):
                        drv.cancel()
                    else:
                        pass
                else:
                    pass
        else:
            pass

    def display_dynamic_models_editor(self) -> None:
        """
        Display the dynamic models editor workspace with the tree panel visible.

        :return: None.
        """
        workspace: DynamicEditorWorkspaceWindow | None = (
            self.dynamic_editor_workspace_session.get_last_active_workspace()
        )
        if workspace is None:
            workspace = self.dynamic_editor_workspace
        else:
            pass

        workspace.set_tree_visible(True)
        if workspace is self.dynamic_editor_workspace:
            self._focus_main_tab(workspace)
        else:
            workspace.show()
            workspace.raise_()
            workspace.activateWindow()

        workspace._set_workspace_circuit(self.circuit)

    def change_circuit_base(self):
        """
        Update the circuit base values from the UI
        """

        Sbase_new = self.settings_window.get_sbase()
        self.circuit.change_base(Sbase_new)

        self.circuit.fBase = self.settings_window.get_fbase()

    def change_circuit_name(self):
        """

        :return:
        """
        self.circuit.name = self.settings_window.get_grid_name().strip()

    def get_snapshot_circuit(self):
        """
        Get a snapshot compilation
        :return: SnapshotData instance
        """
        return compile_numerical_circuit_at(
            circuit=self.circuit, scn_idx=self.database_tab.get_time_series_scn_idx())

    @property
    def numerical_circuit(self) -> NumericalCircuit:
        """
        get the snapshot NumericalCircuit
        :return: NumericalCircuit
        """
        return self.get_snapshot_circuit()

    @property
    def islands(self) -> List[NumericalCircuit]:
        """
        get the snapshot islands
        :return: List[NumericalCircuit]
        """
        numerical_circuit = compile_numerical_circuit_at(
            circuit=self.circuit, scn_idx=self.database_tab.get_time_series_scn_idx())
        calculation_inputs = numerical_circuit.split_into_islands()
        return calculation_inputs

    def initialize_contingencies(self):
        """
        Launch the contingency planner to initialize the contingencies
        :return:
        """
        contingency_planner_dialogue: ContingencyPlannerGUI = ContingencyPlannerGUI(parent=self, grid=self.circuit)
        try:
            exec_dialog_safely(dialog=contingency_planner_dialogue)
            generated_results: bool = contingency_planner_dialogue.generated_results
            contingency_groups: list[dev.ContingencyGroup] = list(contingency_planner_dialogue.contingency_groups)
            contingencies: list[dev.Contingency] = list(contingency_planner_dialogue.contingencies)
        finally:
            delete_dialog_safely(dialog=contingency_planner_dialogue)

        # gather results
        if generated_results:
            if len(contingency_groups):
                self.circuit.contingency_groups += contingency_groups
                self.circuit.contingencies += contingencies
            else:
                info_msg(text="No contingencies were generated :/", title="Contingency planner")
        else:
            pass

    def show_toast(self, message: str, duration: int = 2000):
        """
        Show generic toast
        :param message: Message to display
        :param duration: duration in ms
        """
        self.toast_manager.show_toast(message=message, duration=duration, toast_type="veragrid")

    def show_error_toast(self, message: str, duration: int = 2000):
        """
        Show error toast
        :param message: Message to display
        :param duration: duration in ms
        """
        self.toast_manager.show_error_toast(message=message, duration=duration)

    def show_warning_toast(self, message: str, duration: int = 2000):
        """
        Show warning toast
        :param message: Message to display
        :param duration: duration in ms
        """
        self.toast_manager.show_warning_toast(message=message, duration=duration)

    def show_info_toast(self, message: str, duration: int = 2000):
        """
        Show info toast
        :param message: Message to display
        :param duration: duration in ms
        """
        self.toast_manager.show_info_toast(message=message, duration=duration)

    def get_clustering_results(self) -> Union[ClusteringResults, None]:
        """
        Get the clustering results if available
        :return: ClusteringResults or None
        """
        if self.ui.actionUse_clustering.isChecked():
            _, clustering_results = self.session.clustering

            if clustering_results is not None:
                n = len(clustering_results.time_indices)

                if n != self.settings_window.get_cluster_number():
                    error_msg("The number of clusters in the stored results is different from the specified :(\n"
                              "Run another clustering analysis.")

                    return None
                else:
                    # all ok
                    return clustering_results
            else:
                # no results ...
                self.show_warning_toast("There are no clustering results.")
                self.ui.actionUse_clustering.setChecked(False)
                return None

        else:
            # not marked ...
            return None

    def show_logs(self, logger: Logger, name="Logs", expand_all=True):
        """
        Show logger
        :param logger:
        :param name
        :param expand_all
        :return:
        """
        dlg = LogsDialogue(name=name, logger=logger, expand_all=expand_all, parent=self)
        dlg.setModal(True)
        exec_dialog_safely(dialog=dlg)

    def open_compiled_arrays_window(self) -> None:
        """Show the dedicated compiled-arrays inspection window.

        :return: None.
        """
        if self.compiled_arrays_window is None or not is_dialog_available(self.compiled_arrays_window):
            self.compiled_arrays_window = CompiledArraysWindow(main_gui=self)
            self.compiled_arrays_window.destroyed.connect(self.compiled_arrays_window_destroyed)
        else:
            self.compiled_arrays_window.setup_time_slider()
        self.compiled_arrays_window.show()
        self.compiled_arrays_window.raise_()
        self.compiled_arrays_window.activateWindow()

    def invalidate_compiled_arrays(self) -> None:
        """Clear compiled data when the active circuit changes.

        :return: None.
        """
        if self.compiled_arrays_window is not None and is_dialog_available(self.compiled_arrays_window):
            self.compiled_arrays_window.invalidate_circuit()
        else:
            pass

    def compiled_arrays_window_destroyed(self) -> None:
        """Clear the cached compiled-arrays window after native Qt destruction.

        :return: None.
        """
        self.compiled_arrays_window = None

    def import_symbolic_blocks(self, file_name: str | None = None) -> bool:
        """Import reusable symbolic templates into the open circuit.

        The editor stages ``.vgblock`` or ``.veragrid`` templates outside the
        project and commits them only when the user accepts their configuration.
        Accepted templates are then exposed by every dynamic editor associated
        with the current circuit.

        :return: None.
        """
        dialog: SymbolicBlockTemplateEditorDialog = SymbolicBlockTemplateEditorDialog(
            circuit=self.circuit,
            project_directory=self.project_directory,
            parent=self,
        )
        if isinstance(file_name, str) and file_name:
            dialog.load_source_file(file_name)
        else:
            pass
        dialog_result: int = exec_dialog_safely(dialog=dialog)
        import_accepted: bool = dialog_result == int(QtWidgets.QDialog.DialogCode.Accepted)
        if import_accepted:
            # The accepted dialogue has already registered the validated
            # templates in the circuit, so only dependent GUI views are rebuilt.
            self.dynamic_editor_workspace_session.refresh_dynamic_library_templates(
                circuit=self.circuit,
            )
            self.database_tab.view_objects_data()
        else:
            pass
        return import_accepted

    def import_oem_fmu_model(self, file_name: str | None = None) -> bool:
        """
        Import one manufacturer FMU as a reusable dynamic model template.

        The dialog configures a transient template first, so cancelling or
        rejecting invalid metadata leaves the circuit catalogue unchanged.

        :return: None.
        """
        # Build the candidate outside the canonical catalogue. The template
        # becomes project data only after the existing FMU editor validates it.
        template_number: int = self.circuit.get_fmu_templates_number() + 1
        candidate: FmuTemplate = FmuTemplate(name=f"FMU template {template_number}")
        if isinstance(file_name, str) and file_name:
            candidate.fmu_relative_path = file_name
        else:
            pass
        dialog: FmuTemplateEditorDialog = FmuTemplateEditorDialog(
            circuit=self.circuit,
            template=candidate,
            project_directory=self.project_directory,
            parent=self,
        )
        dialog_result: int = exec_dialog_safely(dialog=dialog)
        import_accepted: bool = dialog_result == int(QtWidgets.QDialog.DialogCode.Accepted)
        if import_accepted:
            # Register the validated template once, then rebuild each open
            # editor library from the circuit-owned catalogue.
            self.circuit.add_fmu_template(candidate)
            self.dynamic_editor_workspace_session.refresh_dynamic_library_templates(
                circuit=self.circuit,
            )
            self.database_tab.view_objects_data()
        else:
            pass
        return import_accepted

    def import_oem_manufacturer_native_model(
            self, worker_artifact: ManufacturerNativeWorkerArtifact | None = None,
            file_name: str | None = None) -> bool:
        """
        Import one manufacturer supplied IEEE/CIGRE DLL or shared library.

        The established importer qualifies the binary in an isolated worker
        and updates the circuit only after all contract checks succeed.

        :param worker_artifact: Optional prepared worker for native qualification.
        :return: None.
        """
        dialog: ManufacturerNativeImporterDialog = ManufacturerNativeImporterDialog(
            assets=self.circuit,
            worker_artifact=worker_artifact,
            parent=self,
        )
        if file_name:
            dialog.set_source_file(file_name)
        else:
            pass
        dialog_result: int = exec_dialog_safely(dialog=dialog)
        import_accepted: bool = dialog_result == int(QtWidgets.QDialog.DialogCode.Accepted)
        if import_accepted:
            # Qualification may create provider-backed RMS and EMT templates.
            # Refresh both the database view and every live editor catalogue.
            self.dynamic_editor_workspace_session.refresh_dynamic_library_templates(
                circuit=self.circuit,
            )
            self.database_tab.view_objects_data()
        else:
            pass
        return import_accepted

    def check_extension(self, path: str) -> bool:
        """
        Check whether a path has an accepted extension.

        :param path: File path received from the GUI or drag-and-drop event.
        :return: ``True`` when the path extension is accepted.
        """
        normalized_path: str = path.casefold()
        for ext in self.accepted_extensions:
            if normalized_path.endswith(ext.casefold()):
                return True

        return False

    def refresh_catalogue_dependent_views(self) -> None:
        """
        Rebuild GUI views that depend on the loaded catalogue.

        :return: None.
        """
        self.database_tab.setup_objects_tree()
        self.database_tab.update_time_series_scenario_combo_box()
        self.database_tab.view_objects_data()
        self.update_from_to_list_views()
        self.update_date_dependent_combos()

    def dragEnterEvent(self, event: QtGui.QDragEnterEvent) -> None:
        """
        Accept drag events only when they contain file URLs.

        :param event: Incoming Qt drag-enter event.
        :return: None.
        """
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event: QtGui.QDragMoveEvent) -> None:
        """
        Keep accepting drag-move events while the payload is a file list.

        :param event: Incoming Qt drag-move event.
        :return: None.
        """
        if event.mimeData().hasUrls():
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event: QtGui.QDropEvent) -> None:
        """
        Process files dropped on the main window.

        The handler filters unsupported extensions first, then decides whether
        the dropped payload should replace the current circuit, merge into it,
        or be treated as a plugin/license side action.

        :param event: Qt drop event containing the dragged file URLs.
        :return: None.
        """
        if event.mimeData().hasUrls():
            events = event.mimeData().urls()
            if len(events) > 0:

                file_names = list()

                any_grid_delta = False
                any_normal_grid = False

                for url in events:
                    file_name = url.toLocalFile()
                    # name, file_extension = os.path.splitext(file_name)
                    file_extension = ''.join(pathlib.Path(file_name).suffixes)
                    if self.check_extension(file_name):
                        file_names.append(file_name)

                        if file_name.endswith('.dgridcal') or file_name.endswith('.dveragrid'):
                            any_grid_delta = True
                        elif file_name.endswith('.vgplugin'):
                            self.install_plugin_now(file_name)
                            return
                        elif file_name.endswith('.license.gslv'):
                            ok, msg = install_gslv_license(file_name)
                            if ok:
                                self.show_info_toast(msg)
                            else:
                                self.show_error_toast(msg)
                            return
                        elif file_name.endswith(".xiidm.bz2"):
                            any_grid_delta = False
                            any_normal_grid = True
                        else:
                            any_normal_grid = True

                    else:
                        self.show_error_toast(
                            self.tr('The file type {file_extension} is not accepted :(').format(
                                file_extension=file_extension.lower()
                            )
                        )

                dss_files: list[str] = [name for name in file_names if name.lower().endswith('.dss')]
                if dss_files and len(file_names) != 1:
                    self.show_warning_toast(self.tr('Drop one OpenDSS master file; it will load the files it references.'))
                    return
                else:
                    pass

                if self.circuit.valid_for_simulation() > 0:

                    if any_grid_delta and not any_normal_grid:
                        # only grid deltas...
                        self.open_file_now(filenames=file_names,
                                           post_function=self.post_import_circuit)
                    else:
                        quit_msg = self.tr("Are you sure that you want to quit the current grid and open a new one?"
                                           "\n If the process is cancelled the grid will remain.")
                        reply: bool = yes_no_question(text=quit_msg, title=self.tr('Message'), parent=self)

                        if reply:
                            self.open_file_now(filenames=file_names)
                else:
                    # Just open the file
                    self.open_file_now(filenames=file_names)

    def prepare_circuit_replacement(self) -> bool:
        """Stop project work and close project-bound editors before replacement.

        :return: Whether replacement may proceed.
        """
        if any(operation in self.stuff_running_now for operation in
               (SimulationTypes.FileOpen, SimulationTypes.FileSave, SimulationTypes.ExportAll)):
            self.show_warning_toast(self.tr("Wait until file operations finish before replacing the project."))
            return False
        else:
            pass
        if not self.stop_project_threads():
            self.show_warning_toast(self.tr("Some operations are still stopping. Try again after they finish."))
            return False
        else:
            pass
        return self.dynamic_editor_workspace_session.close_all_for_project_replacement(parent=self)

    def new_project_now(self, create_default_diagrams: bool = True) -> bool:
        """
        Reset the current GUI state and create one empty project immediately.

        :param create_default_diagrams: Whether to create the default schematic
            and map diagrams for the new empty circuit.
        :return: ``True`` when the project was replaced; ``False`` when an open
            dynamic editor cancelled the replacement.
        """
        if self.prepare_circuit_replacement():
            pass
        else:
            return False

        # clear the circuit model
        self.circuit = MultiCircuit()

        # clear the file name
        self.file_name = ''

        self.diagrams_tab.remove_all_diagrams()

        self.database_tab.setup_objects_tree()
        self.database_tab.update_time_series_scenario_combo_box()

        # clear the results
        self.results_tab.ui.resultsTableView.setModel(None)
        self.results_tab.ui.resultsLogsTreeView.setModel(None)

        # clear the comments
        self.database_tab.ui.comments_textEdit.setText("")

        self.settings_window.set_grid_name("")

        analysis_dialogue: QtWidgets.QMainWindow | QtWidgets.QDialog | None = self.window_manager.get("analysis_dialogue")
        if analysis_dialogue is not None and is_dialog_available(dialog=analysis_dialogue):
            analysis_dialogue.close()

        self.clear_stuff_running()
        self.clear_results()

        if create_default_diagrams:
            self.diagrams_tab.add_complete_bus_branch_diagram()
            self.diagrams_tab.add_map_diagram()
            self.diagrams_tab.set_diagram_widget(self.diagrams_tab.diagram_widgets_list[0])

        return True

    def new_project(self) -> None:
        """
        Prompt the user before replacing the current project with an empty one.

        :return: None.
        """
        if self.circuit.valid_for_simulation() > 0:
            quit_msg = self.tr("Are you sure that you want to quit the current grid and create a new one?")
            reply: bool = yes_no_question(text=quit_msg, title=self.tr('Message'), parent=self)

            if reply:
                self.new_project_now(create_default_diagrams=True)

    def open_file(self) -> None:
        """
        Prompt for one grid file and start the threaded open workflow.

        :return: None.
        """
        if self.server_driver.is_running():
            self.open_server_file_dialogue()
        elif ('file_save' not in self.stuff_running_now) and ('file_open' not in self.stuff_running_now):
            self.clear_remote_database_context()
            if self.circuit.valid_for_simulation() > 0:
                quit_msg = self.tr("Are you sure that you want to quit the current grid and open a new one?"
                                   "\n If the process is cancelled the grid will remain.")
                reply: bool = yes_no_question(text=quit_msg, title=self.tr('Message'), parent=self)

                if reply:
                    self.open_file_threaded()
                else:
                    pass
            else:
                # Just open the file
                self.open_file_threaded()

        else:
            warning_msg(self.tr('There is a file being processed now.'))

    def open_server_file_dialogue(self) -> None:
        """
        Open the server-side file browser dialogue.

        :return: None.
        """
        server_file_dialogue: ServerFileDialogue = ServerFileDialogue(parent=self, app=self)
        exec_dialog_safely(dialog=server_file_dialogue)

    def clear_remote_database_context(self) -> None:
        """
        Forget the current remote database selection context.

        :return: None.
        """
        self.remote_database_file_idtag = ""
        self.remote_database_model_idtag = ""
        self.remote_database_file_name = ""
        self.remote_database_baseline_multiverse = None
        self._pending_remote_database_context = None

    @staticmethod
    def _load_multiverse_from_path(file_name: str) -> MultiVerse:
        """
        Load one VeraGrid archive synchronously and require a multiverse payload.

        :param file_name: VeraGrid archive path.
        :return: Parsed multiverse instance.
        """
        file_handler = FileOpen(file_name=file_name)
        file_handler.open()

        if file_handler.multiverse is None:
            raise ValueError("Remote database file did not contain a multiverse payload")

        return file_handler.multiverse

    @staticmethod
    def _iter_multiverse_nodes(node: ScenarioNode) -> list[ScenarioNode]:
        """
        Flatten one scenario subtree into a node list.

        :param node: Root node to walk.
        :return: Depth-first list of nodes.
        """
        data = [node]

        child: ScenarioNode
        for child in node.children:
            data.extend(VeraGridMainGUI._iter_multiverse_nodes(child))

        return data

    @staticmethod
    def _find_multiverse_node_by_model_idtag(multiverse: MultiVerse, model_idtag: str) -> ScenarioNode | None:
        """
        Find one multiverse node by its model idtag.

        :param multiverse: MultiVerse to search.
        :param model_idtag: Model identifier.
        :return: Matching scenario node or ``None``.
        """
        if len(model_idtag.strip()) == 0:
            return multiverse.current_node

        root_node: ScenarioNode
        for root_node in multiverse.root_nodes:
            node: ScenarioNode
            for node in VeraGridMainGUI._iter_multiverse_nodes(root_node):
                if node.circuit.idtag == model_idtag:
                    return node
                else:
                    pass

        return None

    @staticmethod
    def _are_circuits_equal(circuit_a: MultiCircuit, circuit_b: MultiCircuit) -> bool:
        """
        Compare two circuits for semantic equality.

        :param circuit_a: First circuit.
        :param circuit_b: Second circuit.
        :return: ``True`` when they match.
        """
        equal, _logger = circuit_a.compare_circuits(grid2=circuit_b)
        return equal

    def _download_remote_multiverse(self, file_idtag: str) -> MultiVerse:
        """
        Download one full remote database file and parse it as a multiverse.

        :param file_idtag: Remote file identifier.
        :return: Parsed multiverse snapshot.
        """
        with tempfile.NamedTemporaryFile(delete=False, suffix=".veragrid") as tmp_file:
            temp_path: str = tmp_file.name

        try:
            self.server_driver.download_database_file(
                file_idtag=file_idtag,
                target_path=temp_path,
                model_idtag="",
                base_only=False,
            )
            return self._load_multiverse_from_path(file_name=temp_path)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            else:
                pass

    def _store_remote_model_into_multiverse(self,
                                            multiverse: MultiVerse,
                                            model_idtag: str,
                                            circuit: MultiCircuit) -> None:
        """
        Replace one model inside a remote multiverse snapshot.

        :param multiverse: Target multiverse.
        :param model_idtag: Model identifier to replace.
        :param circuit: New full composed circuit for that model.
        :return: None.
        """
        node = self._find_multiverse_node_by_model_idtag(multiverse=multiverse, model_idtag=model_idtag)

        if node is None:
            raise ValueError(f"Remote model '{model_idtag}' was not found in the selected file")

        multiverse._store_composed_node_data(node=node, composed=circuit.copy())
        multiverse._set_active_node(node)

    def load_remote_database_entry(self,
                                   file_idtag: str,
                                   file_name: str,
                                   model_idtag: str = "",
                                   base_only: bool = False) -> None:
        """
        Download one remote database entry and route it through the normal open workflow.

        :param file_idtag: Remote file identifier.
        :param file_name: Remote file name.
        :param model_idtag: Optional remote model identifier.
        :param base_only: Download only the base model when ``True``.
        :return: None.
        """
        with tempfile.NamedTemporaryFile(delete=False, suffix=".veragrid") as tmp_file:
            temp_path: str = tmp_file.name

        baseline_multiverse: MultiVerse | None = None

        if len(model_idtag.strip()) == 0 and not base_only:
            baseline_temp_path = temp_path
        else:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".veragrid") as baseline_tmp_file:
                baseline_temp_path = baseline_tmp_file.name

        self.server_driver.download_database_file(
            file_idtag=file_idtag,
            target_path=temp_path,
            model_idtag=model_idtag,
            base_only=base_only,
        )

        if baseline_temp_path != temp_path:
            self.server_driver.download_database_file(
                file_idtag=file_idtag,
                target_path=baseline_temp_path,
                model_idtag="",
                base_only=False,
            )
        else:
            pass

        try:
            baseline_multiverse = self._load_multiverse_from_path(file_name=baseline_temp_path)
        finally:
            if baseline_temp_path != temp_path and os.path.exists(baseline_temp_path):
                os.unlink(baseline_temp_path)
            else:
                pass

        self._temporary_remote_download_paths.append(temp_path)
        self._pending_remote_database_context = {
            "file_idtag": file_idtag,
            "file_name": file_name,
            "model_idtag": model_idtag,
            "base_only": base_only,
            "baseline_multiverse": baseline_multiverse,
        }
        self.open_file_now(filenames=temp_path)

    def save_remote_database_entry(self, file_idtag: str, file_name: str, model_idtag: str = "") -> None:
        """
        Save the current project back into one remote database file or model.

        :param file_idtag: Remote file identifier.
        :param file_name: Remote file name.
        :param model_idtag: Optional remote model identifier.
        :return: None.
        """
        with tempfile.NamedTemporaryFile(delete=False, suffix=".veragrid") as tmp_file:
            temp_path: str = tmp_file.name

        try:
            self.circuit.comments = self.database_tab.ui.comments_textEdit.toPlainText()
            options = self.get_file_save_options()

            if len(model_idtag.strip()) == 0:
                saver = filedrv.FileSave(
                    circuit=self.circuit,
                    multiverse=self.multiverse,
                    file_name=temp_path,
                    options=options,
                )
                saver.save()
            else:
                if self.remote_database_baseline_multiverse is None:
                    raise ValueError("No remote baseline is loaded for model-level save")

                baseline_node = self._find_multiverse_node_by_model_idtag(
                    multiverse=self.remote_database_baseline_multiverse,
                    model_idtag=model_idtag,
                )
                if baseline_node is None:
                    raise ValueError(f"Loaded baseline model '{model_idtag}' was not found")

                latest_remote_multiverse = self._download_remote_multiverse(file_idtag=file_idtag)
                latest_remote_node = self._find_multiverse_node_by_model_idtag(
                    multiverse=latest_remote_multiverse,
                    model_idtag=model_idtag,
                )
                if latest_remote_node is None:
                    raise ValueError(f"Current remote model '{model_idtag}' was not found")

                baseline_circuit = self.remote_database_baseline_multiverse.checkout(baseline_node)
                latest_remote_circuit = latest_remote_multiverse.checkout(latest_remote_node)
                merged_circuit = self.circuit.copy()

                if not self._are_circuits_equal(circuit_a=baseline_circuit, circuit_b=latest_remote_circuit):
                    merge_dialogue = GridMergeDialogue(
                        grid=latest_remote_circuit.copy(),
                        diff=merged_circuit,
                    )
                    exec_dialog_safely(dialog=merge_dialogue)

                    if not merge_dialogue.merged_grid:
                        self.show_info_toast(self.tr("Server save cancelled."))
                        return

                    merged_circuit = merge_dialogue.grid

                self._store_remote_model_into_multiverse(
                    multiverse=latest_remote_multiverse,
                    model_idtag=model_idtag,
                    circuit=merged_circuit,
                )
                latest_remote_multiverse.commit_current()

                saver = filedrv.FileSave(
                    circuit=latest_remote_multiverse.current_model,
                    multiverse=latest_remote_multiverse,
                    file_name=temp_path,
                    options=options,
                )
                saver.save()
                self.remote_database_baseline_multiverse = latest_remote_multiverse

            self.server_driver.replace_database_file(
                file_idtag=file_idtag,
                source_path=temp_path,
                upload_file_name=file_name,
            )
            self.remote_database_file_idtag = file_idtag
            self.remote_database_file_name = file_name
            self.remote_database_model_idtag = model_idtag
            self.show_info_toast(self.tr("Server file saved."))
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            else:
                pass

    def delete_remote_database_file(self, file_idtag: str) -> None:
        """
        Delete one remote database file and clear the local remote context if needed.

        :param file_idtag: Remote file identifier.
        :return: None.
        """
        self.server_driver.delete_database_file(file_idtag=file_idtag)

        if self.remote_database_file_idtag == file_idtag:
            self.clear_remote_database_context()
        else:
            pass

        self.show_info_toast(self.tr("Server file deleted."))

    def delete_remote_database_model(self, file_idtag: str, model_idtag: str) -> None:
        """
        Delete one remote model and clear the local remote context if needed.

        :param file_idtag: Remote file identifier.
        :param model_idtag: Remote model identifier.
        :return: None.
        """
        self.server_driver.delete_database_model(file_idtag=file_idtag, model_idtag=model_idtag)

        if self.remote_database_file_idtag == file_idtag and self.remote_database_model_idtag == model_idtag:
            self.remote_database_model_idtag = ""
        else:
            pass

        self.show_info_toast(self.tr("Server model deleted."))

    def cleanup_temporary_remote_downloads(self) -> None:
        """
        Remove every temporary file downloaded from the remote database API.

        :return: None.
        """
        temp_path: str
        for temp_path in self._temporary_remote_download_paths:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
            else:
                pass

        self._temporary_remote_download_paths = list()

    def open_file_threaded(self,
                           post_function: Callable[[], None] | None = None,
                           allow_diff_file_format: bool = False,
                           title: str = 'Open file') -> None:
        """
        Ask the user for one file selection and open it in a worker thread.

        :param post_function: Optional callback executed when the open thread
            finishes successfully.
        :param allow_diff_file_format: Allow loading VeraGrid diff files?
        :param title: Caption shown by the file selection dialogue.
        :return: None.
        """

        files_types = "*.gridcal *.veragrid "

        if allow_diff_file_format:
            files_types += "*.dgridcal *.dveragrid "

        files_types += "*.gch5 *.xlsx *.xls *.sqlite *.dgs *.iidm *.xiidm"
        files_types += "*.m *.matpower *.raw *.RAW *.rawx *.uct *.json *.ejson2 *.ejson3 *.xml *.dss "
        files_types += "*.zip *.dpx *.pwf *.epc *.EPC *.ech *.dta *.nc *.hdf5 *.p"

        dialogue = QtWidgets.QFileDialog(None,
                                         caption=self.tr(title),
                                         directory=self.project_directory,
                                         filter=self.tr("Formats ({files_types})").format(files_types=files_types))
        dialogue.setFileMode(QtWidgets.QFileDialog.FileMode.ExistingFiles)

        if exec_dialog_safely(dialog=dialogue):
            filenames = dialogue.selectedFiles()
            self.open_file_now(filenames, post_function)

    def open_file_now(self, filenames: Union[str, List[str]],
                      post_function: Union[None, Callable[[], None]] = None,
                      bool_prompt_to_ask_if_unclear: bool = True,
                      options: filedrv.FileOpenOptions | None = None) -> bool:
        """
        Start loading one or more files without prompting for confirmation first.

        :param filenames: File path or list of file paths. Multiple entries are
            allowed for multi-file formats such as CIM TP/EQ packages.
        :param post_function: Optional callback executed once the open thread
            finishes.
        :param bool_prompt_to_ask_if_unclear: When ``True``, ambiguous file
            extensions such as ``.xml`` or ``.zip`` open one selector dialogue.
        :param options: Optional preselected file format and import settings.
        :return: Whether a file-opening worker was started.
        """
        if (self._file_open_finishing or SimulationTypes.FileOpen in self.stuff_running_now
                or (self.open_file_thread_object is not None and self.open_file_thread_object.isRunning())):
            self.show_warning_toast(self.tr("A file is already being opened. Wait until it finishes."))
            return False
        else:
            pass
        normalized_filenames: List[str]
        if isinstance(filenames, str):
            normalized_filenames = [filenames]
        else:
            normalized_filenames = filenames

        if len(normalized_filenames) > 0:

            for f_name in normalized_filenames:
                if not os.path.exists(f_name):
                    self.show_warning_toast(self.tr("The file does not exist: {file_name}").format(file_name=f_name))
                    return False

            selected_file_name: str = normalized_filenames[0]

            # Store the selected directory immediately, but keep the current
            # project's filename until the loaded circuit is accepted. This
            # preserves the old project identity if a dynamic editor cancels
            # the replacement after parsing has completed.
            self.project_directory = os.path.dirname(selected_file_name)

            # lock the ui
            self.LOCK()

            options_provided: bool = options is not None
            if options is None:
                options = filedrv.FileOpenOptions()
            else:
                pass

            file_name = normalized_filenames if len(normalized_filenames) > 1 else normalized_filenames[0]

            # try to determine the file type
            if options.file_type is None:
                options.file_type = determine_file_type(file_name)
            else:
                pass

            if options.file_type is None and bool_prompt_to_ask_if_unclear:
                file_selector: FileTypeSelector = FileTypeSelector(file_name=file_name)
                try:
                    exec_dialog_safely(dialog=file_selector)
                    options.file_type = file_selector.file_type
                    selection_accepted: bool = file_selector.was_accepted
                finally:
                    delete_dialog_safely(dialog=file_selector)

                if not selection_accepted or options.file_type is None:
                    self.UNLOCK()
                    return False
                elif options.file_type == FileType.CGMES:
                    cgmes_import_dialogue: CgmesImportDialogue = CgmesImportDialogue(app=self, options=options, filenames=normalized_filenames)
                    if exec_dialog_safely(dialog=cgmes_import_dialogue) != QtWidgets.QDialog.DialogCode.Accepted:
                        self.UNLOCK()
                        return False
                    else:
                        file_name = cgmes_import_dialogue.selected_files
                else:
                    pass

            elif not options_provided and (options.file_type == FileType.PSSE_raw or options.file_type == FileType.PSSE_rawx):
                psse_import_dialogue: PsseImportDialogue = PsseImportDialogue(app=self, options=options)
                if exec_dialog_safely(dialog=psse_import_dialogue) != QtWidgets.QDialog.DialogCode.Accepted:
                    self.UNLOCK()
                    return False
                else:
                    pass
                # NOTE: options will be modified inside
            elif not options_provided and options.file_type == FileType.CGMES:
                cgmes_import_dialogue = CgmesImportDialogue(app=self, options=options, filenames=normalized_filenames)
                if exec_dialog_safely(dialog=cgmes_import_dialogue) != QtWidgets.QDialog.DialogCode.Accepted:
                    self.UNLOCK()
                    return False
                else:
                    file_name = cgmes_import_dialogue.selected_files
            elif not options_provided and options.file_type == FileType.DGS:
                dgs_import_dialogue: DgsImportDialogue = DgsImportDialogue(options=options)
                if exec_dialog_safely(dialog=dgs_import_dialogue) != QtWidgets.QDialog.DialogCode.Accepted:
                    self.UNLOCK()
                    return False
                else:
                    pass
            else:
                pass

            # create thread
            self.open_file_thread_object = filedrv.FileOpenThread(
                file_name=file_name,
                previous_circuit=self.circuit,
                options=options
            )
            self.open_file_thread_object.setParent(self)

            # make connections
            self.open_file_thread_object.progress_signal.connect(self.ui.progressBar.setValue)
            self.open_file_thread_object.progress_text.connect(self.ui.progress_label.setText)
            self.open_file_thread_object.finished.connect(self.UNLOCK)

            self._file_open_callback = self.post_open_file if post_function is None else post_function
            self.open_file_thread_object.finished.connect(self.finish_file_open)

            # thread start
            self.open_file_thread_object.start()

            # register as the latest file driver
            self.last_file_driver = self.open_file_thread_object

            # register thread
            self.stuff_running_now.append(SimulationTypes.FileOpen)
            return True
        else:
            return False

    def finish_file_open(self) -> None:
        """Finish loading without allowing a nested dialog to start another open.

        :return: None.
        """
        self._file_open_finishing = True
        callback: Callable[[], None] | None = self._file_open_callback
        self._file_open_callback = None
        try:
            if callback is not None:
                callback()
            else:
                pass
        finally:
            self._file_open_finishing = False

    def post_open_file(self) -> None:
        """
        Finalize the GUI state after a file-open worker completes.

        The method installs the loaded circuit or multiverse, rebuilds diagrams,
        refreshes date-dependent widgets, applies any persisted GUI config and
        shows import logs when they are present.

        :return: None.
        """

        self.stuff_running_now.remove(SimulationTypes.FileOpen)

        if self.open_file_thread_object is not None:

            if self.open_file_thread_object.is_cancelled():
                self.show_info_toast(self.tr('File import cancelled.'))
            elif self.open_file_thread_object.valid:

                # A successfully parsed file must not coexist with editors that
                # retain devices from the previous circuit. If the user keeps
                # unapplied editor changes, leave the old project untouched.
                project_replacement_accepted: bool = self.new_project_now(create_default_diagrams=False)
                if project_replacement_accepted:
                    pass
                else:
                    self.show_info_toast(
                        self.tr(
                            "The file was loaded but the current project was kept."
                        )
                    )
                    return

                if self.open_file_thread_object.multiverse is not None:
                    # A multiverse file already contains the complete scenario tree and active
                    # scenario. Reassigning through self.circuit would rebuild a fresh
                    # single-root MultiVerse and discard the loaded multiverse information.
                    self.multiverse = self.open_file_thread_object.multiverse
                    if self.circuit is not None:
                        self.diagrams_tab.ui.activeScenarioLabel.setText(self.tr("Current: {circuit_name}").format(
                            circuit_name=self.circuit.name
                        ))
                    self.file_name = (
                        self.open_file_thread_object.file_name
                        if isinstance(self.open_file_thread_object.file_name, str)
                        else (self.open_file_thread_object.file_name[0] if self.open_file_thread_object.file_name else "")
                    )

                elif self.open_file_thread_object.circuit is not None:
                    self.circuit = self.open_file_thread_object.circuit
                    self.file_name = (
                        self.open_file_thread_object.file_name
                        if isinstance(self.open_file_thread_object.file_name, str)
                        else (self.open_file_thread_object.file_name[0] if self.open_file_thread_object.file_name else "")
                    )

                if self.circuit is None:
                    self.show_error_toast(self.tr("No grid to load :("))
                    return

                if self.circuit.has_diagrams():
                    # create the diagrams that came with the file
                    if self.open_file_thread_object.multiverse is not None:
                        self.diagrams_tab.reload_diagrams_for_active_scenario()
                    else:
                        self.diagrams_tab.create_circuit_stored_diagrams()

                else:
                    if self.circuit.get_bus_number() > 300:
                        self.show_info_toast(self.tr("The grid is quite big, no diagram is automatically created"),
                                             duration=5000)

                    else:
                        # create schematic
                        self.diagrams_tab.add_complete_bus_branch_diagram()

                # set base magnitudes
                self.settings_window.set_sbase(self.circuit.Sbase)
                self.settings_window.set_fbase(self.circuit.fBase)

                # set circuit comments
                try:
                    self.database_tab.ui.comments_textEdit.setText(str(self.circuit.comments))
                except ValueError:
                    pass

                # update the drop-down menus that display dates
                self.update_date_dependent_combos()
                self.update_from_to_list_views()

                # get the session tree structure
                session_data_dict = self.open_file_thread_object.get_session_tree()
                mdl = gf.get_tree_model(
                    session_data_dict,
                    self.tr('Sessions'),
                    icons=get_session_tree_icon_map(session_data_dict=session_data_dict)
                )
                self.results_tab.ui.diskSessionsTreeView.setModel(mdl)

                # apply the GUI settings if found:
                gui_config_data = self.open_file_thread_object.json_files.get('gui_config', None)
                if gui_config_data is not None:
                    self.configuration_main.apply_gui_config(data=gui_config_data)

                # clear the results
                self.clear_results()
                self.results_tab.dynamic_results_handlers = dict()
                self.results_tab.clear_dynamic_results_view()

                self.settings_window.set_grid_name(self.circuit.name)

                # if this was a CGMES file, launch the Rosetta GUI
                if self.open_file_thread_object.options.file_type == FileType.CGMES:

                    show_rosetta = yes_no_question(title=self.tr("Show Rosetta"),
                                                   text=self.tr("Do you want to open the Rosetta CGMES browser?"))

                    if show_rosetta:
                        rosetta_window: QtWidgets.QWidget | None = self.window_manager.get("rosseta")
                        if isinstance(rosetta_window, RosetaExplorerGUI) and is_dialog_available(dialog=rosetta_window):
                            rosetta_gui: RosetaExplorerGUI = rosetta_window
                        else:
                            rosetta_gui = RosetaExplorerGUI()
                        if self.open_file_thread_object.cgmes_circuit is not None:
                            rosetta_gui.set_grid_model(self.open_file_thread_object.cgmes_circuit)
                        else:
                            pass
                        rosetta_gui.set_logger(self.open_file_thread_object.cgmes_logger)
                        rosetta_gui.update_combo_boxes()
                        self.show_dialogue(win=rosetta_gui, key="rosseta")
                    else:
                        pass
                else:
                    pass

                if open_logger_requires_dialog(self.open_file_thread_object.logger):
                    dlg = LogsDialogue(self.tr('Open file logger'), self.open_file_thread_object.logger)
                    exec_dialog_safely(dialog=dlg)
                else:
                    pass
                if (self.open_file_thread_object.options.file_type == FileType.CGMES
                        and self.open_file_thread_object.cgmes_logger.has_logs()):
                    cgmes_log: Logger = self.open_file_thread_object.cgmes_logger.get_logger()
                    dlg = LogsDialogue(self.tr('CGMES import logger'), cgmes_log)
                    exec_dialog_safely(dialog=dlg)
                else:
                    pass

                if self._pending_remote_database_context is not None:
                    self.remote_database_file_idtag = str(self._pending_remote_database_context["file_idtag"])
                    self.remote_database_file_name = str(self._pending_remote_database_context["file_name"])
                    self.remote_database_model_idtag = str(self._pending_remote_database_context["model_idtag"])
                    baseline_multiverse = self._pending_remote_database_context.get("baseline_multiverse", None)
                    if isinstance(baseline_multiverse, MultiVerse):
                        self.remote_database_baseline_multiverse = baseline_multiverse
                    else:
                        self.remote_database_baseline_multiverse = None
                else:
                    pass

            else:
                self.show_error_toast(self.tr('Error while loading the file(s)'))
                # else, show the logger if it is necessary
                if len(self.open_file_thread_object.logger) > 0:
                    dlg = LogsDialogue(self.tr('Open file logger'), self.open_file_thread_object.logger)
                    exec_dialog_safely(dialog=dlg)
        else:
            # center nodes
            diagram = self.diagrams_tab.get_selected_diagram_widget()
            if diagram is not None:
                if isinstance(diagram, SchematicWidget):
                    diagram.center_nodes()

        self._pending_remote_database_context = None
        self.cleanup_temporary_remote_downloads()
        self.setup_time_sliders()
        self.database_tab.get_circuit_snapshot_datetime()
        self.configuration_main.change_theme_mode()

    def install_plugin_now(self, file_name: str) -> None:
        """
        Install one VeraGrid plugin package immediately.

        :param file_name: Plugin archive path.
        :return: None.
        """
        if file_name.endswith('.vgplugin'):
            info = get_plugin_info(file_name)

            if info is not None:

                if not info.is_compatible():
                    error_msg(self.tr("{name} {version} requires VeraGrid {veragrid_version}").format(
                        name=info.name,
                        version=info.version,
                        veragrid_version=info.veragrid_version,
                    ), self.tr("Plugin install"))
                    return

                # search for the plugin
                for key, plugin in self.configuration_main.plugins_info.plugins.items():
                    if plugin.name == info.name:

                        ok = yes_no_question(self.tr("There is already a plugin: "
                                                     "{plugin_name} {plugin_version}. "
                                                     "The new plugin is {new_version}. "
                                                     "Install?").format(
                            plugin_name=plugin.name,
                            plugin_version=plugin.version,
                            new_version=info.version,
                        ), self.tr("Plugin install"))
                        if not ok:
                            return
                        else:
                            break

                install_plugin(file_name)
                self.configuration_main.add_plugins()
                info_msg(self.tr("{name} {version} installed!").format(name=info.name, version=info.version),
                         self.tr("Plugin install"))
            else:
                error_msg(self.tr("There is no manifest :("), self.tr("Plugin install"))
        else:
            error_msg(self.tr("Does not seem to be a plugin :/"), self.tr("Plugin install"))

    def select_csv_file(self, caption: str = 'Open CSV file') -> str | None:
        """
        Prompt for one CSV file path.

        :param caption: Dialogue caption.
        :return: Selected CSV file path or ``None``.
        """
        files_types = self.tr("CSV (*.csv)")

        filename, type_selected = QtWidgets.QFileDialog.getOpenFileName(parent=self,
                                                                        caption=self.tr(caption),
                                                                        dir=self.project_directory,
                                                                        filter=files_types)

        if len(filename) > 0:
            return filename
        else:
            return None

    def import_circuit(self) -> None:
        """
        Prompt for another circuit file and route the result to the merge flow.

        :return: None.
        """
        self.open_file_threaded(post_function=self.post_import_circuit,
                                allow_diff_file_format=True)

    def post_import_circuit(self) -> None:
        """
        Merge or append one newly opened circuit into the current project.

        :return: None.
        """
        self.stuff_running_now.remove(SimulationTypes.FileOpen)

        if self.open_file_thread_object is not None:

            new_circuit = self.open_file_thread_object.circuit

            if self.open_file_thread_object.is_cancelled():
                self.show_info_toast(self.tr('File import cancelled.'))
            else:
                if not self.open_file_thread_object.valid:
                    self.show_error_toast(self.tr('Error while loading the file(s)'))
                else:
                    pass
                if open_logger_requires_dialog(self.open_file_thread_object.logger):
                    dlg = LogsDialogue(self.tr('Open file logger'),
                                       self.open_file_thread_object.logger)
                    exec_dialog_safely(dialog=dlg)
                else:
                    pass

            if (self.open_file_thread_object.valid and not self.open_file_thread_object.is_cancelled()
                    and new_circuit is not None):

                merge_dlg = GridMergeDialogue(grid=self.circuit, diff=new_circuit)
                if self.open_file_thread_object.options.file_type == FileType.VeraGrid_delta:
                    merge_dlg.ui.addButton.hide()
                else:
                    pass
                exec_dialog_safely(dialog=merge_dlg)

                if merge_dlg.added_grid or merge_dlg.merged_grid:
                    self.refresh_catalogue_dependent_views()
                    self.show_info_toast(self.tr("Grid imported."))
                else:
                    pass

                if merge_dlg.added_grid:
                    # Create a blank diagram and add to it
                    # logger = self.circuit.add_circuit(new_circuit)

                    # for sure, we want to add to the current schematic
                    diagram_widget = self.diagrams_tab.get_selected_diagram_widget()

                elif (merge_dlg.merged_grid
                      and self.open_file_thread_object.options.file_type == FileType.VeraGrid_delta):
                    # A differential also contains removals and changed objects, not a standalone grid.
                    self.diagrams_tab.remove_dead_graphics_from_all_diagrams()

                elif merge_dlg.merged_grid:

                    dlg3 = CustomQuestionDialogue(title=self.tr("Grid merge"),
                                                  question=self.tr("How do you want to represent the merged grid?"),
                                                  answer1=self.tr("Create new diagram"),
                                                  answer2=self.tr("Add to current diagram"))
                    exec_dialog_safely(dialog=dlg3)

                    if dlg3.accepted_answer == 1:
                        # Create a blank diagram and add to it
                        diagram_widget = self.diagrams_tab.create_blank_schematic_diagram(name=new_circuit.name)

                    elif dlg3.accepted_answer == 2:
                        diagram_widget = self.diagrams_tab.get_selected_diagram_widget()

                    else:
                        # not imported
                        return

                    if diagram_widget is not None:
                        if isinstance(diagram_widget, SchematicWidget):
                            injections_by_bus = new_circuit.get_injection_devices_grouped_by_bus()
                            injections_by_fluid_node = new_circuit.get_injection_devices_grouped_by_fluid_node()

                            diagram_widget.add_elements_to_schematic(buses=new_circuit.buses,
                                                                     lines=new_circuit.lines,
                                                                     dc_lines=new_circuit.dc_lines,
                                                                     transformers2w=new_circuit.transformers2w,
                                                                     transformers3w=new_circuit.transformers3w,
                                                                     transformers_nw=new_circuit.transformers_nw,
                                                                     hvdc_lines=new_circuit.hvdc_lines,
                                                                     vsc_devices=list(new_circuit.vsc_devices),
                                                                     upfc_devices=new_circuit.upfc_devices,
                                                                     switches=new_circuit.switch_devices,
                                                                     fluid_nodes=new_circuit.fluid_nodes,
                                                                     fluid_paths=new_circuit.fluid_paths,
                                                                     injections_by_bus=injections_by_bus,
                                                                     injections_by_fluid_node=injections_by_fluid_node,
                                                                     explode_factor=1.0,
                                                                     prog_func=None,
                                                                     text_func=None)
                            diagram_widget.set_selected_buses(buses=new_circuit.buses)
                        else:
                            info_msg(self.tr("No schematic diagram was selected..."),
                                     title=self.tr("Add to current diagram"))

                else:
                    return

    def export_circuit_differential(self) -> None:
        """
        Open the circuit-differential export dialogue.

        :return: None.
        """
        dlg = GridDiffDialogue(grid=self.circuit)
        exec_dialog_safely(dialog=dlg)

    def save_file_as(self) -> None:
        """
        Force one new target path and then delegate to the normal save flow.

        :return: None.
        """
        # by deleting the file_name, the save_file function will ask for it
        self.file_name = ''
        self.save_file()

    @staticmethod
    def is_direct_veragrid_save_path(file_name: str) -> bool:
        """
        Check whether the current file path is safe for direct VeraGrid overwrite.

        :param file_name: Current GUI file path.
        :return: ``True`` only for native VeraGrid archive files.
        """
        file_extension: str = pathlib.Path(file_name).suffix.lower()
        return file_extension in (".veragrid", ".gridcal")

    def save_file(self) -> None:
        """
        Save the current project to disk using the active file target.

        :return: None.
        """

        if self.server_driver.is_running():
            self.open_server_file_dialogue()
        else:
            # declare the allowed file types
            files_types = self.tr("VeraGrid zip (*.veragrid)")

            # call dialog to select the file
            if self.project_directory is None:
                self.project_directory = ''

            # gather comments
            self.circuit.comments = self.database_tab.ui.comments_textEdit.toPlainText()

            if self.file_name == '' or not self.is_direct_veragrid_save_path(file_name=self.file_name):
                # if the global file_name is empty, ask where to save
                fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

                filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                                self.tr('Save file'),
                                                                                fname,
                                                                                files_types)

                if filename != '':

                    # if the user did not enter the extension, add it automatically
                    name, file_extension = os.path.splitext(filename)

                    if file_extension == '':
                        filename = name + ".veragrid"

                    # we were able to compose the file correctly, now save it
                    self.file_name = filename
                    options = self.get_file_save_options()
                    options.file_type = FileType.VeraGrid
                    self.save_file_now(
                        filename=self.file_name,
                        type_selected=type_selected,
                        options=options,
                    )
            else:
                # save directly
                self.save_file_now(filename=self.file_name)

    def get_file_save_options(self) -> filedrv.FileSavingOptions:
        """
        Build the file-save options from the current GUI state.

        :return: File-save options snapshot.
        """

        # get save data
        sessions_data = self.session.get_save_data() if self.settings_window.get_save_results_in_file() else list()

        # get json files to store
        json_files = {"gui_config": self.configuration_main.get_gui_config_data()}

        options = filedrv.FileSavingOptions(
            sessions_data=sessions_data,
            dictionary_of_json_files=json_files,
            scn_idx=self.database_tab.get_time_series_scn_idx(),
        )

        return options

    def save_file_now(self, filename: str,
                      type_selected: str = "",
                      grid: Union[MultiCircuit, None] = None,
                      options: filedrv.FileSavingOptions | None = None) -> None:
        """
        Launch the threaded save workflow without showing another prompt.

        :param filename: Output file path.
        :param type_selected: Human-readable file-type label selected in the
            save dialogue, for example ``VeraGrid zip (*.veragrid)``.
        :param grid: Optional circuit override. When ``None``, ``self.circuit``
            is saved.
        :param options: Optional file-save options override.
        :return: None.
        """

        if ((SimulationTypes.FileSave not in self.stuff_running_now) and
                (SimulationTypes.FileOpen not in self.stuff_running_now)):
            # lock the ui
            self.LOCK()

            # A blocking save cannot be cancelled by QThread.quit(); refusing a
            # second save keeps two serializers away from the same circuit.
            if self.save_file_thread_object is not None:
                if self.save_file_thread_object.isRunning():
                    warning_msg(self.tr("The current save is still finishing. Please retry when it is done."))
                    self.UNLOCK()
                    return

            options2 = self.get_file_save_options() if options is None else options
            options2.type_selected = type_selected

            self.save_file_thread_object = filedrv.FileSaveThread(
                circuit=self.circuit if grid is None else grid,
                multiverse=self.multiverse,
                file_name=filename,
                options=options2
            )
            self.save_file_thread_object.setParent(self)

            # make connections
            self.save_file_thread_object.progress_signal.connect(self.ui.progressBar.setValue)
            self.save_file_thread_object.progress_text.connect(self.ui.progress_label.setText)
            self.save_file_thread_object.finished.connect(self.UNLOCK)
            self.save_file_thread_object.finished.connect(self.post_file_save)

            # thread start
            self.save_file_thread_object.start()

            # register as the latest file driver
            self.last_file_driver = self.save_file_thread_object

            self.stuff_running_now.append(SimulationTypes.FileSave)

        else:
            warning_msg(self.tr('There is a file being processed..'))

    def post_file_save(self) -> None:
        """
        Finalize the GUI state after one threaded save completes.

        :return: None.
        """
        if self.save_file_thread_object is not None:
            if self.save_file_thread_object.logger is not None:
                if len(self.save_file_thread_object.logger) > 0:
                    dlg: LogsDialogue = LogsDialogue(self.tr('Save file logger'), self.save_file_thread_object.logger)
                    exec_dialog_safely(dialog=dlg)
                else:
                    pass
            else:
                pass
        else:
            pass

        self.stuff_running_now.remove(SimulationTypes.FileSave)

        # Ensure saves triggered via save_file_now() also update the active file name and window title.
        if self.save_file_thread_object is not None and isinstance(self.save_file_thread_object.file_name, str):
            if len(self.save_file_thread_object.file_name.strip()) > 0:
                self.file_name = self.save_file_thread_object.file_name
            else:
                pass
        else:
            pass

        self.settings_window.set_model_version_text(self.tr('Model v. {model_version}').format(
            model_version=self.circuit.model_version
        ))
        self.settings_window.set_grid_idtag_text(self.tr('idtag. {idtag}').format(idtag=self.circuit.idtag))

        # get the session tree structure
        if self.save_file_thread_object is not None:
            session_data_dict = self.save_file_thread_object.get_session_tree()
            mdl = gf.get_tree_model(
                session_data_dict,
                self.tr('Sessions'),
                icons=get_session_tree_icon_map(session_data_dict=session_data_dict)
            )
            self.results_tab.ui.diskSessionsTreeView.setModel(mdl)
        else:
            pass

    def grid_generator(self) -> None:
        """
        Open the random-grid generator dialogue and optionally replace the project.

        :return: None.
        """
        grid_generator_dialogue: GridGeneratorGUI = GridGeneratorGUI(parent=self)
        grid_generator_dialogue.resize(int(1.61 * 600.0), 550)  # golden ratio
        try:
            exec_dialog_safely(dialog=grid_generator_dialogue)
            generator_applied: bool = grid_generator_dialogue.applied
            generated_circuit: MultiCircuit = grid_generator_dialogue.circuit
        finally:
            delete_dialog_safely(dialog=grid_generator_dialogue)

        if generator_applied:

            if self.circuit.valid_for_simulation() > 0:
                reply: bool = yes_no_question(
                    text=self.tr('Are you sure that you want to delete the current grid and replace it?'),
                    title=self.tr('Message'),
                    parent=self,
                )

                if not reply:
                    return

            self.circuit = generated_circuit

            # create schematic
            self.diagrams_tab.redraw_current_diagram()

            # set circuit name
            diagram = self.diagrams_tab.get_selected_diagram_widget()
            if diagram is not None:
                if isinstance(diagram, SchematicWidget):
                    diagram.name = self.tr("Random grid {bus_count} buses").format(
                        bus_count=self.circuit.get_bus_number()
                    )

            # set base magnitudes
            self.settings_window.set_sbase(self.circuit.Sbase)
            self.settings_window.set_fbase(self.circuit.fBase)
            self.settings_window.set_model_version_text(self.tr("Model v. {model_version}").format(
                model_version=self.circuit.model_version
            ))
            self.settings_window.set_grid_idtag_text(self.tr('idtag. {idtag}').format(idtag=self.circuit.idtag))

            # set circuit comments
            self.database_tab.ui.comments_textEdit.setText(self.tr("Grid generated randomly using the RPGM algorithm."))

            # update the drop down menus that display dates
            self.update_date_dependent_combos()
            self.update_from_to_list_views()

            # clear the results
            self.clear_results()

    def import_bus_coordinates(self) -> None:
        """
        Open the coordinate-import dialogue and refresh the XY projection.

        :return: None.
        """
        coordinates_window: CoordinatesInputGUI = CoordinatesInputGUI(grid=self.circuit, parent=self)
        try:
            exec_dialog_safely(dialog=coordinates_window)
            coordinates_accepted: bool = coordinates_window.was_accepted
        finally:
            delete_dialog_safely(dialog=coordinates_window)

        if coordinates_accepted:
            self.diagrams_tab.set_xy_from_lat_lon()
        else:
            pass

    def export_object_profiles(self) -> None:
        """
        Export all object profiles to one Excel workbook.

        :return: None.
        """
        if self.circuit.time_profile is not None:

            # declare the allowed file types
            files_types = self.tr("Excel file (*.xlsx)")
            # call dialog to select the file
            if self.project_directory is None:
                self.project_directory = ''

            fname = os.path.join(self.project_directory, self.tr('profiles of ') + self.settings_window.get_grid_name())

            filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self, self.tr('Save file'), fname,
                                                                            files_types)

            if filename != "":
                if not filename.endswith('.xlsx'):
                    filename += '.xlsx'

                self.circuit.export_profiles(file_name=filename)
        else:
            warning_msg(self.tr('There are no profiles!'), self.tr('Export object profiles'))

    def export_all(self) -> None:
        """
        Export every available simulation result to one ZIP archive.

        :return: None.
        """

        if (SimulationTypes.ExportAll in self.stuff_running_now
                or (self.export_all_thread_object is not None and self.export_all_thread_object.isRunning())):
            self.show_warning_toast(self.tr("A results export is already running."))
            return
        else:
            pass

        available_results = self.get_available_drivers()

        if len(available_results) > 0:

            files_types = self.tr("Zip file (*.zip)")
            fname = os.path.join(self.project_directory, self.tr('Results of ') + self.settings_window.get_grid_name())

            filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self, self.tr('Save file'), fname,
                                                                            files_types)

            if filename != "":
                self.LOCK()

                self.stuff_running_now.append(SimulationTypes.ExportAll)
                self.export_all_thread_object = exprtdrv.ExportAllThread(circuit=self.circuit,
                                                                         drivers_list=available_results,
                                                                         file_name=filename)
                self.export_all_thread_object.setParent(self)

                self.export_all_thread_object.progress_signal.connect(self.ui.progressBar.setValue)
                self.export_all_thread_object.progress_text.connect(self.ui.progress_label.setText)
                self.export_all_thread_object.finished.connect(self.post_export_all)
                self.export_all_thread_object.start()
        else:
            warning_msg(self.tr('There are no results available :/'))

    def post_export_all(self) -> None:
        """
        Finalize the GUI state after the export-all worker completes.

        :return: None.
        """
        self.stuff_running_now.remove(SimulationTypes.ExportAll)

        if self.export_all_thread_object is not None:
            if self.export_all_thread_object.logger.has_logs():
                self.show_logs(name=self.tr('Export all'),
                               logger=self.export_all_thread_object.logger)

        if len(self.stuff_running_now) == 0:
            self.UNLOCK()

    def export_simulation_data(self) -> None:
        """
        Export the compiled calculation data currently shown in the GUI.

        :return: None.
        """
        self.open_compiled_arrays_window()
        if self.compiled_arrays_window is not None:
            self.compiled_arrays_window.export_simulation_data()
        else:
            pass

    def load_results_driver(self) -> None:
        """
        Load one previously saved simulation driver from disk into the session.

        :return: None.
        """
        idx = self.results_tab.ui.diskSessionsTreeView.selectedIndexes()
        if len(idx) > 0:
            tree_mdl = self.results_tab.ui.diskSessionsTreeView.model()
            if not isinstance(tree_mdl, QtGui.QStandardItemModel):
                return
            else:
                pass
            item = tree_mdl.itemFromIndex(idx[0])
            path = gf.get_tree_item_path(item)

            if len(path) > 1:
                session_name = path[0]
                study_name = path[1]
                if self.last_file_driver is not None:
                    data_dict = self.last_file_driver.load_session_objects(session_name=session_name,
                                                                           study_name=study_name)
                    clean_data_dict: Dict[str, Union[pd.DataFrame, np.ndarray]] = {
                        k: v for k, v in data_dict.items() if v is not None
                    }

                    logger = self.session.register_driver_from_disk_data(grid=self.circuit,
                                                                         study_name=study_name,
                                                                         data_dict=clean_data_dict)

                    if logger.has_logs():
                        self.show_logs(name=self.tr("Results parsing"), logger=logger, expand_all=True)

                    self.update_available_results()
                    self.show_info_toast(self.tr("Loaded '{study_name}' results from disk").format(
                        study_name=study_name
                    ))
                else:
                    error_msg(self.tr('No file driver declared :/'))
            else:
                info_msg(self.tr('Select a driver inside a session'), self.tr('Driver load from disk'))

    def show_disk_sessions_context_menu(self, pos) -> None:
        """
        Display the context menu for loading saved results from disk.

        :param pos: Local click position in the tree view.
        :return: None.
        """
        index = self.results_tab.ui.diskSessionsTreeView.indexAt(pos)

        if index.isValid():
            self.results_tab.ui.diskSessionsTreeView.setCurrentIndex(index)
            menu = QtWidgets.QMenu(self.results_tab.ui.diskSessionsTreeView)
            gf.add_menu_entry(menu=menu,
                              text=self.tr("Load results from disk"),
                              icon_path=":/Icons/icons/loadc.png",
                              function_ptr=self.load_results_driver)
            menu.exec(self.results_tab.ui.diskSessionsTreeView.viewport().mapToGlobal(pos))
        else:
            pass

    def import_contingencies(self, filename: str | None = None) -> bool:
        """Import contingencies from a JSON file.

        :param filename: Selected file, or None to open a file picker.
        :return: Whether a file was imported.
        """
        if filename is None or isinstance(filename, bool):
            selected_files: list[str]
            selected_filter: str
            selected_files, selected_filter = QtWidgets.QFileDialog.getOpenFileNames(
                parent=self, caption=self.tr("Open file"), dir=self.project_directory,
                filter=self.tr("Formats (*.json)"),
            )
            filename = selected_files[0] if len(selected_files) == 1 else None
        else:
            pass
        if filename:
            try:
                contingencies = import_contingencies_from_json(filename)
            except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
                self.show_warning_toast(self.tr("Could not import contingencies: {error}").format(error=str(error)))
                return False
            else:
                pass
            logger = self.circuit.set_contingencies(contingencies=contingencies)
            if len(logger) > 0:
                dlg = LogsDialogue(self.tr("Contingencies import"), logger)
                exec_dialog_safely(dialog=dlg)
            else:
                pass
            self.show_info_toast(self.tr("Contingencies imported."))
            return True
        else:
            return False

    def export_contingencies(self) -> None:
        """
        Export current contingencies to one JSON file.

        :return: None.
        """
        if len(self.circuit.contingencies) > 0:

            # declare the allowed file types
            files_types = self.tr("JSON file (*.json)")

            # call dialog to select the file
            filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self, self.tr('Save file'), '',
                                                                            files_types)

            if not (filename.endswith('.json')):
                filename += ".json"

            if filename != "":
                # save file
                export_contingencies_json_file(circuit=self.circuit, file_path=filename)

    def add_default_catalogue(self) -> None:
        """
        Add catalogue elements to the circuit (interactive selection).

        :return: None.
        """
        if isinstance(self, QtWidgets.QWidget):
            dlg = CatalogueElementsSelectionDialogue(parent=self, circuit=self.circuit)
            if exec_dialog_safely(dialog=dlg):
                self.refresh_catalogue_dependent_views()
                self.show_info_toast(self.tr("Catalogue added!"))
            else:
                pass
            return None

        self.refresh_catalogue_dependent_views()
        self.show_info_toast(self.tr("Catalogue added!"))
        return None

    def load_custom_catalogue(self, filename: str | None = None) -> bool:
        """Load a catalogue workbook and merge it into the circuit.

        :param filename: Selected workbook, or None to choose one.
        :return: Whether the catalogue was imported.
        """
        if filename is None or isinstance(filename, bool):
            selected_filter: str
            filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
                parent=self, caption=self.tr("Load catalogue"), dir=self.project_directory,
                filter=self.tr("Catalogue file (*.xlsx)"),
            )
        else:
            pass
        if filename and os.path.exists(filename):
            data, logger = load_catalogue(fname=filename)
            if logger.has_logs():
                self.show_logs(name=self.tr("Open catalogue logger"), logger=logger)
            else:
                pass
            self.circuit.add_catalogue(data)
            self.refresh_catalogue_dependent_views()
            self.show_info_toast(self.tr("Catalogue loaded!"))
            return True
        else:
            return False

    def save_custom_catalogue(self) -> None:
        """
        Export the current catalogue state to one Excel workbook.

        :return: None.
        """

        # declare the allowed file types
        files_types = self.tr("Catalogue Excel file (*.xlsx)")

        # call dialog to select the file
        filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                        self.tr('Save catalogue'),
                                                                        '',
                                                                        files_types)
        if filename != "":
            if not (filename.endswith('.xlsx')):
                filename += ".xlsx"

            save_catalogue(fname=filename, grid=self.circuit)
            self.show_info_toast(self.tr("Catalogue saved!"))

    def set_circuit(self, grid: MultiCircuit, create_diagram: bool = True) -> bool:
        """
        Replace the active circuit and refresh dependent GUI state.

        :param grid: New active circuit.
        :param create_diagram: Whether to create the default bus-branch diagram.
        :return: Whether the circuit was replaced.
        """
        if not self.prepare_circuit_replacement():
            return False
        else:
            pass
        self.diagrams_tab.remove_all_diagrams()

        self.circuit = grid
        self.database_tab.update_time_series_scenario_combo_box()

        if create_diagram:
            self.diagrams_tab.add_complete_bus_branch_diagram()

        self.update_date_dependent_combos()
        self.update_from_to_list_views()
        self.clear_results()
        self.setup_time_sliders()
        self.database_tab.get_circuit_snapshot_datetime()
        self.configuration_main.change_theme_mode()
        return True

    def open_export_grid_shell(self) -> None:
        """
        Open the Export Grid shell dialogue.

        :return: None.
        """
        export_shell: ExportShell = ExportShell(app=self, parent=self)
        exec_dialog_safely(dialog=export_shell)

    def open_import_grid_shell(self) -> None:
        """
        Open the Import Grid shell dialogue.

        :return: None.
        """
        import_shell: ImportShell = ImportShell(app=self, parent=self)
        exec_dialog_safely(dialog=import_shell)

    def export_psse(self) -> None:
        """
        Open the PSS/E export dialogue.

        :return: None.
        """
        dialog: PsseExportDialogue | None = self.psse_export_dialogue
        if is_dialog_available(dialog=dialog):
            pass
        else:
            dialog = PsseExportDialogue(app=self)
            self.psse_export_dialogue = dialog

        if dialog is not None:
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
        else:
            pass

    def export_power_factory(self) -> None:
        """
        Open the DGS export dialogue.

        :return: None.
        """
        dialog: DgsExportDialogue | None = self.dgs_export_dialogue
        if is_dialog_available(dialog=dialog):
            pass
        else:
            dialog = DgsExportDialogue(app=self)
            self.dgs_export_dialogue = dialog

        if dialog is not None:
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
        else:
            pass

    def export_matpower(self) -> None:
        """
        Open the MATPOWER export dialogue.

        :return: None.
        """
        dialog: MatpowerExportDialogue | None = self.matpower_export_dialogue
        if is_dialog_available(dialog=dialog):
            pass
        else:
            dialog = MatpowerExportDialogue(app=self)
            self.matpower_export_dialogue = dialog

        if dialog is not None:
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
        else:
            pass

    def export_ucte(self) -> None:
        """
        Open the UCTE export dialogue.

        :return: None.
        """
        dialog: UcteExportDialogue | None = self.ucte_export_dialogue
        if is_dialog_available(dialog=dialog):
            pass
        else:
            dialog = UcteExportDialogue(app=self)
            self.ucte_export_dialogue = dialog

        if dialog is not None:
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
        else:
            pass

    def export_cim(self) -> None:
        """
        Export the current circuit to one CIM XML file.

        :return: None.
        """
        # if the global file_name is empty, ask where to save
        fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

        files_types = self.tr("CIM (*.xml)")
        filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                        self.tr('Export to CIM'),
                                                                        fname,
                                                                        files_types)

        if filename != '':

            # if the user did not enter the extension, add it automatically
            name, file_extension = os.path.splitext(filename)

            if file_extension == '':
                filename = name + '.xml'

            # we were able to compose the file correctly, now save it
            self.file_name = filename
            self.save_file_now(
                filename=self.file_name,
                type_selected=type_selected,
                options=FileSavingOptions(
                    file_type=FileType.CIM,
                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                )
            )

    def export_cgmes(self) -> None:
        """
        Open the CGMES export dialogue.

        :return: None.
        """
        dialog: CgmesExportDialogue | None = self.cgmes_dialogue
        if is_dialog_available(dialog=dialog):
            pass
        else:
            dialog = CgmesExportDialogue(app=self)
            self.cgmes_dialogue = dialog

        if dialog is not None:
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
        else:
            pass

    def export_power_grid_models(self) -> None:
        """
        Export the current circuit to one Power Grid Models file when available.

        :return: None.
        """

        if PGM_AVAILABLE:
            # if the global file_name is empty, ask where to save
            fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

            files_types = self.tr("Power Grid Models (*.pgm)")
            filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                            self.tr('Export to Power Grid Models'),
                                                                            fname,
                                                                            files_types)

            if filename != '':

                # if the user did not enter the extension, add it automatically
                name, file_extension = os.path.splitext(filename)

                if file_extension == '':
                    filename = name + '.pgm'

                # we were able to compose the file correctly, now save it
                self.file_name = filename
                self.save_file_now(
                    filename=self.file_name,
                    type_selected=type_selected,
                    options=FileSavingOptions(
                        file_type=FileType.PGM,
                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                    )
                )
        else:
            self.show_warning_toast(self.tr("Power Grid Model unavailable: {reason}").format(
                reason=PGM_UNAVAILABLE_REASON
            ))

    def export_json(self) -> None:
        """
        Export the current circuit to one VeraGrid JSON file.

        :return: None.
        """
        # if the global file_name is empty, ask where to save
        fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

        files_types = self.tr("Electrical Json V3 (*.ejson3)")
        filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                        self.tr('Export to JSON'),
                                                                        fname,
                                                                        files_types)

        if filename != '':

            # if the user did not enter the extension, add it automatically
            name, file_extension = os.path.splitext(filename)

            if file_extension == '':
                filename = name + '.ejson3'

            # we were able to compose the file correctly, now save it
            self.file_name = filename
            self.save_file_now(
                filename=self.file_name,
                type_selected=type_selected,
                options=FileSavingOptions(
                    file_type=FileType.VeraGrid_json,
                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                )
            )

    def export_h5(self) -> None:
        """
        Export the current circuit to one VeraGrid HDF5 file.

        :return: None.
        """
        # if the global file_name is empty, ask where to save
        fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

        files_types = self.tr("VeraGrid HDF5 (*.gch5)")
        filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                        self.tr('Export to VeraGrid HDF5'),
                                                                        fname,
                                                                        files_types)

        if filename != '':

            # if the user did not enter the extension, add it automatically
            name, file_extension = os.path.splitext(filename)

            if file_extension == '':
                filename = name + '.gch5'

            # we were able to compose the file correctly, now save it
            self.file_name = filename
            self.save_file_now(
                filename=self.file_name,
                type_selected=type_selected,
                options=FileSavingOptions(
                    file_type=FileType.VeraGrid_h5,
                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                )
            )

    def export_excel(self) -> None:
        """
        Export the current circuit to one VeraGrid Excel workbook.

        :return: None.
        """
        # if the global file_name is empty, ask where to save
        fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

        files_types = self.tr("Excel (*.xlsx)")
        filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                        self.tr('Export to Microsoft Excel'),
                                                                        fname,
                                                                        files_types)

        if filename != '':

            # if the user did not enter the extension, add it automatically
            name, file_extension = os.path.splitext(filename)

            if file_extension == '':
                filename = name + '.xlsx'

            # we were able to compose the file correctly, now save it
            self.file_name = filename
            self.save_file_now(
                filename=self.file_name,
                type_selected=type_selected,
                options=FileSavingOptions(
                    file_type=FileType.VeraGrid_xlsx4,
                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                )
            )

    def export_sqlite(self) -> None:
        """
        Export the current circuit to one VeraGrid SQLite database.

        :return: None.
        """
        # if the global file_name is empty, ask where to save
        fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

        files_types = self.tr("Sqlite (*.sqlite)")
        filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                        self.tr('Export to Sqlite'),
                                                                        fname,
                                                                        files_types)

        if filename != '':

            # if the user did not enter the extension, add it automatically
            name, file_extension = os.path.splitext(filename)

            if file_extension == '':
                filename = name + '.sqlite'

            # we were able to compose the file correctly, now save it
            self.file_name = filename
            self.save_file_now(
                filename=self.file_name,
                type_selected=type_selected,
                options=FileSavingOptions(
                    file_type=FileType.VeraGrid_sqlite,
                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                )
            )

    def export_veragrid_scenario(self):
        """
        Export the current veragrid Scenario to a non-multiverse file
        """
        # if the global file_name is empty, ask where to save
        fname = os.path.join(self.project_directory, self.settings_window.get_grid_name())

        files_types = self.tr("VeraGrid (*.veragrid)")
        filename, type_selected = QtWidgets.QFileDialog.getSaveFileName(self,
                                                                        self.tr('Export VeraGrid scenario'),
                                                                        fname,
                                                                        files_types)

        if filename != '':

            # if the user did not enter the extension, add it automatically
            name, file_extension = os.path.splitext(filename)

            if file_extension == '':
                filename = name + '.veragrid'

            # we were able to compose the file correctly, now save it
            self.file_name = filename
            self.save_file_now(
                filename=self.file_name,
                type_selected=type_selected,
                options=FileSavingOptions(
                    file_type=FileType.VeraGridScenario,
                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                )
            )

    def show_scripting_window(self) -> None:
        """Focus the detachable Scripting tab, raising its floating window if detached.

        :return: None.
        """
        self._focus_main_tab(self.scripting_window)

    @QtCore.Slot(bool)
    def set_server_window_visible(self, is_visible: bool) -> None:
        """
        Show or hide the pre-loaded ServerWindow from its menu toggle action.

        :param is_visible: Target visibility state.
        :return: None.
        """
        if is_visible:
            self.show_dialogue(
                win=self.server_window,
                key='server',
                delete_on_close=False,
            )
        else:
            self.server_window.hide()

    @QtCore.Slot(bool)
    def set_operator_view_visible(self, is_visible: bool) -> None:
        """Create once, then show or hide the managed Operator View from its toggle action.

        :return: None.
        """
        operator_view_key: str = 'operator_view'
        existing_window: QtWidgets.QMainWindow | QtWidgets.QDialog | None = self.window_manager.get(
            key=operator_view_key,
        )
        if is_visible and existing_window is None:
            device_types: list[DeviceType] = [
                DeviceType.SubstationDevice,
                DeviceType.BusDevice,
                DeviceType.LineDevice,
                DeviceType.HVDCLineDevice,
                DeviceType.DCLineDevice,
                DeviceType.Transformer2WDevice,
                DeviceType.Transformer3WDevice,
                DeviceType.TransformerNwDevice,
            ]
            operator_view: OperatorView = OperatorView(
                device_types=device_types,
                main_gui=self,
                parent=self,
            )
            operator_view.setEnabled(self.ui.mainTabWidget.isEnabled())
            self.show_dialogue(
                win=operator_view,
                key=operator_view_key,
                delete_on_close=False,
            )
        elif is_visible and isinstance(existing_window, OperatorView):
            # WindowManager retains this valid instance until Qt emits destroyed on close.
            self.show_dialogue(
                win=existing_window,
                key=operator_view_key,
                delete_on_close=False,
            )
        elif not is_visible and isinstance(existing_window, OperatorView):
            existing_window.hide()
        else:
            # This key is private to OperatorView and cannot safely be reused by another window type.
            return

    def set_operator_view_action_checked(self, is_checked: bool) -> None:
        """Synchronize the toggle action with the Operator View's visibility.

        :param is_checked: Whether the managed Operator View is visible.
        :return: None.
        """
        action = self.ui.actionOperator_View
        signals_were_blocked: bool = action.blockSignals(True)
        action.setChecked(is_checked)
        action.blockSignals(signals_were_blocked)

    def clear_cache(self) -> None:
        """
        Clear Python bytecode cache folders from the VeraGrid source packages.

        :return: None.
        """
        veragrid_root_path: Path = Path(__file__).resolve().parents[2]
        veragrid_engine_root_path: Path = veragrid_root_path.parent / "VeraGridEngine"

        # Remove only Python bytecode caches below the two source package roots.
        removed_count: int = clean_pycache_folders(veragrid_root_path)
        removed_count += clean_pycache_folders(veragrid_engine_root_path)

        self.show_info_toast(
            message=self.tr("Removed {count} __pycache__ folders").format(count=removed_count),
        )

    def refresh_runtime_translations(self) -> None:
        """
        Refresh runtime-owned main-window strings and results labels after a language change.

        :returns: None.
        """
        self.database_tab.refresh_runtime_translations()
        self.configuration_main.refresh_runtime_translations()
        available_results: List[DRIVER_OBJECTS] = self.get_available_drivers()
        self.results_tab.ui.results_treeView.setModel(
            self.build_results_tree_model(available_results=available_results)
        )
        for diagram in self.diagrams_tab.diagram_widgets_list:
            self.diagrams_tab.update_diagram_results(diagram)
        self._update_window_title()

    def global_delete(self):
        """
        Function to dispatch what to do when [supr] is pressed
        :return:
        """
        if self.ui.mainTabWidget.currentWidget() is self.diagrams_tab:
            self.diagrams_tab.delete_selected_diagram_widgets()
        elif self.ui.mainTabWidget.currentWidget() is self.database_tab:
            self.database_tab.delete_selected_db_table_objects()
        else:
            self.show_warning_toast(self.tr("No effect, select diagrams or database"))

    @property
    def server_driver(self) -> ServerDriver:
        """
        Return the server driver owned by ``self.server_main``.

        :return: Active server driver.
        """
        return self.server_main.server_driver

    def get_config_structure(self) -> Dict[str, Dict[str, Any]]:
        """
        Return persistent GUI configuration widgets from ``self.configuration_main``.

        :return: Settings sections mapped to GUI widgets.
        """
        return self.configuration_main.get_config_structure()

    def get_gui_config_data(self) -> Dict[str, Dict[str, Union[float, int, str, bool]]]:
        """
        Serialize GUI configuration values from ``self.configuration_main``.

        :return: Serialized configuration mapping.
        """
        return self.configuration_main.get_gui_config_data()

    def apply_gui_config(self, data: Dict[str, Dict[str, Any]]) -> None:
        """
        Apply GUI configuration values via ``self.configuration_main``.

        :param data: Configuration dictionary.
        :return: None.
        """
        self.configuration_main.apply_gui_config(data=data)

    def save_all_config(self) -> None:
        """
        Save all configuration files needed
        """
        try:
            self.configuration_main.save_gui_config()
        except OSError as error:
            print(f"Could not save GUI config: {error}")

        try:
            self.server_main.save_server_config()
        except OSError as error:
            print(f"Could not save server config: {error}")

    def load_all_config(self) -> None:
        """
        Load all configuration files needed
        """
        self.configuration_main.load_gui_config()
        self.server_main.load_server_config()
        self.configuration_main.add_plugins()

        # apply the theme selected by the settings
        self.configuration_main.change_theme_mode()

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        """
        Close event
        :param event:
        :return:
        """
        write_runtime_state_log(window=self, title="Close requested")

        if self.circuit.get_bus_number() > 0:
            quit_msg = self.tr("Are you sure that you want to exit VeraGrid?")
            reply: bool = yes_no_question(text=quit_msg, title=self.tr("Close"), parent=self)

            if not reply:
                # save config regardless
                self.save_all_config()
                event.ignore()
                return

        # save config regardless
        self.save_all_config()
        threads_stopped: bool = self.stop_project_threads()
        if not threads_stopped:
            event.ignore()
            self.show_warning_toast(
                self.tr("Some operations are still stopping. Try again after they finish.")
            )
            return
        else:
            pass

        if not self.diagrams_tab.power_import_pool.waitForDone(5000):
            event.ignore()
            self.show_warning_toast(self.tr("Some operations are still stopping. Try again after they finish."))
            return
        else:
            pass
        # Detached workspaces are not Qt children of the main window.
        if not self.dynamic_editor_workspace_session.close_all_for_project_replacement(parent=self):
            event.ignore()
            return
        else:
            pass
        if not self.window_manager.close_all():
            event.ignore()
            return
        else:
            pass
        if not self.stop_all_threads():
            event.ignore()
            self.show_warning_toast(self.tr("Some operations are still stopping. Try again after they finish."))
            return
        else:
            pass
        if self.live_mcp_bridge is not None:
            self.live_mcp_bridge.stop()
        else:
            pass
        event.accept()

    def get_simulations(self) -> List[DRIVER_OBJECTS]:
        """
        Get all threads that have to do with simulation
        :return: list of simulation driver objects
        """

        all_threads = list(self.session.drivers.values())

        # set the threads so that the diagram scene objects can plot them
        for diagram in self.diagrams_tab.diagram_widgets_list:
            if isinstance(diagram, (SchematicWidget, MapWidget)):
                diagram.set_results_to_plot(all_threads)

        return all_threads

    def get_available_drivers(self) -> List[DRIVER_OBJECTS]:
        """
        Get a list of all the available results' objects
        :return: list[object]
        """
        lst = list()

        for drv in self.get_simulations():
            if drv is not None:
                if drv.results is not None:
                    lst.append(drv)
                else:
                    pass
            else:
                pass

        return lst

    def get_time_indices(self) -> IntVec | None:
        """
        Get an array of indices of the time steps selected within the start-end interval
        :return: np.array[int]
        """

        if self.circuit.time_profile is None:
            return None
        else:
            start = self.get_simulation_start()
            end = self.get_simulation_end()

            return np.arange(start, end + 1, dtype=int)

    def modify_ui_options_according_to_the_engine(self) -> None:
        """
        Change the UI depending on the engine options.

        :return: None.
        """
        self.settings_window.modify_ui_options_according_to_the_engine()

    def modify_contingency_filter_mode(self) -> None:
        """
        Modify the contingency filter list model based on the selected filter mode.
        """
        filter_mode = self.settings_window.get_contingency_filter_by()

        if filter_mode == ContingencyFilteringMethods.AllActive:
            mdl = None

        elif filter_mode == ContingencyFilteringMethods.Country:
            mdl = gf.get_list_model(lst=[elm.name for elm in self.circuit.get_countries()],
                                    checks=True,
                                    check_value=True)

        elif filter_mode == ContingencyFilteringMethods.Community:
            mdl = gf.get_list_model(lst=[elm.name for elm in self.circuit.get_communities()],
                                    checks=True,
                                    check_value=True)

        elif filter_mode == ContingencyFilteringMethods.Region:
            mdl = gf.get_list_model(lst=[elm.name for elm in self.circuit.get_regions()],
                                    checks=True,
                                    check_value=True)

        elif filter_mode == ContingencyFilteringMethods.Municipality:
            mdl = gf.get_list_model(lst=[elm.name for elm in self.circuit.get_municipalities()],
                                    checks=True,
                                    check_value=True)

        elif filter_mode == ContingencyFilteringMethods.Area:
            mdl = gf.get_list_model(lst=[elm.name for elm in self.circuit.get_areas()],
                                    checks=True,
                                    check_value=True)

        elif filter_mode == ContingencyFilteringMethods.Zone:
            mdl = gf.get_list_model(lst=[elm.name for elm in self.circuit.get_zones()],
                                    checks=True,
                                    check_value=True)

        elif filter_mode == ContingencyFilteringMethods.SensitiveToMonitored:

            drv, res = self.session.linear_power_flow
            if res is None:
                self.show_warning_toast(self.tr("Run a linear analysis to enable filter contingencies by sensitivity"))
                mdl = None
                self.settings_window.contingencies_ui.contingency_filter_by_comboBox.setCurrentIndex(0)
            else:
                threshold = self.settings_window.get_linear_options().lodf_threshold
                sensitive_idx = self.circuit.get_contingency_groups_sensitive_to_monitoring(LODF=res.LODF,
                                                                                            threshold=threshold)
                mdl = gf.get_elm_chck_list_model(lst=self.circuit.contingency_groups,
                                                 check_status=sensitive_idx)
        else:
            raise Exception('Unsupported ContingencyFilteringMethod ' + str(filter_mode.value))

        self.settings_window.set_contingency_groups_filter_model(mdl)

    def get_contingency_groups_matching_the_filter(self) -> List[dev.ContingencyGroup]:
        """
        Get the list of contingencies that match the group
        :return:
        """
        filter_mode = self.settings_window.get_contingency_filter_by()
        filter_model = self.settings_window.contingencies_ui.contingency_group_filter_listView.model()

        if filter_mode == ContingencyFilteringMethods.AllActive:
            return self.circuit.get_contingency_groups_active()
        elif not isinstance(filter_model, QtGui.QStandardItemModel):
            return self.circuit.get_contingency_groups_active()

        elif filter_mode == ContingencyFilteringMethods.Country:
            if self.circuit.get_country_number() > 0:
                idx = gf.get_checked_indices(filter_model)
                elements = self.circuit.get_countries()
                return self.circuit.get_contingency_groups_in(grouping_elements=[elements[i] for i in idx])
            else:
                return self.circuit.get_contingency_groups_active()

        elif filter_mode == ContingencyFilteringMethods.Community:
            if self.circuit.get_communities_number() > 0:
                idx = gf.get_checked_indices(filter_model)
                elements = self.circuit.get_communities()
                return self.circuit.get_contingency_groups_in(grouping_elements=[elements[i] for i in idx])
            else:
                return self.circuit.get_contingency_groups_active()

        elif filter_mode == ContingencyFilteringMethods.Region:
            if self.circuit.get_regions_number() > 0:
                idx = gf.get_checked_indices(filter_model)
                elements = self.circuit.get_regions()
                return self.circuit.get_contingency_groups_in(grouping_elements=[elements[i] for i in idx])
            else:
                return self.circuit.get_contingency_groups_active()

        elif filter_mode == ContingencyFilteringMethods.Municipality:
            if self.circuit.get_municipalities_number() > 0:
                idx = gf.get_checked_indices(filter_model)
                elements = self.circuit.get_municipalities()
                return self.circuit.get_contingency_groups_in(grouping_elements=[elements[i] for i in idx])
            else:
                return self.circuit.get_contingency_groups_active()

        elif filter_mode == ContingencyFilteringMethods.Area:
            if self.circuit.get_area_number() > 0:
                idx = gf.get_checked_indices(filter_model)
                elements = self.circuit.get_areas()
                return self.circuit.get_contingency_groups_in(grouping_elements=[elements[i] for i in idx])
            else:
                return self.circuit.get_contingency_groups_active()

        elif filter_mode == ContingencyFilteringMethods.Zone:
            if self.circuit.get_zone_number() > 0:
                idx = gf.get_checked_indices(filter_model)
                elements = self.circuit.get_areas()
                return self.circuit.get_contingency_groups_in(grouping_elements=[elements[i] for i in idx])
            else:
                return self.circuit.get_contingency_groups_active()

        elif filter_mode == ContingencyFilteringMethods.SensitiveToMonitored:
            idx = gf.get_checked_indices(filter_model)
            return [self.circuit.contingency_groups[i] for i in idx]
        else:
            raise Exception('Unsupported ContingencyFilteringMethod ' + str(filter_mode.value))

    def valid_time_series(self):
        """
        Check if there are valid time series
        """
        if self.circuit.valid_for_simulation():
            if self.circuit.time_profile is not None:
                if self.circuit.get_time_number() > 0:
                    return True
        return False

    def add_simulation(self, val: SimulationTypes) -> None:
        """
        Add a simulation to the simulations list
        :param val: simulation type
        """
        if val not in self.stuff_running_now:
            self.stuff_running_now.append(val)
        else:
            pass

    def remove_simulation(self, val: SimulationTypes) -> None:
        """
        Remove a simulation from the simulations list
        :param val: simulation type
        """
        while val in self.stuff_running_now:
            self.stuff_running_now.remove(val)

    def clear_results(self):
        """
        Clear the results tab
        """
        if self.session.is_anything_running():
            self.show_warning_toast(self.tr("Wait until the running simulations finish before clearing results."))
            return
        else:
            pass

        self.session.clear()

        self.buses_for_storage = list()

        self.calculation_inputs_to_display = None

        self.available_results_dict = dict()
        self.results_tab.ui.resultsTableView.setModel(None)
        for diagram in self.diagrams_tab.diagram_widgets_list:
            self.diagrams_tab.update_diagram_results(diagram)
        self.results_tab.ui.results_treeView.setModel(None)

        self.setup_time_sliders()

        self.database_tab.ui.profiles_tableView.setModel(None)
        self.results_tab.ui.resultsTableView.setModel(None)
        self.database_tab.ui.dataStructureTableView.setModel(None)
        self.results_tab.ui.resultsLogsTreeView.setModel(None)

        self.settings_window.set_sbase(self.circuit.Sbase)
        self.settings_window.set_fbase(self.circuit.fBase)
        self.settings_window.set_model_version_text(
            QtCore.QCoreApplication.translate("SimulationsMain", "Model v. {model_version}").format(
                model_version=self.circuit.model_version,
            )
        )
        self.settings_window.set_grid_idtag_text(
            QtCore.QCoreApplication.translate("SimulationsMain", "idtag. {idtag}").format(
                idtag=self.circuit.idtag,
            )
        )
        self.settings_window.general_ui.user_name_label.setText(
            QtCore.QCoreApplication.translate("SimulationsMain", "User: {user_name}").format(
                user_name=self.circuit.user_name,
            )
        )
        if self.open_file_thread_object is not None:
            if isinstance(self.open_file_thread_object.file_name, str):
                self.settings_window.set_file_info_text(self.open_file_thread_object.file_name)

        self.results_tab.ui.units_label.setText("")

    @staticmethod
    def get_investments_combination_tree_model(drv: sim.InvestmentsEvaluationDriver) -> QtGui.QStandardItemModel:
        """
        Build the model for the Variations panel after an Investments evaluation.
        Only Pareto-front combinations are listed.

        :param drv: InvestmentsEvaluationDriver instance with finalized results
        :return: QStandardItemModel with one top-level row per Pareto combination
        """
        model: QtGui.QStandardItemModel = QtGui.QStandardItemModel()
        model.setHorizontalHeaderLabels(
            [QtCore.QCoreApplication.translate("SimulationsMain", "Pareto combination")] + list(drv.results.f_names)
        )

        # Iterate only over Pareto-front rows. sorting_indices points back into the
        # full _x/_f arrays, so drv.results.x[i, :] is still the right way to look
        # up the x vector. We tag each row with its original index via UserRole so
        # the click handler can recover the x vector regardless of how Qt later
        # sorts or filters the panel.
        for i in drv.results.sorting_indices:
            idx: np.ndarray = np.where(drv.results.x[i, :] != 0)[0]
            if len(idx):
                label_item: QtGui.QStandardItem = QtGui.QStandardItem(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Pareto combination {index}").format(
                        index=i,
                    )
                )
                label_item.setData(int(i), QtCore.Qt.ItemDataRole.UserRole)
                row_items: List[QtGui.QStandardItem] = [label_item] + [
                    QtGui.QStandardItem(f"{fi:.2f}") for fi in drv.results.f[i, :]
                ]
                model.appendRow(row_items)

                # Investment names go under the combination row as children. Clicks
                # on a child still trigger combinations_tree_clicked, which walks
                # back up to the top-level row to recover the combination index.
                for k in idx:
                    name_item: QtGui.QStandardItem = QtGui.QStandardItem(str(drv.results.x_names[k]))
                    label_item.appendRow([name_item])
            else:
                # empty combination (no investments active) - skip it
                pass

        return model

    @staticmethod
    def get_catalogue_combination_tree_model(
            drv: sim.CatalogueOptimizationDriver) -> QtGui.QStandardItemModel:
        """
        Build the model for the Variations panel after a Catalogue Optimization run.
        Only Pareto-front combinations are listed (using the deduplicated indices
        produced by InvestmentsEvaluationResults.finalize). Each combination row
        is expanded to show one child per decision variable in the form
        "<branch_name>: <integer index>", so the user can read off which
        template-pool index was chosen for each branch.

        :param drv: CatalogueOptimizationDriver instance with finalized results
        :return: QStandardItemModel with one top-level row per Pareto combination
        """
        model: QtGui.QStandardItemModel = QtGui.QStandardItemModel()
        model.setHorizontalHeaderLabels(
            [QtCore.QCoreApplication.translate("SimulationsMain", "Pareto combination")] + list(drv.results.f_names)
        )

        # Iterate over Pareto-front rows only. sorting_indices points back into
        # the full _x/_f arrays, so drv.results.x[i, :] is the right slice. We
        # tag each row with its combination index via UserRole so the click
        # handler can recover the integer x vector independently of any Qt
        # sorting or filtering applied to the view.
        for i in drv.results.sorting_indices:
            x_vec: np.ndarray = drv.results.x[i, :]
            label_item: QtGui.QStandardItem = QtGui.QStandardItem(
                QtCore.QCoreApplication.translate("SimulationsMain", "Pareto combination {index}").format(
                    index=i,
                )
            )
            label_item.setData(int(i), QtCore.Qt.ItemDataRole.UserRole)
            row_items: List[QtGui.QStandardItem] = [label_item] + [
                QtGui.QStandardItem(f"{fi:.2f}") for fi in drv.results.f[i, :]
            ]
            model.appendRow(row_items)

            # One child per decision variable: "<branch name>: <integer index>".
            # Unlike the Investments panel (binary vector, where zeros are
            # hidden), every catalogue slot has a meaningful non-zero meaning,
            # so we list all of them — the integer alone tells the user which
            # template pool index NSGA-3 picked for each branch.
            for k in range(len(x_vec)):
                child_text: str = f"{drv.results.x_names[k]}: {int(x_vec[k])}"
                name_item: QtGui.QStandardItem = QtGui.QStandardItem(child_text)
                label_item.appendRow([name_item])

        return model

    @staticmethod
    def get_short_circuits_combination_tree_model(drv: sim.ShortCircuitDriver) -> QtGui.QStandardItemModel:
        """
        Get the investments combination tree model
        :param drv:
        :return:
        """
        model = QtGui.QStandardItemModel()
        model.setHorizontalHeaderLabels(
            [QtCore.QCoreApplication.translate("SimulationsMain", "Short circuits")]
        )

        for i, sc_name in enumerate(drv.results.sc_names):
            row_items = [QtGui.QStandardItem(sc_name)]
            model.appendRow(row_items)

        return model

    def fill_combinations_tree(self, drv: DRIVER_OBJECTS | None):
        """
        Fill the tree driver
        :param drv: Any Driver object
        """
        if drv is None:
            self.diagrams_tab.ui.combinationsTreeView.setModel(None)
        else:
            if isinstance(drv, sim.InvestmentsEvaluationDriver):
                model = self.get_investments_combination_tree_model(drv=drv)
                self.diagrams_tab.ui.combinationsTreeView.setModel(model)

            elif isinstance(drv, sim.CatalogueOptimizationDriver):
                model = self.get_catalogue_combination_tree_model(drv=drv)
                self.diagrams_tab.ui.combinationsTreeView.setModel(model)

            elif isinstance(drv, sim.ProtectionSequenceDriver) and isinstance(drv.results, ProtectionSequenceResults):
                model = QtGui.QStandardItemModel()
                model.setHorizontalHeaderLabels([self.tr('Protection sequence cases')])
                all_cases = QtGui.QStandardItem(self.tr('All cases'))
                all_cases.setData('', QtCore.Qt.ItemDataRole.UserRole)
                model.appendRow([all_cases])
                for index, name in enumerate(drv.results.case_names):
                    item = QtGui.QStandardItem(f'{name} | {drv.results.case_fault_names[index]} ({drv.results.case_status[index]})')
                    item.setData(drv.results.case_idtags[index], QtCore.Qt.ItemDataRole.UserRole)
                    item.setToolTip(drv.results.case_errors[index])
                    model.appendRow([item])
                self.diagrams_tab.ui.combinationsTreeView.setModel(model)

            elif isinstance(drv, sim.ShortCircuitDriver):
                model = self.get_short_circuits_combination_tree_model(drv=drv)
                self.diagrams_tab.ui.combinationsTreeView.setModel(model)
                # self.diagrams_tab.ui.combinationsTreeView.expandAll()

            else:
                self.diagrams_tab.ui.combinationsTreeView.setModel(None)

    def build_results_tree_model(self, available_results: List[DRIVER_OBJECTS]) -> QtGui.QStandardItemModel:
        """
        Build the results tree with translated labels and enum payloads.

        :param available_results: Simulation drivers with result objects.
        :return: Tree model for the results view.
        """
        model: QtGui.QStandardItemModel = QtGui.QStandardItemModel()
        model.setHorizontalHeaderLabels([translate_tree_label('Results')])
        root_item: QtGui.QStandardItem = model.invisibleRootItem()

        for driver in available_results:
            # Study rows carry the simulation enum. The label can be translated independently.
            study_item: QtGui.QStandardItem = QtGui.QStandardItem(translate_tree_label(str(driver.tpe.value)))
            study_item.setEditable(False)
            study_item.setData(driver.tpe, QtCore.Qt.ItemDataRole.UserRole)

            icon_path: str | None = SIMULATION_ICONS_DICT.get(driver.tpe, None)
            if icon_path is not None:
                icon: QtGui.QIcon = QtGui.QIcon()
                icon.addPixmap(QtGui.QPixmap(icon_path))
                study_item.setIcon(icon)
            else:
                pass

            root_item.appendRow(study_item)
            # Protection reports are organized by case in the Protections results tab.
            if (
                driver.tpe not in (SimulationTypes.ProtectionCoordination_run, SimulationTypes.ProtectionSequence_run)
                and isinstance(driver.results, ResultsTemplate)
            ):
                self.fill_results_tree_model_item(parent_item=study_item,
                                                  results_tree=driver.results.get_results_type_tree())
            else:
                pass

        return model

    def fill_results_tree_model_item(self,
                                     parent_item: QtGui.QStandardItem,
                                     results_tree: ResultTreeValue) -> None:
        """
        Add result tree entries below one parent item.

        :param parent_item: Parent tree item.
        :param results_tree: Result tree as dictionaries or lists of result enums.
        :return: None.
        """
        if isinstance(results_tree, Mapping):
            for key, value in results_tree.items():
                # Group nodes are navigation labels. Leaf result nodes below them carry ResultTypes.
                source_text: str = str(key.value) if isinstance(key, ResultTypes) else str(key)
                group_item: QtGui.QStandardItem = QtGui.QStandardItem(translate_tree_label(source_text))
                group_item.setEditable(False)
                parent_item.appendRow(group_item)
                self.fill_results_tree_model_item(parent_item=group_item, results_tree=value)
        elif isinstance(results_tree, Sequence):
            for result_type in results_tree:
                if isinstance(result_type, ResultTypes):
                    result_item: QtGui.QStandardItem = QtGui.QStandardItem(
                        translate_tree_label(str(result_type.value))
                    )
                    result_item.setEditable(False)
                    result_item.setData(result_type, QtCore.Qt.ItemDataRole.UserRole)
                    parent_item.appendRow(result_item)
                else:
                    pass
        else:
            pass

    def update_available_results(self, completed_study: SimulationTypes | None = None) -> None:
        """
        Update the results that are displayed in the results tab.

        :param completed_study: Completed study to show on the current diagram, if any.
        :return: None.
        """

        self.available_results_dict = dict()
        steps_dict: Dict[SimulationTypes, List[str]] = dict()

        # clear results lists
        self.results_tab.ui.results_treeView.setModel(None)

        available_results = self.get_available_drivers()
        max_steps = 0
        for driver in available_results:
            if isinstance(driver.results, ResultsTemplate):
                self.available_results_dict[driver.tpe] = driver.results.get_results_type_dict()
            else:
                pass
            steps: List[str] = [str(step) for step in driver.get_steps()]
            steps_dict[driver.tpe] = steps
            if len(steps) > max_steps:
                max_steps = len(steps)
        self.diagrams_tab.available_results_steps_dict = steps_dict

        self.results_tab.ui.results_treeView.setModel(self.build_results_tree_model(available_results=available_results))
        current_diagram: BaseDiagramWidget | None = self.diagrams_tab.get_selected_diagram_widget()
        for diagram in self.diagrams_tab.diagram_widgets_list:
            if diagram is current_diagram:
                self.diagrams_tab.update_diagram_results(diagram, selected_study=completed_study)
            else:
                self.diagrams_tab.update_diagram_results(diagram)
        self.results_tab.ui.resultsTableView.setModel(None)
        self.results_tab.ui.resultsLogsTreeView.setModel(None)
        if current_diagram is not None and completed_study is not None and current_diagram.results_combo.currentData() == completed_study:
            current_diagram.colour_diagram(allow_popups=False)
        else:
            pass

        # Update the operator if existing
        operator_view_window = self.window_manager.get(key='operator_view')
        if isinstance(operator_view_window, OperatorView):
            operator_view_window.refresh_simulation_results()
        else:
            pass

    def get_compatible_from_to_buses_and_inter_branches(self) -> dev.InterAggregationInfo:
        """
        Get the lists that help defining the inter area objects
        :return: InterAggregationInfo
        """
        dev_tpe_from, dev_tpe_to = self.settings_window.get_from_to_exchange_types()
        from_idx, to_idx = self.settings_window.get_from_to_checked_indices()
        if self.settings_window.transfer_ui.fromListView.model() is not None:
            devs_from = self.circuit.get_elements_by_type(dev_tpe_from)
            objects_from: List[AREA_TYPES] = [
                elm for elm in (devs_from[i] for i in from_idx) if isinstance(elm, AREA_TYPES)
            ]
        else:
            objects_from: List[AREA_TYPES] = []
            self.show_error_toast(self.tr("No from areas!"))

        if self.settings_window.transfer_ui.toListView.model() is not None:
            devs_to = self.circuit.get_elements_by_type(dev_tpe_to)
            objects_to: List[AREA_TYPES] = [
                elm for elm in (devs_to[i] for i in to_idx) if isinstance(elm, AREA_TYPES)
            ]
        else:
            objects_to: List[AREA_TYPES] = []
            self.show_error_toast(self.tr("No to areas!"))

        info: dev.InterAggregationInfo = self.circuit.get_inter_aggregation_info(objects_from=objects_from,
                                                                                 objects_to=objects_to)

        if info.logger.has_logs():
            # Show dialogue
            self.show_logs(name="Add selected DB objects to current diagram", logger=info.logger)

        return info

    def get_selected_power_flow_options(self) -> sim.PowerFlowOptions:
        """
        Gather power flow run options from the SettingsWindow.

        :return: sim.PowerFlowOptions
        """
        return self.settings_window.get_selected_power_flow_options()

    def adjust_controls_start_tolerance(self, value: int | None = None) -> None:
        """
        Keep the controls activation tolerance consistent with the solver tolerance.

        :param value: Qt signal payload, unused
        :return: Nothing
        """
        self.settings_window.adjust_controls_start_tolerance(value=value)

    def get_selected_rms_simulation_options(self) -> sim.RmsOptions:
        """
        Gather rms simulation run options from the SettingsWindow.

        :return: sim.RmsOptions
        """
        return self.settings_window.get_selected_rms_simulation_options()

    def get_selected_rms_small_signal_stability_options(self) -> sim.RmsSmallSignalStabilityOptions:
        """
        Gather RMS SmallSignal simulation run options from the SettingsWindow.

        :return: RmsSmallSignalStabilityOptions
        """
        return self.settings_window.get_selected_rms_small_signal_stability_options()

    def get_selected_emt_simulation_options(self) -> sim.EmtOptions:
        """
        Gather EMT simulation run options from the SettingsWindow.

        :return: sim.EmtOptions
        """
        return self.settings_window.get_selected_emt_simulation_options()

    def get_selected_emt_small_signal_stability_options(self) -> sim.SmallSignalStabilityEmtOptions:
        """
        Gather EMT SmallSignal simulation run options from the SettingsWindow.

        :return: sim.SmallSignalStabilityEmtOptions
        """
        return self.settings_window.get_selected_emt_small_signal_stability_options()

    def select_optimization_results(self, computed: List[SimulationTypes]) -> SimulationTypes | None:
        """
        Select the optimization results the "OPF results to power flow" option sets into the power flow:
        the only ones computed, or the ones the user picks in a modal dialog when there are several.
        Without results, or if the user cancels, the option is unchecked and nothing is set.
        :param computed: simulations whose results are available, in the order to offer them
        :return: the selected simulation, or None
        """
        selected: SimulationTypes | None
        if len(computed) == 0:
            warning_msg(self.tr('There are no OPF or NTC results, '
                                'therefore this operation will not use optimization information.'))
            selected = None
        elif len(computed) == 1:
            selected = computed[0]
        else:
            dialog: QtWidgets.QDialog = QtWidgets.QDialog(self)
            dialog.setWindowTitle(self.tr('OPF results to power flow'))
            layout: QtWidgets.QVBoxLayout = QtWidgets.QVBoxLayout(dialog)

            label: QtWidgets.QLabel = QtWidgets.QLabel(self.tr('Results to set into the power flow:'), dialog)
            layout.addWidget(label)

            combo: QtWidgets.QComboBox = QtWidgets.QComboBox(dialog)
            tpe: SimulationTypes
            for tpe in computed:
                icon_path: str | None = SIMULATION_ICONS_DICT.get(tpe, None)
                if icon_path is not None:
                    combo.addItem(QtGui.QIcon(icon_path), tpe.value, tpe)
                else:
                    combo.addItem(tpe.value, tpe)
            layout.addWidget(combo)

            buttons: QtWidgets.QDialogButtonBox = QtWidgets.QDialogButtonBox(
                QtWidgets.QDialogButtonBox.StandardButton.Ok | QtWidgets.QDialogButtonBox.StandardButton.Cancel,
                dialog,
            )
            buttons.accepted.connect(dialog.accept)
            buttons.rejected.connect(dialog.reject)
            layout.addWidget(buttons)

            result_code: int = exec_dialog_safely(dialog)
            if result_code == int(QtWidgets.QDialog.DialogCode.Accepted):
                selected = combo.currentData()
            else:
                selected = None
            delete_dialog_safely(dialog)

        if selected is None:
            self.ui.actionOpf_to_Power_flow.setChecked(False)
        else:
            pass  # keep the option checked

        return selected

    def get_opf_results(
        self,
        use_opf: bool,
    ) -> sim.OptimalPowerFlowResults | sim.OptimalNetTransferCapacityResults | None:
        """
        Get the snapshot optimization results the power flow must reproduce (OPF or NTC).

        :param use_opf: use OPF flag
        :return: Snapshot OPF or NTC results, or None
        """
        opf_results: sim.OptimalPowerFlowResults | sim.OptimalNetTransferCapacityResults | None
        if use_opf:

            _, results = self.session.optimal_power_flow
            ntc_results: sim.OptimalNetTransferCapacityResults | None
            _, ntc_results = self.session.optimal_net_transfer_capacity

            # the results computed so far, which the user chooses from when there are several
            computed: List[SimulationTypes] = list()
            if results is not None:
                computed.append(SimulationTypes.OPF_run)
            else:
                pass  # no OPF results
            if ntc_results is not None:
                computed.append(SimulationTypes.OPF_NTC_run)
            else:
                pass  # no NTC results

            selected: SimulationTypes | None = self.select_optimization_results(computed=computed)
            if selected == SimulationTypes.OPF_run:
                opf_results = results
            elif selected == SimulationTypes.OPF_NTC_run:
                opf_results = ntc_results
            else:
                opf_results = None
        else:
            opf_results = None

        return opf_results

    def select_time_series_optimization_results(self, use_opf: bool) -> SimulationTypes | None:
        """
        Select the time series optimization results the power flow time series must reproduce
        :param use_opf: use OPF flag
        :return: OPFTimeSeries_run, SDDP_run, OptimalNetTransferCapacityTimeSeries_run, or None
        """
        if use_opf:
            opf_ts_results: sim.OptimalPowerFlowTimeSeriesResults | None
            sddp_results: sim.SddpResults | None
            ntc_ts_results: sim.OptimalNetTransferCapacityTimeSeriesResults | None
            _, opf_ts_results = self.session.optimal_power_flow_ts
            _, sddp_results = self.session.sddp
            _, ntc_ts_results = self.session.optimal_net_transfer_capacity_ts

            # the results computed so far, which the user chooses from when there are several
            computed: List[SimulationTypes] = list()
            if opf_ts_results is not None:
                computed.append(SimulationTypes.OPFTimeSeries_run)
            else:
                pass  # no OPF time series results
            if sddp_results is not None:
                computed.append(SimulationTypes.SDDP_run)
            else:
                pass  # no SDDP results
            if ntc_ts_results is not None:
                computed.append(SimulationTypes.OptimalNetTransferCapacityTimeSeries_run)
            else:
                pass  # no NTC time series results

            return self.select_optimization_results(computed=computed)
        else:
            return None

    def get_opf_ts_results(
        self,
        use_opf: bool,
    ) -> (
        sim.OptimalPowerFlowTimeSeriesResults
        | sim.SddpResults
        | sim.OptimalNetTransferCapacityTimeSeriesResults
        | None
    ):
        """
        Get the selected time-series optimization results (OPF TS, SDDP, or NTC TS).

        :param use_opf: use the OPF?
        :return: Selected time-series results, or None
        """
        selected: SimulationTypes | None = self.select_time_series_optimization_results(use_opf=use_opf)
        if selected == SimulationTypes.OPFTimeSeries_run:
            _, res = self.session.optimal_power_flow_ts
            return res
        elif selected == SimulationTypes.SDDP_run:
            _, res = self.session.sddp
            return res
        elif selected == SimulationTypes.OptimalNetTransferCapacityTimeSeries_run:
            _, res = self.session.optimal_net_transfer_capacity_ts
            return res
        else:
            return None

    def ts_flag(self) -> bool:
        """
        Is the time series flag enabled?
        :return:
        """
        return self.ui.actionactivate_time_series.isChecked()

    def power_flow_dispatcher(self):
        """
        Dispatch the power flow action
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.PowerFlowTimeSeries_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.PowerFlow_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)

        else:
            if self.ts_flag():
                self.run_power_flow_time_series()
            else:
                self.run_power_flow()

    def power_flow_3ph_dispatcher(self):
        """
        Dispatch the power flow action
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.PowerFlowTimeSeries3ph_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.PowerFlow3ph_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)

        else:
            if self.ts_flag():
                self.run_power_flow_time_series_3ph()
            else:
                self.run_power_flow3ph()

    def optimal_power_flow_dispatcher(self):
        """
        Dispatch the optimal power flow action
        :return:
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.OPFTimeSeries_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.OPF_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)
        else:
            if self.ts_flag():
                self.run_opf_time_series()
            else:
                self.run_opf()

    def sddp_dispatcher(self) -> None:
        """
        Dispatch the Stochastic Dual Dynamic Programming (SDDP) action.
        :return: None
        """
        if self.server_driver.is_running():
            instruction: RemoteInstruction = RemoteInstruction(
                operation=SimulationTypes.SDDP_run,
                scn_idx=self.database_tab.get_time_series_scn_idx(),
            )
            self.run_remote(instruction=instruction)
        else:
            self.run_sddp()

    def nodal_capacity_dispatcher(self):
        """
        Dispatch the nodal capacity action
        :return:
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.NodalCapacityTimeSeries_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.NodalCapacity_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)
        else:
            if self.ts_flag():
                self.run_nodal_capacity_time_series()
            else:
                self.run_nodal_capacity()

    def atc_dispatcher(self):
        """
        Dispatch the NTC action
        :return:
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.NetTransferCapacityTS_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.NetTransferCapacity_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)
        else:
            if self.ts_flag():
                self.run_available_transfer_capacity_ts()
            else:
                self.run_available_transfer_capacity()

    def optimal_ntc_opf_dispatcher(self):
        """
        Dispatch the optimal NTC action
        :return:
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.NetTransferCapacityTS_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.NetTransferCapacity_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)
        else:
            if self.ts_flag():
                self.run_opf_ntc_ts()
            else:
                self.run_opf_ntc()

    def linear_pf_dispatcher(self):
        """
        Dispatch the linear power flow action
        :return:
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.LinearAnalysis_TS_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.LinearAnalysis_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)
        else:
            if self.ts_flag():
                self.run_linear_analysis_ts()
            else:
                self.run_linear_analysis()

    def contingencies_dispatcher(self):
        """
        Dispatch the contingencies action
        :return:
        """
        if self.server_driver.is_running():
            if self.ts_flag():
                instruction = RemoteInstruction(operation=SimulationTypes.ContingencyAnalysisTS_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            else:
                instruction = RemoteInstruction(operation=SimulationTypes.ContingencyAnalysis_run, scn_idx=self.database_tab.get_time_series_scn_idx())

            self.run_remote(instruction=instruction)

        else:
            if self.ts_flag():
                self.run_contingency_analysis_ts()
            else:
                self.run_contingency_analysis()

    def reliability_dispatcher(self):
        """
        Dispatch the reliability action
        :return:
        """
        if self.server_driver.is_running():
            instruction = RemoteInstruction(operation=SimulationTypes.Reliability_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            self.run_remote(instruction=instruction)

        else:
            self.run_reliability()

    def rms_dispatcher(self):
        """
        Dispatch the reliability action
        :return:
        """
        if len(self.circuit.rms_events_groups) == 0:
            # An event group defines the simulation scenario, even when it
            # contains no events. Stop before either local or remote dispatch
            # so starting a simulation never modifies the circuit implicitly.
            error_msg(
                self.tr(
                    "An RMS simulation cannot run without an RMS Events Group. "
                    "Go to Events -> Add RMS event and add a group, even if it contains no events."
                )
            )
            return
        else:
            pass

        if self.server_driver.is_running():
            instruction = RemoteInstruction(operation=SimulationTypes.RmsDynamic_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            self.run_remote(instruction=instruction)

        else:
            if self.circuit.valid_for_simulation():

                if not self.session.is_this_running(SimulationTypes.RmsDynamic_run):

                    logger = self.circuit.check_rms_models()
                    if logger.has_errors():
                        # Show dialogue
                        dlg = LogsDialogue(name=self.tr("RMS pre simulation check"),
                                           logger=logger, parent=self)
                        dlg.setModal(True)
                        exec_dialog_safely(dialog=dlg)
                        return
                    else:
                        self.run_rms()

                else:
                    self.show_warning_toast(self.tr('Another rms simulation is running already...'))

            else:
                pass

    def emt_dispatcher(self):
        """
        Dispatch the reliability action
        :return:
        """
        if len(self.circuit.emt_events_groups) == 0:
            # Keep the EMT scenario selection explicit and block every
            # execution path until the circuit owns at least one group.
            error_msg(
                self.tr(
                    "An EMT simulation cannot run without an EMT Events Group. "
                    "Go to Events -> Add EMT event and add a group, even if it contains no events."
                )
            )
            return
        else:
            pass

        if self.server_driver.is_running():
            instruction = RemoteInstruction(operation=SimulationTypes.EmtDynamic_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            self.run_remote(instruction=instruction)

        else:
            if self.circuit.valid_for_simulation():

                if not self.session.is_this_running(SimulationTypes.EmtDynamic_run):

                    # logger = self.circuit.check_emt_models()
                    # if logger.has_errors():
                    #     # Show dialogue
                    #     dlg = LogsDialogue(name="EMT pre simulation check",
                    #                        logger=logger)
                    #     dlg.setModal(True)
                    #     dlg.exec()
                    #     return
                    # else:

                    self.run_emt()

                else:
                    self.show_warning_toast(self.tr('Another EMT simulation is running already...'))

            else:
                pass

    def rms_small_signal_dispatcher(self):
        """
        Dispatch the reliability action
        :return:
        """
        if self.server_driver.is_running():
            instruction = RemoteInstruction(operation=SimulationTypes.RmsSmallSignal_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            self.run_remote(instruction=instruction)

        else:
            self.run_rms_small_signal_stability()

    def emt_small_signal_dispatcher(self):
        """
        Dispatch the reliability action
        :return:
        """
        if self.server_driver.is_running():
            instruction = RemoteInstruction(operation=SimulationTypes.RmsSmallSignal_run, scn_idx=self.database_tab.get_time_series_scn_idx())
            self.run_remote(instruction=instruction)

        else:
            self.run_emt_small_signal_stability()

    def run_power_flow(self):
        """
        Run a power flow simulation
        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.PowerFlow_run):

                self.LOCK()

                self.add_simulation(SimulationTypes.PowerFlow_run)

                self.ui.progress_label.setText(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                # get the power flow options from the GUI
                options = self.get_selected_power_flow_options()

                opf_results = self.get_opf_results(use_opf=self.ui.actionOpf_to_Power_flow.isChecked())

                self.ui.progress_label.setText(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Running power flow..."))

                # set power flow object instance
                engine = self.get_preferred_engine()
                drv = sim.PowerFlowDriver(grid=self.circuit,
                                          options=options,
                                          opf_results=opf_results,
                                          engine=engine)

                self.session.run(drv,
                                 post_func=self.post_power_flow,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            else:
                self.show_warning_toast(self.tr('Another simulation of the same type is running...'))
        else:
            pass

    def run_power_flow_3ph(self):
        """
        Run a power flow simulation
        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.PowerFlow_run):

                self.LOCK()

                self.add_simulation(SimulationTypes.PowerFlow_run)

                self.ui.progress_label.setText(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                # get the power flow options from the GUI
                options = self.get_selected_power_flow_options()

                opf_results = self.get_opf_results(use_opf=self.ui.actionOpf_to_Power_flow.isChecked())

                self.ui.progress_label.setText(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Running power flow..."))

                # set power flow object instance
                engine = self.get_preferred_engine()
                drv = sim.PowerFlowDriver3Ph(grid=self.circuit,
                                             options=options,
                                             opf_results=opf_results if isinstance(opf_results, sim.OptimalPowerFlowResults) else None,
                                             engine=engine)

                self.session.run(drv,
                                 post_func=self.post_power_flow,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            else:
                self.show_warning_toast(self.tr('Another simulation of the same type is running...'))
        else:
            pass

    def post_power_flow(self):
        """
        Action performed after the power flow.
        Returns:

        """
        # update the results in the circuit structures

        _, results = self.session.power_flow

        if results is not None:
            self.ui.progress_label.setText('Colouring power flow results in the grid...')
            self.remove_simulation(SimulationTypes.PowerFlow_run)
            self.update_available_results(completed_study=SimulationTypes.PowerFlow_run)

            if results.converged:
                self.show_info_toast(self.tr("Power flow converged :)"))
            else:
                self.show_warning_toast(self.tr("Power flow not converged :/"))

        else:
            warning_msg(self.tr('There are no power flow results.\nIs there any slack bus or generator?'),
                        self.tr('Power flow'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_power_flow3ph(self):
        """
        Run a power flow simulation
        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.PowerFlow3ph_run):

                self.LOCK()

                self.add_simulation(SimulationTypes.PowerFlow3ph_run)

                self.ui.progress_label.setText(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                # get the power flow options from the GUI
                options = self.get_selected_power_flow_options()

                opf_results = self.get_opf_results(use_opf=self.ui.actionOpf_to_Power_flow.isChecked())

                self.ui.progress_label.setText(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Running power flow..."))

                # set power flow object instance
                engine = self.get_preferred_engine()
                drv = sim.PowerFlowDriver3Ph(grid=self.circuit,
                                             options=options,
                                             opf_results=opf_results if isinstance(opf_results, sim.OptimalPowerFlowResults) else None,
                                             engine=engine)

                self.session.run(drv,
                                 post_func=self.post_power_flow3ph,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            else:
                self.show_warning_toast(self.tr('Another simulation of the same type is running...'))
        else:
            pass

    def post_power_flow3ph(self):
        """
        Action performed after the power flow.
        Returns:

        """
        # update the results in the circuit structures

        driver, results = self.session.power_flow_3ph

        self.remove_simulation(SimulationTypes.PowerFlow3ph_run)

        try:
            if results is not None:
                self.ui.progress_label.setText('Colouring power flow results in the grid...')
                self.update_available_results(completed_study=SimulationTypes.PowerFlow3ph_run)

                if results.converged:
                    self.show_info_toast(self.tr("Power flow 3ph converged :)"))
                else:
                    self.show_warning_toast(self.tr("Power flow 3ph not converged :/"))

            elif driver is not None and driver.logger.has_errors():
                # The worker preserves the actual failure, including invalid Z0/Z2 data.
                self.show_logs(logger=driver.logger, name=self.tr('Power flow 3ph failed'))
            else:
                warning_msg(self.tr('There are no power flow results.\nIs there any slack bus or generator?'),
                            self.tr('Power flow'))
        finally:
            if not self.session.is_anything_running():
                self.UNLOCK()

    def add_harmonic_order(self) -> None:
        """Add the harmonic order configured in the SettingsWindow."""
        self.settings_window.add_harmonic_order()

    def remove_harmonic_orders(self) -> None:
        """Remove highlighted orders from the SettingsWindow."""
        self.settings_window.remove_harmonic_orders()

    def run_harmonics_3ph(self) -> None:
        """Start a harmonic study with an internally computed three-phase power flow.

        :return: None.
        """
        if self.circuit.valid_for_simulation():
            if not self.session.is_this_running(SimulationTypes.Harmonics3phase_run):
                selected_orders: np.ndarray | None = None
                if not self.settings_window.get_harmonics_use_spectra():
                    orders_list: QtWidgets.QListWidget = (
                        self.settings_window.harmonics_ui.harmonics_orders_listWidget
                    )
                    selected_orders = np.array([float(orders_list.item(index).data(QtCore.Qt.ItemDataRole.UserRole))
                                                for index in range(orders_list.count())
                                                if orders_list.item(index).checkState() == QtCore.Qt.CheckState.Checked])
                    if selected_orders.size == 0:
                        self.show_warning_toast(self.tr('Select at least one harmonic order.'))
                        return
                    else:
                        pass
                else:
                    pass
                self.LOCK()
                self.add_simulation(SimulationTypes.Harmonics3phase_run)
                driver: sim.Harmonics3phaseDriver = sim.Harmonics3phaseDriver(
                    grid=self.circuit, options=self.get_selected_power_flow_options(), selected_orders=selected_orders)
                self.session.run(driver, post_func=self.post_harmonics_3ph,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)
            else:
                self.show_warning_toast(self.tr('Another harmonics study is running.'))
        else:
            pass

    def post_harmonics_3ph(self) -> None:
        """Publish harmonic results or show the study failure diagnostics.

        :return: None.
        """
        driver, results = self.session.get_driver_results(SimulationTypes.Harmonics3phase_run)
        self.remove_simulation(SimulationTypes.Harmonics3phase_run)
        try:
            if results is not None:
                self.update_available_results(completed_study=SimulationTypes.Harmonics3phase_run)
                if driver is not None and any('Harmonic spectrum on slack generator ignored' in entry.msg
                                              for entry in driver.logger.entries):
                    self.show_warning_toast(self.tr('The spectrum on a slack generator was ignored.'))
                else:
                    pass
            elif driver is not None and driver.logger.has_errors():
                self.show_logs(logger=driver.logger, name=self.tr('Harmonics 3ph failed'))
            else:
                self.show_warning_toast(self.tr('No harmonic results are available.'))
        finally:
            if not self.session.is_anything_running():
                self.UNLOCK()
            else:
                pass

    def run_power_flow_time_series_3ph(self):
        """
        Run a three-phase power-flow time-series simulation in a separated thread from the GUI.

        :return: None.
        """
        if self.circuit.valid_for_simulation():
            if not self.session.is_this_running(SimulationTypes.PowerFlowTimeSeries3ph_run):
                if self.valid_time_series():
                    self.LOCK()

                    self.add_simulation(SimulationTypes.PowerFlowTimeSeries3ph_run)

                    self.ui.progress_label.setText(
                        QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                    opf_time_series_results = self.get_opf_ts_results(
                        use_opf=self.ui.actionOpf_to_Power_flow.isChecked()
                    )
                    options = self.get_selected_power_flow_options()

                    opf_ts_res = self.get_opf_ts_results(use_opf=self.ui.actionOpf_to_Power_flow.isChecked())
                    drv = sim.PowerFlowTimeSeriesDriver3Ph(
                        grid=self.circuit,
                        scn_idx=self.database_tab.get_time_series_scn_idx(),
                        options=options,
                        time_indices=self.get_time_indices(),
                        opf_time_series_results=(
                            opf_ts_res
                            if isinstance(opf_ts_res, sim.OptimalPowerFlowTimeSeriesResults)
                            else None
                        ),
                        clustering_results=self.get_clustering_results(),
                        engine=self.get_preferred_engine()
                    )

                    self.session.run(drv,
                                     post_func=self.post_power_flow_time_series_3ph,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                else:
                    self.show_warning_toast(self.tr('There are no time series.'))
            else:
                self.show_warning_toast(self.tr('Another three-phase time series power flow is being executed now...'))
        else:
            pass

    def post_power_flow_time_series_3ph(self):
        """
        Events to do when the three-phase time-series simulation has finished.

        :return: None.
        """
        _, results = self.session.power_flow_3ph_ts

        self.remove_simulation(SimulationTypes.PowerFlowTimeSeries3ph_run)

        try:
            if results is not None:
                results.expand_clustered_results()
                self.update_available_results(completed_study=SimulationTypes.PowerFlowTimeSeries3ph_run)
            else:
                self.show_warning_toast(self.tr('No results for the three-phase time series simulation.'))
        finally:
            if not self.session.is_anything_running():
                self.UNLOCK()

    def get_se_options(self) -> sim.StateEstimationOptions:
        """
        Gather State Estimation options from the SettingsWindow.

        :return: StateEstimationOptions
        """
        return self.settings_window.get_se_options()

    def run_state_estimation(self):
        """
        Run a power flow simulation
        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.StateEstimation_run):

                self.LOCK()

                self.add_simulation(SimulationTypes.StateEstimation_run)

                self.ui.progress_label.setText(
                    QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                # get the power flow options from the GUI
                options = self.get_se_options()

                self.ui.progress_label.setText('Running state estimation...')

                drv = sim.StateEstimationDriver(
                    self.circuit,
                    options,
)

                self.session.run(drv,
                                 post_func=self.post_state_estimation,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            else:
                self.show_warning_toast(self.tr('Another simulation of the same type is running...'))
        else:
            pass

    def post_state_estimation(self):
        """
        Action performed after the power flow.
        Returns:

        """
        # update the results in the circuit structures

        _, results = self.session.state_estimation

        if results is not None:
            self.ui.progress_label.setText('Colouring state estimation results in the grid...')
            self.remove_simulation(SimulationTypes.StateEstimation_run)
            self.update_available_results(completed_study=SimulationTypes.StateEstimation_run)

            if results.converged:
                self.show_info_toast(self.tr("State estimation converged :)"))
            else:
                self.show_warning_toast(self.tr("State estimation not converged :/"))

        else:
            warning_msg(self.tr('There are no state estimation results.\nIs there any slack bus or generator?'),
                        self.tr('State estimation'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def open_protection_coordination_editor(self) -> None:
        """Edit stored coordination pairs and inspect their characteristic plots.

        :return: None.
        """
        relays: list[dev.OvercurrentRelayDevice | dev.FuseDevice | dev.RecloserDevice] = list()
        for device_type in (DeviceType.OvercurrentRelayDevice, DeviceType.FuseDevice, DeviceType.RecloserDevice):
            raw_devices = self.circuit.get_elements_by_type(device_type)
            if isinstance(raw_devices, list):
                for elm in raw_devices:
                    if isinstance(elm, (dev.OvercurrentRelayDevice, dev.FuseDevice, dev.RecloserDevice)):
                        relays.append(elm)
                    else:
                        pass
            else:
                pass
        short_circuit, results = self.session.short_circuit
        if not isinstance(short_circuit, sim.ShortCircuitDriver) or short_circuit.grid is not self.circuit:
            short_circuit = None
        else:
            pass
        dialog: ProtectionCoordinationDialog = ProtectionCoordinationDialog(relays, self, circuit=self.circuit,
                                                                              short_circuit=short_circuit)
        if exec_dialog_safely(dialog=dialog) == QtWidgets.QDialog.DialogCode.Accepted:
            self.database_tab.view_objects_data()
        else:
            pass

    def protection_short_circuit_driver(self) -> sim.ShortCircuitDriver:
        """Return a configured fault study to reuse or prepare in the worker.

        :return: Study for the current circuit.
        """
        short_circuit, results = self.session.short_circuit
        if (isinstance(short_circuit, sim.ShortCircuitDriver) and short_circuit.grid is self.circuit
                and short_circuit.options is not None and short_circuit.pf_options is not None):
            return short_circuit
        else:
            options: sim.PowerFlowOptions = self.get_selected_power_flow_options()
            if self.settings_window.get_apply_impedance_tolerances():
                options.branch_impedance_tolerance_mode = BranchImpedanceMode.Lower
            else:
                options.branch_impedance_tolerance_mode = BranchImpedanceMode.Specified
            return sim.ShortCircuitDriver(grid=self.circuit, options=sim.ShortCircuitOptions(), pf_options=options,
                                          pf_results=None, pf_results3ph=None)

    def run_protection_sequence(self) -> None:
        """Run every enabled protection sequence case declared in the database.

        :return: None.
        """
        cases = self.circuit.get_elements_by_type(DeviceType.ProtectionSequenceCaseDevice)
        if self.session.is_this_running(SimulationTypes.ProtectionSequence_run):
            warning_msg(self.tr('A protection sequence is already running.'))
        elif not isinstance(cases, list) or not any(
            isinstance(case, ProtectionSequenceCase) and case.active for case in cases
        ):
            warning_msg(self.tr('Add at least one active protection sequence case in the database.'))
        elif not self.circuit.short_circuit_event:
            warning_msg(self.tr('Add at least one short-circuit event in the database.'))
        else:
            driver: sim.ProtectionSequenceDriver = sim.ProtectionSequenceDriver(self.protection_short_circuit_driver())
            self.add_simulation(SimulationTypes.ProtectionSequence_run)
            self.LOCK()
            self.session.run(driver, post_func=self.post_protection_sequence,
                             prog_func=self.ui.progressBar.setValue, text_func=self.ui.progress_label.setText)

    def post_protection_sequence(self) -> None:
        """Publish the event trace or report the worker's failure.

        :return: None.
        """
        sender: QtCore.QObject | None = self.sender()
        self.remove_simulation(SimulationTypes.ProtectionSequence_run)
        try:
            if isinstance(sender, GcThread) and sender.has_failed():
                if len(sender.logger.entries) > 0:
                    error_msg(self.tr('Protection sequence failed: ') + sender.logger.entries[-1].msg)
                else:
                    error_msg(self.tr('Protection sequence failed. Check the simulation log.'))
            else:
                driver = self.session.get_driver(SimulationTypes.ProtectionSequence_run)
                if (isinstance(driver, sim.ProtectionSequenceDriver)
                        and len(driver.short_circuit.results.snapshot_signature) == 1
                        and not driver.short_circuit.logger.has_errors()):
                    self.session.register(driver.short_circuit)
                else:
                    pass
                self.update_available_results(completed_study=SimulationTypes.ProtectionSequence_run)
                if driver is not None and driver.logger.has_errors():
                    self.show_warning_toast(self.tr('Some protection sequence cases failed. Check the case report and simulation log.'))
                else:
                    pass
        finally:
            if not self.session.is_anything_running():
                self.UNLOCK()
            else:
                pass

    def run_protection_coordination(self) -> None:
        """Run all active database coordination pairs against declared faults.

        :return: None.
        """
        pairs = self.circuit.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)
        if self.session.is_this_running(SimulationTypes.ProtectionCoordination_run):
            warning_msg(self.tr('A protection coordination study is already running.'))
        elif not isinstance(pairs, list) or not any(
            isinstance(pair, ProtectionCoordinationPair) and pair.active for pair in pairs
        ):
            warning_msg(self.tr('Add at least one active protection coordination pair in the database.'))
        elif not self.circuit.short_circuit_event:
            warning_msg(self.tr('Add at least one short-circuit event in the database.'))
        else:
            driver: sim.ProtectionCoordinationDriver = sim.ProtectionCoordinationDriver(self.protection_short_circuit_driver())
            self.add_simulation(SimulationTypes.ProtectionCoordination_run)
            self.LOCK()
            self.session.run(driver, post_func=self.post_protection_coordination,
                             prog_func=self.ui.progressBar.setValue, text_func=self.ui.progress_label.setText)

    def post_protection_coordination(self) -> None:
        """Publish the coordination report and indicate any rejected cases.

        :return: None.
        """
        sender: QtCore.QObject | None = self.sender()
        self.remove_simulation(SimulationTypes.ProtectionCoordination_run)
        try:
            if isinstance(sender, GcThread) and sender.has_failed():
                error_msg(self.tr('Protection coordination failed. Check the simulation log.'))
            else:
                driver = self.session.get_driver(SimulationTypes.ProtectionCoordination_run)
                if (isinstance(driver, sim.ProtectionCoordinationDriver)
                        and len(driver.short_circuit.results.snapshot_signature) == 1
                        and not driver.short_circuit.logger.has_errors()):
                    self.session.register(driver.short_circuit)
                else:
                    pass
                self.update_available_results(completed_study=SimulationTypes.ProtectionCoordination_run)
                if driver is not None and driver.logger.has_errors():
                    self.show_warning_toast(self.tr('Some coordination cases could not be evaluated. Check the case report and simulation log.'))
                else:
                    pass
        finally:
            if not self.session.is_anything_running():
                self.UNLOCK()
            else:
                pass

    def run_short_circuit(self):
        """
        Run a short circuit simulation
        The short circuit simulation must be performed after a power flow simulation
        without any load or topology change
        :return:
        """
        if self.circuit.valid_for_simulation():
            if not self.session.is_this_running(SimulationTypes.ShortCircuit_run):

                _, pf_results = self.session.power_flow
                _, pf_results3ph = self.session.power_flow_3ph

                if self.circuit.get_short_circuit_event_number() == 0:
                    warning_msg(self.tr(
                        "You need to define short circuits in the Database.\n"
                        "Add them by right click on a bus and selecting on the context menu."
                    ))
                else:
                    methods = {event.method for event in self.circuit.short_circuit_event}
                    needs_pf = any(method in (MethodShortCircuit.sequences, MethodShortCircuit.sequences_vsc)
                                   for method in methods)
                    needs_pf_3ph = MethodShortCircuit.phases in methods

                    missing = list()
                    if needs_pf and pf_results is None:
                        missing.append('Run a power flow simulation first.')
                    if needs_pf_3ph and pf_results3ph is None:
                        missing.append('Run a 3-phase power flow simulation first.')

                    if missing:
                        info_msg(self.tr(
                            "{missing_results}\nThe results are needed to initialize this simulation."
                        ).format(missing_results="\n".join(missing)))
                    else:
                        self.add_simulation(SimulationTypes.ShortCircuit_run)

                        self.LOCK()

                        if self.settings_window.get_apply_impedance_tolerances():
                            branch_impedance_tolerance_mode = BranchImpedanceMode.Lower
                        else:
                            branch_impedance_tolerance_mode = BranchImpedanceMode.Specified

                        # get the power flow options from the GUI
                        sc_options = sim.ShortCircuitOptions()

                        pf_options = self.get_selected_power_flow_options()
                        if any(sc.method == MethodShortCircuit.sequences_vsc
                               for sc in self.circuit.short_circuit_event):
                            pf_options.limit_i_vsc = True

                        drv = sim.ShortCircuitDriver(grid=self.circuit,
                                                     options=sc_options,
                                                     pf_options=pf_options,
                                                     pf_results=pf_results,
                                                     pf_results3ph=pf_results3ph)
                        self.session.run(drv,
                                         post_func=self.post_short_circuit,
                                         prog_func=self.ui.progressBar.setValue,
                                         text_func=self.ui.progress_label.setText)
            else:
                warning_msg(self.tr('Another short circuit is being executed now...'))
        else:
            pass

    def post_short_circuit(self):
        """
        Action performed after the short circuit.
        Returns:

        """
        # Read the Qt worker first because it carries the actual exception log
        # when the driver failed before publishing results into the session.
        sender: QtCore.QObject | None = self.sender()
        worker_failed: bool = False
        error_text: str = self.tr('The short-circuit worker finished without results.')
        results: sim.ShortCircuitResults | None

        if isinstance(sender, GcThread):
            results = sender.driver.results
            worker_failed = sender.has_failed()

            if len(sender.logger.entries) > 0:
                error_text = sender.logger.entries[-1].msg
            else:
                if len(sender.driver.logger.entries) > 0:
                    error_text = sender.driver.logger.entries[-1].msg
                else:
                    pass
        else:
            # Direct calls, tests and older code paths still retrieve the
            # results from the session as before.
            _, results = self.session.short_circuit

        self.remove_simulation(SimulationTypes.ShortCircuit_run)

        try:
            if results is not None and not worker_failed:
                self.ui.progress_label.setText('Colouring short circuit results in the grid...')
                self.update_available_results(completed_study=SimulationTypes.ShortCircuit_run)

            else:
                error_msg(self.tr('Short circuit failed:\n') + error_text)
        finally:
            if not self.session.is_anything_running():
                self.UNLOCK()

    def get_linear_options(self) -> sim.LinearAnalysisOptions:
        """
        Get the LinearAnalysisOptions defined by the SettingsWindow.

        :return: LinearAnalysisOptions
        """
        return self.settings_window.get_linear_options()

    def run_linear_analysis(self):
        """
        Run a Power Transfer Distribution Factors analysis
        :return:
        """
        if self.circuit.valid_for_simulation():
            if not self.session.is_this_running(SimulationTypes.LinearAnalysis_run):

                self.add_simulation(SimulationTypes.LinearAnalysis_run)

                self.LOCK()

                opf_results = self.get_opf_results(use_opf=self.ui.actionOpf_to_Power_flow.isChecked())

                engine = self.get_preferred_engine()
                drv = sim.LinearAnalysisDriver(grid=self.circuit,
                                               options=self.get_linear_options(),
                                               engine=engine,
                                               opf_results=opf_results if isinstance(opf_results, sim.OptimalPowerFlowResults) else None,
)

                self.session.run(drv,
                                 post_func=self.post_linear_analysis,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)
            else:
                self.show_warning_toast(self.tr('Another PTDF is being executed now...'))
        else:
            pass

    def post_linear_analysis(self):
        """
        Action performed after the short circuit.
        Returns:

        """
        self.remove_simulation(SimulationTypes.LinearAnalysis_run)

        # update the results in the circuit structures
        _, results = self.session.linear_power_flow
        if results is not None:

            self.ui.progress_label.setText('Colouring PTDF results in the grid...')

            self.update_available_results(completed_study=SimulationTypes.LinearAnalysis_run)
        else:
            self.show_warning_toast(self.tr('Something went wrong, There are no PTDF results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_linear_analysis_ts(self):
        """
        Run PTDF time series simulation
        """
        if self.circuit.valid_for_simulation():
            if self.valid_time_series():
                if not self.session.is_this_running(SimulationTypes.LinearAnalysis_TS_run):

                    self.add_simulation(SimulationTypes.LinearAnalysis_TS_run)
                    self.LOCK()

                    opf_time_series_results = self.get_opf_ts_results(
                        use_opf=self.ui.actionOpf_to_Power_flow.isChecked()
                    )

                    drv = sim.LinearAnalysisTimeSeriesDriver(grid=self.circuit,
                                                             scn_idx=self.database_tab.get_time_series_scn_idx(),
                                                             options=self.get_linear_options(),
                                                             time_indices=self.get_time_indices(),
                                                             clustering_results=self.get_clustering_results(),
                                                             opf_time_series_results=opf_time_series_results)

                    self.session.run(drv,
                                     post_func=self.post_linear_analysis_ts,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                else:
                    warning_msg(self.tr('Another PTDF time series is being executed now...'))
            else:
                self.show_warning_toast(self.tr('There are no time series...'))

    def post_linear_analysis_ts(self):
        """
        Action performed after the short circuit.
        Returns:

        """
        self.remove_simulation(SimulationTypes.LinearAnalysis_TS_run)

        # update the results in the circuit structures
        _, results = self.session.linear_power_flow_ts
        if results is not None:

            # expand the clusters
            results.expand_clustered_results()

            self.ui.progress_label.setText('Colouring PTDF results in the grid...')

            if results.S.shape[0] > 0:
                self.update_available_results(completed_study=SimulationTypes.LinearAnalysis_TS_run)
            else:
                self.update_available_results()
                self.show_warning_toast(self.tr('Cannot colour because the PTDF results have zero time steps :/'))

        else:
            self.show_warning_toast(self.tr('Something went wrong, There are no PTDF Time series results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def on_contingency_engine_changed(self) -> None:
        """
        Update contingency base/post-contingency solver selectors when the contingency engine changes.

        :return: None.
        """
        self.settings_window.on_contingency_engine_changed()

    def get_contingency_options(self) -> sim.ContingencyAnalysisOptions:
        """
        Collect contingency analysis options from the Contingencies page.

        :return: ContingencyAnalysisOptions instance.
        """
        return self.settings_window.get_contingency_options(
            contingency_groups=self.get_contingency_groups_matching_the_filter()
        )

    def run_contingency_analysis(self):
        """
        Run a Power Transfer Distribution Factors analysis
        :return:
        """
        if self.circuit.valid_for_simulation():

            if len(self.circuit.contingency_groups) > 0:

                if not self.session.is_this_running(SimulationTypes.ContingencyAnalysis_run):

                    self.add_simulation(SimulationTypes.ContingencyAnalysis_run)

                    self.LOCK()

                    opf_results = self.get_opf_results(use_opf=self.ui.actionOpf_to_Power_flow.isChecked())

                    drv = sim.ContingencyAnalysisDriver(grid=self.circuit,
                                                        options=self.get_contingency_options(),
                                                        linear_multiple_contingencies=None,  # it initializes inside
                                                        opf_results=opf_results if isinstance(opf_results, sim.OptimalPowerFlowResults) else None,
                                                        engine=self.get_preferred_engine(),
                                                        scn_idx=self.database_tab.get_time_series_scn_idx())

                    self.session.run(drv,
                                     post_func=self.post_contingency_analysis,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                else:
                    self.show_warning_toast(self.tr('Another contingency analysis is being executed now...'))

            else:
                self.show_warning_toast(self.tr('There are no contingency groups declared...'))
        else:
            pass

    def post_contingency_analysis(self):
        """
        Action performed after the short circuit.
        Returns:

        """
        self.remove_simulation(SimulationTypes.ContingencyAnalysis_run)

        # update the results in the circuit structures
        _, results = self.session.contingency
        if results is not None:

            self.ui.progress_label.setText('Colouring contingency analysis results in the grid...')

            self.update_available_results(completed_study=SimulationTypes.ContingencyAnalysis_run)

        else:
            self.show_error_toast(self.tr('Something went wrong, There are no contingency analysis results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_contingency_analysis_ts(self) -> None:
        """
        Run a Power Transfer Distribution Factors analysis
        :return:
        """
        if self.circuit.valid_for_simulation():

            if len(self.circuit.contingency_groups) > 0:

                if self.valid_time_series():
                    if not self.session.is_this_running(SimulationTypes.ContingencyAnalysisTS_run):

                        self.add_simulation(SimulationTypes.ContingencyAnalysisTS_run)

                        self.LOCK()

                        opf_ts_results = self.get_opf_ts_results(use_opf=self.ui.actionOpf_to_Power_flow.isChecked())

                        drv = sim.ContingencyAnalysisTimeSeriesDriver(grid=self.circuit,
                                                                      options=self.get_contingency_options(),
                                                                      time_indices=self.get_time_indices(),
                                                                      clustering_results=self.get_clustering_results(),
                                                                      opf_time_series_results=opf_ts_results,
                                                                      engine=self.get_preferred_engine(),
                                                                      scn_idx=self.database_tab.get_time_series_scn_idx())

                        self.session.run(drv,
                                         post_func=self.post_contingency_analysis_ts,
                                         prog_func=self.ui.progressBar.setValue,
                                         text_func=self.ui.progress_label.setText)
                    else:
                        self.show_warning_toast(self.tr('Another LODF is being executed now...'))
                else:
                    self.show_warning_toast(self.tr('There are no time series...'))

            else:
                self.show_warning_toast(self.tr('There are no contingency groups declared...'))

        else:
            pass

    def post_contingency_analysis_ts(self) -> None:
        """
        Action performed after the short circuit.
        Returns:

        """
        self.remove_simulation(SimulationTypes.ContingencyAnalysisTS_run)

        # update the results in the circuit structures
        _, results = self.session.contingency_ts
        if results is not None:

            # expand the clusters
            results.expand_clustered_results()

            self.ui.progress_label.setText('Colouring results in the grid...')

            self.update_available_results(completed_study=SimulationTypes.ContingencyAnalysisTS_run)

        else:
            self.show_error_toast(self.tr('Something went wrong, There are no contingency time series results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_available_transfer_capacity(self):
        """
        Run a Power Transfer Distribution Factors analysis
        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.NetTransferCapacity_run):
                atc_params = self.settings_window.get_atc_params()
                distributed_slack = atc_params["distributed_slack"]
                dT = 1.0
                threshold = atc_params["threshold"]
                max_report_elements = 5
                # available transfer capacity inter areas
                info: dev.InterAggregationInfo = self.get_compatible_from_to_buses_and_inter_branches()

                if not info.valid:
                    return

                idx_from: IntVec = info.idx_bus_from
                idx_to: IntVec = info.idx_bus_to
                idx_br: IntVec = info.idx_branches
                sense_br: Vec = info.sense_branches

                # HVDC
                idx_hvdc_br: IntVec = info.idx_hvdc
                sense_hvdc_br: Vec = info.sense_hvdc

                if atc_params["use_pf_values"]:
                    _, pf_results = self.session.power_flow
                    if pf_results is not None:
                        Pf = pf_results.Sf.real
                        Pf_hvdc = pf_results.Pf_hvdc.real
                        use_provided_flows = True
                    else:
                        self.show_warning_toast(
                            self.tr('There were no power flow values available. Linear flows will be used.'))
                        use_provided_flows = False
                        Pf_hvdc = None
                        Pf = None
                else:
                    use_provided_flows = False
                    Pf = None
                    Pf_hvdc = None

                if len(idx_from) == 0:
                    error_msg(self.tr('The area "from" has no buses!'))
                    return

                if len(idx_to) == 0:
                    error_msg(self.tr('The area "to" has no buses!'))
                    return

                if len(idx_br) == 0:
                    error_msg(self.tr('There are no inter-area Branches!'))
                    return

                mode = atc_params["transfer_method"]

                options = sim.AvailableTransferCapacityOptions(distributed_slack=distributed_slack,
                                                               use_provided_flows=use_provided_flows,
                                                               bus_idx_from=idx_from,
                                                               bus_idx_to=idx_to,
                                                               idx_br=idx_br,
                                                               sense_br=sense_br,
                                                               Pf=Pf,
                                                               idx_hvdc_br=idx_hvdc_br,
                                                               sense_hvdc_br=sense_hvdc_br,
                                                               Pf_hvdc=Pf_hvdc,
                                                               dT=dT,
                                                               threshold=threshold,
                                                               mode=mode,
                                                               max_report_elements=max_report_elements)

                drv = sim.AvailableTransferCapacityDriver(grid=self.circuit,
                                                          options=options,
                                                          scn_idx=self.database_tab.get_time_series_scn_idx())

                self.session.run(drv,
                                 post_func=self.post_available_transfer_capacity,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)
                self.add_simulation(SimulationTypes.NetTransferCapacity_run)
                self.LOCK()

            else:
                self.show_warning_toast(self.tr('Another contingency analysis is being executed now...'))

        else:
            pass

    def post_available_transfer_capacity(self):
        """
        Action performed after the short circuit.
        Returns:

        """
        self.remove_simulation(SimulationTypes.NetTransferCapacity_run)
        _, results = self.session.net_transfer_capacity

        # update the results in the circuit structures
        if results is not None:

            self.ui.progress_label.setText('Colouring ATC results in the grid...')

            self.update_available_results(completed_study=SimulationTypes.NetTransferCapacity_run)
        else:
            self.show_error_toast(self.tr('Something went wrong, There are no ATC results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_available_transfer_capacity_ts(self, use_clustering=False):
        """
        Run a Power Transfer Distribution Factors analysis
        :return:
        """
        if self.circuit.valid_for_simulation():

            if self.valid_time_series():
                if not self.session.is_this_running(SimulationTypes.NetTransferCapacity_run):

                    atc_params = self.settings_window.get_atc_params()
                    distributed_slack = atc_params["distributed_slack"]
                    dT = 1.0
                    threshold = atc_params["threshold"]
                    max_report_elements = 5

                    # available transfer capacity inter areas
                    info: dev.InterAggregationInfo = self.get_compatible_from_to_buses_and_inter_branches()

                    if not info.valid:
                        return

                    idx_from = info.idx_bus_from
                    idx_to = info.idx_bus_to
                    idx_br = info.idx_branches
                    sense_br = info.sense_branches

                    # HVDC
                    idx_hvdc_br = info.idx_hvdc
                    sense_hvdc_br = info.sense_hvdc

                    if atc_params["use_pf_values"]:
                        _, pf_results = self.session.power_flow_ts
                        if pf_results is not None:
                            Pf = np.asarray(pf_results.Sf.real, dtype=np.float64)
                            Pf_hvdc = np.asarray(pf_results.hvdc_Pf.real, dtype=np.float64)
                            use_provided_flows = True
                        else:
                            warning_msg(
                                self.tr('There were no power flow values available. Linear flows will be used.'))
                            use_provided_flows = False
                            Pf_hvdc = None
                            Pf = None
                    else:
                        use_provided_flows = False
                        Pf_hvdc = None
                        Pf = None

                    if len(idx_from) == 0:
                        error_msg(self.tr('The area "from" has no buses!'))
                        return

                    if len(idx_to) == 0:
                        error_msg(self.tr('The area "to" has no buses!'))
                        return

                    if len(idx_br) == 0:
                        error_msg(self.tr('There are no inter-area Branches!'))
                        return

                    mode = atc_params["transfer_method"]
                    cluster_number = self.settings_window.get_cluster_number()
                    options = sim.AvailableTransferCapacityOptions(distributed_slack=distributed_slack,
                                                                   use_provided_flows=use_provided_flows,
                                                                   bus_idx_from=idx_from,
                                                                   bus_idx_to=idx_to,
                                                                   idx_br=idx_br,
                                                                   sense_br=sense_br,
                                                                   Pf=Pf,
                                                                   idx_hvdc_br=idx_hvdc_br,
                                                                   sense_hvdc_br=sense_hvdc_br,
                                                                   Pf_hvdc=Pf_hvdc,
                                                                   dT=dT,
                                                                   threshold=threshold,
                                                                   mode=mode,
                                                                   max_report_elements=max_report_elements,
                                                                   use_clustering=use_clustering,
                                                                   cluster_number=cluster_number)

                    drv = sim.AvailableTransferCapacityTimeSeriesDriver(
                        grid=self.circuit,
                        options=options,
                        time_indices=self.get_time_indices(),
                        clustering_results=self.get_clustering_results(),
                        scn_idx=self.database_tab.get_time_series_scn_idx()
                    )

                    self.session.run(drv,
                                     post_func=self.post_available_transfer_capacity_ts,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                    self.add_simulation(SimulationTypes.NetTransferCapacityTS_run)
                    self.LOCK()

                else:
                    self.show_warning_toast(self.tr('Another ATC time series is being executed now...'))
            else:
                self.show_warning_toast(self.tr('There are no time series!'))
        else:
            pass

    def post_available_transfer_capacity_ts(self):
        """
        Action performed after the short circuit.
        Returns:

        """
        self.remove_simulation(SimulationTypes.NetTransferCapacityTS_run)

        # update the results in the circuit structures
        _, results = self.session.net_transfer_capacity_ts
        if results is not None:

            # expand the clusters
            results.expand_clustered_results()

            self.ui.progress_label.setText('Colouring ATC time series results in the grid...')

            self.update_available_results(completed_study=SimulationTypes.NetTransferCapacityTS_run)
        else:
            self.show_error_toast(self.tr('Something went wrong, There are no ATC time series results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_continuation_power_flow(self):
        """
        Run voltage stability (voltage collapse) in a separated thread
        :return:
        """

        if self.circuit.valid_for_simulation():

            pf_drv, pf_results = self.session.power_flow

            if pf_results is not None:

                if not self.session.is_this_running(SimulationTypes.ContinuationPowerFlow_run):

                    # get the selected UI options
                    cpf_params = self.settings_window.get_cpf_params()
                    use_alpha = cpf_params["start_from_default"]

                    # direction vector
                    alpha = cpf_params["alpha"]
                    n = len(self.circuit.buses)

                    # vector that multiplies the target power: The continuation direction
                    alpha_vec = np.ones(n)

                    if cpf_params["atc_mode"]:
                        use_alpha = True
                        info: dev.InterAggregationInfo = self.get_compatible_from_to_buses_and_inter_branches()

                        if info.valid:
                            idx_from = info.idx_bus_from
                            idx_to = info.idx_bus_to

                            alpha_vec[idx_from] *= 2
                            alpha_vec[idx_to] *= -2
                            sel_bus_idx = np.zeros(0, dtype=int)  # for completeness

                            # HVDC
                            idx_hvdc_br = info.idx_hvdc
                            sense_hvdc_br = info.sense_hvdc
                        else:
                            sel_bus_idx = np.zeros(0, dtype=int)  # for completeness
                            # incompatible areas...exit
                            return
                    else:
                        sel_buses = self.diagrams_tab.get_diagram_selected_buses()
                        if len(sel_buses) == 0:
                            # all nodes
                            alpha_vec *= alpha
                            sel_bus_idx = np.zeros(0, dtype=int)  # for completeness
                        else:
                            # pick the selected nodes
                            sel_bus_idx = np.array([k for k, bus, graphic_obj in sel_buses])
                            alpha_vec[sel_bus_idx] = alpha_vec[sel_bus_idx] * alpha

                    use_profiles = cpf_params["start_from_selected"]
                    start_idx = cpf_params["departure_idx"]
                    end_idx = cpf_params["target_idx"]

                    if len(sel_bus_idx) > 0:
                        S = self.circuit.get_Sbus()
                        if S[sel_bus_idx].sum() == 0:
                            warning_msg(self.tr('You have selected a group of buses with no power injection.\n'
                                                'this will result in an infinite continuation, since the loading variation '
                                                'of buses with zero injection will be infinite.'),
                                        self.tr('Continuation Power Flow'))
                            return

                    pf_options = self.get_selected_power_flow_options()

                    # declare voltage collapse options
                    vc_options = sim.ContinuationPowerFlowOptions(step=0.0001,
                                                                  approximation_order=sim.CpfParametrization.Natural,
                                                                  adapt_step=True,
                                                                  step_min=0.00001,
                                                                  step_max=0.2,
                                                                  error_tol=1e-3,
                                                                  tol=pf_options.tolerance,
                                                                  max_it=pf_options.max_iter,
                                                                  stop_at=cpf_params["stop_at"],
                                                                  verbose=0)

                    if use_alpha:
                        """
                        use the current power situation as start
                        and a linear combination of the current situation as target
                        """
                        # lock the UI
                        self.LOCK()

                        drv: sim.ContinuationPowerFlowDriver | None = None
                        try:
                            self.ui.progress_label.setText(
                                QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                            #  compose the base power
                            Sbase: CxVec = pf_results.Sbus / self.circuit.Sbase

                            base_overload_number = len(np.where(np.abs(pf_results.loading) > 1)[0])

                            vc_inputs = sim.ContinuationPowerFlowInput(Sbase=Sbase,
                                                                       Vbase=pf_results.voltage,
                                                                       Starget=Sbase * alpha,
                                                                       base_overload_number=base_overload_number)

                            pf_options = self.get_selected_power_flow_options()

                            # create object
                            drv = sim.ContinuationPowerFlowDriver(grid=self.circuit,
                                                                  options=vc_options,
                                                                  inputs=vc_inputs,
                                                                  pf_options=pf_options,
                                                                  scn_idx=self.database_tab.get_time_series_scn_idx())
                            self.add_simulation(SimulationTypes.ContinuationPowerFlow_run)
                            self.session.run(drv,
                                             post_func=self.post_continuation_power_flow,
                                             prog_func=self.ui.progressBar.setValue,
                                             text_func=self.ui.progress_label.setText)
                        except Exception as e:
                            error_message: str = str(e)
                            self.remove_simulation(SimulationTypes.ContinuationPowerFlow_run)
                            self.UNLOCK()
                            self.show_error_toast(self.tr("Voltage stability failed to start"), duration=4000)
                            if drv is not None:
                                drv.logger.add_error(error_message)
                                self.show_logs(logger=drv.logger, name=self.tr("Voltage stability logs"))
                            else:
                                pass

                    elif use_profiles:
                        """
                        Here the start and finish power states are taken from the profiles
                        """
                        if start_idx > -1 and end_idx > -1:

                            # lock the UI
                            self.LOCK()

                            drv: sim.ContinuationPowerFlowDriver | None = None
                            try:
                                nc_start = compile_numerical_circuit_at(
                                    circuit=self.circuit,
                                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                                    t_idx=start_idx)
                                Sbus_init = nc_start.get_power_injections_pu()

                                nc_end = compile_numerical_circuit_at(
                                    circuit=self.circuit,
                                    scn_idx=self.database_tab.get_time_series_scn_idx(),
                                    t_idx=end_idx)
                                Sbus_end = nc_end.get_power_injections_pu()

                                pf_drv_start = sim.PowerFlowDriver(
                                    grid=self.circuit,
                                    options=pf_options,
)
                                pf_drv_start.run()

                                # get the power Injections array to get the initial and end points
                                vc_inputs = sim.ContinuationPowerFlowInput(Sbase=Sbus_init,
                                                                           Vbase=pf_drv_start.results.voltage,
                                                                           Starget=Sbus_end)

                                pf_options = self.get_selected_power_flow_options()

                                # create object
                                drv = sim.ContinuationPowerFlowDriver(grid=self.circuit,
                                                                      options=vc_options,
                                                                      inputs=vc_inputs,
                                                                      pf_options=pf_options,
                                                                      scn_idx=self.database_tab.get_time_series_scn_idx())
                                self.add_simulation(SimulationTypes.ContinuationPowerFlow_run)
                                self.session.run(drv,
                                                 post_func=self.post_continuation_power_flow,
                                                 prog_func=self.ui.progressBar.setValue,
                                                 text_func=self.ui.progress_label.setText)
                            except Exception as e:
                                error_message: str = str(e)
                                self.remove_simulation(SimulationTypes.ContinuationPowerFlow_run)
                                self.UNLOCK()
                                self.show_error_toast(self.tr("Voltage stability failed to start"), duration=4000)
                                if drv is not None:
                                    drv.logger.add_error(error_message)
                                    self.show_logs(logger=drv.logger, name=self.tr("Voltage stability logs"))
                                else:
                                    pass
                        else:
                            self.show_warning_toast(
                                self.tr('Check the selected start and finnish time series indices.'))
                else:
                    self.show_warning_toast(self.tr('Another voltage collapse simulation is running...'))
            else:
                info_msg(self.tr('Run a power flow simulation first.\n'
                                 'The results are needed to initialize this simulation.'))
        else:
            pass

    def post_continuation_power_flow(self):
        """
        Actions performed after the voltage stability. Launched by the thread after its execution
        :return:
        """
        drv, results = self.session.continuation_power_flow

        self.remove_simulation(SimulationTypes.ContinuationPowerFlow_run)

        if results is not None:

            if results.voltages is not None and len(results.voltages) > 0:
                self.update_available_results(completed_study=SimulationTypes.ContinuationPowerFlow_run)
            else:
                self.session.delete_driver(SimulationTypes.ContinuationPowerFlow_run)
                self.show_warning_toast(self.tr('The voltage stability did not converge.\n'
                                                'Is this case already at the collapse limit?'), 5000)
                if drv is not None:
                    if drv.logger.has_logs():
                        self.show_logs(logger=drv.logger, name=self.tr("Voltage stability logs"))
                    else:
                        pass
                else:
                    pass
        else:
            self.session.delete_driver(SimulationTypes.ContinuationPowerFlow_run)
            self.show_error_toast(self.tr('Something went wrong, There are no voltage stability results.'))
            if drv is not None:
                if drv.logger.has_logs():
                    self.show_logs(logger=drv.logger, name=self.tr("Voltage stability logs"))
                else:
                    pass
            else:
                pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_power_flow_time_series(self):
        """
        Run a time series power flow simulation in a separated thread from the gui
        @return:
        """
        if self.circuit.valid_for_simulation():
            if not self.session.is_this_running(SimulationTypes.PowerFlowTimeSeries_run):
                if self.valid_time_series():
                    self.LOCK()

                    self.add_simulation(SimulationTypes.PowerFlowTimeSeries_run)

                    self.ui.progress_label.setText(
                        QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                    # the OPF, SDDP, or NTC time series results, when the option is checked
                    opf_time_series_results = self.get_opf_ts_results(
                        use_opf=self.ui.actionOpf_to_Power_flow.isChecked()
                    )

                    options = self.get_selected_power_flow_options()

                    drv = sim.PowerFlowTimeSeriesDriver(grid=self.circuit,
                                                        scn_idx=self.database_tab.get_time_series_scn_idx(),
                                                        options=options,
                                                        time_indices=self.get_time_indices(),
                                                        opf_time_series_results=opf_time_series_results,
                                                        clustering_results=self.get_clustering_results(),
                                                        engine=self.get_preferred_engine())

                    self.session.run(drv,
                                     post_func=self.post_power_flow_time_series,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)

                else:
                    self.show_warning_toast(self.tr('There are no time series.'))
            else:
                self.show_warning_toast(self.tr('Another time series power flow is being executed now...'))
        else:
            pass

    def post_power_flow_time_series(self):
        """
        Events to do when the time series simulation has finished
        @return:
        """

        _, results = self.session.power_flow_ts

        if results is not None:

            # expand the clusters
            results.expand_clustered_results()

            self.remove_simulation(SimulationTypes.PowerFlowTimeSeries_run)

            self.update_available_results(completed_study=SimulationTypes.PowerFlowTimeSeries_run)


        else:
            self.show_warning_toast(self.tr('No results for the time series simulation.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_stochastic(self):
        """
        Run a Monte Carlo simulation
        @return:
        """

        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.MonteCarlo_run):

                if self.valid_time_series():

                    self.LOCK()

                    self.add_simulation(SimulationTypes.StochasticPowerFlow)

                    self.ui.progress_label.setText(
                        QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                    pf_options = self.get_selected_power_flow_options()

                    simulation_type, tol, max_iter = self.settings_window.get_stochastic_params()
                    drv = sim.StochasticPowerFlowDriver(self.circuit,
                                                        pf_options,
                                                        mc_tol=tol,
                                                        batch_size=100,
                                                        sampling_points=max_iter,
                                                        simulation_type=simulation_type,
                                                        scn_idx=self.database_tab.get_time_series_scn_idx())
                    self.session.run(drv,
                                     post_func=self.post_stochastic,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                else:
                    self.show_warning_toast(self.tr('Stochastic power flow needs at least one time-series sample.'))

            else:
                self.show_warning_toast(self.tr('Another Monte Carlo simulation is running...'))

        else:
            pass

    def post_stochastic(self):
        """
        Actions to perform after the Monte Carlo simulation is finished
        @return:
        """

        _, results = self.session.stochastic_power_flow

        if results is not None:

            self.remove_simulation(SimulationTypes.StochasticPowerFlow)

            self.update_available_results(completed_study=SimulationTypes.StochasticPowerFlow)


        else:
            pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def post_cascade(self, idx=None):
        """
        Actions to perform after the cascade simulation is finished
        """

        # update the results in the circuit structures
        self.remove_simulation(SimulationTypes.Cascade_run)

        _, results = self.session.cascade
        if results is None:
            return
        else:
            pass
        n = len(results.events)

        if n > 0:

            # display the last event, if none is selected
            if idx is None:
                idx = n - 1

            # Accumulate all the failed Branches
            br_idx = np.zeros(0, dtype=int)
            for i in range(idx):
                br_idx = np.r_[br_idx, results.events[i].removed_idx]

            # pick the results at the designated cascade step
            # results = results.events[idx].pf_results  # StochasticPowerFlowResults object

            # Update results
            self.update_available_results(completed_study=SimulationTypes.Cascade_run)

            # print grid

        if not self.session.is_anything_running():
            self.UNLOCK()

    def get_opf_options(self) -> Union[None, sim.OptimalPowerFlowOptions]:
        """
        Get the GUI OPF options from the SettingsWindow.

        :return: OptimalPowerFlowOptions or None
        """
        _, pf_results = self.session.power_flow
        _, sddp_results = self.session.sddp
        return self.settings_window.get_opf_options(
            contingency_groups_used=self.get_contingency_groups_matching_the_filter(),
            pf_results=pf_results,
            sddp_results=sddp_results,
            get_inter_aggregation_info=self.get_compatible_from_to_buses_and_inter_branches,
            on_error=self.show_error_toast,
            on_warning=self.show_warning_toast,
        )

    def run_opf(self) -> None:
        """
        Run OPF simulation
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.OPF_run):

                self.remove_simulation(SimulationTypes.OPF_run)

                self.ui.progress_label.setText('Running optimal power flow...')

                options: sim.OptimalPowerFlowOptions | None = self.get_opf_options()

                if options is not None:
                    if (options.solver == SolverType.NONLINEAR_OPF
                            and self.circuit.get_fluid_nodes_number() > 0):
                        self.show_warning_toast(self.tr("Fluid nodes are ignored for nonlinear OPF"))
                    else:
                        pass
                else:
                    return None

                # set power flow object instance
                drv: sim.OptimalPowerFlowDriver = sim.OptimalPowerFlowDriver(
                    grid=self.circuit,
                    options=options,
                    engine=self.get_preferred_engine(),

                )

                self.add_simulation(SimulationTypes.OPF_run)
                self.LOCK()

                try:
                    self.session.run(drv,
                                     post_func=self.post_opf,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                except Exception as e:
                    error_message: str = str(e)
                    self.remove_simulation(SimulationTypes.OPF_run)
                    self.UNLOCK()
                    self.show_error_toast(self.tr("Optimal power flow failed to start"), duration=4000)
                    drv.logger.add_error(error_message)
                    self.show_logs(logger=drv.logger, name=self.tr("Optimal power flow logs"))

            else:
                self.show_warning_toast(self.tr('Another OPF is being run...'))
                return None
        else:
            return None

    def post_opf(self) -> None:
        """
        Actions to run after the OPF simulation
        """
        drv, results = self.session.optimal_power_flow

        self.remove_simulation(SimulationTypes.OPF_run)

        if results is not None:

            if results.converged:
                self.show_info_toast(self.tr("Optimal power flow converged :)"))
            else:
                self.show_warning_toast(self.tr('Optimal power flow not converged :/\n'
                                                'Check that all Branches have rating and \n'
                                                'that the generator bounds are ok.\n'
                                                'You may also use the diagnostic tool (F8)'),
                                        duration=4000)

            self.update_available_results(completed_study=SimulationTypes.OPF_run)


        else:
            self.show_error_toast(self.tr('Something went wrong, there are no OPF results.'), duration=4000)
            if drv is not None:
                if drv.logger.has_logs():
                    self.show_logs(logger=drv.logger, name=self.tr("Optimal power flow logs"))
                else:
                    pass
            else:
                pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_opf_time_series(self) -> None:
        """
        OPF Time Series run
        """
        if self.circuit.valid_for_simulation():

            if self.circuit.has_time_series:
                if not self.session.is_this_running(SimulationTypes.OPFTimeSeries_run):

                    if self.circuit.time_profile is not None:

                        # get the power flow options from the GUI
                        options: sim.OptimalPowerFlowOptions | None = self.get_opf_options()

                        if options is not None:
                            time_indices: IntVec | None = self.get_time_indices()

                            if time_indices is not None:
                                if len(time_indices) <= 1:
                                    self.show_warning_toast(
                                        self.tr("Running OPF time series with only one time step in range")
                                    )
                                else:
                                    pass
                            else:
                                self.show_warning_toast(self.tr('There are no time series...'))
                                return None

                            if (options.solver == SolverType.NONLINEAR_OPF
                                    and self.circuit.get_fluid_nodes_number() > 0):
                                self.show_warning_toast(self.tr("Fluid nodes are ignored for this simulation"))
                            else:
                                pass

                            # Compile the grid in the worker after the launch state is registered.
                            self.ui.progress_label.setText(
                                QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                            # create the OPF time series instance
                            # if non_sequential:
                            drv: sim.OptimalPowerFlowTimeSeriesDriver = sim.OptimalPowerFlowTimeSeriesDriver(
                                grid=self.circuit,
                                options=options,
                                time_indices=time_indices,
                                clustering_results=self.get_clustering_results(),
                                scn_idx=self.database_tab.get_time_series_scn_idx()
                            )

                            drv.engine = self.get_preferred_engine()

                            self.add_simulation(SimulationTypes.OPFTimeSeries_run)
                            self.LOCK()

                            try:
                                self.session.run(drv,
                                                 post_func=self.post_opf_time_series,
                                                 prog_func=self.ui.progressBar.setValue,
                                                 text_func=self.ui.progress_label.setText)
                            except Exception as e:
                                error_message: str = str(e)
                                self.remove_simulation(SimulationTypes.OPFTimeSeries_run)
                                self.UNLOCK()
                                self.show_error_toast(self.tr("OPF time series failed to start"), duration=4000)
                                drv.logger.add_error(error_message)
                                self.show_logs(logger=drv.logger, name=self.tr("OPF time series logs"))
                        else:
                            return None

                    else:
                        self.show_warning_toast(self.tr('There are no time series...'))

                else:
                    self.show_warning_toast(self.tr('Another OPF time series is running already...'))
            else:
                self.show_error_toast(self.tr("The grid doesn't have time series :/"))
        else:
            self.show_warning_toast(self.tr('Nothing to simulate...'))

    def post_opf_time_series(self) -> None:
        """
        Post OPF Time Series
        """

        drv, results = self.session.optimal_power_flow_ts

        # The worker sets ``results`` to ``None`` when it catches an exception.
        # Always remove the GUI marker so a failed thread cannot leave stale state.
        self.remove_simulation(SimulationTypes.OPFTimeSeries_run)

        if results is not None:

            # expand the clusters
            results.expand_clustered_results()

            self.update_available_results(completed_study=SimulationTypes.OPFTimeSeries_run)


        else:
            self.show_error_toast(self.tr('Something went wrong, there are no OPF time series results.'), duration=4000)
            if drv is not None:
                if drv.logger.has_logs():
                    self.show_logs(logger=drv.logger, name=self.tr("OPF time series logs"))
                else:
                    pass
            else:
                pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def get_sddp_options(self) -> Union[None, sim.SddpOptions]:
        """
        Get the SDDP options from the SettingsWindow.

        :return: SddpOptions or None
        """
        return self.settings_window.get_sddp_options(opf_options=self.get_opf_options())

    def run_sddp(self) -> None:
        """
        Run a multi-stage Stochastic Dual Dynamic Programming (SDDP) simulation.

        :return: None
        """
        if self.circuit.valid_for_simulation():
            if self.circuit.has_time_series and self.circuit.time_profile is not None:
                if not self.session.is_this_running(SimulationTypes.SDDP_run):
                    options: sim.SddpOptions | None = self.get_sddp_options()
                    if options is None:
                        return None
                    else:
                        pass

                    time_indices: IntVec | None = self.get_time_indices()
                    if time_indices is not None:
                        if len(time_indices) <= 1:
                            self.show_warning_toast(
                                self.tr("Running SDDP with only one time step in range")
                            )
                        else:
                            pass
                    else:
                        self.show_warning_toast(self.tr("There are no time series..."))
                        return None

                    self.ui.progress_label.setText(
                        QtCore.QCoreApplication.translate("SimulationsMain", "Compiling SDDP stages...")
                    )

                    drv: sim.SddpDriver = sim.SddpDriver(
                        grid=self.circuit,
                        options=options,
                        time_indices=time_indices,
                    )
                    drv.engine = self.get_preferred_engine()

                    self.add_simulation(SimulationTypes.SDDP_run)
                    self.LOCK()

                    try:
                        self.session.run(
                            drv,
                            post_func=self.post_sddp,
                            prog_func=self.ui.progressBar.setValue,
                            text_func=self.ui.progress_label.setText,
                        )
                    except Exception as e:
                        error_message: str = str(e)
                        self.remove_simulation(SimulationTypes.SDDP_run)
                        self.UNLOCK()
                        self.show_error_toast(self.tr("SDDP failed to start"), duration=4000)
                        drv.logger.add_error(error_message)
                        self.show_logs(logger=drv.logger, name=self.tr("SDDP logs"))
                else:
                    self.show_warning_toast(self.tr("Another SDDP simulation is running already..."))
            else:
                self.show_error_toast(self.tr("The grid doesn't have time series :/"))
        else:
            self.show_warning_toast(self.tr("Nothing to simulate..."))

    def post_sddp(self) -> None:
        """
        Post-processing after the SDDP simulation completes.

        :return: None
        """
        drv, results = self.session.sddp

        self.remove_simulation(SimulationTypes.SDDP_run)

        if results is not None:
            self.update_available_results(completed_study=SimulationTypes.SDDP_run)
            if results.converged:
                self.show_info_toast(self.tr("SDDP converged :)"))
            else:
                self.show_info_toast(self.tr("SDDP completed :)"))
        else:
            self.show_error_toast(self.tr("Something went wrong, there are no SDDP results."), duration=4000)
            if drv is not None:
                if drv.logger.has_logs():
                    self.show_logs(logger=drv.logger, name=self.tr("SDDP logs"))
                else:
                    pass
            else:
                pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def get_opf_ntc_options(self) -> Union[None, sim.OptimalNetTransferCapacityOptions]:
        """
        Get the NTC options from the SettingsWindow.

        :return: OptimalNetTransferCapacityOptions
        """
        info: dev.InterAggregationInfo = self.get_compatible_from_to_buses_and_inter_branches()
        return self.settings_window.get_opf_ntc_options(
            info=info,
            opf_options=self.get_opf_options(),
            on_error=error_msg,
        )

    def run_opf_ntc(self):
        """
        Run OPF simulation
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.OPF_NTC_run):

                self.remove_simulation(SimulationTypes.OPF_NTC_run)

                options = self.get_opf_ntc_options()

                if options is None:
                    return

                else:
                    self.ui.progress_label.setText('Running optimal net transfer capacity...')

                    # set power flow object instance
                    drv = sim.OptimalNetTransferCapacityDriver(
                        grid=self.circuit,
                        options=options,
                        scn_idx=self.database_tab.get_time_series_scn_idx())

                    self.LOCK()
                    self.session.run(drv,
                                     post_func=self.post_opf_ntc,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)

            else:
                self.show_warning_toast(self.tr('Another OPF is being run...'))
        else:
            pass

    def post_opf_ntc(self):
        """
        Actions to run after the OPF simulation
        """
        drv, results = self.session.optimal_net_transfer_capacity

        if results is not None:
            self.remove_simulation(SimulationTypes.OPF_NTC_run)
            self.update_available_results(completed_study=SimulationTypes.OPF_NTC_run)

            # three possible solutions: optimal, optimal-but-relaxed, or not optimal.
            solution_state = results.get_solution_state(slack_tol_mw=0.1)
            total_slack_mw = results.get_total_slack_mw()
            if solution_state == SolutionState.Optimal:
                if drv is not None and drv.logger.error_count() == 0:
                    self.show_info_toast("Optimal result")
                else:
                    self.show_warning_toast("Optimal result, but check the logs")
            elif solution_state == SolutionState.Relaxed:
                self.show_warning_toast(f"Feasible only with relaxed limits: "
                                        f"{total_slack_mw:.1f} MW of slack (see the overloads results)")
            else:
                self.show_warning_toast("Not optimal result :/")

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_opf_ntc_ts(self):
        """
        Run OPF NTC time series simulation
        """
        if self.circuit.valid_for_simulation():
            if self.circuit.has_time_series:
                if not self.session.is_this_running(SimulationTypes.OPF_NTC_TS_run):

                    self.remove_simulation(SimulationTypes.OPF_NTC_TS_run)

                    options = self.get_opf_ntc_options()

                    if options is None:
                        return

                    else:

                        self.ui.progress_label.setText('Running optimal net transfer capacity time series...')

                        # set optimal net transfer capacity driver instance
                        drv = sim.OptimalNetTransferCapacityTimeSeriesDriver(
                            grid=self.circuit,
                            options=options,
                            time_indices=self.get_time_indices(),
                            clustering_results=self.get_clustering_results(),
                            scn_idx=self.database_tab.get_time_series_scn_idx()
                        )

                        self.LOCK()
                        self.session.run(drv,
                                         post_func=self.post_opf_ntc_ts,
                                         prog_func=self.ui.progressBar.setValue,
                                         text_func=self.ui.progress_label.setText)

                else:
                    self.show_warning_toast(self.tr('Another Optimal NCT time series is being run...'))
            else:
                self.show_error_toast(self.tr("The grid doesn't have time series :/"))
        else:
            pass

    def post_opf_ntc_ts(self):
        """
        Actions to run after the optimal net transfer capacity time series simulation
        """

        _, results = self.session.optimal_net_transfer_capacity_ts

        if results is not None:

            # expand the clusters
            results.expand_clustered_results()

            # delete from the current simulations
            self.remove_simulation(SimulationTypes.OPF_NTC_TS_run)

            if results is not None:
                self.update_available_results(completed_study=SimulationTypes.OPF_NTC_TS_run)


        else:
            pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_find_node_groups(self):
        """
        Run the node groups algorithm
        """
        if self.ui.actionFind_node_groups.isChecked():

            _, ptdf_results = self.session.linear_power_flow

            if ptdf_results is not None:

                self.LOCK()
                sigmas, min_group_size = self.settings_window.get_node_grouping_params()
                drv = sim.NodeGroupsDriver(grid=self.circuit,
                                           sigmas=sigmas,
                                           min_group_size=min_group_size,
                                           ptdf_results=ptdf_results)

                self.session.run(drv,
                                 post_func=self.post_run_find_node_groups,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            else:
                self.show_error_toast(self.tr('There are no PTDF results :/'))

        else:
            # delete_with_dialogue the markers
            self.diagrams_tab.clear_big_bus_markers()

    def post_run_find_node_groups(self):
        """
        Colour the grid after running the node grouping
        :return:
        """
        self.UNLOCK()
        print('\nGroups:')

        _, results = self.session.node_groups_driver

        if results is not None:
            self.remove_simulation(SimulationTypes.InputsAnalysis_run)
            self.update_available_results(completed_study=SimulationTypes.NodeGrouping_run)

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_inputs_analysis(self):
        """

        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.InputsAnalysis_run):

                self.remove_simulation(SimulationTypes.InputsAnalysis_run)

                # set power flow object instance
                drv = sim.InputsAnalysisDriver(self.circuit)

                self.LOCK()
                self.session.run(drv,
                                 post_func=self.post_inputs_analysis,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            else:
                self.show_warning_toast(self.tr('Another inputs analysis is being run...'))
        else:
            pass

    def post_inputs_analysis(self):
        """

        :return:
        """
        _, results = self.session.inputs_analysis

        if results is not None:
            self.remove_simulation(SimulationTypes.InputsAnalysis_run)
            self.update_available_results(completed_study=SimulationTypes.InputsAnalysis_run)

        if not self.session.is_anything_running():
            self.UNLOCK()

    def storage_location(self):
        """
        Add storage markers to the schematic
        """

        if self.circuit.valid_for_simulation():

            if self.ui.actionStorage_location_suggestion.isChecked():

                _, ts_results = self.session.power_flow_ts

                if ts_results is not None:

                    # perform a time series analysis
                    ts_analysis = grid_analysis.TimeSeriesResultsAnalysis(
                        self.circuit,
                        ts_results,
                        scn_idx=self.database_tab.get_time_series_scn_idx())

                    # get the indices of the buses selected for storage
                    idx = np.where(ts_analysis.buses_selected_for_storage_frequency > 0)[0]

                    if len(idx) > 0:

                        frequencies = ts_analysis.buses_selected_for_storage_frequency[idx]

                        fmax = np.max(frequencies)

                        # prepare the color map
                        seq: List[Tuple[float, str]] = [(0, 'green'),
                                                        (0.6, 'orange'),
                                                        (1.0, 'red')]
                        cmap: NativeColorMap = NativeColorMap(stops=seq)

                        self.buses_for_storage = list()
                        colors = list()

                        # get all batteries grouped by bus
                        batt_by_bus = self.circuit.get_batteries_by_bus()

                        for i, freq in zip(idx, frequencies):

                            bus: dev.Bus = self.circuit.buses[i]
                            batts = batt_by_bus.get(bus, None)

                            # add a marker to the bus if there are no batteries in it
                            if batts is None:
                                self.buses_for_storage.append(bus)
                                r, g, b, a = cmap(freq / fmax)
                                color = QtGui.QColor(int(r * 255), int(g * 255), int(b * 255), int(a * 255))
                                colors.append(color)

                        self.diagrams_tab.set_big_bus_marker_colours(buses=self.buses_for_storage, colors=colors, tool_tips=None)
                    else:

                        info_msg(self.tr('No problems were detected, therefore no storage is suggested'),
                                 self.tr('Storage location'))

                else:
                    warning_msg(self.tr('There is no time series simulation.\n It is needed for this functionality.'),
                                self.tr('Storage location'))

            else:

                # delete_with_dialogue the red dots
                self.diagrams_tab.clear_big_bus_markers()
        else:
            pass

    def run_sigma_analysis(self):
        """
        Run the sigma analysis
        """
        if self.circuit.valid_for_simulation():
            options = self.get_selected_power_flow_options()
            t_idx = self.get_diagram_slider_index()
            scn_idx: int = self.database_tab.get_time_series_scn_idx()
            bus_names = np.array([b.name for b in self.circuit.buses])
            sigma_driver = sim.SigmaAnalysisDriver(
                grid=self.circuit,
                options=options,
                t_idx=t_idx,
                scn_idx=scn_idx)
            sigma_driver.run()

            if sigma_driver.results is not None and not sigma_driver.results.converged:
                self.show_error_toast("Sigma coefficients did not converge :(")

            old_dialog: QtWidgets.QMainWindow | QtWidgets.QDialog | None = self.window_manager.get(
                "sigma_analysis_dialogue"
            )
            if isinstance(old_dialog, SigmaAnalysisGUI) and is_dialog_available(dialog=old_dialog):
                old_dialog.grid = self.circuit
                old_dialog.options = options
                old_dialog.t_idx = t_idx
                old_dialog.scn_idx = scn_idx
                old_dialog.bus_names = bus_names
                old_dialog.setup_time_slider(t_idx=t_idx)
                old_dialog.apply_results(results=sigma_driver.results, bus_names=bus_names)
                old_dialog.resize(int(1.61 * 600.0), 550)
                self.show_dialogue(win=old_dialog, key="sigma_analysis_dialogue")
            else:
                sigma_dialogue: SigmaAnalysisGUI = SigmaAnalysisGUI(
                    parent=self,
                    results=sigma_driver.results,
                    bus_names=bus_names,
                    grid=self.circuit,
                    options=options,
                    t_idx=t_idx,
                    scn_idx=scn_idx,
                    classical_sigma=False,
                    dpr_use_stored_guess=True,
                    dpr_control_q=options.control_Q,
                    dpr_control_discrete_shunts=True,
                    dpr_control_qv_droop=True,
                    dpr_distributed_slack=options.distributed_slack,
                )
                sigma_dialogue.resize(int(1.61 * 600.0), 550)
                self.show_dialogue(win=sigma_dialogue, key="sigma_analysis_dialogue")

    def run_investments_evaluation(self) -> None:
        """
        Run investments evaluation
        """
        if self.circuit.valid_for_simulation():

            if len(self.circuit.investments_groups) > 0:

                if not self.session.is_this_running(SimulationTypes.InvestmentsEvaluation_run):

                    # evaluation method
                    method, obj_fn_tpe, max_eval_factor, _firm_cap = self.settings_window.get_investments_params()

                    # maximum number of function evaluations as a factor of the number of investments
                    max_eval = max_eval_factor * len(self.circuit.investments_groups)

                    # compose the options
                    options = sim.InvestmentsEvaluationOptions(
                        solver=method,
                        max_eval=max_eval,
                        pf_options=self.get_selected_power_flow_options(),
                        opf_options=self.get_opf_options(),
                        obj_tpe=obj_fn_tpe,
                        plugin_fcn_ptr=None,
                    )

                    if obj_fn_tpe == InvestmentsEvaluationObjectives.PowerFlow:
                        problem = sim.PowerFlowInvestmentProblem(
                            grid=self.circuit,
                            pf_options=self.get_selected_power_flow_options(),
                            scn_idx=self.database_tab.get_time_series_scn_idx()
                        )

                    elif obj_fn_tpe == InvestmentsEvaluationObjectives.TimeSeriesPowerFlow:
                        opf_ts_res = self.get_opf_ts_results(
                            use_opf=self.ui.actionOpf_to_Power_flow.isChecked()
                        )
                        problem = sim.TimeSeriesPowerFlowInvestmentProblem(
                            grid=self.circuit,
                            pf_options=self.get_selected_power_flow_options(),
                            scn_idx=self.database_tab.get_time_series_scn_idx(),
                            time_indices=self.get_time_indices(),
                            clustering_results=self.get_clustering_results(),
                            opf_time_series_results=(
                                opf_ts_res
                                if isinstance(opf_ts_res, sim.OptimalPowerFlowTimeSeriesResults)
                                else None
                            ),
                            engine=self.get_preferred_engine()
                        )

                    elif obj_fn_tpe == InvestmentsEvaluationObjectives.LinearOptimalPowerFlowTimeSeries:

                        if self.circuit.has_time_series:
                            problem = sim.TimeSeriesLinearOptimalPowerFlowInvestmentProblem(
                                grid=self.circuit,
                                opf_options=self.get_opf_options(),
                                time_indices=self.get_time_indices(),
                                clustering_results=self.get_clustering_results(),
                                engine=self.get_preferred_engine()
                            )
                        else:
                            self.show_warning_toast(self.tr('Linear OPF investment studies need time data...'))
                            return

                    elif obj_fn_tpe == InvestmentsEvaluationObjectives.OptimalPowerFlowThenPowerFlowTimeSeries:

                        if self.circuit.has_time_series:
                            problem = sim.TimeSeriesOptimalPowerFlowThenPowerFlowInvestmentProblem(
                                grid=self.circuit,
                                opf_options=self.get_opf_options(),
                                pf_options=self.get_selected_power_flow_options(),
                                time_indices=self.get_time_indices(),
                                clustering_results=self.get_clustering_results(),
                                engine=self.get_preferred_engine()
                            )
                        else:
                            self.show_warning_toast(
                                self.tr('Linear OPF and power flow investment studies need time data...'))
                            return

                    elif obj_fn_tpe == InvestmentsEvaluationObjectives.GenerationAdequacy:

                        if self.circuit.has_time_series:
                            problem = sim.AdequacyInvestmentProblem(
                                grid=self.circuit,
                                scn_idx=self.database_tab.get_time_series_scn_idx(),
                                n_monte_carlo_sim=self.settings_window.get_reliability_params()[1],
                                use_monte_carlo=True,
                                save_file=False,
                                time_indices=self.get_time_indices(),
                                clustering_results=self.get_clustering_results()
                            )
                        else:
                            self.show_warning_toast(self.tr('Adequacy studies need time data...'))
                            return

                    elif obj_fn_tpe == InvestmentsEvaluationObjectives.SimpleDispatch:

                        if self.circuit.has_time_series:
                            problem = sim.AdequacyInvestmentProblem(
                                grid=self.circuit,
                                scn_idx=self.database_tab.get_time_series_scn_idx(),
                                n_monte_carlo_sim=self.settings_window.get_reliability_params()[1],
                                use_firm_capacity_penalty=self.settings_window.get_investments_params()[3] > 0,
                                minimum_firm_share=self.settings_window.get_investments_params()[3] / 100.0,
                                use_monte_carlo=False,
                                save_file=False,
                                time_indices=self.get_time_indices(),
                                clustering_results=self.get_clustering_results()
                            )
                        else:
                            self.show_warning_toast(self.tr('Adequacy studies need time data...'))
                            return

                    else:
                        self.show_error_toast(self.tr("Objective not supported yet :/"))
                        return

                    drv = sim.InvestmentsEvaluationDriver(
                        grid=self.circuit,
                        options=options,
                        problem=problem,
                        engine=self.get_preferred_engine(),
                        scn_idx=self.database_tab.get_time_series_scn_idx(),
                    )

                    self.add_simulation(SimulationTypes.InvestmentsEvaluation_run)
                    self.LOCK()
                    try:
                        self.session.run(
                            drv,
                            post_func=self.post_investments_evaluation,
                            prog_func=self.ui.progressBar.setValue,
                            text_func=self.ui.progress_label.setText
                        )
                    except Exception:
                        self.remove_simulation(SimulationTypes.InvestmentsEvaluation_run)
                        if not self.session.is_anything_running():
                            self.UNLOCK()
                        else:
                            pass
                        raise

                else:
                    self.show_warning_toast(self.tr('Another contingency analysis is being executed now...'))
            else:
                warning_msg(self.tr("There are no investment groups, "
                                    "you need to create some so that VeraGrid can evaluate them ;)"))

        else:
            pass

    def post_investments_evaluation(self) -> None:
        """
        Post investments evaluation
        """
        sender: QtCore.QObject | None = self.sender()
        if isinstance(sender, GcThread):
            driver = sender.driver
            results = driver.results
            worker_failed: bool = sender.has_failed()
        else:
            driver, results = self.session.investments_evaluation
            worker_failed = False

        self.remove_simulation(SimulationTypes.InvestmentsEvaluation_run)

        # update the results in the circuit structures
        if results is not None and not worker_failed:
            self.ui.progress_label.setText('Colouring investments evaluation results in the grid...')

            # Cache every Investment object in the live grid so the Variations-panel
            # click handler can deactivate them all before activating just the ones
            # in the clicked Pareto combination. We snapshot the list itself (not
            # device states) because per-click semantics are "force every touched
            # device to inactive, then activate the selected subset" — exactly the
            # convention the optimizer used. This avoids the bug where capturing
            # device.active states could leak True flags through the revert path.
            self._investments_all = list(self.circuit.investments)
            raw_elements_dict, _ = self.circuit.get_all_elements_dict()
            all_elements_dict: dict[str, EditableDevice] = {
                k: v for k, v in raw_elements_dict.items() if isinstance(v, EditableDevice)
            }

            # create a schematic diagram for the best Pareto-optimal investment combination
            if isinstance(driver, sim.InvestmentsEvaluationDriver) and len(results.sorting_indices) > 0:
                best_x = results.x[results.sorting_indices[0], :].astype(int)
                inv_list = driver.problem.get_investments_for_combination(x=best_x)

                # First deactivate every investment-touched device, then activate only the ones in
                # best_x — same all-off-then-selected convention the Variations-panel click handler
                # uses, so the state right after a run matches clicking the top Pareto row.
                self.circuit.set_investments_status(investments_list=self._investments_all,
                                                    apply_investment=False,
                                                    all_elements_dict=all_elements_dict)
                self.circuit.set_investments_status(investments_list=inv_list,
                                                    apply_investment=True,
                                                    all_elements_dict=all_elements_dict)
            else:
                # no Pareto results - nothing to apply
                pass

            # apply result-based colouring after the baseline + best-Pareto state is set
            self.update_available_results(completed_study=SimulationTypes.InvestmentsEvaluation_run)
        else:
            if driver is not None and driver.logger.has_logs():
                self.show_logs(logger=driver.logger, name="Investments evaluation error")
            else:
                pass

            if worker_failed:
                self.show_error_toast(self.tr('Investments evaluation failed. Check the logs for details.'))
            else:
                self.show_warning_toast(self.tr('Investments evaluation finished without results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_clustering(self):
        """
        Run a clustering analysis
        """
        if self.circuit.valid_for_simulation() > 0 and self.circuit.get_time_number() > 0:

            if not self.session.is_this_running(SimulationTypes.ClusteringAnalysis_run):

                n_points = self.settings_window.get_cluster_number()
                nt = self.circuit.get_time_number()
                if n_points < nt:

                    self.add_simulation(SimulationTypes.ClusteringAnalysis_run)

                    self.LOCK()

                    # get the power flow options from the GUI
                    options = sim.ClusteringAnalysisOptions(n_points=n_points)

                    drv = sim.ClusteringDriver(grid=self.circuit,
                                               options=options,
                                               scn_idx=self.database_tab.get_time_series_scn_idx())
                    self.session.run(drv,
                                     post_func=self.post_clustering,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)

                else:
                    warning_msg(self.tr('You cannot find {0} clusters for {1} time steps.\n'
                                        'Modify the number of clusters in the ML settings.').format(n_points, nt),
                                title=self.tr("Clustering"))

            else:
                self.show_warning_toast(self.tr('Another clustering is being executed now...'))
        else:
            pass

    def post_clustering(self):
        """
        Action performed after clustering.
        Returns:

        """
        # update the results in the circuit structures
        self.remove_simulation(SimulationTypes.ClusteringAnalysis_run)

        _, results = self.session.clustering
        if results is not None:

            self.update_available_results(completed_study=SimulationTypes.ClusteringAnalysis_run)
        else:
            self.show_error_toast(self.tr('Something went wrong, there are no clustering results.'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def fuse_devices(self):
        """
        Fuse the devices per node into a single device per category
        """
        ok = yes_no_question(self.tr("This action will fuse all the devices per node and per category. Are you sure?"),
                             self.tr("Fuse devices"))

        if ok:
            deleted_devices = self.circuit.fuse_devices()

            for diagram_widget in self.diagrams_tab.diagram_widgets_list:
                diagram_widget.delete_diagram_elements(elements=list(deleted_devices))

    def activate_clustering(self):
        """
        When activating the use of clustering, also activate time series
        :return:
        """
        if self.ui.actionUse_clustering.isChecked():

            # check if there are clustering results yet
            _, clustering_results = self.session.clustering

            if clustering_results is not None:
                n = len(clustering_results.time_indices)

                if n != self.settings_window.get_cluster_number():
                    error_msg(
                        self.tr("The number of clusters in the stored results is different from the specified :(\n"
                                "Run another clustering analysis."))
                    self.ui.actionUse_clustering.setChecked(False)
                    return None
                else:
                    # all ok
                    self.ui.actionactivate_time_series.setChecked(True)
                    return None
            else:
                # no results ...
                self.show_warning_toast("There are no clustering results.")
                self.ui.actionUse_clustering.setChecked(False)
                return None

    def get_nodal_capacity_options(self) -> sim.NodalCapacityOptions:
        """
        Get the nodal capacity options from the SettingsWindow.

        :return: NodalCapacityOptions
        """
        bus_dict = self.circuit.get_bus_index_dict()
        sel_buses = self.diagrams_tab.get_diagram_selected_buses()
        capacity_nodes_idx = np.array([bus_dict[b] for _, b, _ in sel_buses])

        return self.settings_window.get_nodal_capacity_options(
            capacity_nodes_idx=capacity_nodes_idx,
            opf_options=self.get_opf_options(),
        )

    def run_nodal_capacity(self):
        """
        Nodal capacity snapshot run
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.NodalCapacity_run):

                options = self.get_nodal_capacity_options()
                if len(options.capacity_nodes_idx) == 0:
                    error_msg(text=self.tr("For this simulation, you need to select some buses from the interface"),
                              title=self.tr("Nodal hosting capacity"))
                    return

                self.remove_simulation(SimulationTypes.NodalCapacity_run)
                self.ui.progress_label.setText('Running nodal hosting capacity...')
                self.LOCK()

                drv = sim.NodalCapacityDriver(grid=self.circuit,
                                              options=options,
                                              engine=self.get_preferred_engine(),
                                              scn_idx=self.database_tab.get_time_series_scn_idx())

                self.add_simulation(SimulationTypes.NodalCapacity_run)
                try:
                    self.session.run(drv,
                                     post_func=self.post_nodal_capacity,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                except Exception as e:
                    error_message: str = str(e)
                    self.remove_simulation(SimulationTypes.NodalCapacity_run)
                    self.UNLOCK()
                    self.show_error_toast(self.tr("Nodal capacity failed to start"), duration=4000)
                    drv.logger.add_error(error_message)
                    self.show_logs(logger=drv.logger, name=self.tr("Nodal capacity logs"))
            else:
                self.show_warning_toast(self.tr('Another nodal capacity study is being run...'))

    def run_nodal_capacity_time_series(self):
        """
        OPF Time Series run
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.NodalCapacityTimeSeries_run):

                # get the power flow options from the GUI
                options = self.get_nodal_capacity_options()

                if len(options.capacity_nodes_idx) == 0:
                    error_msg(text=self.tr("For this simulation, you need to select some buses from the interface"),
                              title=self.tr("Nodal hosting capacity"))
                    return

                if self.ts_flag():
                    time_indices = self.get_time_indices()
                    clustering_results = self.get_clustering_results()
                else:
                    # snapshot
                    time_indices = None
                    clustering_results = None

                self.add_simulation(SimulationTypes.NodalCapacityTimeSeries_run)

                self.LOCK()

                # Compile the grid
                self.ui.progress_label.setText(self.tr("Compiling the grid..."))

                if options is not None:
                    # create the OPF time series instance
                    # if non_sequential:
                    drv = sim.NodalCapacityTimeSeriesDriver(grid=self.circuit,
                                                            options=options,
                                                            time_indices=time_indices,
                                                            clustering_results=clustering_results,
                                                            scn_idx=self.database_tab.get_time_series_scn_idx())

                    drv.engine = self.get_preferred_engine()

                    try:
                        self.session.run(drv,
                                         post_func=self.post_nodal_capacity_time_series,
                                         prog_func=self.ui.progressBar.setValue,
                                         text_func=self.ui.progress_label.setText)
                    except Exception as e:
                        error_message: str = str(e)
                        self.remove_simulation(SimulationTypes.NodalCapacityTimeSeries_run)
                        self.UNLOCK()
                        self.show_error_toast(self.tr("Nodal capacity time series failed to start"), duration=4000)
                        drv.logger.add_error(error_message)
                        self.show_logs(logger=drv.logger, name=self.tr("Nodal capacity time series logs"))

            else:
                self.show_warning_toast(self.tr('Another OPF time series is running already...'))

        else:
            pass

    def post_nodal_capacity(self):
        """
        Post nodal capacity
        """
        drv, results = self.session.nodal_capacity_optimization

        self.remove_simulation(SimulationTypes.NodalCapacity_run)

        if results is not None:
            self.update_available_results(completed_study=SimulationTypes.NodalCapacity_run)
        else:
            self.session.delete_driver(SimulationTypes.NodalCapacity_run)
            self.show_error_toast(self.tr('Something went wrong, there are no nodal capacity results.'), duration=4000)
            if drv is not None:
                if drv.logger.has_logs():
                    self.show_logs(logger=drv.logger, name=self.tr("Nodal capacity logs"))
                else:
                    pass
            else:
                pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def post_nodal_capacity_time_series(self):
        """
        Post nodal capacity time series
        """

        drv, results = self.session.nodal_capacity_optimization_ts

        self.remove_simulation(SimulationTypes.NodalCapacityTimeSeries_run)

        if results is not None:
            results.expand_clustered_results()
            self.update_available_results(completed_study=SimulationTypes.NodalCapacityTimeSeries_run)
        else:
            self.session.delete_driver(SimulationTypes.NodalCapacityTimeSeries_run)
            self.show_error_toast(self.tr('Something went wrong, there are no nodal capacity time series results.'),
                                  duration=4000)
            if drv is not None:
                if drv.logger.has_logs():
                    self.show_logs(logger=drv.logger, name=self.tr("Nodal capacity time series logs"))
                else:
                    pass
            else:
                pass

        if not self.session.is_anything_running():
            self.UNLOCK()
        else:
            pass

    def run_reliability(self):
        """
        Run reliability study
        :return:
        """
        if self.circuit.valid_for_simulation():

            if self.circuit.get_time_number() > 0:

                if not self.session.is_this_running(SimulationTypes.Reliability_run):

                    self.add_simulation(SimulationTypes.Reliability_run)

                    self.LOCK()

                    # Compile the grid
                    self.ui.progress_label.setText(
                        QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                    pf_options = self.get_selected_power_flow_options()

                    mode, n_sim = self.settings_window.get_reliability_params()

                    drv = sim.ReliabilityStudyDriver(grid=self.circuit,
                                                     pf_options=pf_options,
                                                     time_indices=self.get_time_indices(),
                                                     reliability_mode=mode,
                                                     n_sim=n_sim,
                                                     scn_idx=self.database_tab.get_time_series_scn_idx())

                    self.session.run(drv,
                                     post_func=self.post_reliability,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)

                else:
                    self.show_warning_toast(self.tr('Another reliability study is running already...'))
            else:
                self.show_warning_toast(self.tr('Reliability studies need time data...'))
        else:
            pass

    def post_reliability(self):
        """

        :return:
        """
        _, results = self.session.reliability_analysis

        if results is not None:

            # delete from the current simulations
            self.remove_simulation(SimulationTypes.Reliability_run)

            if results is not None:
                self.update_available_results(completed_study=SimulationTypes.Reliability_run)
        else:
            pass

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_rms(self) -> None:
        """
        Run an RMS simulation from one converged power-flow operating point.

        :return: None.
        """
        self.remove_simulation(SimulationTypes.RmsDynamic_run)

        _, pf_results = self.session.power_flow

        rms_options = self.get_selected_rms_simulation_options()
        if rms_options.simulation_time > 0.0:

            if pf_results is None:
                info_msg(self.tr('Run a power flow simulation first.\n'
                                 'The results are needed to initialize this simulation.'))
            else:
                if bool(pf_results.converged):
                    self.add_simulation(SimulationTypes.RmsDynamic_run)

                    # self.add_simulation(SimulationTypes.RmsDynamic_run)
                    self.ui.progress_label.setText('Running rms simulation...')
                    self.LOCK()

                    drv = sim.RmsSimulationDriver(grid=self.circuit,
                                                  options=self.get_selected_rms_simulation_options(),
                                                  pf_results=pf_results)

                    self.session.run(drv,
                                     post_func=self.post_rms,
                                     prog_func=self.ui.progressBar.setValue,
                                     text_func=self.ui.progress_label.setText)
                else:
                    info_msg(self.tr('The power flow did not converge.\n'
                                     'Resolve the operating point before running this RMS simulation.'))
        else:
            info_msg(self.tr('The simulation time is 0. Change it to a proper time in settings.'))

    def post_rms(self) -> None:
        """
        Finalize the RMS simulation workflow and report only active-group status.

        :return: None.
        """
        drv, results = self.session.rms_dynamic_simulation

        # A completed or failed worker is no longer an active simulation. Keep
        # this cleanup outside the results branch because an engine validation
        # error deliberately produces no result shell.
        self.remove_simulation(SimulationTypes.RmsDynamic_run)
        self.update_available_results(completed_study=SimulationTypes.RmsDynamic_run)

        if results is not None:
            # Only active event groups are simulated, so the completion report
            # must ignore inactive groups whose default result flags remain False.
            active_group_indices: list[int] = list()
            group_count: int = min(len(self.circuit.rms_events_groups), len(results.rms_events_group_names))
            group_index: int
            for group_index in range(group_count):
                rms_events_group = self.circuit.rms_events_groups[group_index]
                if rms_events_group.active and results.has_event_group_results[group_index]:
                    active_group_indices.append(group_index)
                else:
                    pass

            if len(active_group_indices) > 0:
                # Report initialization failures only for groups that were part
                # of the executed simulation batch.
                bad_initialization_names: list[str] = list()
                active_index: int
                group_name: str
                for active_index in active_group_indices:
                    group_name = str(results.rms_events_group_names[active_index])
                    if results.well_initialized[active_index]:
                        pass
                    else:
                        bad_initialization_names.append(group_name)

                if len(bad_initialization_names) > 0:
                    group_name: str
                    for group_name in bad_initialization_names:
                        self.show_warning_toast(f"Simulation bad initialized for {group_name}:/")
                else:
                    self.show_info_toast(self.tr("Simulation well initialized for all active simulation groups :)"))

                # Report convergence failures only for groups that were part of
                # the executed simulation batch.
                not_converged_names: list[str] = list()
                for active_index in active_group_indices:
                    group_name = str(results.rms_events_group_names[active_index])
                    if results.converged[active_index]:
                        pass
                    else:
                        not_converged_names.append(group_name)

                if len(not_converged_names) > 0:
                    self.ui.progress_label.setText("RMS stopped with partial results")
                    if drv is not None and drv.logger.has_logs():
                        self.show_logs(logger=drv.logger, name="RMS simulation stopped")
                    self.show_error_toast(
                        f"RMS stopped; partial results available for {', '.join(not_converged_names)}",
                        duration=5000,
                    )
                else:
                    self.show_info_toast(self.tr("Simulation converged for all active simulation groups :)"))
            else:
                self.show_info_toast(self.tr("There are no active RMS event groups to report."))

        else:
            if drv is not None and drv.logger.has_logs():
                self.show_logs(logger=drv.logger, name="RMS simulation error")
            else:
                warning_msg(self.tr('There are no rms simulation results.'), self.tr('Rms simulation'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_emt(self):
        """
        Run emt simulation
        :return:
        """

        self.remove_simulation(SimulationTypes.EmtDynamic_run)

        logger = self.circuit.check_emt_models()
        if logger.has_errors():
            self.show_logs(name="EMT pre simulation check", logger=logger)
            return
        else:
            pass

        _, pf_results_3ph = self.session.power_flow_3ph

        _, pf_results = self.session.power_flow

        emt_options = self.get_selected_emt_simulation_options()
        if emt_options.simulation_time > 0.0:
            if pf_results_3ph is not None:

                self.add_simulation(SimulationTypes.EmtDynamic_run)
                self.ui.progress_label.setText('Running EMT simulation...')
                self.LOCK()

                drv = sim.EmtSimulationDriver(grid=self.circuit,
                                              options=self.get_selected_emt_simulation_options(),
                                              pf_results_3ph=pf_results_3ph,
                                              pf_results=pf_results)

                self.session.run(drv,
                                 post_func=self.post_emt,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            elif pf_results is not None:

                # self.add_simulation(SimulationTypes.RmsDynamic_run)
                self.ui.progress_label.setText(
                    'Running EMT simulation from balanced power flow results ...')
                self.LOCK()

                drv = sim.EmtSimulationDriver(grid=self.circuit,
                                              options=self.get_selected_emt_simulation_options(),
                                              pf_results=pf_results)

                self.session.run(drv,
                                 post_func=self.post_emt,
                                 prog_func=self.ui.progressBar.setValue,
                                 text_func=self.ui.progress_label.setText)

            else:
                info_msg(self.tr('Run a power flow simulation first.\n'
                                 'The results are needed to initialize this simulation.'))

        else:
            info_msg(self.tr('The simulation time is 0. Change it to a proper time in settings.'))

    def post_emt(self) -> None:
        """
        Finalize the EMT simulation workflow and report only active-group status.

        :return: None.
        """
        drv, results = self.session.emt_dynamic_simulation

        # A failed construction has no results object, but it has still finished.
        # Always clear the running entry so the GUI unlocks and can run again.
        self.remove_simulation(SimulationTypes.EmtDynamic_run)
        self.update_available_results(completed_study=SimulationTypes.EmtDynamic_run)

        if results is not None:
            # Only active event groups are simulated, so the completion report
            # must ignore inactive groups whose default result flags remain False.
            active_group_indices: list[int] = list()
            group_count: int = min(len(self.circuit.emt_events_groups), len(results.emt_events_group_names))
            group_index: int
            for group_index in range(group_count):
                emt_events_group = self.circuit.emt_events_groups[group_index]
                if emt_events_group.active:
                    active_group_indices.append(group_index)
                else:
                    pass

            if len(active_group_indices) > 0:
                # Report initialization failures only for groups that were part
                # of the executed simulation batch.
                bad_initialization_names: list[str] = list()
                active_index: int
                group_name: str
                for active_index in active_group_indices:
                    group_name = str(results.emt_events_group_names[active_index])
                    if results.well_initialized[active_index]:
                        pass
                    else:
                        bad_initialization_names.append(group_name)

                if len(bad_initialization_names) > 0:
                    for group_name in bad_initialization_names:
                        self.show_warning_toast(f"Simulation bad initialized for {group_name}:/")
                else:
                    self.show_info_toast("Simulation well initialized for all active simulation groups :)")

                # Report convergence failures only for groups that were part of
                # the executed simulation batch.
                not_converged_names: list[str] = list()
                for active_index in active_group_indices:
                    group_name = str(results.emt_events_group_names[active_index])
                    if results.converged[active_index]:
                        pass
                    else:
                        not_converged_names.append(group_name)

                if len(not_converged_names) > 0:
                    for group_name in not_converged_names:
                        self.show_warning_toast(f"Simulation not converged for {group_name}:/")
                else:
                    self.show_info_toast("Simulation converged for all active simulation groups :)")
            else:
                self.show_info_toast("There are no active EMT event groups to report.")

        else:
            has_detailed_logs: bool = False

            # GcThread carries both the uncaught exception and the driver's logs,
            # so it is the authoritative source for construction failures.
            if drv is not None and drv.logger.has_logs():
                self.show_logs(logger=drv.logger, name="EMT simulation error")
                has_detailed_logs = True
            else:
                pass

            # Keep a driver fallback for failures reported without an uncaught
            # exception. Do not show it after the thread logger because the thread
            # already merges those records and duplicate dialogs obscure the cause.
            if has_detailed_logs:
                pass
            elif drv is not None and drv.logger.has_logs():
                self.show_logs(logger=drv.logger, name="EMT simulation logs")
                has_detailed_logs = True
            else:
                pass

            if has_detailed_logs:
                pass
            else:
                warning_msg(self.tr('There are no emt simulation results.'), self.tr('Emt simulation'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def automatic_pf_precision(self):
        """
        Find the automatic tolerance
        :return:
        """
        tolerance, tol_idx = self.circuit.get_automatic_precision()

        if tol_idx > 12:
            tol_idx = 12

        self.settings_window.set_tolerance_index(tol_idx)

    def run_remote(self, instruction):
        """
        Run remote simulation
        :param instruction:
        :return:
        """

        if self.server_driver.is_running():
            driver = RemoteJobDriver(grid=self.circuit,
                                     instruction=instruction,
                                     base_url=self.server_driver.base_url(),
                                     certificate_path=self.server_driver.get_certificate_path(),
                                     request_timeout_s=self.server_driver.request_timeout_s)
            driver.result_driver_signal.connect(self.register_remote_result, QtCore.Qt.ConnectionType.QueuedConnection)
            driver.finished.connect(self.post_run_remote_finished)

            self._remote_jobs[driver.idtag] = driver

            driver.start()

    @QtCore.Slot(object)
    def register_remote_result(self, result_driver: DRIVER_OBJECTS) -> None:
        """Register a remote result only for its still-active circuit.

        :param result_driver: Driver carrying the received result.
        :return: None.
        """
        sender: QtCore.QObject | None = self.sender()
        if (isinstance(sender, RemoteJobDriver) and sender.grid is self.circuit
                and not sender.is_cancel() and self._remote_jobs.get(sender.idtag, None) is sender):
            self.session.register_driver(result_driver)
            sender.result_registered = True
        else:
            pass

    def post_run_remote_finished(self) -> None:
        """
        Process one remote job only after its QThread has actually finished.

        :return: None.
        """
        sender: QtCore.QObject | None = self.sender()
        if isinstance(sender, RemoteJobDriver) and sender.grid is self.circuit and not sender.is_cancel():
            self.post_run_remote(driver_idtag=sender.idtag)
        elif isinstance(sender, RemoteJobDriver):
            self._remote_jobs.pop(sender.idtag, None)
        else:
            pass

    def post_run_remote(self, driver_idtag: str):
        """
        Function executed upon data reception complete
        :return:
        """
        print("Done!")

        remote_job_driver: RemoteJobDriver | None = self._remote_jobs.get(driver_idtag, None)

        if remote_job_driver is not None:
            if remote_job_driver.logger.has_logs():
                # Show dialogue
                self.show_logs(remote_job_driver.logger, name="Remote connection logs")

            if remote_job_driver.result_registered:
                self.update_available_results(completed_study=remote_job_driver.instruction.operation)
            else:
                self.update_available_results()

            self._remote_jobs.pop(driver_idtag)

            self.show_info_toast(self.tr("Remote results received!"))

    def run_rms_small_signal_stability(self):
        """
        Run small-signal simulation RMS
        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.RmsSmallSignal_run):

                logger = self.circuit.check_rms_models()
                if logger.has_errors():
                    # Show dialogue
                    dlg = LogsDialogue(name=self.tr("Small-signal stability RMS pre simulation check"),
                                       logger=logger, parent=self)
                    dlg.setModal(True)
                    exec_dialog_safely(dialog=dlg)
                    return
                else:

                    _, pf_results = self.session.power_flow

                    if pf_results is not None:

                        self.add_simulation(SimulationTypes.RmsSmallSignal_run)

                        self.LOCK()

                        # Compile the grid
                        self.ui.progress_label.setText(
                            QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                        # get the small signal stability analysis simulation options from the GUI
                        options = self.get_selected_rms_small_signal_stability_options()
                        rms_options = self.get_selected_rms_simulation_options()

                        self.ui.progress_label.setText('Performing Small-Signal Stability analysis...')

                        drv = sim.SmallSignalStabilityRmsDriver(grid=self.circuit,
                                                                rms_options=rms_options,
                                                                sss_options=options,
                                                                pf_results=pf_results)

                        self.session.run(drv,
                                         post_func=self.post_rms_small_signal_stability,
                                         prog_func=self.ui.progressBar.setValue,
                                         text_func=self.ui.progress_label.setText)

                    else:
                        info_msg(self.tr('Run a power flow simulation first.\n'
                                         'The results are needed to initialize this simulation.'))

            else:
                self.show_warning_toast(
                    self.tr('Another Small-Signal stability analysis simulation is running already...'))

        else:
            pass

    def post_rms_small_signal_stability(self):
        """

        :return:
        """
        drv, results = self.session.small_signal_stability_simulation

        # The simulation is no longer part of the active-run list whether it
        # succeeded or failed.  Leaving it there makes subsequent runs appear
        # duplicated in the GUI state.
        self.remove_simulation(SimulationTypes.RmsSmallSignal_run)
        self.update_available_results(completed_study=SimulationTypes.RmsSmallSignal_run)

        if results is not None:
            self.show_info_toast(self.tr("Small-signal stability analysis RMS has finished correctly!"))

        else:
            if drv is not None and drv.logger.has_logs():
                self.show_logs(logger=drv.logger, name="RMS small-signal simulation error")
            else:
                pass

            warning_msg(self.tr('There are no Small-Signal Stability analysis RMS results.'),
                        self.tr('Small-Signal Stability analysis RMS'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def run_emt_small_signal_stability(self):
        """
        Run small-signal simulation EMT
        :return:
        """
        if self.circuit.valid_for_simulation():

            if not self.session.is_this_running(SimulationTypes.EmtSmallSignal_run):

                logger = self.circuit.check_emt_models()
                if logger.has_errors():
                    # Show dialogue
                    dlg = LogsDialogue(name=self.tr("Small-signal stability EMT pre simulation check"),
                                       logger=logger, parent=self)
                    dlg.setModal(True)
                    exec_dialog_safely(dialog=dlg)
                    return
                else:

                    _, pf_results = self.session.power_flow_3ph

                    # The Floquet period is sampled as an integer number of EMT steps, so the
                    # target period must be a whole multiple of the EMT time step
                    period_options: sim.SmallSignalStabilityEmtOptions = self.get_selected_emt_small_signal_stability_options()
                    period_time_step: float = self.get_selected_emt_simulation_options().time_step
                    period_steps: float = 0.0
                    if period_time_step > 0.0:
                        period_steps = period_options.target_period / period_time_step
                    else:
                        pass
                    period_is_multiple: bool = (period_steps >= 1.0
                                                and abs(period_steps - round(period_steps)) <= 1e-6 * period_steps)

                    if pf_results is not None and not period_is_multiple:
                        warning_msg(self.tr('The Floquet target period ({0} s) must be a whole multiple '
                                            'of the EMT time step ({1} s).').format(period_options.target_period,
                                                                                    period_time_step),
                                    self.tr('Small-signal stability EMT'))

                    elif pf_results is not None:

                        self.add_simulation(SimulationTypes.EmtSmallSignal_run)

                        self.LOCK()

                        # Compile the grid
                        self.ui.progress_label.setText(
                            QtCore.QCoreApplication.translate("SimulationsMain", "Compiling the grid..."))

                        # get the small-signal stability analysis simulation options from the GUI
                        sss_options = self.get_selected_emt_small_signal_stability_options()
                        emt_options = self.get_selected_emt_simulation_options()

                        self.ui.progress_label.setText('Performing Small-Signal Stability analysis...')

                        drv = sim.SmallSignalStabilityEmtDriver(grid=self.circuit,
                                                                emt_options=emt_options,
                                                                sss_options=sss_options,
                                                                pf_results=pf_results)

                        self.session.run(drv,
                                         post_func=self.post_emt_small_signal_stability,
                                         prog_func=self.ui.progressBar.setValue,
                                         text_func=self.ui.progress_label.setText)

                    else:
                        info_msg(self.tr('Run a power flow simulation first.\n'
                                         'The results are needed to initialize this simulation.'))
            else:
                self.show_warning_toast(
                    self.tr('Another Small-Signal stability analysis EMT simulation is running already...'))

        else:
            pass

    def post_emt_small_signal_stability(self) -> None:
        """Finalize EMT small-signal analysis and expose engine diagnostics.

        :return: None.
        """
        driver, results = self.session.small_signal_stability_simulation

        # Problem construction can fail before a results object exists, so the
        # active-run bookkeeping must be cleared on both outcomes.
        self.remove_simulation(SimulationTypes.EmtSmallSignal_run)
        self.update_available_results(completed_study=SimulationTypes.EmtSmallSignal_run)

        if results is not None:
            self.show_info_toast(self.tr("Small-Signal stability analysis EMT has finished correctly!"))

        else:
            if driver is not None and driver.logger.has_logs():
                self.show_logs(logger=driver.logger, name="EMT small-signal simulation error")
            else:
                warning_msg(self.tr('There are no Small-Signal Stability analysis EMT results.'),
                            self.tr('Small-Signal Stability analysis EMT'))

        if not self.session.is_anything_running():
            self.UNLOCK()

    def update_available_mip_solvers(self) -> None:
        """
        Refresh the available MIP solvers in the SettingsWindow.

        :return: None.
        """
        self.settings_window.update_available_mip_solvers()

    def candidate_investment_generator(self):
        """
        Handler for the "Candidate investment generator" menu action.

        Runs the transmission-expansion candidate generator (AC PF -> LODF N-1 screening ->
        PTDF-ranked reinforcements -> shortlist -> AC PF verification) and lets the user pick
        which candidates to materialise as investments. Requires a selected diagram, mirroring
        the procedural grid expansion flow.

        :return:
        """
        if not self.circuit.valid_for_simulation():
            return

        # A diagram must be selected so the generated candidates can be drawn/attached, just
        # like the procedural grid expansion flow.
        current_diagram = self.diagrams_tab.get_selected_diagram_widget()
        if current_diagram is None:
            self.map_warning = MapWarningDialog(parent=self)
            exec_dialog_safely(dialog=self.map_warning)
            return

        self.candidate_investments_window = CandidateInvestmentsWindow(app=self)
        exec_dialog_safely(dialog=self.candidate_investments_window)

    def procedural_grid_expansion(self):
        """

        :return:
        """
        # Fetch the active diagram using the inherited method
        current_diagram = self.diagrams_tab.get_selected_diagram_widget()

        # Check if the active diagram is NOT a MapWidget
        if current_diagram is None:  # Before it was "if not isinstance(current_diagram, MapWidget):" but it did not work
            map_warning: MapWarningDialog = MapWarningDialog(parent=self)
            try:
                exec_dialog_safely(dialog=map_warning)
            finally:
                delete_dialog_safely(dialog=map_warning)
            return

        # The dialog is non-modal so the user can keep working with the Diagrams panel while it is
        # open (the Pareto method displays each clicked alternative on the map and as a schematic).
        # Only one instance is kept: if it is already open, bring it to the front.
        if self.procedural_grid_window is not None and is_dialog_available(self.procedural_grid_window):
            self.procedural_grid_window.raise_()
            self.procedural_grid_window.activateWindow()
        else:
            self.procedural_grid_window = ProceduralGridWindow(app=self, parent=self)
            self.procedural_grid_window.setModal(False)
            self.procedural_grid_window.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose, True)
            self.procedural_grid_window.show()

    def catalogue_element_optimization(self) -> None:
        """
        Handler for the "Catalogue element optimization" menu action.

        Optimises the choice of catalogue templates for the user-selected branches using NSGA-3.
        Only AC `Line` and `Transformer2W` branches are considered at this stage.

        :return:
        """
        # Bail out early if the circuit cannot be simulated (no buses, etc.).
        if not self.circuit.valid_for_simulation():
            return
        else:
            pass

        # The catalogue optimization works off a schematic selection: only schematic widgets expose
        # the per-element selection API needed below.
        current_diagram = self.diagrams_tab.get_selected_diagram_widget()
        if not isinstance(current_diagram, SchematicWidget):
            warning_msg(self.tr("Catalogue optimization requires an active schematic diagram with a selection."),
                        self.tr("Catalogue optimization"))
            return
        else:
            pass

        # Pull the API objects underlying the selected schematic items and keep only the ones we
        # know how to optimise. The GUI restricts the user to AC lines and 2-winding transformers.
        api_selection = current_diagram._get_selection_api_objects()
        selected_branches: List[Union[dev.Line, dev.Transformer2W]] = list()
        for elm in api_selection:
            if isinstance(elm, dev.Line):
                selected_branches.append(elm)
            elif isinstance(elm, dev.Transformer2W):
                selected_branches.append(elm)
            else:
                pass  # ignore non-branch selections silently; they are not optimisable here

        # Empty selection: warn the user and stop. Running the optimization would have nothing to do.
        if len(selected_branches) == 0:
            warning_msg(self.tr("Select at least one AC line or two-winding transformer in the schematic "
                                "before running the catalogue optimization."),
                        self.tr("Catalogue optimization"))
            return
        else:
            pass

        # Block re-entry: only one catalogue optimization at a time.
        if self.session.is_this_running(SimulationTypes.CatalogueOptimization_run):
            self.show_warning_toast(self.tr('Another catalogue optimization is already running...'))
            return
        else:
            pass

        # Build the problem first; it raises ValueError if every selected branch ended up with
        # one option or fewer (in which case there is nothing to optimise over).
        try:
            problem = sim.CatalogueOptimizationProblem(
                grid=self.circuit,
                pf_options=self.get_selected_power_flow_options(),
                selected_branches=selected_branches,
                scn_idx=self.database_tab.get_time_series_scn_idx(),
                voltage_tolerance=0.1,
            )
        except ValueError as ex:
            warning_msg(str(ex), self.tr("Catalogue optimization"))
            return

        # Maximum number of evaluations: scale the per-decision spinbox by the number of slots.
        # Reuse the investments-evaluation spinbox to avoid adding a new GUI widget.
        max_eval: int = (self.settings_window.get_investments_params()[2]
                         * problem.n_vars())

        # Compose the options object.
        options = sim.CatalogueOptimizationOptions(
            max_eval=max_eval,
            pf_options=self.get_selected_power_flow_options(),
        )

        # Build and launch the driver via the standard session pipeline.
        drv = sim.CatalogueOptimizationDriver(
            grid=self.circuit,
            options=options,
            problem=problem,
        )

        self.session.run(
            drv,
            post_func=self.post_catalogue_element_optimization,
            prog_func=self.ui.progressBar.setValue,
            text_func=self.ui.progress_label.setText,
        )
        self.add_simulation(SimulationTypes.CatalogueOptimization_run)
        self.LOCK()

    def post_catalogue_element_optimization(self) -> None:
        """
        Post-execution callback for the catalogue optimization driver.

        Mirrors `post_investments_evaluation`: clears the running-simulation flag,
        refreshes the available-results combo, applies the best Pareto member's
        templates to the live MultiCircuit so the user lands on a usable grid
        state, and recolours the diagrams to expose the new results.

        :return:
        """
        driver, results = self.session.catalogue_optimization

        if results is not None:
            # Clear the "running" flag so the GUI re-enables future runs.
            self.remove_simulation(SimulationTypes.CatalogueOptimization_run)

            self.ui.progress_label.setText('Colouring catalogue optimization results in the grid...')

            # Apply the best Pareto member's templates to the live grid so the
            # diagram immediately reflects the optimizer's top recommendation.
            # The driver itself reverts state after every evaluation (via the
            # problem's _restore_baseline), so right now every branch is back
            # at its pre-evaluation baseline. We re-apply the chosen combo on
            # top so subsequent clicks in the Variations panel can use the
            # same restore-then-apply convention without ambiguity about what
            # state the grid is currently in.
            if driver is not None and len(results.sorting_indices) > 0:
                best_x: np.ndarray = results.x[results.sorting_indices[0], :]
                # Restore baseline first, then apply: matches the click handler
                # so the auto-displayed state is identical to what clicking the
                # same Pareto row would produce.
                driver.problem.restore_baseline()
                driver.problem.apply_combination(x=best_x)
            else:
                # No Pareto results available - leave the grid at baseline.
                pass

            self.update_available_results(completed_study=SimulationTypes.CatalogueOptimization_run)
        else:
            pass

    def display_grid_analysis(self):
        """
        Display the grid analysis GUI
        """

        old_dialog: QtWidgets.QMainWindow | QtWidgets.QDialog | None = self.window_manager.get("analysis_dialogue")
        if isinstance(old_dialog, GridAnalysisGUI) and is_dialog_available(dialog=old_dialog):
            # WindowManager keeps the existing keyed window, so refresh that
            # instance before asking it to show again.
            old_dialog.circuit = self.circuit
            old_dialog.power_flow_options = self.get_selected_power_flow_options()
            old_dialog.analyze_all()
            old_dialog.resize(int(1.61 * 600.0), 600)
            self.show_dialogue(win=old_dialog, key="analysis_dialogue")
        else:
            analysis_dialogue: GridAnalysisGUI = GridAnalysisGUI(
                circuit=self.circuit,
                power_flow_options=self.get_selected_power_flow_options(),
                parent=self
            )
            analysis_dialogue.resize(int(1.61 * 600.0), 600)
            self.show_dialogue(win=analysis_dialogue, key="analysis_dialogue")


def create_linux_desktop_entry(app_name: str, qrc_icon_path: str):
    """
    Create a .desktop entry for a PySide app using a resource icon (":/path/to/icon.svg").

    Parameters
    ----------
    app_name : str
        Name of the application (also used for StartupWMClass).
    qrc_icon_path : str
        Path to the icon inside the .qrc (e.g. ':/icons/app_icon.svg')
    """
    if not sys.platform.startswith("linux"):
        # print("[INFO] Not running on Linux, skipping .desktop creation.")
        return None

    # Extract icon from Qt resource to a real file
    icon = QIcon(qrc_icon_path)
    if icon.isNull():
        print(f"[WARNING] Could not find icon in resource: {qrc_icon_path}")
        return None

    # Temporary export path (user local cache)
    cache_dir = os.path.expanduser(f"~/.cache/{app_name}")
    os.makedirs(cache_dir, exist_ok=True)
    icon_path = os.path.join(cache_dir, f"{app_name}.png")

    # Save first available icon size
    pixmap = icon.pixmap(256, 256)
    pixmap.save(icon_path, "PNG")

    # Create .desktop entry
    desktop_dir = os.path.expanduser("~/.local/share/applications")
    os.makedirs(desktop_dir, exist_ok=True)
    desktop_file = os.path.join(desktop_dir, f"{app_name}.desktop")

    if not os.path.exists(desktop_file):
        exec_path = f"{sys.executable} {os.path.abspath(sys.argv[0])}"
        content = f"""[Desktop Entry]
Version={__VeraGrid_VERSION__}
Type=Application
Name={app_name}
Exec={exec_path}
Icon={icon_path}
Terminal=false
StartupWMClass={app_name}
Categories=Utility;
"""
        with open(desktop_file, "w") as f:
            f.write(content)
        os.chmod(desktop_file, 0o755)
        print(f"[OK] Created .desktop entry: {desktop_file}")
    else:
        pass
        # print(f"[INFO] .desktop entry already exists: {desktop_file}")

    return desktop_file


def check_all_svgs():
    """
    Iterate through all resources registered by icons_rc and check SVG validity.
    :returns: if any icon has errors
    """
    it = QDirIterator(":/Icons", QDirIterator.IteratorFlag.Subdirectories)
    bad_files = []

    while it.hasNext():
        path = it.next()
        if path.lower().endswith(".svg"):
            res = QResource(path)
            if not res.isValid():
                print(f"[MISSING] {path}")
                bad_files.append((path, "missing"))
            else:
                renderer = QSvgRenderer(path)
                if not renderer.isValid():
                    print(f"[INVALID] {path}")
                    bad_files.append((path, "invalid"))
                else:
                    pass

    if len(bad_files) > 0:
        print("\nSVG compatibility summary:")
        for path, status in bad_files:
            print(f"  {status.upper():<8} {path}")

        update_all_icons()
    else:
        print("SVG compatibility summary: all ok")


def shutdown_main_window(window: "VeraGridMainGUI") -> None:
    """
    Stop owned GUI workers before Qt/Python starts destroying widgets.

    :param window: Main GUI window.
    :return: None.
    """
    window.stop_all_threads()


def runVeraGrid() -> None:
    """
    Main function to run the GUI
    :return:
    """
    crash_log_path: str = get_crash_log_path()
    qt_log_path: str = get_qt_log_path()
    write_log_header(file_path=crash_log_path, title="Starting")
    write_log_header(file_path=qt_log_path, title="Starting")
    crash_log_file: TextIO = open(crash_log_path, "a", encoding="utf-8")
    faulthandler.enable(file=crash_log_file, all_threads=True)
    sys.excepthook = exception_hook
    QtCore.qInstallMessageHandler(qt_message_handler)

    qdarktheme.enable_hi_dpi()

    app = QApplication(sys.argv)
    translation_controller = ApplicationTranslator(app)
    translation_controller.set_language(read_saved_language())

    # MacOS: display icons in menus
    app.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, False)

    icon_name = ':/Program icon/icons/VeraGrid_icon.png'
    icon = QtGui.QIcon(icon_name)

    # will check os internally
    create_linux_desktop_entry("veragrid", qrc_icon_path=icon_name)

    # macOS: Fix to show the icon on the task bar
    app.setWindowIcon(icon)

    window_ = VeraGridMainGUI(translation_controller=translation_controller)
    window_.setWindowIcon(icon)  # also apply directly
    app.aboutToQuit.connect(window_.stop_all_threads)

    # process the argument if provided
    if len(sys.argv) > 1:
        f_name = sys.argv[1]
        if os.path.exists(f_name):
            window_.open_file_now(filenames=[f_name])

    # launch
    h_ = 780
    window_.resize(int(1.7 * h_), h_)  # almost the golden ratio :)
    window_.show()
    result: int = app.exec()
    shutdown_main_window(window=window_)
    sys.exit(result)


if __name__ == "__main__":
    runVeraGrid()
