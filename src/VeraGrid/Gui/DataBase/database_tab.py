# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from datetime import datetime
import numpy as np
from typing import Dict, List, Set, TYPE_CHECKING, Tuple, Union
from PySide6 import QtGui, QtCore, QtWidgets

from VeraGrid.Gui.associations_model import AssociationsModel
from VeraGrid.Gui.table_view_header_wrap import HeaderViewWithWordWrap, VerticalHeaderWidthResizer
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.Topology.VoltageLevels import vl_creation_common_functions as substation_wizards
import VeraGridEngine.basic_structures as bs
import VeraGridEngine.Devices as dev
import VeraGridEngine.Devices.Diagrams.palettes as palettes
import VeraGrid.Gui.gui_functions as gf
from VeraGrid.Gui.object_model import ObjectsModel
from VeraGrid.Gui.object_column_filter_dialog import ObjectColumnFilterDialog, set_line_edit_clear_action
from VeraGrid.Gui.object_proxy_model import ObjectModelFilterProxy
from VeraGrid.Gui.profiles_model import ProfilesModel
from VeraGrid.Gui.i18n import translate_tree_label
from VeraGridEngine.enumerations import DeviceType, DynamicSimulationMode, TimeSeriesSearchPoint, PrpCat
from VeraGridEngine.Devices.types import ALL_DEV_TYPES, ASSOCIATION_TYPES
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice
from VeraGridEngine.Devices.Parents.branch_parent import BranchParent
from VeraGridEngine.Devices.Parents.injection_parent import InjectionParent
from VeraGridEngine.Topology.detect_substations import detect_substations, detect_facilities
from VeraGridEngine.Simulations.Sddp.sddp_inflow_generator import fit_and_generate_par_inflow_scenarios
from VeraGrid.Gui.Analysis.object_plot_analysis import object_histogram_analysis
from VeraGrid.Gui.messages import yes_no_question, warning_msg, info_msg
from VeraGrid.Gui.Diagrams.diagrams_tab import DIAGRAM_WIDGETS
from VeraGrid.Gui.DeviceEditors.TowerBuilder.LineBuilderDialogue import TowerBuilderGUI
from VeraGrid.Gui.DeviceEditors.UndergroundCableBuilder.underground_cable_builder import UndergroundCableBuilderGUI
from VeraGrid.Gui.dialog_lifecycle import delete_dialog_safely, exec_dialog_safely, is_dialog_available
from VeraGrid.Gui.Visualization.visualization import NativeColorMap
from VeraGrid.Gui.PlotDialogue.plot_dialogue import PlotDialogue
from VeraGrid.Gui.FmuTemplateEditor.fmu_template_editor import FmuTemplateEditorDialog
from VeraGrid.Gui.DeviceEditors.HarmonicSpectrumEditor.harmonic_spectrum_editor import HarmonicSpectrumEditor
from VeraGrid.Gui.ManufacturerNativeImporter.manufacturer_native_importer import ManufacturerNativeImporterDialog
from VeraGrid.Gui.SystemScaler.system_scaler import SystemScaler
from VeraGrid.Gui.Diagrams.MapWidget.grid_map_widget import GridMapWidget, generate_map_diagram
from VeraGrid.Gui.Diagrams.PowerInfrastructure.island_repair_dialog import IslandRepairDialog
from VeraGrid.Gui.Diagrams.PowerInfrastructure.power_circuit_enrichment import connect_circuit_islands
from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget, make_diagram_from_buses
from VeraGrid.Gui.Diagrams.SchematicWidget.Branches.line_graphics_template import LineGraphicTemplateItem
from VeraGrid.Gui.GridReduce.grid_reduce import GridReduceDialogue
from VeraGrid.Gui.SubstationDesigner.substation_designer import SubstationDesigner
from VeraGrid.Gui.general_dialogues import (LogsDialogue, CustomQuestionDialogue, CheckListDialogue,
                                            NewConnectedDeviceDialogue, DeviceSelectorDialogue, InputNumberDialogue)
from VeraGrid.Gui.DeviceEditors.device_editor_factory import build_device_editor_dialog
from VeraGrid.Gui.Icons.icon_associations import DEV_ICONS_DICT
from VeraGrid.Gui.DataBase.database_tab_ui import Ui_DataBaseTabWidget
from VeraGrid.Gui.general_dialogues import NewProfilesStructureDialogue, TimeReIndexDialogue, StartEndSelectionDialogue
from VeraGrid.Gui.messages import error_msg
from VeraGrid.Gui.FileDialogues.ProfilesInput.models_dialogue import ModelsInputGUI
from VeraGrid.Gui.FileDialogues.ProfilesInput.profile_dialogue import ProfileInputGUI, GeneratorsProfileOptionsDialogue
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import SimulationTypes


if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI




class DataBaseTabWidget(QtWidgets.QWidget):
    """
    Independent widget hosting the Data / Database workspace and time-events controllers.
    """

    def __init__(self,
                 main_gui: VeraGridMainGUI,
                 parent: QtWidgets.QWidget | None = None) -> None:
        """
        Initialize the DataBase tab widget.

        :param main_gui: Main VeraGrid window instance.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QWidget.__init__(self, parent)
        self.main_gui: VeraGridMainGUI = main_gui
        self.models_input_dialogue: ModelsInputGUI | None = None
        self.ui: Ui_DataBaseTabWidget = Ui_DataBaseTabWidget()
        self.ui.setupUi(self)
        self.ui.dataStructuresSplitter.setStretchFactor(0, 3)
        self.ui.dataStructuresSplitter.setStretchFactor(1, 4)


        # list of all the objects of the selected type under the Objects tab
        self.type_objects_list = list()

        # Tree proxy used to filter the visible database device tree while preserving source item payloads.
        self.device_tree_proxy_model: QtCore.QSortFilterProxyModel | None = None

        # Width-resize controller for the object table index/name header.
        self.db_table_index_resizer: VerticalHeaderWidthResizer | None = None

        # Non-modal island connection and snapshot repair window.
        self._island_repair_dialog: IslandRepairDialog | None = None
        self._island_repair_circuit: dev.MultiCircuit | None = None

        # setup the objects tree
        self.setup_objects_tree()

        ts_search_points_mdl = gf.ComboModel(
            enum_values=[TimeSeriesSearchPoint.HighestLoad,
                         TimeSeriesSearchPoint.LowestLoad],
            translate=self.tr
        )
        self.ui.goToTsPointComboBox.setModel(ts_search_points_mdl)

        self.ui.smart_search_lineEdit.setPlaceholderText(
            self.tr("Type the object name or a smart filter expression ...")
        )

        prop_filter_mdl = gf.ComboModel(
            icon_enum_values=[
                (PrpCat.All, ":/Icons/icons/edit.png"),
                (PrpCat.TP, ":/Icons/icons/automatic_layout.png"),
                (PrpCat.PF, ":/Icons/icons/pf.png"),
                (PrpCat.PF3, ":/Icons/icons/pf3.png"),
                (PrpCat.Harmonics, ":/Icons/icons/harmonics_3ph.png"),
                (PrpCat.SC, ":/Icons/icons/short_circuit.png"),
                (PrpCat.OPF, ":/Icons/icons/dcopf.png"),
                (PrpCat.CON, ":/Icons/icons/otdf.png"),
                (PrpCat.REL, ":/Icons/icons/reliability.png"),
                (PrpCat.NTC, ":/Icons/icons/ntc_opf.png"),
                (PrpCat.INV, ":/Icons/icons/expansion_planning.png"),
                (PrpCat.RMS, ":/Icons/icons/dyn.png"),
                (PrpCat.EMT, ":/Icons/icons/dyn_emt.png"),
            ],
            translate=self.tr
        )
        self.ui.dbFilterComboBox.setModel(prop_filter_mdl)

        # Buttons
        self.ui.filter_pushButton.clicked.connect(self.objects_smart_search)
        self.ui.delete_selected_objects_pushButton.clicked.connect(self.delete_selected_db_table_objects)
        self.ui.add_object_pushButton.clicked.connect(self.add_objects)
        self.ui.structure_analysis_pushButton.clicked.connect(self.objects_histogram_analysis_plot)
        self.ui.goToTsPointButton.clicked.connect(self.search_ts_point)

        # menu trigger
        self.main_gui.ui.actionDelete_inconsistencies.triggered.connect(self.delete_inconsistencies)
        self.main_gui.ui.actionClean_database.triggered.connect(self.clean_database)
        self.main_gui.ui.actionScale.triggered.connect(self.scale)
        self.main_gui.ui.actionDetect_substations.triggered.connect(self.detect_substations)
        self.main_gui.ui.actionDetect_facilities.triggered.connect(self.detect_facilities)
        self.main_gui.ui.actionGrid_reduction.triggered.connect(self.grid_reduction_from_schematic_selection)
        self.main_gui.ui.actionConnect_islands.triggered.connect(self.connect_power_islands)
        self.main_gui.ui.actionSubstation_wizard.triggered.connect(self.add_substation_with_wizard)
        self.main_gui.ui.actionSet_model_x_y_based_on_lat_lon.triggered.connect(self.set_model_x_y_based_on_lat_lon)
        self.main_gui.ui.actionRestore_investments.triggered.connect(self.restore_investments)

        # tree click
        self.ui.dataStructuresTreeView.clicked.connect(self.view_objects_data)
        self.ui.device_tree_search_lineEdit.textChanged.connect(self.on_device_tree_search_text_changed)
        set_line_edit_clear_action(line_edit=self.ui.device_tree_search_lineEdit)

        # line edit enter
        self.ui.smart_search_lineEdit.returnPressed.connect(self.objects_smart_search)

        # table click
        self.ui.dataStructureTableView.clicked.connect(self.on_data_structure_table_clicked)

        # context menu
        self.ui.dataStructureTableView.customContextMenuRequested.connect(self.show_objects_context_menu)

        # Set context menu policy to CustomContextMenu
        self.ui.dataStructureTableView.setContextMenuPolicy(QtGui.Qt.ContextMenuPolicy.CustomContextMenu)

        # wrap headers
        self.ui.dataStructureTableView.setHorizontalHeader(HeaderViewWithWordWrap(self.ui.dataStructureTableView))
        self.db_table_index_resizer = VerticalHeaderWidthResizer(table_view=self.ui.dataStructureTableView)
        self.ui.profiles_tableView.setHorizontalHeader(HeaderViewWithWordWrap(self.ui.profiles_tableView))
        self.ui.associationsTableView.setHorizontalHeader(HeaderViewWithWordWrap(self.ui.associationsTableView))
        self.ui.dataStructureTableView.horizontalHeader().setContextMenuPolicy(
            QtCore.Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.ui.dataStructureTableView.horizontalHeader().customContextMenuRequested.connect(
            self.show_object_column_filter_dialog
        )
        self.ui.dataStructureTableView.verticalHeader().setContextMenuPolicy(
            QtCore.Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.ui.dataStructureTableView.verticalHeader().customContextMenuRequested.connect(
            self.show_db_table_index_context_menu
        )

        # combobox change
        self.ui.associationsComboBox.currentTextChanged.connect(self.on_associations_combo_box_change)
        self.ui.dbFilterComboBox.currentIndexChanged.connect(self.view_objects_data)
        self.ui.time_series_scenario_comboBox.currentIndexChanged.connect(self.time_series_scenario_changed)
        self.update_time_series_scenario_combo_box()


        # --------------------------------------------------------------------------------------------------------------
        self.main_gui.ui.actionre_index_time.triggered.connect(self.re_index_time)

        # Buttons
        self.ui.new_profiles_structure_pushButton.clicked.connect(self.new_profiles_structure)
        self.ui.delete_profiles_structure_pushButton.clicked.connect(self.delete_profiles_structure)
        self.ui.edit_profiles_pushButton.clicked.connect(self.import_profiles)
        self.ui.crop_profiles_pushButton.clicked.connect(self.crop_profiles)
        self.ui.crop_cluster_profiles_pushButton.clicked.connect(self.crop_profiles_cluster)

        self.ui.edit_profiles_from_models_pushButton.clicked.connect(self.import_profiles_from_models)
        self.ui.set_profile_state_button.clicked.connect(self.set_profile_state_to_snapshot)
        self.ui.profile_add_pushButton.clicked.connect(lambda: self.modify_profiles('+'))
        self.ui.profile_subtract_pushButton.clicked.connect(lambda: self.modify_profiles('-'))
        self.ui.profile_multiply_pushButton.clicked.connect(lambda: self.modify_profiles('*'))
        self.ui.profile_divide_pushButton.clicked.connect(lambda: self.modify_profiles('/'))
        self.ui.set_profile_value_pushButton.clicked.connect(lambda: self.modify_profiles('set'))
        self.ui.set_linear_combination_profile_pushButton.clicked.connect(self.set_profile_as_linear_combination)
        self.ui.plot_time_series_pushButton.clicked.connect(self.plot_profiles)
        self.ui.copy_profile_pushButton.clicked.connect(self.copy_profiles)
        self.ui.paste_profiles_pushButton.clicked.connect(self.paste_profiles)

        # combobox change
        self.ui.device_type_magnitude_comboBox.currentTextChanged.connect(self.profile_device_type_changed)

    def retranslate_ui(self) -> None:
        """
        Reapply Qt translations to the DataBase tab UI.

        :return: None.
        """
        self.ui.retranslateUi(self)

    def expand_object_tree_nodes(self) -> None:
        """
        Expand objects' tree nodes.

        :return: None.
        """
        proxy = self.ui.dataStructuresTreeView.model()
        for row in range(proxy.rowCount()):
            index = proxy.index(row, 0)
            self.ui.dataStructuresTreeView.expand(index)

    def setup_objects_tree(self):
        """
        Setup the database left tree object
        """

        db_tree_model: QtGui.QStandardItemModel = QtGui.QStandardItemModel()
        db_tree_model.setHorizontalHeaderLabels([translate_tree_label('Objects')])

        root_item: QtGui.QStandardItem = db_tree_model.invisibleRootItem()
        grouped_device_types: Dict[str, List[DeviceType]] = self.main_gui.circuit.get_template_objects_type_dict()
        device_labels: Dict[DeviceType, str] = {
            DeviceType.UndergroundCableTypeDevice: 'Cable',
            DeviceType.UnderGroundLineDevice: 'Cable System',
        }

        for group_name, device_types in grouped_device_types.items():
            # Category rows are only display nodes. Runtime selection is stored only on device leaves.
            group_item: QtGui.QStandardItem = QtGui.QStandardItem(translate_tree_label(str(group_name)))
            group_item.setEditable(False)
            root_item.appendRow(group_item)

            for device_type in device_types:
                # The displayed label can be translated while the enum payload remains stable.
                label: str = device_labels.get(device_type, str(device_type.value))
                device_item: QtGui.QStandardItem = QtGui.QStandardItem(translate_tree_label(label))
                device_item.setEditable(False)
                device_item.setData(device_type, QtCore.Qt.ItemDataRole.UserRole)

                icon_path: str | None = DEV_ICONS_DICT.get(device_type, None)
                if icon_path is not None:
                    icon: QtGui.QIcon = QtGui.QIcon()
                    icon.addPixmap(QtGui.QPixmap(icon_path))
                    device_item.setIcon(icon)
                else:
                    pass

                group_item.appendRow(device_item)

        device_tree_proxy_model: QtCore.QSortFilterProxyModel = QtCore.QSortFilterProxyModel(
            self.ui.dataStructuresTreeView)
        device_tree_proxy_model.setSourceModel(db_tree_model)
        device_tree_proxy_model.setRecursiveFilteringEnabled(True)
        device_tree_proxy_model.setAutoAcceptChildRows(True)
        device_tree_proxy_model.setFilterCaseSensitivity(QtCore.Qt.CaseSensitivity.CaseInsensitive)
        device_tree_proxy_model.setFilterKeyColumn(0)
        device_tree_proxy_model.setFilterFixedString(self.ui.device_tree_search_lineEdit.text())
        self.device_tree_proxy_model = device_tree_proxy_model

        self.ui.dataStructuresTreeView.setModel(device_tree_proxy_model)
        self.ui.dataStructuresTreeView.setRootIsDecorated(True)
        self.expand_object_tree_nodes()

    def on_device_tree_search_text_changed(self, text: str) -> None:
        """
        Filter the database device tree by the typed search text.

        :param text: Search text from ``device_tree_search_lineEdit``.
        :return: None.
        """
        if self.device_tree_proxy_model is not None:
            # The proxy filters display text only; item UserRole data still carries the DeviceType enum.
            self.device_tree_proxy_model.setFilterFixedString(text)
            self.expand_object_tree_nodes()
        else:
            pass

    def refresh_runtime_translations(self) -> None:
        """
        Refresh runtime-built database tree labels after one language change.

        :return: None.
        """
        self.setup_objects_tree()

    def create_objects_model(self, elements, elm_type: DeviceType) -> ObjectsModel:
        """
        Generate the objects' table model
        :param elements: list of elements
        :param elm_type: name of DeviceType.BusDevice
        :return: QtCore.QAbstractTableModel
        """
        template_elm, dictionary_of_lists = self.main_gui.circuit.get_dictionary_of_lists(elm_type=elm_type)

        filter_prop = self.ui.dbFilterComboBox.currentData()

        # Spectrum points are edited in the dedicated table, not as serialized text.
        property_list = [prop for prop in template_elm.property_list
                         if elm_type != DeviceType.HarmonicSpectrumDevice or prop.name != 'entries']
        mdl = ObjectsModel(
            objects=elements,
            property_list=property_list,
            time_index=self.main_gui.get_db_slider_index(),
            scn_idx=self.get_time_series_scn_idx(),
            parent=self.ui.dataStructureTableView,
            editable=True,
            dictionary_of_lists=dictionary_of_lists,
            properties_filter=filter_prop,
            error_msg_ptr=self.main_gui.show_error_toast
        )

        return mdl

    def display_profiles(self, proxy_mdl: ObjectModelFilterProxy):
        """
        Display profile
        :param proxy_mdl: ObjectModelFilterProxy used for the object's table
        """
        if self.main_gui.circuit.time_profile is not None:

            dev_type: DeviceType | None = self.get_db_object_selected_type()

            if dev_type is not None:

                magnitudes, mag_types = self.main_gui.circuit.profile_magnitudes.get(dev_type, (list(), list()))

                if len(magnitudes) > 0:
                    _, dictionary_of_lists = self.main_gui.circuit.get_dictionary_of_lists(elm_type=dev_type)

                    idx = self.ui.device_type_magnitude_comboBox.currentIndex()
                    magnitude = magnitudes[idx]
                    mtype = mag_types[idx]

                    profile_elements: List[EditableDevice] = [
                        elm for elm in proxy_mdl.get_objects_in_display_order()
                        if isinstance(elm, EditableDevice)
                    ]
                    mdl = ProfilesModel(time_array=self.main_gui.circuit.get_time_array(),
                                        elements=profile_elements,
                                        device_type=dev_type,
                                        magnitude=magnitude,
                                        data_format=mtype,
                                        scn_idx=self.get_time_series_scn_idx(),
                                        dictionary_of_lists=dictionary_of_lists,
                                        parent=self.ui.profiles_tableView)
                    self.ui.profiles_tableView.setModel(mdl)
                else:
                    self.ui.profiles_tableView.setModel(None)
            else:
                self.ui.profiles_tableView.setModel(None)

    def get_time_series_scn_idx(self) -> int:
        """Get the scenario column selected in the time-series toolbar.

        :return: Selected scenario column, or the deterministic column.
        """
        scn_idx: int = self.ui.time_series_scenario_comboBox.currentIndex()
        if scn_idx > -1:
            return scn_idx
        else:
            return 0

    def update_time_series_scenario_combo_box(self) -> None:
        """Synchronize the time-series scenario selector with circuit scenarios.

        :return: None.
        """
        combo_box: QtWidgets.QComboBox = self.ui.time_series_scenario_comboBox
        selected_idtag: str | None = combo_box.currentData()
        scenarios: List[dev.StochasticScenario] = self.main_gui.circuit.get_scenarios()
        signal_blocker: QtCore.QSignalBlocker = QtCore.QSignalBlocker(combo_box)
        combo_box.clear()

        scenario: dev.StochasticScenario
        for scenario in scenarios:
            combo_box.addItem(scenario.name, scenario.idtag)

        selected_index: int = combo_box.findData(selected_idtag)
        selection_lost: bool = selected_index == -1 and selected_idtag is not None
        if selected_index > -1:
            combo_box.setCurrentIndex(selected_index)
        else:
            combo_box.setCurrentIndex(0)

        del signal_blocker

        # Refresh the profile table when the previously selected scenario was removed.
        if selection_lost:
            self.time_series_scenario_changed(combo_box.currentIndex())
        else:
            pass

    def time_series_scenario_changed(self, scn_idx: int) -> None:
        """Rebuild the profile table for a selected stochastic scenario.

        :param scn_idx: Selected scenario column.
        :return: None.
        """
        if scn_idx > -1:
            proxy_mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
            if proxy_mdl is not None:
                self.display_profiles(proxy_mdl=proxy_mdl)
            else:
                self.ui.profiles_tableView.setModel(None)
        else:
            pass

    def objects_model_data_changed(self,
                                   top_left: QtCore.QModelIndex,
                                   bottom_right: QtCore.QModelIndex,
                                   roles: List[int]) -> None:
        """Refresh scenario labels after a scenario-table property edit.

        A series reactance layout edit invalidates its materialized R/X, so the
        layouts left pending are applied again on the grid Sbase and fBase.

        :param top_left: First changed table index.
        :param bottom_right: Last changed table index.
        :param roles: Changed Qt data roles.
        :return: None.
        """
        del top_left
        del bottom_right
        del roles
        selected_type: DeviceType | None = self.get_db_object_selected_type()
        if selected_type == DeviceType.ScenarioDevice:
            self.update_time_series_scenario_combo_box()
        elif selected_type in (DeviceType.OvercurrentRelayDevice, DeviceType.FuseDevice, DeviceType.RecloserDevice):
            self.refresh_schematic_protection()
        elif selected_type == DeviceType.SeriesReactanceDevice:
            logger: bs.Logger = bs.Logger()
            reactance: dev.SeriesReactance
            for reactance in self.main_gui.circuit.series_reactances:
                if not reactance.is_layout_applied():
                    reactance.apply_layout(self.main_gui.circuit.Sbase, self.main_gui.circuit.fBase, logger)
                else:
                    pass
            if len(logger):
                dlg = LogsDialogue(name=self.tr("Series reactance layout"), logger=logger, parent=self.main_gui)
                dlg.setModal(True)
                exec_dialog_safely(dialog=dlg)
            else:
                pass
        else:
            pass

    def refresh_schematic_protection(self) -> None:
        """Refresh protection markers after a database relay edit.

        :return: None.
        """
        for diagram in self.main_gui.diagrams_tab.diagram_widgets_list:
            if isinstance(diagram, SchematicWidget):
                for branch in self.main_gui.circuit.get_branches(add_vsc=False, add_hvdc=False, add_switch=True):
                    graphic = diagram.graphics_manager.query(branch)
                    if isinstance(graphic, LineGraphicTemplateItem):
                        graphic.refresh_protection_markers()
                    else:
                        pass
            else:
                pass

    def display_associations(self, proxy_mdl: ObjectModelFilterProxy):
        """
        Display the association table
        :param proxy_mdl: ObjectModelFilterProxy used for the object's table
        :return:
        """
        dev_type: DeviceType | None = self.get_db_object_selected_type()
        association_property_name = self.ui.associationsComboBox.currentText()

        if dev_type is not None and proxy_mdl is not None and association_property_name != "":

            elements = proxy_mdl.get_objects_in_display_order()

            if len(elements) > 0:

                gc_prop = elements[0].get_property_by_name(prop_name=association_property_name)
                associations: dev.Associations = elements[0].get_snapshot_value_by_name(name=association_property_name)
                associated_objects_raw = self.main_gui.circuit.get_elements_by_type(device_type=associations.device_type)
                associated_objects: List[ASSOCIATION_TYPES] = (
                    [item for item in associated_objects_raw if isinstance(item, ASSOCIATION_TYPES)]
                    if isinstance(associated_objects_raw, list)
                    else list()
                )
                self.ui.association_units_label.setText(gc_prop.units)

                if len(associated_objects) > 0:
                    mdl = AssociationsModel(objects=elements,
                                            associated_objects=associated_objects,
                                            gc_prop=gc_prop,
                                            table_view=self.ui.associationsTableView,
                                            t_idx=self.main_gui.get_db_slider_index(),
                                            scn_idx=self.get_time_series_scn_idx(),
                                            decimals=8 if dev_type == DeviceType.ScenarioDevice else 2)

                    self.ui.associationsTableView.setModel(mdl)
                else:
                    self.ui.associationsTableView.setModel(None)
            else:
                self.ui.associationsTableView.setModel(None)
                self.ui.association_units_label.setText("")
        else:
            self.ui.associationsTableView.setModel(None)
            self.ui.association_units_label.setText("")

    def on_associations_combo_box_change(self):
        """
        Triggered on self.database_tab.ui.associationsComboBox.currentTextChanged
        """
        proxy_mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
        if proxy_mdl is not None:
            self.display_associations(proxy_mdl=proxy_mdl)
        else:
            pass

    def copy_objects_data(self):
        """
        Copy the current displayed objects table to the clipboard
        """
        mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
        if mdl is not None:
            mdl.copy_to_clipboard()
            self.main_gui.show_info_toast('Copied!')
        else:
            warning_msg(self.tr('There is no data displayed, please display one'), self.tr('Copy profile to clipboard'))

    def paste_objects_data(self) -> None:
        """
        Paste clipboard values into the current displayed objects table.

        :return: None.
        """
        mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

        if mdl is not None:
            selected_indexes: List[QtCore.QModelIndex] = self.ui.dataStructureTableView.selectedIndexes()

            if len(selected_indexes) > 0:
                rows: List[int] = sorted(set(index.row() for index in selected_indexes))
                cols: List[int] = sorted(set(index.column() for index in selected_indexes))
                row_idx: int = rows[0]
                col_idx: int = cols[0]
            else:
                rows = list()
                cols = list()
                row_idx = 0
                col_idx = 0

            pasted_cells: int = mdl.paste_from_clipboard(
                row_idx=row_idx,
                col_idx=col_idx,
                selected_rows=rows,
                selected_cols=cols,
            )

            if pasted_cells > 0:
                self.main_gui.show_info_toast(self.tr('Pasted!'))
            else:
                self.main_gui.show_warning_toast(self.tr('Nothing to paste'))
        else:
            warning_msg(self.tr('There is no data displayed, please display one'), self.tr('Paste data'))

    def get_db_object_selected_type(self) -> DeviceType | None:
        """
        Get the selected object type in the database tree view
        :return:
        """
        indices = self.ui.dataStructuresTreeView.selectedIndexes()

        if len(indices) > 0:
            item_data: object = indices[0].data(role=QtCore.Qt.ItemDataRole.UserRole)
            if isinstance(item_data, DeviceType):
                return item_data
            else:
                return None
        else:
            return None

    def get_selected_objects_model(self) -> Tuple[ObjectsModel | None, List[ALL_DEV_TYPES] | None, DeviceType | None]:
        """
        Get the selected objects' model
        :return: ObjectsModel, list of objects, object type name
        """
        if len(self.ui.dataStructuresTreeView.selectedIndexes()) == 0:
            return None, None, None

        if self.ui.dataStructuresTreeView.selectedIndexes()[0].parent().row() > -1:
            # if the clicked element has a valid parent...

            elm_type: DeviceType | None = self.get_db_object_selected_type()

            if elm_type is not None:

                elements_raw = self.main_gui.circuit.get_elements_by_type(device_type=elm_type)
                elements: List[ALL_DEV_TYPES] = elements_raw if isinstance(elements_raw, list) else list()

                objects_mdl = self.create_objects_model(elements=elements, elm_type=elm_type)

                return objects_mdl, elements, elm_type
            else:
                return None, None, None

        return None, None, None

    def view_objects_data(self):
        """
        On click, display the objects' properties
        """

        objects_mdl, elements, elm_type = self.get_selected_objects_model()

        if objects_mdl is not None:

            proxy = ObjectModelFilterProxy(mdl=objects_mdl)  # pass the same underlying list

            # update slice-view
            self.type_objects_list = elements
            self.ui.dataStructureTableView.setModel(proxy)
            objects_mdl.dataChanged.connect(self.objects_model_data_changed)
            if self.db_table_index_resizer is not None:
                self.db_table_index_resizer.reposition()
            else:
                pass

            # update time series view
            if elm_type is not None:
                ts_mdl = gf.get_list_model(self.main_gui.circuit.profile_magnitudes[elm_type][0])
                self.ui.device_type_magnitude_comboBox.setModel(ts_mdl)
                self.ui.device_type_magnitude_comboBox_2.setModel(ts_mdl)
                self.display_profiles(proxy_mdl=proxy)
                # the TS display will be triggered by the on-change event of the combobox

                # update the associations view
                assoc_mdl = gf.get_list_model(self.main_gui.circuit.device_associations[elm_type])
                self.ui.associationsComboBox.setModel(assoc_mdl)
                self.display_associations(proxy_mdl=proxy)
            else:
                pass

        else:
            self.ui.dataStructureTableView.setModel(None)
            self.ui.device_type_magnitude_comboBox.clear()
            self.ui.device_type_magnitude_comboBox_2.clear()
            self.ui.associationsComboBox.clear()

    def show_object_column_filter_dialog(self, position: QtCore.QPoint) -> None:
        """
        Open the Excel-like filter popup for the clicked object table column.

        :param position: Header-local click position.
        :return: None.
        """
        model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
        header: QtWidgets.QHeaderView = self.ui.dataStructureTableView.horizontalHeader()
        source_column: int = header.logicalIndexAt(position)

        if model is not None and source_column > -1:

            exec_dialog_safely(
                dialog=ObjectColumnFilterDialog(
                    proxy_model=model,
                    source_column=source_column,
                    table_view=self.ui.dataStructureTableView,
                    refresh_object_table_dependants_ptr=self.refresh_object_table_dependants,
                    global_position=header.mapToGlobal(position),
                    parent=self.main_gui,
                )
            )
        else:
            pass

    def refresh_object_table_dependants(self) -> None:
        """
        Refresh views that consume the displayed object row order.

        :return: None.
        """
        proxy_model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
        if proxy_model is not None:
            self.ui.dataStructureTableView.horizontalHeader().viewport().update()
            self.display_profiles(proxy_mdl=proxy_model)
            self.display_associations(proxy_mdl=proxy_model)
        else:
            pass

    def get_selected_table_buses(self) -> Tuple[Set[dev.Bus], List[ALL_DEV_TYPES]]:
        """
        Get the list of selected buses, regardless of the object table type
        If the object has buses, this one takes them
        :return:
        """
        proxy_model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
        buses = set()
        selected_objects: List[ALL_DEV_TYPES] = list()

        if proxy_model is not None:

            sel_idx = self.ui.dataStructureTableView.selectedIndexes()
            objects: List[ALL_DEV_TYPES] = proxy_model.get_objects_in_display_order()

            if len(objects) > 0:

                if len(sel_idx) > 0:
                    unique = {idx.row() for idx in sel_idx}
                    selected_objects = proxy_model.get_objects_at_proxy_rows(proxy_rows=sorted(unique))

                    buses = self.main_gui.circuit.get_buses_from_objects(elements=selected_objects,
                                                                dtype=objects[0].device_type)

        return buses, selected_objects

    def get_selected_table_substations(self) -> Tuple[Set[dev.Substation], List[ALL_DEV_TYPES]]:
        """
        Get the substations matching the table selection
        :return:  set of substations, list of selected objects originating the substation set
        """
        selected_objects: List[ALL_DEV_TYPES] = self.main_gui.diagrams_tab.get_selected_db_table_objects()
        substations: Set[dev.Substation] = self.main_gui.circuit.get_substations_set_from_grouping(
            selected_objects=selected_objects
        )
        return substations, selected_objects

    def delete_selected_db_table_objects(self) -> None:
        """Delete every unblocked selection from the database and diagrams.

        Assets owns reference validation. This view reports general blockers
        and mutates diagrams only after the Engine deletion is permitted.

        :return: None.
        """
        selected_objects: List[ALL_DEV_TYPES] = self.main_gui.diagrams_tab.get_selected_db_table_objects()
        if len(selected_objects) == 0:
            return
        else:
            pass

        confirmed: bool = yes_no_question(
            self.tr("Are you sure that you want to delete the selected elements?"),
            self.tr("Delete"),
        )
        if not confirmed:
            return
        else:
            pass

        deleted_count: int = 0
        obj: ALL_DEV_TYPES
        for obj in selected_objects:
            if obj.device_type == DeviceType.ScenarioDevice and self.main_gui.circuit.get_scenarios_number() <= 1:
                warning_msg(
                    self.tr("A circuit must retain at least one deterministic scenario."),
                    self.tr("Element in use"),
                )
            else:
                blockers: List[ALL_DEV_TYPES] = self.main_gui.circuit.get_element_deletion_blockers(obj)
                if len(blockers) == 0:
                    # Assets owns the deletion and reference policy.
                    self.main_gui.circuit.delete_element(obj=obj)
                    deleted_count += 1

                    # Diagrams follow only a deletion accepted by Assets.
                    diagram: DIAGRAM_WIDGETS
                    for diagram in self.main_gui.diagrams_tab.diagram_widgets_list:
                        diagram.delete_element_utility_function(device=obj, propagate=False)
                else:
                    blocker_names: str = ", ".join(blocker.name for blocker in blockers)
                    warning_msg(
                        self.tr("The element is still referenced by: {names}").format(
                            names=blocker_names
                        ),
                        self.tr("Element in use"),
                    )

        self.view_objects_data()
        self.refresh_schematic_protection()
        self.update_time_series_scenario_combo_box()
        self.main_gui.update_from_to_list_views()
        self.main_gui.update_date_dependent_combos()
        self.main_gui.show_info_toast(f"{deleted_count} objects deleted")

    def duplicate_selected_db_table_objects(self):
        """
        Delete selection
        """

        selected_objects = self.main_gui.diagrams_tab.get_selected_db_table_objects()

        if len(selected_objects):

            ok = yes_no_question(self.tr('Are you sure that you want to duplicate the selected elements?'),
                                 self.tr('Duplicate'))
            if ok:
                for obj in selected_objects:
                    cpy = obj.copy(forced_new_idtag=True)
                    cpy.name += ' copy'
                    if isinstance(cpy, ALL_DEV_TYPES):
                        self.main_gui.circuit.add_element(obj=cpy)
                    else:
                        pass

                # update the view
                self.view_objects_data()
                self.update_time_series_scenario_combo_box()
                self.main_gui.update_from_to_list_views()
                self.main_gui.update_date_dependent_combos()

    def fuse_selected_db_table_objects(self):
        """
        Fuse selection
        """

        selected_objects = self.main_gui.diagrams_tab.get_selected_db_table_objects()

        if len(selected_objects):

            if selected_objects[0].device_type == DeviceType.SubstationDevice:

                ok = yes_no_question(self.tr('Are you sure that you want to merge the selected substations?'),
                                     self.tr('Merge'))
                if ok:
                    # merge substations into the first
                    substations_to_merge: List[dev.Substation] = [
                        elm for elm in selected_objects if isinstance(elm, dev.Substation)
                    ]
                    self.main_gui.circuit.merge_substations(selected_objects=substations_to_merge)

                    # update the view
                    self.view_objects_data()
                    self.main_gui.update_from_to_list_views()
                    self.main_gui.update_date_dependent_combos()

                    self.main_gui.show_info_toast(f"{len(selected_objects)} substations merged")
            else:
                self.main_gui.show_warning_toast(
                    f'Merge function not available for {selected_objects[0].device_type.value} devices')

    def copy_selected_idtag(self):
        """
        Copy selected idtags
        """

        selected_objects = self.main_gui.diagrams_tab.get_selected_db_table_objects()

        if len(selected_objects):
            # copy to clipboard
            cb = QtWidgets.QApplication.clipboard()
            cb.clear()
            cb.setText("\n".join([obj.idtag for obj in selected_objects]))

            self.main_gui.show_info_toast("Copied!")

    def add_objects_to_current_diagram(self):
        """
        Add selected DB objects to current diagram
        """

        selected_objects = self.main_gui.diagrams_tab.get_selected_db_table_objects()

        if len(selected_objects):

            diagram = self.main_gui.diagrams_tab.get_selected_diagram_widget()
            logger = bs.Logger()

            if isinstance(diagram, SchematicWidget):
                injections_by_bus = self.main_gui.circuit.get_injection_devices_grouped_by_bus()
                injections_by_fluid_node = self.main_gui.circuit.get_injection_devices_grouped_by_fluid_node()

                for device in selected_objects:
                    diagram.add_object_to_the_schematic(elm=device,
                                                        injections_by_bus=injections_by_bus,
                                                        injections_by_fluid_node=injections_by_fluid_node,
                                                        logger=logger)

            elif isinstance(diagram, GridMapWidget):

                for device in selected_objects:
                    diagram.add_object_to_the_schematic(elm=device, logger=logger)

            if len(logger):
                dlg = LogsDialogue(name=self.tr("Add selected DB objects to current diagram"),
                                   logger=logger, parent=self.main_gui)
                dlg.setModal(True)
                exec_dialog_safely(dialog=dlg)

    def add_new_bus_diagram_from_selection(self):
        """
        Create a New diagram from a buses selection
        """
        selected_buses, selected_objects = self.get_selected_table_buses()

        if len(selected_buses):
            diagram = make_diagram_from_buses(circuit=self.main_gui.circuit,
                                              buses=selected_buses,
                                              name=selected_objects[0].name + " diagram")

            diagram_widget = SchematicWidget(
                gui=self.main_gui,
                diagram=diagram,
                default_bus_voltage=self.main_gui.diagrams_tab.get_default_voltage(),
                time_index=self.main_gui.get_diagram_slider_index()
            )

            self.main_gui.diagrams_tab.add_diagram_widget_and_diagram(diagram_widget=diagram_widget,
                                                diagram=diagram)
            self.main_gui.diagrams_tab.set_diagrams_list_view()

            self.main_gui.show_info_toast(f"{diagram.name} added")

    def add_new_map_from_database_selection(self):
        """
        Create a New map from a buses selection
        """

        # from whatever, get the selected substations
        selected_buses, selected_objects = self.get_selected_table_buses()

        if len(selected_buses):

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

            new_se_dlg: CheckListDialogue = CheckListDialogue(
                objects_list=[e.value for e in tpes]
            )

            if self.main_gui.circuit.get_substation_number() > 0:
                # showing this menu only makes sense if there is anything there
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
            else:
                self.main_gui.show_warning_toast("No substations to draw...")
                return

            cmap = palettes.Colormaps.VeraGrid
            subgrid = self.main_gui.circuit.slice_buses(buses=list(selected_buses))

            diagram = generate_map_diagram(
                substations=subgrid.get_substations() if show_substations else list(),
                voltage_levels=subgrid.get_voltage_levels() if show_substations else list(),
                lines=subgrid.get_lines() if show_lines else list(),
                dc_lines=subgrid.get_dc_lines() if show_dc_lines else list(),
                hvdc_lines=subgrid.get_hvdc() if show_hvdc_lines else list(),
                fluid_nodes=subgrid.get_fluid_nodes(),
                fluid_paths=subgrid.get_fluid_paths(),
                external_grids=subgrid.external_grids if show_external_grids else list(),
                static_generators=subgrid.static_generators if show_static_generators else list(),
                loads=subgrid.loads if show_loads else list(),
                batteries=subgrid.batteries if show_batteries else list(),
                generators=subgrid.generators if show_generators else list(),
                prog_func=None,
                text_func=None,
                name='Map diagram',
                use_flow_based_width=False,
                min_branch_width=1,
                max_branch_width=20,
                min_bus_width=1,
                max_bus_width=40,
                arrow_size=1,
                palette=cmap,
                default_bus_voltage=self.main_gui.diagrams_tab.get_default_voltage()
            )

            default_tile_source = self.main_gui.diagrams_tab.tile_sources[0]
            tile_source = self.main_gui.diagrams_tab.tile_name_dict.get(diagram.tile_source, default_tile_source)

            diagram_widget = GridMapWidget(
                gui=self.main_gui,
                tile_src=tile_source,
                start_level=diagram.start_level,
                longitude=diagram.longitude,
                latitude=diagram.latitude,
                name=str(diagram.name),
                diagram=diagram,
            )

            self.main_gui.diagrams_tab.add_diagram_widget_and_diagram(diagram_widget=diagram_widget,
                                                diagram=diagram)
            self.main_gui.diagrams_tab.set_diagrams_list_view()

            self.main_gui.show_info_toast(f"{diagram.name} added")

    def crop_model_to_buses_selection(self):
        """
        Crop model to buses selection
        :return:
        """
        selected_buses, selected_objects = self.get_selected_table_buses()

        if len(selected_buses):
            to_be_deleted: list[dev.Bus] = [bus for bus in self.main_gui.circuit.buses if bus not in selected_buses]
            blocked: list[dev.Bus] = [bus for bus in to_be_deleted if self.main_gui.circuit.get_element_deletion_blockers(bus)]
            if blocked:
                names: str = ', '.join(bus.name for bus in blocked)
                self.main_gui.show_warning_toast(self.tr('Cannot crop buses referenced by protection devices: {names}').format(
                    names=names))
            else:
                ok: bool = yes_no_question(
                    text=self.tr("This will delete all buses and their connected elements that were not selected."
                                 "This cannot be undone and it is dangerous if you don't know"
                                 "what you are doing. \nAre you sure?"),
                    title=self.tr("Crop model to buses selection?"))

                if ok:
                    for bus in to_be_deleted:
                        self.main_gui.circuit.delete_bus(obj=bus, delete_associated=True)

                    self.view_objects_data()  # re-paint the table
                    self.main_gui.show_info_toast(f"{len(to_be_deleted)} buses removed from the model")
                else:
                    pass
        else:
            pass

    def grid_reduction_from_table_selection(self) -> None:
        """
        Crop model to buses selection
        """
        selected_buses, selected_objects = self.get_selected_table_buses()

        if len(selected_buses):
            grid_reduction_dialogue: GridReduceDialogue = GridReduceDialogue(grid=self.main_gui.circuit,
                                                                             session=self.main_gui.session,
                                                                             selected_buses_set=selected_buses)

            try:
                exec_dialog_safely(dialog=grid_reduction_dialogue)
                did_reduce: bool = grid_reduction_dialogue.did_reduce
                reduction_logger: bs.Logger = grid_reduction_dialogue.logger
                reduced_grid: dev.MultiCircuit | None = grid_reduction_dialogue.reduced_grid
            finally:
                delete_dialog_safely(dialog=grid_reduction_dialogue)

            if did_reduce and reduced_grid is not None:

                if not self.main_gui.set_circuit(grid=reduced_grid, create_diagram=True):
                    return
                else:
                    pass

                # update the view
                self.view_objects_data()
                self.update_time_series_scenario_combo_box()
                self.main_gui.update_from_to_list_views()
                self.main_gui.update_date_dependent_combos()

                if reduction_logger.has_logs():
                    logs_dialogue: LogsDialogue = LogsDialogue(name=self.tr("Grid reduction"),
                                                               logger=reduction_logger, parent=self.main_gui)
                    exec_dialog_safely(dialog=logs_dialogue)
                else:
                    pass
            else:
                self.main_gui.show_warning_toast("No reduction done")
                if reduction_logger.has_logs():
                    logs_dialogue: LogsDialogue = LogsDialogue(name=self.tr("Grid reduction"),
                                                               logger=reduction_logger, parent=self.main_gui)
                    exec_dialog_safely(dialog=logs_dialogue)
                else:
                    pass
        else:
            self.main_gui.show_warning_toast("Select some elements first")

    def grid_reduction_from_schematic_selection(self) -> None:
        """
        Call the grid reduction dialogue on the schematic selection
        """

        diagram_widget: SchematicWidget | GridMapWidget | None = self.main_gui.diagrams_tab.get_selected_diagram_widget()
        selected_buses: List[dev.Bus] = list()
        if isinstance(diagram_widget, SchematicWidget):
            self.main_gui.diagrams_tab.remove_dead_graphics_from_all_diagrams()
            selected_buses = [bus for _i, bus, _graphic in diagram_widget.get_selected_buses()]

        elif isinstance(diagram_widget, GridMapWidget):
            self.main_gui.diagrams_tab.remove_dead_graphics_from_all_diagrams()
            selected_buses = [bus for _i, bus, _graphic in diagram_widget.get_selected_buses()]
        else:
            return

        if len(selected_buses):
            selected_buses_set: Set[dev.Bus] = set(selected_buses)

            grid_reduction_dialogue: GridReduceDialogue = GridReduceDialogue(
                grid=self.main_gui.circuit,
                session=self.main_gui.session,
                selected_buses_set=selected_buses_set
            )

            try:
                exec_dialog_safely(dialog=grid_reduction_dialogue)
                did_reduce: bool = grid_reduction_dialogue.did_reduce
                reduction_logger: bs.Logger = grid_reduction_dialogue.logger
                reduced_grid: dev.MultiCircuit | None = grid_reduction_dialogue.reduced_grid
            finally:
                delete_dialog_safely(dialog=grid_reduction_dialogue)

            if did_reduce and reduced_grid is not None:
                if not self.main_gui.set_circuit(grid=reduced_grid, create_diagram=True):
                    return
                else:
                    pass
                self.main_gui.show_info_toast("Done!")

                if reduction_logger.has_logs():
                    logs_dialogue: LogsDialogue = LogsDialogue(name=self.tr("Grid reduction"),
                                                               logger=reduction_logger, parent=self.main_gui)
                    exec_dialog_safely(dialog=logs_dialogue)
                else:
                    pass
            else:
                self.main_gui.show_warning_toast("No reduction done")
                if reduction_logger.has_logs():
                    logs_dialogue: LogsDialogue = LogsDialogue(name=self.tr("Grid reduction"),
                                                               logger=reduction_logger, parent=self.main_gui)
                    exec_dialog_safely(dialog=logs_dialogue)
                else:
                    pass

            return
        else:
            self.main_gui.show_warning_toast("No selected buses :/")
            return

    def _prompt_connected_buses(
        self,
        name: str,
        bus_count: int,
        allow_last_bus_none: bool = False,
    ) -> Tuple[str, List[dev.Bus | None]] | None:
        """
        Prompt the user to pick buses for a newly created connected device.

        :param name: Suggested device name.
        :param bus_count: Number of bus selectors to show.
        :param allow_last_bus_none: Whether the final bus slot may remain empty.
        :return: Tuple of (chosen_name, selected_buses) or ``None`` if cancelled or no buses exist.
        """
        circuit_buses: List[dev.Bus] = self.main_gui.circuit.get_buses()
        if len(circuit_buses) == 0:
            self.main_gui.show_warning_toast(self.tr("There are no buses to connect this device."))
            return None
        else:
            buses_for_dlg: List[ALL_DEV_TYPES] = list(circuit_buses)
            dlg: NewConnectedDeviceDialogue = NewConnectedDeviceDialogue(
                name=name,
                bus_count=bus_count,
                buses=buses_for_dlg,
                parent=self.main_gui,
                allow_last_bus_none=allow_last_bus_none,
            )
            if exec_dialog_safely(dialog=dlg) == QtWidgets.QDialog.DialogCode.Accepted:
                raw_buses: List[ALL_DEV_TYPES | None] = dlg.get_buses()
                narrowed_buses: List[dev.Bus | None] = [
                    bus_item if isinstance(bus_item, dev.Bus) else None
                    for bus_item in raw_buses
                ]
                return dlg.get_name(), narrowed_buses
            else:
                return None

    def _prompt_target_device(
        self,
        devices_by_type: Dict[DeviceType, List[ALL_DEV_TYPES]],
    ) -> EditableDevice | None:
        """
        Prompt the user to pick a target device from a grouped device dictionary.

        :param devices_by_type: Candidate devices grouped by ``DeviceType``.
        :return: Selected device or ``None`` if cancelled.
        """
        dlg: DeviceSelectorDialogue = DeviceSelectorDialogue(
            devices_by_type=devices_by_type,
            allow_none=False,
            parent=self.main_gui,
        )
        if exec_dialog_safely(dialog=dlg) == QtWidgets.QDialog.DialogCode.Accepted:
            return dlg.get_selected_device()
        else:
            return None

    def add_objects(self):
        """
        Add default objects objects
        """
        model = self.main_gui.diagrams_tab.get_current_objects_model_view()
        elm_type: DeviceType | None = self.get_db_object_selected_type()

        if model is not None and elm_type is not None:

            if elm_type == DeviceType.ScenarioDevice:
                scenario: dev.StochasticScenario = dev.StochasticScenario(
                    name=f'{elm_type.value} {self.main_gui.circuit.get_scenarios_number() + 1}',
                    probability=0.0,
                )
                self.main_gui.circuit.add_scenario(scenario=scenario)

            elif elm_type == DeviceType.LoadDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.loads) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    load_obj: dev.Load = dev.Load(name=prompt_res[0])
                    load_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=load_obj)
                else:
                    pass

            elif elm_type == DeviceType.StaticGeneratorDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.static_generators) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    sgen_obj: dev.StaticGenerator = dev.StaticGenerator(name=prompt_res[0])
                    sgen_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=sgen_obj)
                else:
                    pass

            elif elm_type == DeviceType.GeneratorDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.generators) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    gen_obj: dev.Generator = dev.Generator(name=prompt_res[0])
                    gen_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=gen_obj)
                else:
                    pass

            elif elm_type == DeviceType.BatteryDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.batteries) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    batt_obj: dev.Battery = dev.Battery(name=prompt_res[0])
                    batt_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=batt_obj)
                else:
                    pass

            elif elm_type == DeviceType.ShuntDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.shunts) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    shunt_obj: dev.Shunt = dev.Shunt(name=prompt_res[0])
                    shunt_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=shunt_obj)
                else:
                    pass

            elif elm_type == DeviceType.ExternalGridDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.external_grids) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    ext_obj: dev.ExternalGrid = dev.ExternalGrid(name=prompt_res[0])
                    ext_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=ext_obj)
                else:
                    pass

            elif elm_type == DeviceType.CurrentInjectionDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.current_injections) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    ci_obj: dev.CurrentInjection = dev.CurrentInjection(name=prompt_res[0])
                    ci_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=ci_obj)
                else:
                    pass

            elif elm_type == DeviceType.ControllableShuntDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.controllable_shunts) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    csh_obj: dev.ControllableShunt = dev.ControllableShunt(name=prompt_res[0])
                    csh_obj.bus = prompt_res[1][0]
                    self.main_gui.circuit.add_element(obj=csh_obj)
                else:
                    pass

            elif elm_type == DeviceType.LineDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.lines) + 1}',
                    bus_count=2,
                )
                if prompt_res is not None and prompt_res[1][0] is not None and prompt_res[1][1] is not None:
                    self.main_gui.circuit.add_element(
                        obj=dev.Line(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    )
                else:
                    pass

            elif elm_type == DeviceType.DCLineDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.dc_lines) + 1}',
                    bus_count=2,
                )
                if prompt_res is not None and prompt_res[1][0] is not None and prompt_res[1][1] is not None:
                    self.main_gui.circuit.add_element(
                        obj=dev.DcLine(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    )
                else:
                    pass

            elif elm_type == DeviceType.Transformer2WDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.transformers2w) + 1}',
                    bus_count=2,
                )
                if prompt_res is not None and prompt_res[1][0] is not None and prompt_res[1][1] is not None:
                    self.main_gui.circuit.add_element(
                        obj=dev.Transformer2W(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    )
                else:
                    pass

            elif elm_type == DeviceType.Transformer3WDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.transformers3w) + 1}',
                    bus_count=3,
                )
                if (
                    prompt_res is not None
                    and prompt_res[1][0] is not None
                    and prompt_res[1][1] is not None
                    and prompt_res[1][2] is not None
                ):
                    self.main_gui.circuit.add_element(
                        obj=dev.Transformer3W(
                            name=prompt_res[0],
                            bus1=prompt_res[1][0],
                            bus2=prompt_res[1][1],
                            bus3=prompt_res[1][2],
                        )
                    )
                else:
                    pass

            elif elm_type == DeviceType.TransformerNwDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.transformers_nw) + 1}',
                    bus_count=3,
                )
                if (
                    prompt_res is not None
                    and prompt_res[1][0] is not None
                    and prompt_res[1][1] is not None
                    and prompt_res[1][2] is not None
                ):
                    nw_buses: List[dev.Bus] = [b for b in prompt_res[1] if b is not None]
                    self.main_gui.circuit.add_element(
                        obj=dev.TransformerNW(
                            name=prompt_res[0],
                            winding_count=len(nw_buses),
                            buses=nw_buses,
                        )
                    )
                else:
                    pass

            elif elm_type == DeviceType.HVDCLineDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.hvdc_lines) + 1}',
                    bus_count=2,
                )
                if prompt_res is not None and prompt_res[1][0] is not None and prompt_res[1][1] is not None:
                    self.main_gui.circuit.add_element(
                        obj=dev.HvdcLine(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    )
                else:
                    pass

            elif elm_type in (DeviceType.VscDevice, DeviceType.LccDevice):
                converter_count: int = (
                    len(self.main_gui.circuit.vsc_devices)
                    if elm_type == DeviceType.VscDevice
                    else len(self.main_gui.circuit.lcc_devices)
                )
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {converter_count + 1}',
                    bus_count=3,
                    allow_last_bus_none=True,
                )
                if prompt_res is not None and prompt_res[1][0] is not None and prompt_res[1][1] is not None:
                    bus_from: dev.Bus = prompt_res[1][0]
                    bus_to: dev.Bus = prompt_res[1][1]
                    bus_dc_n: dev.Bus | None = prompt_res[1][2]
                    has_ac_dc_pair: bool = bus_from.is_dc != bus_to.is_dc
                    has_valid_dc_negative_bus: bool = True if bus_dc_n is None else bus_dc_n.is_dc
                    if has_ac_dc_pair and has_valid_dc_negative_bus:
                        if elm_type == DeviceType.LccDevice:
                            conv_obj: dev.VSC | dev.LCC = dev.LCC(
                                name=prompt_res[0], bus_from=bus_from, bus_to=bus_to, bus_dc_n=bus_dc_n
                            )
                        else:
                            conv_obj = dev.VSC(
                                name=prompt_res[0], bus_from=bus_from, bus_to=bus_to, bus_dc_n=bus_dc_n
                            )
                        self.main_gui.circuit.add_element(obj=conv_obj)
                    else:
                        self.main_gui.show_warning_toast(
                            self.tr("Converters need one AC bus, one DC bus, and an optional DC bus.")
                        )
                else:
                    pass

            elif elm_type in (DeviceType.UpfcDevice, DeviceType.TcscDevice, DeviceType.SsscDevice, DeviceType.IpfcDevice):
                raw_existing_facts = self.main_gui.circuit.get_elements_by_type(elm_type)
                facts_count: int = len(raw_existing_facts) if isinstance(raw_existing_facts, list) else 0
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {facts_count + 1}',
                    bus_count=2,
                )
                if prompt_res is not None and prompt_res[1][0] is not None and prompt_res[1][1] is not None:
                    if elm_type == DeviceType.UpfcDevice:
                        obj_br: dev.UPFC | dev.TCSC | dev.SSSC | dev.IPFC = dev.UPFC(
                            name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1]
                        )
                    elif elm_type == DeviceType.TcscDevice:
                        obj_br = dev.TCSC(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    elif elm_type == DeviceType.SsscDevice:
                        obj_br = dev.SSSC(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    else:
                        obj_br = dev.IPFC(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    self.main_gui.circuit.add_element(obj=obj_br)
                else:
                    pass

            elif elm_type == DeviceType.StatcomDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.statcoms) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    obj_st: dev.STATCOM = dev.STATCOM(name=prompt_res[0], bus=prompt_res[1][0])
                    self.main_gui.circuit.add_statcom(bus=prompt_res[1][0], api_obj=obj_st)
                else:
                    pass

            elif elm_type == DeviceType.SvcDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.svcs) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    obj_svc: dev.SVC = dev.SVC(name=prompt_res[0], bus=prompt_res[1][0])
                    self.main_gui.circuit.add_svc(bus=prompt_res[1][0], api_obj=obj_svc)
                else:
                    pass

            elif elm_type == DeviceType.SynchronousCompensatorDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.synchronous_compensators) + 1}',
                    bus_count=1,
                )
                if prompt_res is not None and prompt_res[1][0] is not None:
                    obj_sc: dev.SynchronousCompensator = dev.SynchronousCompensator(
                        name=prompt_res[0], bus=prompt_res[1][0]
                    )
                    self.main_gui.circuit.add_synchronous_compensator(bus=prompt_res[1][0], api_obj=obj_sc)
                else:
                    pass

            elif elm_type == DeviceType.SeriesReactanceDevice:
                prompt_res = self._prompt_connected_buses(
                    name=f'{elm_type.value} {len(self.main_gui.circuit.series_reactances) + 1}',
                    bus_count=2,
                )
                if prompt_res is not None and prompt_res[1][0] is not None and prompt_res[1][1] is not None:
                    self.main_gui.circuit.add_element(
                        obj=dev.SeriesReactance(name=prompt_res[0], bus_from=prompt_res[1][0], bus_to=prompt_res[1][1])
                    )
                else:
                    pass

            elif elm_type == DeviceType.SubstationDevice:
                self.main_gui.circuit.add_substation(dev.Substation(name=f'SE {self.main_gui.circuit.get_substation_number() + 1}'))
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.VoltageLevelDevice:
                self.main_gui.circuit.add_voltage_level(dev.VoltageLevel(
                    name=f'VL {self.main_gui.circuit.get_voltage_levels_number() + 1}')
                )
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.BusBarDevice:
                self.main_gui.circuit.add_bus_bar(dev.BusBar(name=f'BB {self.main_gui.circuit.get_bus_bars_number() + 1}'))
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.ZoneDevice:
                self.main_gui.circuit.add_zone(dev.Zone(name=f'Zone {self.main_gui.circuit.get_zone_number() + 1}'))
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.BiddingZoneDevice:
                self.main_gui.circuit.add_bidding_zone(dev.BiddingZone(
                    name=f'Bidding zone {self.main_gui.circuit.get_bidding_zone_number() + 1}')
                )
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.AreaDevice:
                self.main_gui.circuit.add_area(dev.Area(name=f'Area {self.main_gui.circuit.get_area_number() + 1}'))
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.CountryDevice:
                self.main_gui.circuit.add_country(dev.Country(name=f'Country {self.main_gui.circuit.get_country_number() + 1}'))
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.CommunityDevice:
                self.main_gui.circuit.add_community(dev.Community(
                    name=f'Community {self.main_gui.circuit.get_communities_number() + 1}')
                )
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.RegionDevice:
                self.main_gui.circuit.add_region(dev.Region(name=f'Region {self.main_gui.circuit.get_regions_number() + 1}'))
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.MunicipalityDevice:
                self.main_gui.circuit.add_municipality(dev.Municipality(
                    name=f'Municipalities {self.main_gui.circuit.get_municipalities_number() + 1}')
                )
                self.main_gui.update_from_to_list_views()

            elif elm_type == DeviceType.BusDevice:
                self.main_gui.circuit.add_bus(dev.Bus(name=f'Bus {self.main_gui.circuit.get_bus_number() + 1}'))

            elif elm_type == DeviceType.ContingencyDevice:
                cont_devices_by_type: Dict[DeviceType, List[ALL_DEV_TYPES]] = dict()
                cont_supported_types: Tuple[DeviceType, ...] = (
                    DeviceType.DCLineDevice,
                    DeviceType.LineDevice,
                    DeviceType.HVDCLineDevice,
                    DeviceType.Transformer2WDevice,
                    DeviceType.WindingDevice,
                    DeviceType.SeriesReactanceDevice,
                    DeviceType.UpfcDevice,
                    DeviceType.GeneratorDevice,
                    DeviceType.BatteryDevice,
                    DeviceType.StaticGeneratorDevice,
                )
                cont_device_count: int = 0

                for target_device_type in cont_supported_types:
                    raw_target = self.main_gui.circuit.get_elements_by_type(device_type=target_device_type)
                    target_devices: List[ALL_DEV_TYPES] = list(raw_target) if isinstance(raw_target, list) else list()
                    cont_devices_by_type[target_device_type] = target_devices
                    cont_device_count = cont_device_count + len(target_devices)

                if cont_device_count > 0:
                    selected_cont_device: EditableDevice | None = self._prompt_target_device(
                        devices_by_type=cont_devices_by_type
                    )
                    if isinstance(selected_cont_device, EditableDevice):
                        if len(self.main_gui.circuit.contingency_groups) > 0:
                            contingency_group: dev.ContingencyGroup = self.main_gui.circuit.contingency_groups[0]
                        else:
                            contingency_group = dev.ContingencyGroup(
                                name=f"Contingency group {self.main_gui.circuit.get_contingency_groups_number() + 1}",
                                category="single",
                            )
                            self.main_gui.circuit.add_contingency_group(contingency_group)

                        contingency: dev.Contingency = dev.Contingency(
                            device=selected_cont_device,
                            code=selected_cont_device.code,
                            name=f"Contingency {selected_cont_device.name}",
                            value=0,
                            group=contingency_group,
                        )
                        self.main_gui.circuit.add_contingency(contingency)
                    else:
                        pass
                else:
                    self.main_gui.show_warning_toast(self.tr("There are no supported devices to target."))

            elif elm_type == DeviceType.ContingencyGroupDevice:
                cont_group = dev.ContingencyGroup(
                    name=f"Contingency group {self.main_gui.circuit.get_contingency_groups_number() + 1}"
                )
                self.main_gui.circuit.add_contingency_group(cont_group)

            elif elm_type == DeviceType.RemedialActionGroupDevice:
                ra_group = dev.RemedialActionGroup(
                    name=f"Remedial actions group {self.main_gui.circuit.get_remedial_action_groups_number() + 1}"
                )
                self.main_gui.circuit.add_remedial_action_group(ra_group)

            elif elm_type == DeviceType.RemedialActionDevice:
                ra_devices_by_type: Dict[DeviceType, List[ALL_DEV_TYPES]] = dict()
                ra_supported_types: Tuple[DeviceType, ...] = (
                    DeviceType.DCLineDevice,
                    DeviceType.LineDevice,
                    DeviceType.HVDCLineDevice,
                    DeviceType.Transformer2WDevice,
                    DeviceType.WindingDevice,
                    DeviceType.SeriesReactanceDevice,
                    DeviceType.UpfcDevice,
                    DeviceType.GeneratorDevice,
                    DeviceType.BatteryDevice,
                    DeviceType.StaticGeneratorDevice,
                )
                ra_device_count: int = 0

                for target_device_type in ra_supported_types:
                    raw_target = self.main_gui.circuit.get_elements_by_type(device_type=target_device_type)
                    target_devices = list(raw_target) if isinstance(raw_target, list) else list()
                    ra_devices_by_type[target_device_type] = target_devices
                    ra_device_count = ra_device_count + len(target_devices)

                if ra_device_count > 0:
                    selected_ra_device: EditableDevice | None = self._prompt_target_device(
                        devices_by_type=ra_devices_by_type
                    )
                    if isinstance(selected_ra_device, EditableDevice):
                        if len(self.main_gui.circuit.remedial_action_groups) > 0:
                            remedial_action_group: dev.RemedialActionGroup = self.main_gui.circuit.remedial_action_groups[0]
                        else:
                            remedial_action_group = dev.RemedialActionGroup(
                                name=(
                                    f"Remedial actions group "
                                    f"{self.main_gui.circuit.get_remedial_action_groups_number() + 1}"
                                ),
                                category="single",
                            )
                            self.main_gui.circuit.add_remedial_action_group(remedial_action_group)

                        remedial_action: dev.RemedialAction = dev.RemedialAction(
                            device=selected_ra_device,
                            code=selected_ra_device.code,
                            name=f"RA {selected_ra_device.name}",
                            value=0,
                            group=remedial_action_group,
                        )
                        self.main_gui.circuit.add_remedial_action(remedial_action)
                    else:
                        pass
                else:
                    self.main_gui.show_warning_toast(self.tr("There are no supported devices to target."))

            elif elm_type == DeviceType.InvestmentsGroupDevice:
                inv_group = dev.InvestmentsGroup(name=f"Investments group {len(self.main_gui.circuit.investments_groups) + 1}")
                self.main_gui.circuit.add_investments_group(inv_group)

            elif elm_type == DeviceType.InvestmentDevice:
                inv_devices_by_type: Dict[DeviceType, List[ALL_DEV_TYPES]] = dict()
                all_devices_by_type = self.main_gui.circuit.get_all_elements_dict_by_type(string_keys=False)
                excluded_device_types: Set[DeviceType] = set((
                    DeviceType.ContingencyDevice,
                    DeviceType.ContingencyGroupDevice,
                    DeviceType.InvestmentDevice,
                    DeviceType.InvestmentsGroupDevice,
                    DeviceType.ShortCircuitEvent,
                    DeviceType.RemedialActionDevice,
                    DeviceType.RemedialActionGroupDevice,
                ))
                inv_device_count: int = 0

                for target_device_type, target_devices_dict in all_devices_by_type.items():
                    if not isinstance(target_device_type, DeviceType) or target_device_type in excluded_device_types:
                        pass
                    else:
                        target_devices = [
                            item for item in target_devices_dict.values() if isinstance(item, ALL_DEV_TYPES)
                        ]
                        inv_devices_by_type[target_device_type] = target_devices
                        inv_device_count = inv_device_count + len(target_devices)

                if inv_device_count > 0:
                    selected_inv_device: EditableDevice | None = self._prompt_target_device(
                        devices_by_type=inv_devices_by_type
                    )
                    if isinstance(selected_inv_device, EditableDevice):
                        if len(self.main_gui.circuit.investments_groups) > 0:
                            investment_group: dev.InvestmentsGroup = self.main_gui.circuit.investments_groups[0]
                        else:
                            investment_group = dev.InvestmentsGroup(
                                name=f"Investments group {len(self.main_gui.circuit.investments_groups) + 1}",
                                category="single",
                            )
                            self.main_gui.circuit.add_investments_group(investment_group)

                        investment: dev.Investment = dev.Investment(
                            device=selected_inv_device,
                            code=selected_inv_device.code,
                            name=f"{selected_inv_device.type_name}: {selected_inv_device.name}",
                            CAPEX=0.0,
                            group=investment_group,
                        )
                        self.main_gui.circuit.add_investment(investment)
                    else:
                        pass
                else:
                    self.main_gui.show_warning_toast(self.tr("There are no devices to target."))

            elif elm_type == DeviceType.ProtectionCoordinationPairDevice:
                self.main_gui.circuit.add_element(dev.ProtectionCoordinationPair())

            elif elm_type == DeviceType.ProtectionSequenceCaseDevice:
                self.main_gui.circuit.add_element(dev.ProtectionSequenceCase())

            elif elm_type == DeviceType.ProtectionDeviceGroupDevice:
                self.main_gui.circuit.add_element(dev.ProtectionDeviceGroup())

            elif elm_type == DeviceType.ProtectionGroupMemberDevice:
                self.main_gui.circuit.add_element(dev.ProtectionGroupMember())

            elif elm_type in (DeviceType.OvercurrentRelayDevice, DeviceType.FuseDevice, DeviceType.RecloserDevice):
                # Select a concrete monitored branch so the relay can be evaluated immediately.
                relay_types: Tuple[DeviceType, ...] = (DeviceType.LineDevice, DeviceType.Transformer2WDevice,
                                                        DeviceType.WindingDevice, DeviceType.SwitchDevice,
                                                        DeviceType.SeriesReactanceDevice)
                relay_targets: Dict[DeviceType, List[ALL_DEV_TYPES]] = dict()
                for relay_type in relay_types:
                    relay_targets[relay_type] = list(self.main_gui.circuit.get_elements_by_type(device_type=relay_type))
                if any(relay_targets.values()):
                    relay_dialogue: DeviceSelectorDialogue = DeviceSelectorDialogue(devices_by_type=relay_targets,
                                                                                    allow_none=False, parent=self.main_gui)
                    if exec_dialog_safely(dialog=relay_dialogue) == QtWidgets.QDialog.DialogCode.Accepted:
                        relay_branch: EditableDevice | None = relay_dialogue.get_selected_device()
                        if isinstance(relay_branch, BranchParent):
                            if elm_type == DeviceType.FuseDevice:
                                self.main_gui.circuit.add_element(dev.FuseDevice(device=relay_branch,
                                                                        name=f'{relay_branch.name} fuse'))
                            elif elm_type == DeviceType.RecloserDevice:
                                self.main_gui.circuit.add_element(dev.RecloserDevice(device=relay_branch,
                                                                            name=f'{relay_branch.name} recloser'))
                            else:
                                self.main_gui.circuit.add_element(dev.OvercurrentRelayDevice(device=relay_branch,
                                                                                   name=f'{relay_branch.name} relay'))
                        else:
                            pass
                    else:
                        pass
                else:
                    self.main_gui.show_warning_toast(self.tr("There are no branches to monitor."))

            elif elm_type == DeviceType.ShortCircuitEvent:
                sc_buses: List[dev.Bus] = self.main_gui.circuit.get_buses()
                if len(sc_buses) > 0:
                    buses_for_sc: List[ALL_DEV_TYPES] = list(sc_buses)
                    selected_sc_device: EditableDevice | None = self._prompt_target_device(
                        devices_by_type={DeviceType.BusDevice: buses_for_sc}
                    )
                    if isinstance(selected_sc_device, dev.Bus):
                        short_circuit_event: dev.ShortCircuitEvent = dev.ShortCircuitEvent(
                            name=f"{selected_sc_device.name} fault",
                            device=selected_sc_device,
                        )
                        self.main_gui.circuit.add_short_circuit_event(short_circuit_event)
                    else:
                        pass
                else:
                    self.main_gui.show_warning_toast(self.tr("There are no buses to connect this device."))

            elif elm_type == DeviceType.BranchGroupDevice:
                group = dev.BranchGroup(name=f"Branch group {self.main_gui.circuit.get_branch_groups_number() + 1}")
                self.main_gui.circuit.add_branch_group(group)

            elif elm_type == DeviceType.TechnologyGroup:
                tech_group = dev.TechnologyGroup(name=f"Technology Group {len(self.main_gui.circuit.technology_groups) + 1}")
                self.main_gui.circuit.add_technology_group(tech_group)

            elif elm_type == DeviceType.Technology:
                tech = dev.Technology(name=f"Technology {len(self.main_gui.circuit.technologies) + 1}")
                self.main_gui.circuit.add_technology(tech)

            elif elm_type == DeviceType.AncillaryServiceDevice:
                service = dev.AncillaryService(name=f"Ancillary service {self.main_gui.circuit.get_ancillary_service_number() + 1}")
                self.main_gui.circuit.add_ancillary_service(service)

            elif elm_type == DeviceType.AncillaryServiceOfferDevice:
                offer = dev.AncillaryServiceOffer(
                    name=f"Ancillary service offer {self.main_gui.circuit.get_ancillary_service_offer_number() + 1}"
                )
                self.main_gui.circuit.add_ancillary_service_offer(offer)

            elif elm_type == DeviceType.OverheadLineTypeDevice:

                ohl_obj = dev.OverheadLineType()
                ohl_obj.frequency = self.main_gui.circuit.fBase
                ohl_obj.name = f'Tower {len(self.main_gui.circuit.overhead_line_types) + 1}'
                self.main_gui.circuit.add_overhead_line(ohl_obj)

            elif elm_type == DeviceType.UnderGroundLineDevice:

                name = f'Cable System {len(self.main_gui.circuit.underground_cable_types) + 1}'
                self.main_gui.circuit.add_underground_line(dev.UndergroundLineType(name=name))

            elif elm_type == DeviceType.UndergroundCableTypeDevice:

                name = f'Cable {len(self.main_gui.circuit.underground_cable_constructions) + 1}'
                self.main_gui.circuit.add_underground_cable(dev.UndergroundCableType(name=name))

            elif elm_type == DeviceType.SequenceLineDevice:

                name = f'Sequence line {len(self.main_gui.circuit.sequence_line_types) + 1}'
                self.main_gui.circuit.add_sequence_line(dev.SequenceLineType(name=name))

            elif elm_type == DeviceType.HarmonicSpectrumDevice:
                name = f'Harmonic spectrum {len(self.main_gui.circuit.harmonic_spectra) + 1}'
                self.main_gui.circuit.add_element(dev.HarmonicSpectrum(name=name))

            elif elm_type == DeviceType.WireDevice:

                name = f'Wire {len(self.main_gui.circuit.wire_types) + 1}'
                self.main_gui.circuit.add_wire(dev.Wire(name=name))

            elif elm_type == DeviceType.TransformerTypeDevice:

                name = f'Transformer type {len(self.main_gui.circuit.transformer_types) + 1}'
                self.main_gui.circuit.add_transformer_type(
                    dev.TransformerType(
                        hv_nominal_voltage=10,
                        lv_nominal_voltage=0.4,
                        nominal_power=2,
                        copper_losses=0.8,
                        iron_losses=0.1,
                        no_load_current=0.1,
                        short_circuit_voltage=0.1,
                        gr_hv1=0.5,
                        gx_hv1=0.5,
                        name=name,
                    )
                )

            elif elm_type == DeviceType.FuelDevice:

                name = f'Fuel {len(self.main_gui.circuit.fuels) + 1}'
                self.main_gui.circuit.add_fuel(dev.Fuel(name=name))

            elif elm_type == DeviceType.EmissionGasDevice:

                name = f'Gas {len(self.main_gui.circuit.emission_gases) + 1}'
                self.main_gui.circuit.add_emission_gas(dev.EmissionGas(name=name))

            elif elm_type == DeviceType.Owner:

                name = f'Owner {len(self.main_gui.circuit.owners) + 1}'
                self.main_gui.circuit.add_owner(dev.Owner(name=name))

            elif elm_type == DeviceType.ModellingAuthority:

                name = f'Modelling authority {self.main_gui.circuit.get_modelling_authorities_number()}'
                self.main_gui.circuit.add_modelling_authority(dev.ModellingAuthority(name=name))

            elif elm_type == DeviceType.FacilityDevice:

                name = f'Facility {self.main_gui.circuit.get_facility_number()}'
                self.main_gui.circuit.add_facility(dev.Facility(name=name))

            elif elm_type == DeviceType.MarketUnitDevice:

                name = f'Market unit {self.main_gui.circuit.get_market_unit_number()}'
                self.main_gui.circuit.add_market_unit(dev.MarketUnit(name=name))

            elif elm_type == DeviceType.MarketUnitsGroupDevice:

                name = f'Market unit group{self.main_gui.circuit.get_market_unit_group_number()}'
                self.main_gui.circuit.add_market_unit_group(dev.MarketUnitsGroup(name=name))

            elif elm_type == DeviceType.ManufacturerNativeModelDevice:

                # A provider is valid only after its binary completed isolated
                # inspection, so this database action never creates an empty row.
                importer_dialog: QtWidgets.QDialog = ManufacturerNativeImporterDialog(
                    assets=self.main_gui.circuit,
                    parent=self.main_gui,
                )
                exec_dialog_safely(dialog=importer_dialog)

            elif elm_type == DeviceType.EmtModelTemplateDevice:

                name = f'EMT template {len(self.main_gui.circuit.emt_models)}'
                self.main_gui.circuit.add_emt_model(dev.EmtModelTemplate(name=name))

            elif elm_type == DeviceType.RmsModelTemplateDevice:

                name = f'RMS event {len(self.main_gui.circuit.rms_events)}'
                self.main_gui.circuit.add_rms_model(dev.RmsModelTemplate(name=name))

            elif elm_type == DeviceType.FmuTemplateDevice:

                name = f'FMU template {len(self.main_gui.circuit.fmu_templates) + 1}'
                self.main_gui.circuit.add_fmu_template(dev.FmuTemplate(name=name))

            elif elm_type == DeviceType.RmsEventDevice:

                name = f'RMS event {len(self.main_gui.circuit.rms_events)}'
                self.main_gui.circuit.add_rms_event(dev.RmsEvent(name=name))

            elif elm_type == DeviceType.RmsEventsGroupDevice:

                name = f'RMS event group {len(self.main_gui.circuit.rms_events_groups)}'
                self.main_gui.circuit.add_rms_events_group(dev.RmsEventsGroup(name=name))

            elif elm_type == DeviceType.EmtEventDevice:

                name = f'EMT event {len(self.main_gui.circuit.emt_events)}'
                self.main_gui.circuit.add_emt_event(dev.EmtEvent(name=name))

            elif elm_type == DeviceType.EmtEventsGroupDevice:

                name = f'EMT event group {len(self.main_gui.circuit.emt_events_groups)}'
                self.main_gui.circuit.add_emt_events_group(dev.EmtEventsGroup(name=name))

            elif elm_type == DeviceType.ControlPc:

                name = f'Control PC {len(self.main_gui.circuit.control_pcs)}'
                self.main_gui.circuit.add_control_pc(dev.ControlPc(name=name))

            else:
                info_msg(self.tr("This object does not support table-like addition.\nUse the schematic instead."))
                return

            # update the view
            self.view_objects_data()
            if elm_type in (DeviceType.OvercurrentRelayDevice, DeviceType.FuseDevice, DeviceType.RecloserDevice):
                self.refresh_schematic_protection()
            else:
                pass
            self.update_time_series_scenario_combo_box()

    def colour_branches_like_group(self):
        """
        Colour the branches like the branch group
        """
        model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

        if model is not None:

            if len(self.ui.dataStructuresTreeView.selectedIndexes()) > 0:

                rows = np.unique([sel.row() for sel in self.ui.dataStructureTableView.selectedIndexes()])

                for i in rows:

                    elm: ALL_DEV_TYPES | None = model.get_object_at_proxy_row(proxy_row=int(i))

                    if isinstance(elm, dev.BranchGroup):

                        for br in self.main_gui.circuit.get_branches_iter(add_vsc=True,
                                                                 add_hvdc=True,
                                                                 add_switch=True):
                            if br.group == elm:
                                br.color = elm.color
                    else:
                        pass

                self.main_gui.show_info_toast("Done!")
            else:
                self.main_gui.show_warning_toast("Nothing selected :/")

    def launch_device_editor(self, elm: EditableDevice) -> None:
        """
        Open the best available editor for one editable device.

        :param elm: Device to edit.
        :return: None.
        """
        # Route the device through the same specialized editors used by database-row editing.
        if isinstance(elm, dev.HarmonicSpectrum):
            spectrum_editor: HarmonicSpectrumEditor = HarmonicSpectrumEditor(spectrum=elm, parent=self.main_gui)
            if exec_dialog_safely(dialog=spectrum_editor):
                self.view_objects_data()
            else:
                pass
        elif isinstance(elm, dev.OverheadLineType):
            tower_builder_window: TowerBuilderGUI = TowerBuilderGUI(
                tower=elm,
                wires_catalogue=self.main_gui.circuit.wire_types
            )
            tower_builder_window.setModal(True)
            tower_builder_window.resize(int(1.81 * 700.0), 700)
            exec_dialog_safely(dialog=tower_builder_window)

        elif isinstance(elm, dev.UndergroundLineType):
            cable_builder_window: UndergroundCableBuilderGUI = UndergroundCableBuilderGUI(
                system=elm,
                cables_catalogue=self.main_gui.circuit.underground_cable_constructions,
                parent=self.main_gui,
            )
            cable_builder_window.setModal(True)
            cable_builder_window.resize(int(1.81 * 700.0), 700)
            exec_dialog_safely(dialog=cable_builder_window)

        elif isinstance(elm, dev.RmsModelTemplate):
            self.main_gui.open_dynamic_editor(api_object=elm, circuit=self.main_gui.circuit,
                                     preferred_mode=DynamicSimulationMode.RMS)

        elif isinstance(elm, dev.EmtModelTemplate):
            self.main_gui.open_dynamic_editor(api_object=elm, circuit=self.main_gui.circuit,
                                     preferred_mode=DynamicSimulationMode.EMT)

        elif isinstance(elm, dev.ManufacturerNativeModel):
            native_dialog: QtWidgets.QDialog = ManufacturerNativeImporterDialog(
                assets=self.main_gui.circuit,
                provider=elm,
                parent=self.main_gui,
            )
            if exec_dialog_safely(dialog=native_dialog):
                self.view_objects_data()
            else:
                pass

        elif isinstance(elm, dev.FmuTemplate):
            dlg: QtWidgets.QDialog = FmuTemplateEditorDialog(
                circuit=self.main_gui.circuit,
                template=elm,
                project_directory=self.main_gui.project_directory,
                parent=self.main_gui,
            )
            if exec_dialog_safely(dialog=dlg):
                self.view_objects_data()
            else:
                pass

        elif isinstance(elm, ALL_DEV_TYPES):
            dlg: QtWidgets.QDialog = build_device_editor_dialog(api_object=elm, circuit=self.main_gui.circuit, main_gui=self.main_gui)
            exec_dialog_safely(dialog=dlg)
            if elm.device_type in (DeviceType.OvercurrentRelayDevice, DeviceType.FuseDevice, DeviceType.RecloserDevice):
                self.refresh_schematic_protection()
            else:
                pass
        else:
            pass

    def launch_object_editor(self) -> None:
        """
        Edit catalogue element
        """
        model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

        if model is not None:

            if len(self.ui.dataStructuresTreeView.selectedIndexes()) > 0:

                elm_type: DeviceType | None = self.get_db_object_selected_type()

                # get the selected index
                idx_proxy: int = self.ui.dataStructureTableView.currentIndex().row()

                if idx_proxy > -1 and elm_type is not None:

                    # get the object from the table itself
                    elm: ALL_DEV_TYPES | None = model.get_object_at_proxy_row(proxy_row=idx_proxy)

                    if elm is None:
                        info_msg(self.tr('Choose an element from the table'))
                    elif isinstance(elm, EditableDevice):
                        self.launch_device_editor(elm=elm)

                    else:

                        warning_msg(self.tr('No editor available.\n'
                                            'The values can be changed from the table or '
                                            'via context menus in the graphical interface.'),
                                    self.tr('Edit'))
                else:
                    info_msg(self.tr('Choose an element from the table'))
            else:
                info_msg(self.tr('Choose an element from the table'))
        else:
            info_msg(self.tr('Select a catalogue element and then a catalogue object'))

    def set_value_to_column(self):
        """
        Set the value to all the column
        :return: Nothing
        """
        idx = self.ui.dataStructureTableView.currentIndex()
        mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
        col = idx.column()
        if mdl is not None:
            if col > -1:
                mdl.copy_to_column(idx)
                # update the view
                self.view_objects_data()
            else:
                info_msg(self.tr('Select some element to serve as source to copy'), self.tr('Set value to column'))
        else:
            pass

    def set_db_table_index_width(self) -> None:
        """
        Set the database object table index column width.

        :return: None.
        """
        vertical_header: QtWidgets.QHeaderView = self.ui.dataStructureTableView.verticalHeader()
        current_width: int = max(vertical_header.width(), 80)
        width: int
        accepted: bool
        width, accepted = QtWidgets.QInputDialog.getInt(
            self.main_gui,
            self.tr("Index column width"),
            self.tr("Width in pixels"),
            current_width,
            40,
            2000,
            10,
        )

        if accepted:
            if self.db_table_index_resizer is not None:
                self.db_table_index_resizer.set_header_width(width=width)
            else:
                vertical_header.setMinimumWidth(40)
                vertical_header.setMaximumWidth(2000)
                vertical_header.setFixedWidth(width)
                self.ui.dataStructureTableView.updateGeometries()
        else:
            pass

    def show_db_table_index_context_menu(self, pos: QtCore.QPoint) -> None:
        """
        Show the database table index-column context menu.

        :param pos: Relative click position.
        :return: None.
        """
        context_menu: QtWidgets.QMenu = QtWidgets.QMenu(parent=self.ui.dataStructureTableView)

        gf.add_menu_entry(menu=context_menu,
                          text=self.tr("Set index width"),
                          icon_path=":/Icons/icons/grid_icon.png",
                          function_ptr=self.set_db_table_index_width)

        context_menu.exec(self.ui.dataStructureTableView.verticalHeader().mapToGlobal(pos))

    def on_data_structure_table_clicked(self, proxy_index: QtCore.QModelIndex) -> None:
        """
        Handle clicks on the data structure table.
        Open the hosted device editor when the click is accompanied by the Ctrl modifier.

        :param proxy_index: Clicked index in the visible table model.
        :return: None.
        """
        if bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.KeyboardModifier.ControlModifier):
            self.open_hosted_device_editor_at_proxy_index(proxy_index=proxy_index)
        else:
            pass

    def open_hosted_device_editor_at_proxy_index(self, proxy_index: QtCore.QModelIndex) -> bool:
        """
        Open the editor for the device stored in one object-table cell.

        :param proxy_index: Clicked index in the visible table model.
        :return: ``True`` when a hosted device editor was opened.
        """
        if proxy_index.isValid():
            proxy_model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

            if proxy_model is not None:
                source_model: QtCore.QAbstractItemModel | None = proxy_model.sourceModel()

                if isinstance(source_model, ObjectsModel):
                    # The table can be sorted or filtered, so raw values must be read from the source index.
                    source_index: QtCore.QModelIndex = proxy_model.mapToSource(proxy_index)
                    hosted_device: EditableDevice | None = source_model.get_hosted_device_at_index(index=source_index)

                    if hosted_device is not None:
                        self.launch_device_editor(elm=hosted_device)
                        return True
                    else:
                        return False
                else:
                    return False
            else:
                return False
        else:
            return False

    def highlight_selection_buses(self):
        """
        Highlight and select the buses of the selected objects
        """

        model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

        if model is not None:

            sel_idx = self.ui.dataStructureTableView.selectedIndexes()
            objects = model.get_objects_in_display_order()

            if len(objects) > 0:

                if len(sel_idx) > 0:

                    unique = set()
                    for idx in sel_idx:
                        unique.add(idx.row())
                    sel_obj = model.get_objects_at_proxy_rows(proxy_rows=sorted(unique))

                    elm = objects[0]

                    self.main_gui.diagrams_tab.clear_big_bus_markers()
                    color = QtGui.QColor(55, 200, 171, 180)

                    if elm.device_type == DeviceType.BusDevice:
                        bus_list: List[dev.Bus] = [item for item in sel_obj if isinstance(item, dev.Bus)]
                        self.main_gui.diagrams_tab.set_big_bus_marker(buses=bus_list, color=color)

                    elif elm.device_type in [DeviceType.BranchDevice,
                                             DeviceType.LineDevice,
                                             DeviceType.Transformer2WDevice,
                                             DeviceType.HVDCLineDevice,
                                             DeviceType.VscDevice,
                                             DeviceType.LccDevice,
                                             DeviceType.DCLineDevice]:
                        buses: List[dev.Bus] = list()
                        for br in sel_obj:
                            if isinstance(br, BranchParent):
                                if br.bus_from is not None:
                                    buses.append(br.bus_from)
                                if br.bus_to is not None:
                                    buses.append(br.bus_to)
                        self.main_gui.diagrams_tab.set_big_bus_marker(buses=buses, color=color)

                    else:
                        buses = list()
                        for item in sel_obj:
                            if isinstance(item, InjectionParent) and item.bus is not None:
                                buses.append(item.bus)
                        self.main_gui.diagrams_tab.set_big_bus_marker(buses=buses, color=color)

                else:
                    info_msg(self.tr('Select some elements to highlight'), self.tr('Highlight'))
            else:
                pass

    def get_objects_time_index(self) -> Union[None, int]:
        """
        Get the time index of the objects slider already
        accounting for the -1 -> None conversion
        :return: None or int
        """
        t_idx = self.ui.db_step_slider.value()
        if t_idx <= -1:
            return None
        else:
            return t_idx

    def highlight_based_on_property(self):
        """
        Highlight and select the buses of the selected objects
        """
        indices = self.ui.dataStructureTableView.selectedIndexes()

        if len(indices):
            model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

            if model is not None:
                objects: List[ALL_DEV_TYPES] = model.get_objects_in_display_order()
                t_idx = self.get_objects_time_index()
                scn_idx: int = self.get_time_series_scn_idx()

                if model.rowCount() > 0:
                    col_indices = list({index.column() for index in indices})
                    elm = model.get_object_at_proxy_row(proxy_row=0)
                    if elm is None:
                        info_msg(self.tr("No object found :("), self.tr("Highlight based on property"))
                        return
                    else:
                        pass
                    attr = model.attributes[col_indices[0]]
                    gc_prop = elm.registered_properties[attr]
                    if gc_prop is None:
                        info_msg(
                            self.tr("The proprty {property_name} cannot be found :(").format(property_name=attr),
                            self.tr("Highlight based on property"),
                        )
                        return

                    if gc_prop.tpe in [float, int]:

                        self.main_gui.diagrams_tab.clear_big_bus_markers()

                        if elm.device_type == DeviceType.BusDevice:
                            # buses
                            buses = objects
                            values = [elm.get_value(prop=gc_prop, t_idx=t_idx, scn_idx=scn_idx)
                                      for elm in objects]

                        elif elm.device_type in [DeviceType.BranchDevice,
                                                 DeviceType.LineDevice,
                                                 DeviceType.DCLineDevice,
                                                 DeviceType.HVDCLineDevice,
                                                 DeviceType.Transformer2WDevice,
                                                 DeviceType.SwitchDevice,
                                                 DeviceType.VscDevice,
                                                 DeviceType.LccDevice,
                                                 DeviceType.UpfcDevice]:
                            # Branches
                            buses_hl: List[dev.Bus] = list()
                            values = list()
                            for br in objects:
                                if isinstance(br, BranchParent):
                                    gc_prop = br.registered_properties[attr]
                                    if br.bus_from is not None:
                                        buses_hl.append(br.bus_from)
                                        val = br.get_value(prop=gc_prop, t_idx=t_idx, scn_idx=scn_idx)
                                        values.append(val)
                                    if br.bus_to is not None:
                                        buses_hl.append(br.bus_to)
                                        val = br.get_value(prop=gc_prop, t_idx=t_idx, scn_idx=scn_idx)
                                        values.append(val)

                        else:
                            # loads, generators, etc...
                            buses_hl = list()
                            values = list()
                            for obj_item in objects:
                                if isinstance(obj_item, InjectionParent) and obj_item.bus is not None:
                                    gc_prop = obj_item.registered_properties[attr]
                                    val = obj_item.get_value(prop=gc_prop, t_idx=t_idx, scn_idx=scn_idx)
                                    buses_hl.append(obj_item.bus)
                                    values.append(val)

                        # build the color map
                        seq = [(0.0, 'gray'),
                               (0.5, 'orange'),
                               (1, 'red')]
                        cmap: NativeColorMap = NativeColorMap(stops=seq)
                        mx = max(values) if len(values) > 0 else 0

                        if mx != 0:

                            colors: List[QtGui.QColor] = list()
                            for value in values:
                                r, g, b, a = cmap(value / mx)
                                colors.append(QtGui.QColor(int(r * 255), int(g * 255), int(b * 255), int(a * 255)))

                            # color based on the value
                            self.main_gui.diagrams_tab.set_big_bus_marker_colours(buses=buses_hl, colors=colors, tool_tips=None)

                        else:
                            info_msg(self.tr('The maximum value is 0, so the coloring cannot be applied'),
                                     self.tr('Highlight based on property'))
                    else:
                        info_msg(self.tr('The selected property must be of a numeric type'),
                                 self.tr('Highlight based on property'))

                else:
                    pass

    def assign_to_profile(self):
        """
        Assign the snapshot values at the object DB to the profiles
        """
        indices = self.ui.dataStructureTableView.selectedIndexes()

        if len(indices):
            model: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

            if model is not None:
                logger = bs.Logger()

                t_idx = self.get_objects_time_index()
                scn_idx: int = self.get_time_series_scn_idx()
                attr_list = list()
                for index in indices:
                    i = index.row()
                    p_idx = index.column()
                    elm = model.get_object_at_proxy_row(proxy_row=i)
                    if elm is not None:
                        attr = model.attributes[p_idx]
                        gc_prop = elm.registered_properties[attr]
                        attr_list.append(attr)
                        if gc_prop.has_profile():
                            val = elm.get_value(prop=gc_prop, t_idx=t_idx, scn_idx=scn_idx)
                            profile = elm.get_profile_by_prop(prop=gc_prop)
                            if profile is not None:
                                profile.fill(val)
                            else:
                                logger.add_error("No profile found for " + attr, device=elm.name)
                        else:
                            logger.add_error("No profile found for " + attr, device=elm.name)
                    else:
                        logger.add_error("No object found for selected row", device=str(i))

                if logger.size():
                    logs_window = LogsDialogue(self.tr("Assign to profile"), logger=logger, parent=self.main_gui)
                    exec_dialog_safely(dialog=logs_window)
                else:
                    lst = ", ".join(attr_list)
                    self.main_gui.show_info_toast(f"{lst} assigned to profile")
        else:
            info_msg(self.tr("Select a cell or a column first"), self.tr("Assign to profile"))

    def objects_histogram_analysis_plot(self) -> None:
        """Open native histogram tabs for the selected device properties.

        :return: None.
        """
        elm_type: DeviceType | None = self.get_db_object_selected_type()

        if elm_type is not None:
            if len(self.main_gui.circuit.get_elements_by_type(device_type=elm_type)):
                histogram_data: tuple[list[str], list[np.ndarray]] | None = object_histogram_analysis(
                    circuit=self.main_gui.circuit,
                    object_type=elm_type.value,
                    t_idx=self.main_gui.get_db_slider_index(),
                    scn_idx=self.get_time_series_scn_idx(),
                )
                if histogram_data is not None:
                    property_names: list[str] = histogram_data[0]
                    property_values: list[np.ndarray] = histogram_data[1]
                    dialog_title: str = self.tr("{device_type} distributions").format(device_type=elm_type.value)
                    plot_dialogue: PlotDialogue = PlotDialogue(title=dialog_title, parent=self.main_gui)
                    has_histogram: bool = False
                    property_index: int
                    for property_index in range(len(property_names)):
                        values: np.ndarray = property_values[property_index]
                        finite_values: np.ndarray = values[np.isfinite(values)]
                        if len(finite_values) > 0:
                            bin_count: int = min(max(int(np.sqrt(len(finite_values))), 4), 32)
                            chart_title: str = self.tr("{device_type} {property_name} distribution").format(
                                device_type=elm_type.value,
                                property_name=property_names[property_index],
                            )
                            accepted: bool
                            if has_histogram:
                                accepted = plot_dialogue.add_histogram_tab(
                                    tab_title=property_names[property_index],
                                    values=finite_values,
                                    bin_count=bin_count,
                                    title=chart_title,
                                    x_axis_title=property_names[property_index],
                                    y_axis_title=self.tr("Count"),
                                )
                            else:
                                accepted = plot_dialogue.set_histogram(
                                    values=finite_values,
                                    bin_count=bin_count,
                                    title=chart_title,
                                    x_axis_title=property_names[property_index],
                                    y_axis_title=self.tr("Count"),
                                )
                                if accepted:
                                    plot_dialogue.set_current_tab_title(property_names[property_index])
                                else:
                                    pass
                            if accepted:
                                has_histogram = True
                            else:
                                pass
                        else:
                            pass
                    if has_histogram:
                        self.main_gui.register_open_plot_dialog(plot_dialogue)
                        plot_dialogue.show()
                    else:
                        plot_dialogue.reject()
                else:
                    self.main_gui.show_warning_toast(self.tr("This device type has no numeric histogram data."))
            else:
                pass
        else:
            info_msg(self.tr('Select a data structure'))

    def objects_smart_search(self):
        """
        Objects and time series object-based filtering
        :return:
        """

        # gather the model, which for sure is a ExpressionFilterProxy or None
        proxy_mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()

        if proxy_mdl is not None:
            if len(proxy_mdl.get_objects_in_db_order()) > 0:

                has_err, err_txt = proxy_mdl.setExpression(self.ui.smart_search_lineEdit.text())

                # display time series
                self.display_profiles(proxy_mdl=proxy_mdl)

                # display associations
                self.display_associations(proxy_mdl=proxy_mdl)

                if has_err:
                    self.main_gui.show_error_toast(err_txt)

            else:
                # nothing to search
                self.main_gui.show_warning_toast("The collection is empty...")

        else:
            self.main_gui.show_warning_toast("Nothing to search on, select an object...")

        return None

    def delete_inconsistencies(self):
        """
        Call delete_with_dialogue shit
        :return:
        """
        ok = yes_no_question(
            self.tr("This action removes all disconnected devices with no active profile and delete all small islands"),
            self.tr("Delete inconsistencies"))

        if ok:
            logger = self.delete_shit()

            if len(logger) > 0:
                dlg: LogsDialogue = LogsDialogue(self.tr("Delete inconsistencies"), logger, parent=self.main_gui)
                dlg.setModal(True)
                exec_dialog_safely(dialog=dlg)
            else:
                pass
        else:
            pass

    def delete_shit(self, min_island=1):
        """
        Delete small islands, disconnected stuff and other garbage
        """
        numerical_circuit_ = compile_numerical_circuit_at(
            circuit=self.main_gui.circuit, scn_idx=self.get_time_series_scn_idx())
        islands = numerical_circuit_.split_into_islands()
        logger = bs.Logger()
        buses_to_delete = list()
        buses_to_delete_idx = list()
        for island in islands:
            if island.nbus <= min_island:
                for r in island.bus_data.original_idx:
                    buses_to_delete.append(self.main_gui.circuit.buses[r])
                    buses_to_delete_idx.append(r)

        for r, bus in enumerate(self.main_gui.circuit.buses):
            if not bus.active and not np.any(bus.active_prof.toarray()):
                if r not in buses_to_delete_idx:
                    buses_to_delete.append(bus)
                    buses_to_delete_idx.append(r)

        for elm in buses_to_delete:
            if not self.main_gui.circuit.get_element_deletion_blockers(elm):
                self.main_gui.diagrams_tab.delete_from_all_diagrams(elements=[elm])
                self.main_gui.circuit.delete_element(obj=elm)
                logger.add_info("Deleted " + str(elm.device_type.value), elm.name)
            else:
                pass

        # search other elements to delete_with_dialogue
        for dev_lst in [self.main_gui.circuit.lines,
                        self.main_gui.circuit.dc_lines,
                        self.main_gui.circuit.vsc_devices,
                        self.main_gui.circuit.hvdc_lines,
                        self.main_gui.circuit.transformers2w,
                        self.main_gui.circuit.get_generators(),
                        self.main_gui.circuit.get_loads(),
                        self.main_gui.circuit.get_shunts(),
                        self.main_gui.circuit.get_batteries(),
                        self.main_gui.circuit.get_static_generators()]:

            for elm in list(dev_lst):
                if not elm.active and not np.any(elm.active_prof.toarray()):
                    if not self.main_gui.circuit.get_element_deletion_blockers(elm):
                        self.main_gui.diagrams_tab.delete_from_all_diagrams(elements=[elm])
                        self.main_gui.circuit.delete_element(obj=elm)
                        logger.add_info("Deleted " + str(elm.device_type.value), elm.name)
                    else:
                        pass
                else:
                    pass

        self.main_gui.diagrams_tab.remove_dead_graphics_from_all_diagrams()
        return logger

    def clean_database(self):
        """
        Clean the DataBase
        """

        ok = yes_no_question(
            self.tr("This action may delete_with_dialogue unused objects and references, \nAre you sure?"),
            title=self.tr("DB clean"))

        if ok:
            logger = self.main_gui.circuit.clean()

            if len(logger) > 0:
                dlg: LogsDialogue = LogsDialogue(self.tr('DB clean logger'), logger, parent=self.main_gui)
                exec_dialog_safely(dialog=dlg)
            else:
                pass
        else:
            pass

    def scale(self):
        """
        Show the system scaler window
        The scaler window may modify the circuit
        """
        system_scaler_window: SystemScaler = SystemScaler(grid=self.main_gui.circuit, parent=self.main_gui)
        exec_dialog_safely(dialog=system_scaler_window)

    def detect_substations(self):
        """
        Call the detect substations logic
        """

        ok = yes_no_question(self.tr("Do you want to try to detect substations and voltage levels in the grid model?"),
                             self.tr("Detect substations"))

        if ok:
            _rx_enabled, val = self.main_gui.settings_window.get_rx_threshold_info()
            detect_substations(grid=self.main_gui.circuit,
                               r_x_threshold=val)

    def detect_facilities(self):
        """
        Call the detect facilities logic
        """
        ok = yes_no_question(self.tr("Do you want to try to detect facilities in the grid model?"),
                             self.tr("Detect facilities"))

        if ok:
            detect_facilities(grid=self.main_gui.circuit)

    def generate_par_scenarios(self) -> None:
        """Generate inflow scenarios and transition devices for the current circuit.

        :return: None.
        """
        if not self.main_gui.circuit.has_time_series or self.main_gui.circuit.time_profile is None:
            self.main_gui.show_warning_toast(self.tr("The grid has no time series to fit PAR(p) scenarios"))
        elif len(self.main_gui.circuit.fluid_nodes) == 0:
            self.main_gui.show_warning_toast(self.tr("The grid has no fluid nodes to generate inflow scenarios"))
        else:
            dialog: InputNumberDialogue = InputNumberDialogue(
                min_value=1, max_value=100, default_value=3, is_int=True,
                title=self.tr("Generate PAR(p) scenarios"),
                text=self.tr("Number of scenarios. Existing scenarios, transitions and scenario profiles will be replaced."),
                w=600,
            )
            exec_dialog_safely(dialog)
            if dialog.is_accepted:
                n_scenarios: int = int(dialog.value)
                stage_length: int = self.main_gui.settings_window.get_sddp_stage_length()
                period: int = stage_length if stage_length > 1 else 24
                fit_and_generate_par_inflow_scenarios(
                    grid=self.main_gui.circuit,
                    n_scenarios=n_scenarios,
                    ar_order=1,
                    period=period,
                    random_seed=self.main_gui.settings_window.get_sddp_random_seed(),
                )
                self.update_time_series_scenario_combo_box()
                self.view_objects_data()
                self.main_gui.show_info_toast(self.tr("Generated {} PAR(1) hydro inflow scenarios").format(n_scenarios))
            else:
                pass

    def show_objects_context_menu(self, pos: QtCore.QPoint):
        """
        Show diagrams list view context menu
        :param pos: Relative click position
        """
        if len(self.ui.dataStructuresTreeView.selectedIndexes()) > 0:
            context_index: QtCore.QModelIndex = self.ui.dataStructureTableView.indexAt(pos)
            selected_indexes: List[QtCore.QModelIndex] = self.ui.dataStructureTableView.selectedIndexes()

            if context_index.isValid() and context_index not in selected_indexes:
                self.ui.dataStructureTableView.setCurrentIndex(context_index)
            else:
                pass

            if bool(QtWidgets.QApplication.keyboardModifiers() & QtCore.Qt.KeyboardModifier.ControlModifier):
                if self.open_hosted_device_editor_at_proxy_index(proxy_index=context_index):
                    return
                else:
                    pass
            else:
                pass

            elm_type: DeviceType | None = self.get_db_object_selected_type()

            context_menu: QtWidgets.QMenu = QtWidgets.QMenu(parent=self.ui.dataStructureTableView)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Edit"),
                              icon_path=":/Icons/icons/edit.png",
                              function_ptr=self.launch_object_editor)

            if elm_type == DeviceType.ProtectionCoordinationPairDevice:
                gf.add_menu_entry(menu=context_menu,
                                  text=self.tr("Edit coordination pairs and plots"),
                                  icon_path=":/Icons/icons/protection_coordination.png",
                                  function_ptr=self.main_gui.open_protection_coordination_editor)
            else:
                pass

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Add"),
                              icon_path=":/Icons/icons/plus.png",
                              function_ptr=self.add_objects)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Delete"),
                              icon_path=":/Icons/icons/minus.png",
                              function_ptr=self.delete_selected_db_table_objects)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Duplicate object"),
                              icon_path=":/Icons/icons/copy.png",
                              function_ptr=self.duplicate_selected_db_table_objects)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Merge"),
                              icon_path=":/Icons/icons/fusion.png",
                              function_ptr=self.fuse_selected_db_table_objects)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Copy idtag"),
                              icon_path=":/Icons/icons/copy.png",
                              function_ptr=self.copy_selected_idtag)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Crop model to buses selection"),
                              icon_path=":/Icons/icons/schematic.png",
                              function_ptr=self.crop_model_to_buses_selection)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Grid reduction"),
                              icon_path=":/Icons/icons/schematic.png",
                              function_ptr=self.grid_reduction_from_table_selection)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Copy table"),
                              icon_path=":/Icons/icons/copy.png",
                              function_ptr=self.copy_objects_data)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Paste column"),
                              icon_path=":/Icons/icons/paste.png",
                              function_ptr=self.paste_objects_data)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Set value to column"),
                              icon_path=":/Icons/icons/copy2down.png",
                              function_ptr=self.set_value_to_column)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Set index width"),
                              icon_path=":/Icons/icons/grid_icon.png",
                              function_ptr=self.set_db_table_index_width)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Assign to profile"),
                              icon_path=":/Icons/icons/assign_to_profile.png",
                              function_ptr=self.assign_to_profile)

            if elm_type == DeviceType.ScenarioDevice:
                gf.add_menu_entry(menu=context_menu,
                                  text=self.tr("Generate PAR(p) inflow scenarios"),
                                  icon_path=":/Icons/icons/sddp.png",
                                  function_ptr=self.generate_par_scenarios)
            else:
                pass

            if elm_type == DeviceType.BranchGroupDevice:
                gf.add_menu_entry(menu=context_menu,
                                  text=self.tr("Colour branches like this"),
                                  icon_path=":/Icons/icons/assign_to_profile.png",
                                  function_ptr=self.colour_branches_like_group)
            else:
                pass

            context_menu.addSeparator()

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("New vicinity diagram"),
                              icon_path=":/Icons/icons/grid_icon.png",
                              function_ptr=self.main_gui.diagrams_tab.add_bus_vicinity_diagram_from_model)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("New diagram from selection"),
                              icon_path=":/Icons/icons/schematicadd_to.png",
                              function_ptr=self.add_new_bus_diagram_from_selection)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Add to current diagram"),
                              icon_path=":/Icons/icons/schematicadd_to.png",
                              function_ptr=self.add_objects_to_current_diagram)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Highlight buses selection"),
                              icon_path=":/Icons/icons/highlight.png",
                              function_ptr=self.highlight_selection_buses)

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("Highlight based on property"),
                              icon_path=":/Icons/icons/highlight2.png",
                              function_ptr=self.highlight_based_on_property)

            context_menu.addSeparator()

            gf.add_menu_entry(menu=context_menu,
                              text=self.tr("New map from selection"),
                              icon_path=":/Icons/icons/map.png",
                              function_ptr=self.add_new_map_from_database_selection)

            # Convert global position to local position of the list widget
            mapped_pos = self.ui.dataStructureTableView.viewport().mapToGlobal(pos)
            context_menu.exec(mapped_pos)

        else:
            pass

    def add_substation_with_wizard(self):
        """
        Add substation with all its objects using a wizard
        :return:
        """

        # Get selected buses from the current diagram if any
        selected_buses_tuples = self.main_gui.diagrams_tab.get_diagram_selected_buses()
        buses_to_replace = [bus for _, bus, _ in selected_buses_tuples] if selected_buses_tuples else None

        kv = self.main_gui.diagrams_tab.get_default_voltage()
        dlg = SubstationDesigner(grid=self.main_gui.circuit, default_voltage=kv)
        exec_dialog_safely(dialog=dlg)
        if dlg.was_ok():

            se_object, voltage_levels = substation_wizards.create_substation(
                grid=self.main_gui.circuit,
                se_name=dlg.get_name(),
                se_code=dlg.get_code(),
                lat=dlg.get_latitude(),
                lon=dlg.get_longitude(),
                vl_templates=dlg.get_voltage_levels(),
                buses_to_replace=buses_to_replace if buses_to_replace is not None else list()
            )

            dlg3 = CustomQuestionDialogue(title=self.tr("New substation"),
                                          question=self.tr("How do you want to represent the merged grid?"),
                                          answer1=self.tr("Create new diagram"),
                                          answer2=self.tr("Add to current diagram"))
            exec_dialog_safely(dialog=dlg3)

            if dlg3.accepted_answer == 1:
                # Create a blank diagram and add to it
                self.main_gui.diagrams_tab.new_bus_branch_diagram_from_substation(substations=[se_object])

            elif dlg3.accepted_answer == 2:
                self.main_gui.diagrams_tab.add_substation_to_current_diagram(substations=[se_object])

            else:
                # not imported
                return

    def search_ts_point(self):
        """
        Search time step point
        """

        mode: TimeSeriesSearchPoint = self.ui.goToTsPointComboBox.currentData()

        if mode == TimeSeriesSearchPoint.LowestLoad:

            total = np.zeros(self.main_gui.circuit.get_time_number())
            for elm in self.main_gui.circuit.loads:
                total += elm.P_prof.toarray()

            if len(total) > 0:
                try:
                    idx = int(np.argmin(total))
                except ValueError:
                    self.main_gui.show_error_toast(f"{mode.value} could not be found")
                    return

                self.ui.db_step_slider.setValue(idx)
            else:
                self.main_gui.show_warning_toast("No time steps to navigate to")

        elif mode == TimeSeriesSearchPoint.HighestLoad:

            total = np.zeros(self.main_gui.circuit.get_time_number())
            for elm in self.main_gui.circuit.loads:
                total += elm.P_prof.toarray()

            if len(total) > 0:
                try:
                    idx = int(np.argmax(total))
                except ValueError:
                    self.main_gui.show_error_toast(f"{mode.value} could not be found")
                    return

                self.ui.db_step_slider.setValue(idx)
            else:
                self.main_gui.show_warning_toast("No time steps to navigate to")

        else:
            return

    def set_model_x_y_based_on_lat_lon(self):
        """
        Change values of x,y in the database using the latitude and longitude of the buses
        :return:
        """
        ok = yes_no_question(text=self.tr("Setting the database buses x,y position from their latitude and longitude "
                                          "values will change the buses values but not the current diagrams. "
                                          "New diagrams will use the new values"),
                             title="")

        if ok:
            logger = self.main_gui.circuit.fill_xy_from_lat_lon()

            if logger.has_logs():
                self.main_gui.show_logs(logger=logger, name="set (x,y) from (lat, lon)")
            else:
                self.main_gui.show_info_toast("x, y changed!")

    def restore_investments(self):
        """
        Restore investments to the circuit
        :return:
        """
        ok = yes_no_question(
            text=self.tr("This action will restore the circuit to the state before the last investment "
                         "modification. Do you want to proceed?"),
            title=self.tr("Restore investments"))

        if ok:
            self.main_gui.circuit.restore_investments()
            for diagram_widget in self.main_gui.diagrams_tab.diagram_widgets_list:
                if isinstance(diagram_widget, SchematicWidget):
                    diagram_widget.recolour_mode()
                else:
                    # map widgets and other diagram types do not encode active state
                    # via dashed/solid pen styling, so they have nothing to refresh
                    pass

            # re-apply result-based colouring on top of the active-state styling
            self.main_gui.diagrams_tab.colour_diagrams()
            self.main_gui.show_info_toast("Investments restored!")

        return None

    def connect_power_islands(self) -> None:
        """Open the non-modal window to repair snapshot data and connect geographic islands.

        :return: None.
        """
        if self._island_repair_dialog is not None and is_dialog_available(self._island_repair_dialog):
            self._island_repair_dialog.show()
            self._island_repair_dialog.raise_()
            self._island_repair_dialog.activateWindow()
        else:
            dialog: IslandRepairDialog = IslandRepairDialog(parent=self.main_gui, circuit=self.main_gui.circuit)
            self._island_repair_dialog = dialog
            self._island_repair_circuit = self.main_gui.circuit
            dialog.accepted.connect(self._on_island_repair_accepted)
            dialog.rejected.connect(self._on_island_repair_rejected)
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()

    def _cleanup_island_repair_dialog(self) -> None:
        """Detach and schedule deletion of the non-modal island repair window.

        :return: None.
        """
        dialog: IslandRepairDialog | None = self._island_repair_dialog
        self._island_repair_dialog = None
        self._island_repair_circuit = None
        if dialog is not None and is_dialog_available(dialog):
            delete_dialog_safely(dialog)
        else:
            pass

    def _on_island_repair_accepted(self) -> None:
        """Run snapshot repair and geographic island connection when accepted.

        :return: None.
        """
        dialog: IslandRepairDialog | None = self._island_repair_dialog
        target_circuit: dev.MultiCircuit | None = self._island_repair_circuit
        if (dialog is not None and is_dialog_available(dialog)
                and target_circuit is self.main_gui.circuit):
            distance_km: float = dialog.ui.distance_spinBox.value()
            include_inactive: bool = dialog.ui.include_inactive_checkBox.isChecked()
            include_links: bool = dialog.ui.include_links_checkBox.isChecked()
            template: dev.OverheadLineType | dev.SequenceLineType | dev.UndergroundLineType | None = dialog.ui.template_comboBox.currentData()
            remove_small_islands: bool = dialog.ui.remove_small_islands_checkBox.isChecked()
            min_island_buses: int = dialog.ui.min_island_buses_spinBox.value()
            keep_compact_islands_independent: bool = dialog.ui.keep_compact_islands_checkBox.isChecked()
            self._cleanup_island_repair_dialog()

            logger: bs.Logger = bs.Logger()
            map_widget: GridMapWidget | None = None
            for diagram_widget in self.main_gui.diagrams_tab.diagram_widgets_list:
                if isinstance(diagram_widget, GridMapWidget):
                    map_widget = diagram_widget
                    break
                else:
                    pass

            if map_widget is not None:
                map_widget.connect_islands(
                    distance_km,
                    include_inactive,
                    include_links,
                    template,
                    logger,
                    remove_small_islands=remove_small_islands,
                    min_island_buses=min_island_buses,
                    keep_compact_islands_independent=keep_compact_islands_independent,
                )
            else:
                try:
                    connect_circuit_islands(
                        circuit=self.main_gui.circuit,
                        diagram=None,
                        maximum=distance_km,
                        include_inactive=include_inactive,
                        include_links=include_links,
                        template=template,
                        logger=logger,
                        remove_small_islands=remove_small_islands,
                        min_island_buses=min_island_buses,
                        keep_compact_islands_independent=keep_compact_islands_independent,
                    )
                except Exception as error:
                    logger.add_error('Island connection or repair failed', value=str(error))

            self.main_gui.show_logs(logger=logger, name=self.tr("Island connections and repairs"))
        else:
            self._cleanup_island_repair_dialog()

    def _on_island_repair_rejected(self) -> None:
        """Clean up when the non-modal island repair window is closed.

        :return: None.
        """
        self._cleanup_island_repair_dialog()

    def profile_device_type_changed(self):
        """
        profile_device_type_changed
        """
        proxy_mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
        if proxy_mdl is not None:
            self.display_profiles(proxy_mdl=proxy_mdl)
        else:
            pass

    def new_profiles_structure(self):
        """
        Create new profiles structure
        :return:
        """
        dlg = NewProfilesStructureDialogue()
        if exec_dialog_safely(dialog=dlg):
            steps, step_length, step_unit, time_base = dlg.get_values()

            self.ui.profiles_tableView.setModel(None)

            if isinstance(time_base, datetime):
                self.main_gui.circuit.create_profiles(steps=steps,
                                             step_length=step_length,
                                             step_unit=step_unit,
                                             time_base=time_base)
            else:
                pass

            proxy_mdl: ObjectModelFilterProxy | None = self.main_gui.diagrams_tab.get_current_objects_model_view()
            if proxy_mdl is not None:
                self.display_profiles(proxy_mdl=proxy_mdl)
            else:
                pass

            self.main_gui.update_date_dependent_combos()

    def delete_profiles_structure(self):
        """
        Delete all profiles
        :return: Nothing
        """

        if self.main_gui.circuit.time_profile is not None:
            quit_msg = "Are you sure that you want to delete the profiles?"
            reply: bool = yes_no_question(text=quit_msg, title=self.tr('Message'), parent=self.main_gui)

            if reply:
                self.main_gui.circuit.delete_profiles()
                self.ui.profiles_tableView.setModel(None)
                self.main_gui.update_date_dependent_combos()
                self.main_gui.update_from_to_list_views()
            else:
                pass
        else:
            warning_msg(self.tr('There are no profiles'), self.tr('Delete profiles'))

    def import_profiles(self):
        """
        Profile importer
        """
        dev_type: DeviceType | None = self.get_db_object_selected_type()

        if dev_type is not None:
            idx = self.ui.device_type_magnitude_comboBox.currentIndex()

            magnitudes, mag_types = self.main_gui.circuit.profile_magnitudes[dev_type]
            raw_objects = self.main_gui.circuit.get_elements_by_type(dev_type)
            objects: List[ALL_DEV_TYPES] = raw_objects if isinstance(raw_objects, list) else list()
            magnitude = magnitudes[idx]

            if len(objects) > 0 and idx > -1:
                profile_input_dialogue: ProfileInputGUI = ProfileInputGUI(parent=self.main_gui,
                                                                          circuit=self.main_gui.circuit,
                                                                          dev_type=dev_type,
                                                                          objects=objects,
                                                                          magnitude=magnitude)

                profile_input_dialogue.resize(int(1.61 * 600.0), 550)  # golden ratio
                try:
                    exec_dialog_safely(dialog=profile_input_dialogue)  # exec leaves the parent on hold

                    # Note: the ProfileInputGUI will handle the profile assigning
                    if profile_input_dialogue.was_accepted:

                        # set up sliders
                        self.main_gui.update_date_dependent_combos()
                        proxy_mdl = self.main_gui.diagrams_tab.get_current_objects_model_view()
                        if proxy_mdl is not None:
                            self.display_profiles(proxy_mdl=proxy_mdl)
                        else:
                            pass
                        self.main_gui.show_info_toast("Profiles imported", duration=3000)

                        # ask to update active profile when magnitude is P for generators and loads
                        if len(objects) > 0:
                            if magnitude == 'P':
                                if objects[0].device_type == DeviceType.GeneratorDevice:

                                    dlg: GeneratorsProfileOptionsDialogue = GeneratorsProfileOptionsDialogue()
                                    try:
                                        exec_dialog_safely(dialog=dlg)
                                        correct_active_profile: bool = dlg.correct_active_profile.isChecked()
                                        set_non_dispatchable: bool = dlg.set_non_dispatchable.isChecked()
                                    finally:
                                        delete_dialog_safely(dialog=dlg)

                                    if correct_active_profile:
                                        self.main_gui.fix_generators_active_based_on_the_power(ask_before=False)
                                        self.main_gui.show_info_toast("Generators active status set")
                                    else:
                                        pass

                                    if set_non_dispatchable:
                                        for i, elm in enumerate(objects):
                                            if isinstance(elm, dev.Generator):
                                                if profile_input_dialogue.has_profile(i):
                                                    # if there was a profile, we want the generator not dispatchable
                                                    elm.enabled_dispatch = False
                                                    elm.enabled_dispatch_prof.fill(False)
                                                else:
                                                    elm.enabled_dispatch = True
                                                    elm.enabled_dispatch_prof.fill(True)
                                            else:
                                                pass

                                        self.main_gui.show_info_toast("Generators dispatchable status set")
                                    else:
                                        pass

                                elif objects[0].device_type == DeviceType.LoadDevice:
                                    ok1 = yes_no_question(self.tr("Do you want to correct the loads active profile "
                                                          "based on the active power profile?"),
                                                          self.tr("Match"))
                                    if ok1:
                                        self.main_gui.fix_loads_active_based_on_the_power(ask_before=False)
                                        self.main_gui.show_info_toast("Loads active status set")
                                    else:
                                        pass
                                else:
                                    pass
                            else:
                                pass
                        else:
                            # the dialogue was closed
                            self.main_gui.show_warning_toast("No profiles imported...")
                    else:
                        # the dialogue was closed
                        self.main_gui.show_warning_toast("No profiles imported...")
                finally:
                    delete_dialog_safely(dialog=profile_input_dialogue)

            else:
                self.main_gui.show_error_toast("There are no objects...", duration=3000)
        else:
            pass

    def crop_profiles(self):
        """
        Crop (resample) the profiles
        """
        if self.main_gui.circuit.has_time_series:
            if self.main_gui.circuit.get_time_number() > 0:
                start_end_dialogue_window: StartEndSelectionDialogue = StartEndSelectionDialogue(
                    min_value=0,
                    max_value=len(self.main_gui.circuit.time_profile),
                    time_array=self.main_gui.circuit.time_profile)

                start_end_dialogue_window.setModal(True)
                try:
                    exec_dialog_safely(dialog=start_end_dialogue_window)
                    start_end_accepted: bool = start_end_dialogue_window.is_accepted
                    start_value: int = start_end_dialogue_window.start_value
                    end_value: int = start_end_dialogue_window.end_value
                finally:
                    delete_dialog_safely(dialog=start_end_dialogue_window)

                if start_end_accepted:
                    self.main_gui.circuit.resample_profiles2(
                        t0=start_value,
                        t1=end_value + 1
                    )

                    self.main_gui.setup_sim_indices(st=start_value, en=end_value)

                    self.view_objects_data()

                    self.main_gui.show_info_toast("Resampled!")
                else:
                    pass
            else:
                self.main_gui.show_error_toast("Empty time series :/")

        else:
            self.main_gui.show_warning_toast("No profiles to crop :/")

    def crop_profiles_cluster(self):
        """
        Crop (resample) the profiles
        """
        if self.main_gui.circuit.has_time_series:
            if self.main_gui.circuit.get_time_number() > 0:
                _, clustering_results = self.main_gui.session.clustering

                if clustering_results is not None:
                    n = len(clustering_results.time_indices)

                    if n != self.main_gui.settings_window.get_cluster_number():
                        error_msg(self.tr("The number of clusters in the stored results is different from the specified :(\n"
                                  "Run another clustering analysis."))

                        return
                    else:
                        # all ok
                        ok = yes_no_question(self.tr("Are you sure that you want to crop "
                                             "the profiles to the clustered results?\n"
                                             "This cannot be undone.\n"
                                             "Also, the clustering will be removed after this."))

                        if ok:
                            self.main_gui.circuit.resample_profiles(indices=clustering_results.time_indices)
                            self.main_gui.setup_sim_indices(st=0, en=self.main_gui.circuit.get_time_number() - 1)

                            # we need to remove the clustering simulation because it no longer matches the time data
                            self.main_gui.session.delete_driver(driver_type=SimulationTypes.ClusteringAnalysis_run)

                            self.view_objects_data()
                            self.main_gui.show_info_toast("Resampled!")
                else:
                    self.main_gui.show_error_toast("Run clustering simulation first")

            else:
                self.main_gui.show_error_toast("Empty time series :/")

        else:
            self.main_gui.show_warning_toast("No profiles to crop :/")

    def modify_profiles(self, operation='+'):
        """
        Edit profiles with a linear combination
        Args:
            operation: '+', '-', '*', '/'

        Returns: Nothing
        """
        value = self.ui.profile_factor_doubleSpinBox.value()

        dev_type: DeviceType | None = self.get_db_object_selected_type()

        if dev_type is not None:
            magnitudes, mag_types = self.main_gui.circuit.profile_magnitudes[dev_type]
            idx = self.ui.device_type_magnitude_comboBox.currentIndex()

            if idx > -1:
                magnitude = magnitudes[idx]
                raw_objects = self.main_gui.circuit.get_elements_by_type(dev_type)
                objects: List[ALL_DEV_TYPES] = raw_objects if isinstance(raw_objects, list) else list()
                # Assign profiles
                if len(objects) > 0:

                    indices = self.ui.profiles_tableView.selectedIndexes()

                    # attr = objects[0].properties_with_profile[magnitude]

                    model = self.ui.profiles_tableView.model()

                    mod_cols = list()

                    if len(indices) == 0:
                        # no index was selected
                        for i, elm in enumerate(objects):

                            # get the property object
                            gc_prop = elm.registered_properties[magnitude]

                            # get the profile
                            profile = elm.get_profile_by_prop(prop=gc_prop)
                            if profile is not None:
                                # compute the dense array (this is the simple way of doing this)
                                array = profile.toarray()

                                if operation == '+':
                                    raw_mod = array + value
                                    mod_cols.append(i)

                                elif operation == '-':
                                    raw_mod = array - value
                                    mod_cols.append(i)

                                elif operation == '*':
                                    raw_mod = array * value
                                    mod_cols.append(i)

                                elif operation == '/':
                                    raw_mod = array / value
                                    mod_cols.append(i)

                                elif operation == 'set':
                                    raw_mod = np.ones(len(array)) * value
                                    mod_cols.append(i)

                                else:
                                    raise Exception('Operation not supported: ' + str(operation))

                                if gc_prop.tpe is int:
                                    mod_array = raw_mod.astype(int)
                                elif gc_prop.tpe is bool:
                                    mod_array = raw_mod.astype(bool)
                                else:
                                    mod_array = raw_mod.astype(float)

                                # apply the newly computed array
                                profile.set(arr=mod_array)
                            else:
                                pass

                    else:
                        # indices were selected ...

                        for idx in indices:

                            # get the device
                            elm = objects[idx.column()]

                            # get the property object
                            gc_prop = elm.registered_properties[magnitude]

                            # get the profile
                            profile = elm.get_profile_by_prop(prop=gc_prop)
                            if profile is not None:
                                # compute the dense array (this is the simple way of doing this)
                                array = profile.toarray().copy()

                                if operation == '+':
                                    array[idx.row()] += value
                                    mod_cols.append(idx.column())

                                elif operation == '-':
                                    array[idx.row()] -= value
                                    mod_cols.append(idx.column())

                                elif operation == '*':
                                    array[idx.row()] *= value
                                    mod_cols.append(idx.column())

                                elif operation == '/':
                                    array[idx.row()] /= value
                                    mod_cols.append(idx.column())

                                elif operation == 'set':
                                    array[idx.row()] = value
                                    mod_cols.append(idx.column())

                                else:
                                    raise Exception('Operation not supported: ' + str(operation))

                                # apply the newly computed array
                                profile.set(arr=array)
                            else:
                                pass

                    # update model
                    if isinstance(model, ProfilesModel):
                        model.update()
                    else:
                        pass

    def set_profile_as_linear_combination(self):
        """
        Edit profiles with a linear combination
        Returns: Nothing
        """
        logger: Logger = Logger()
        # value = self.database_tab.ui.profile_factor_doubleSpinBox.value()

        dev_type: DeviceType | None = self.get_db_object_selected_type()
        if dev_type is not None:
            magnitudes, mag_types = self.main_gui.circuit.profile_magnitudes[dev_type]
            idx_from = self.ui.device_type_magnitude_comboBox.currentIndex()
            magnitude_from = magnitudes[idx_from]

            idx_to = self.ui.device_type_magnitude_comboBox_2.currentIndex()
            magnitude_to = magnitudes[idx_to]

            if self.main_gui.circuit.valid_for_simulation() and magnitude_from != magnitude_to:

                msg = "Are you sure that you want to overwrite the values " + magnitude_to + \
                      " with the values of " + magnitude_from + "?"

                reply: bool = yes_no_question(text=msg, title=self.tr('Message'), parent=self.main_gui)

                if reply:
                    raw_objects = self.main_gui.circuit.get_elements_by_type(dev_type)
                    objects: List[ALL_DEV_TYPES] = raw_objects if isinstance(raw_objects, list) else list()

                    # Assign profiles
                    if len(objects) > 0:

                        for i, elm in enumerate(objects):
                            profile_from = elm.get_profile(magnitude=magnitude_from)
                            profile_to = elm.get_profile(magnitude=magnitude_to)
                            if profile_from is not None and profile_to is not None:
                                profile_to.set(profile_from.toarray())
                            else:
                                print(f"P or Q profile None in {elm.name}")

                        proxy_mdl = self.main_gui.diagrams_tab.get_current_objects_model_view()
                        if proxy_mdl is not None:
                            self.display_profiles(proxy_mdl=proxy_mdl)
                        else:
                            pass

                else:
                    # rejected the operation
                    pass

            else:
                # no buses or no actual change
                pass

        if logger.has_logs():
            self.main_gui.show_logs(name="Set profile", logger=logger)

    def re_index_time(self):
        """
        Re-index time
        :return:
        """

        dlg = TimeReIndexDialogue()
        dlg.setModal(True)
        exec_dialog_safely(dialog=dlg)

        if dlg.is_accepted:
            t0_val = dlg.date_time_editor.dateTime().toPython()
            t0: datetime | None = t0_val if isinstance(t0_val, datetime) else None
            self.main_gui.circuit.re_index_time2(t0=t0,
                                        step_size=dlg.step_length.value(),
                                        step_unit=dlg.units.currentData())

            self.main_gui.update_date_dependent_combos()

    def plot_profiles(self):
        """
        Plot profiles from the time events
        """
        dev_type: DeviceType | None = self.get_db_object_selected_type()

        if dev_type is not None:
            magnitudes, mag_types = self.main_gui.circuit.profile_magnitudes[dev_type]
            idx = self.ui.device_type_magnitude_comboBox.currentIndex()
            magnitude = magnitudes[idx]

            # get the selected element
            obj_idx = self.ui.profiles_tableView.selectedIndexes()

            # NOTE: we use the (filtered or not) objects table model
            #       to get the objects for the (filtered or not) time series
            proxy_model = self.ui.dataStructureTableView.model()
            if not isinstance(proxy_model, ObjectModelFilterProxy):
                return
            else:
                pass
            objects = proxy_model.get_objects_in_display_order()

            t = self.main_gui.circuit.time_profile

            # Assign profiles
            if len(obj_idx) > 0:
                units_dict = {attr: pair.units for attr, pair in objects[0].registered_properties.items()}
                data_tpe = objects[0].get_property_by_name(magnitude).tpe
                unit = units_dict[magnitude]

                # get the unique columns in the selected cells
                cols = set()
                for i in range(len(obj_idx)):
                    cols.add(obj_idx[i].column())

                # Copy selected profile buffers before constructing the child
                # dialog so its paint code never references mutable device data.
                series_names: list[str] = list()
                series_values: list[np.ndarray] = list()
                for k in cols:
                    arr = objects[k].get_profile(magnitude=magnitude).toarray()

                    if data_tpe == bool:
                        series_names.append(objects[k].name)
                        series_values.append(np.asarray(arr, dtype=int))
                    elif data_tpe == float:
                        series_names.append(objects[k].name)
                        series_values.append(np.asarray(arr, dtype=float))
                    elif data_tpe == int:
                        series_names.append(objects[k].name)
                        series_values.append(np.asarray(arr, dtype=float))
                    else:
                        pass

                if len(series_values) > 0:
                    plot_dialogue: PlotDialogue = PlotDialogue(title=self.tr("Profiles plot"), parent=self.main_gui)
                    accepted: bool = plot_dialogue.set_time_series(
                        time_values=np.asarray(t),
                        series_names=series_names,
                        series_values=series_values,
                        title=self.tr("Profiles plot"),
                        y_axis_title=unit,
                    )
                    if accepted:
                        # BaseMainGui retains these modeless child dialogs and
                        # closes them before its native main-window teardown.
                        self.main_gui.register_open_plot_dialog(plot_dialogue)
                        plot_dialogue.show()
                    else:
                        plot_dialogue.reject()
                        self.main_gui.show_error_toast(self.tr("Selected profiles cannot be charted"))
                else:
                    self.main_gui.show_warning_toast(self.tr("Selected profile values are not numeric"))
            else:
                pass

    def import_profiles_from_models(self):
        """
        Open the dialogue to load profile data from models
        """

        if not self.main_gui.circuit.valid_for_simulation():
            warning_msg(self.tr("There are no objects to which to assign a profile. \n"
                        "You need to load or create a grid!"))
            return

        if self.main_gui.circuit.time_profile is None:
            models_input_dialogue: ModelsInputGUI = ModelsInputGUI(parent=self.main_gui, main_grid=self.main_gui.circuit)
            self.models_input_dialogue = models_input_dialogue

            models_input_dialogue.resize(int(1.61 * 600.0), 550)  # golden ratio
            try:
                result = exec_dialog_safely(dialog=models_input_dialogue)  # exec leaves the parent on hold
                logger = models_input_dialogue.process_logger
            finally:
                self.models_input_dialogue = None
                delete_dialog_safely(dialog=models_input_dialogue)

            if result or (self.main_gui.circuit is models_input_dialogue.main_grid
                          and self.main_gui.circuit.time_profile is not None):

                # set up sliders
                self.main_gui.update_date_dependent_combos()
                proxy_mdl = self.main_gui.diagrams_tab.get_current_objects_model_view()
                if proxy_mdl is not None:
                    self.display_profiles(proxy_mdl=proxy_mdl)
                else:
                    pass

            else:
                pass

            if logger.has_logs():
                self.main_gui.show_logs(name="Import profiles", logger=logger)
            else:
                pass

        else:
            warning_msg(self.tr("The import of profiles from many grid models "
                        "can only be done if the grid has not profiles :/"))

    def get_circuit_snapshot_datetime(self):
        """
        Set the datetime from the circuit
        """
        val = self.main_gui.circuit.snapshot_time
        self.main_gui.settings_window.set_snapshot_datetime(val)

    def set_profile_state_to_snapshot(self):
        """
        Set the selected profiles state in the grid
        """
        idx = self.ui.db_step_slider.value()

        if idx > -1:
            self.main_gui.circuit.set_state(t=idx, scn_idx=self.get_time_series_scn_idx())
            self.get_circuit_snapshot_datetime()
            self.main_gui.show_info_toast("Profile value set to the snapshot")
        else:
            info_msg(self.tr('Select a time series step to copy to the snapshot'), self.tr('Set snapshot'))

    def copy_profiles(self):
        """
        Copy the current displayed profiles to the clipboard
        """

        mdl = self.ui.profiles_tableView.model()

        if isinstance(mdl, ProfilesModel):
            selected_indexes = self.ui.profiles_tableView.selectedIndexes()
            total_cells: int = mdl.rowCount() * mdl.columnCount()

            if len(selected_indexes) == 0 or len(selected_indexes) == total_cells:
                ok = mdl.copy_to_clipboard()
            else:
                rows: List[int] = sorted(set(index.row() for index in selected_indexes))
                cols: List[int] = sorted(set(index.column() for index in selected_indexes))
                ok = mdl.copy_to_clipboard(cols=cols, rows=rows, include_headers=False)

            if ok:
                self.main_gui.show_info_toast('Copied!')
            else:
                self.main_gui.show_warning_toast('Nothing to copy')
        else:
            warning_msg(self.tr('There is no profile displayed, please display one'), self.tr('Copy profile to clipboard'))

    def paste_profiles(self):
        """
        Paste clipboard data into the profile
        """

        mdl = self.ui.profiles_tableView.model()
        if isinstance(mdl, ProfilesModel):

            selected_indexes = self.ui.profiles_tableView.selectedIndexes()
            if len(selected_indexes) > 0:
                rows: List[int] = sorted(set(index.row() for index in selected_indexes))
                cols: List[int] = sorted(set(index.column() for index in selected_indexes))
                row_idx = rows[0]
                col_idx = cols[0]
            else:
                rows = list()
                cols = list()
                row_idx = 0
                col_idx = 0

            mdl.paste_from_clipboard(row_idx=row_idx,
                                     col_idx=col_idx,
                                     selected_rows=rows,
                                     selected_cols=cols)
        else:
            warning_msg(self.tr('There is no profile displayed, please display one'), self.tr('Paste profile to clipboard'))
