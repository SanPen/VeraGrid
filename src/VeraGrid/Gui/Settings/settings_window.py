# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable, Dict, List, TYPE_CHECKING, Tuple, Union

import numpy as np
from PySide6 import QtCore, QtGui, QtWidgets

import VeraGrid.Gui.gui_functions as gf
import VeraGridEngine.Simulations as sim
import VeraGridEngine.Devices as dev
from VeraGrid.Gui.Diagrams.generic_graphics import is_dark_mode
from VeraGrid.Gui.Settings.ai_connection_settings_ui import Ui_AiConnectionSettingsWidget
from VeraGrid.Gui.Settings.branch_rating_settings_ui import Ui_BranchRatingSettingsWidget
from VeraGrid.Gui.Settings.cascading_settings_ui import Ui_CascadingSettingsWidget
from VeraGrid.Gui.Settings.clustering_settings_ui import Ui_ClusteringSettingsWidget
from VeraGrid.Gui.Settings.contingencies_settings_ui import Ui_ContingenciesSettingsWidget
from VeraGrid.Gui.Settings.cpf_settings_ui import Ui_CpfSettingsWidget
from VeraGrid.Gui.Settings.emt_settings_ui import Ui_EmtSettingsWidget
from VeraGrid.Gui.Settings.emt_small_signal_settings_ui import Ui_EmtSmallSignalSettingsWidget
from VeraGrid.Gui.Settings.general_settings_ui import Ui_GeneralSettingsWidget
from VeraGrid.Gui.Settings.grid_reduction_settings_ui import Ui_GridReductionSettingsWidget
from VeraGrid.Gui.Settings.harmonics_settings_ui import Ui_HarmonicsSettingsWidget
from VeraGrid.Gui.Settings.investments_settings_ui import Ui_InvestmentsSettingsWidget
from VeraGrid.Gui.Settings.linear_settings_ui import Ui_LinearSettingsWidget
from VeraGrid.Gui.Settings.nodal_capacity_settings_ui import Ui_NodalCapacitySettingsWidget
from VeraGrid.Gui.Settings.node_grouping_settings_ui import Ui_NodeGroupingSettingsWidget
from VeraGrid.Gui.Settings.ntc_linear_settings_ui import Ui_NtcLinearSettingsWidget
from VeraGrid.Gui.Settings.ntc_optimization_settings_ui import Ui_NtcOptimizationSettingsWidget
from VeraGrid.Gui.Settings.opf_general_settings_ui import Ui_OpfGeneralSettingsWidget
from VeraGrid.Gui.Settings.opf_linear_settings_ui import Ui_OpfLinearSettingsWidget
from VeraGrid.Gui.Settings.opf_nonlinear_settings_ui import Ui_OpfNonlinearSettingsWidget
from VeraGrid.Gui.Settings.power_flow_settings_ui import Ui_PowerFlowSettingsWidget
from VeraGrid.Gui.Settings.reliability_settings_ui import Ui_ReliabilitySettingsWidget
from VeraGrid.Gui.Settings.rms_settings_ui import Ui_RmsSettingsWidget
from VeraGrid.Gui.Settings.rms_small_signal_settings_ui import Ui_RmsSmallSignalSettingsWidget
from VeraGrid.Gui.Settings.sddp_settings_ui import Ui_SddpSettingsWidget
from VeraGrid.Gui.Settings.settings_window_ui import Ui_SettingsWindow
from VeraGrid.Gui.Settings.state_estimation_settings_ui import Ui_StateEstimationSettingsWidget
from VeraGrid.Gui.Settings.stochastic_settings_ui import Ui_StochasticSettingsWidget
from VeraGrid.Gui.Settings.transfer_settings_ui import Ui_TransferSettingsWidget
from VeraGrid.Gui.i18n import (
    ApplicationLanguage,
    get_language_display_text,
    get_language_flag_icon_path,
)
from VeraGridEngine.Compilers.Gslv.activation import GSLV_AVAILABLE
from VeraGridEngine.Compilers.circuit_to_pgm import PGM_AVAILABLE
from VeraGridEngine.Utils.MIP.selected_interface import (
    get_available_mip_frameworks,
    get_available_mip_solvers,
)
from VeraGridEngine.enumerations import (
    AvailableTransferMode,
    BranchImpedanceMode,
    ContingencyFilteringMethods,
    ContingencyMethod,
    DeviceType,
    DynamicIntegrationMethod,
    EmtInitializationMethod,
    EmtProblemTypes,
    EmtSolverTypes,
    EngineType,
    InvestmentEvaluationMethod,
    InvestmentsEvaluationObjectives,
    MIPFramework,
    MIPSolvers,
    NodalCapacityMethod,
    OpfDispatchMode,
    ReliabilityMode,
    RmsInitializationMethod,
    RmsProblemTypes,
    SmallSignalEmtBuildTypes,
    SolverType,
    SparseSolver,
    TimeGrouping,
    ZonalGrouping,
)
from VeraGridEngine.Simulations.EMT.solvers.structural_compiled_solver import StructuralCompiledWarmupPolicy

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


def get_valid_controls_start_tolerance_index(
    tolerance_idx: int,
    controls_start_tolerance_idx: int,
    controls_start_tolerance_min_idx: int,
) -> int:
    """
    Keep the controls activation tolerance above the solver tolerance.

    :param tolerance_idx: Solver tolerance exponent shown as ``1e-idx``.
    :param controls_start_tolerance_idx: Controls activation exponent shown as ``1e-idx``.
    :param controls_start_tolerance_min_idx: Minimum exponent allowed by the GUI spin box.
    :return: Valid controls activation exponent.
    """
    if controls_start_tolerance_idx > tolerance_idx:
        # The GUI stores exponents, so ``tol * 100`` means subtracting two decades.
        adjusted_idx: int = tolerance_idx - 2

        # Clamp to the spin box minimum because the GUI cannot represent values larger than ``1e-1``.
        if adjusted_idx < controls_start_tolerance_min_idx:
            adjusted_idx = controls_start_tolerance_min_idx
        else:
            pass

        return adjusted_idx
    else:
        return controls_start_tolerance_idx


class SettingsWindow(QtWidgets.QWidget):
    """
    Detachable main tab widget hosting all VeraGrid simulation and application settings pages.
    """

    def __init__(self,
                 main_gui: VeraGridMainGUI | None = None,
                 parent: QtWidgets.QWidget | None = None) -> None:
        """
        Initialize the settings widget, load all setting page widgets, and bind tree navigation.

        :param main_gui: Main VeraGrid window used for action sync and callbacks.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QWidget.__init__(self, parent)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.ui: Ui_SettingsWindow = Ui_SettingsWindow()
        self.ui.setupUi(self)
        self._main_gui: VeraGridMainGUI | None = main_gui

        # Instantiate each settings page widget and its generated UI wrapper.
        self.general_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.general_ui: Ui_GeneralSettingsWidget = Ui_GeneralSettingsWidget()
        self.general_ui.setupUi(self.general_widget)

        self.ai_connection_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.ai_connection_ui: Ui_AiConnectionSettingsWidget = Ui_AiConnectionSettingsWidget()
        self.ai_connection_ui.setupUi(self.ai_connection_widget)

        self.power_flow_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.power_flow_ui: Ui_PowerFlowSettingsWidget = Ui_PowerFlowSettingsWidget()
        self.power_flow_ui.setupUi(self.power_flow_widget)

        self.linear_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.linear_ui: Ui_LinearSettingsWidget = Ui_LinearSettingsWidget()
        self.linear_ui.setupUi(self.linear_widget)

        self.harmonics_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.harmonics_ui: Ui_HarmonicsSettingsWidget = Ui_HarmonicsSettingsWidget()
        self.harmonics_ui.setupUi(self.harmonics_widget)

        self.contingencies_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.contingencies_ui: Ui_ContingenciesSettingsWidget = Ui_ContingenciesSettingsWidget()
        self.contingencies_ui.setupUi(self.contingencies_widget)

        self.cpf_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.cpf_ui: Ui_CpfSettingsWidget = Ui_CpfSettingsWidget()
        self.cpf_ui.setupUi(self.cpf_widget)

        self.se_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.se_ui: Ui_StateEstimationSettingsWidget = Ui_StateEstimationSettingsWidget()
        self.se_ui.setupUi(self.se_widget)

        self.opf_general_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.opf_general_ui: Ui_OpfGeneralSettingsWidget = Ui_OpfGeneralSettingsWidget()
        self.opf_general_ui.setupUi(self.opf_general_widget)

        self.opf_linear_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.opf_linear_ui: Ui_OpfLinearSettingsWidget = Ui_OpfLinearSettingsWidget()
        self.opf_linear_ui.setupUi(self.opf_linear_widget)

        self.opf_nonlinear_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.opf_nonlinear_ui: Ui_OpfNonlinearSettingsWidget = Ui_OpfNonlinearSettingsWidget()
        self.opf_nonlinear_ui.setupUi(self.opf_nonlinear_widget)

        self.sddp_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.sddp_ui: Ui_SddpSettingsWidget = Ui_SddpSettingsWidget()
        self.sddp_ui.setupUi(self.sddp_widget)

        self.ntc_linear_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.ntc_linear_ui: Ui_NtcLinearSettingsWidget = Ui_NtcLinearSettingsWidget()
        self.ntc_linear_ui.setupUi(self.ntc_linear_widget)

        self.ntc_optimization_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.ntc_optimization_ui: Ui_NtcOptimizationSettingsWidget = Ui_NtcOptimizationSettingsWidget()
        self.ntc_optimization_ui.setupUi(self.ntc_optimization_widget)

        self.nodal_capacity_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.nodal_capacity_ui: Ui_NodalCapacitySettingsWidget = Ui_NodalCapacitySettingsWidget()
        self.nodal_capacity_ui.setupUi(self.nodal_capacity_widget)

        self.transfer_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.transfer_ui: Ui_TransferSettingsWidget = Ui_TransferSettingsWidget()
        self.transfer_ui.setupUi(self.transfer_widget)

        self.rms_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.rms_ui: Ui_RmsSettingsWidget = Ui_RmsSettingsWidget()
        self.rms_ui.setupUi(self.rms_widget)

        self.rms_small_signal_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.rms_small_signal_ui: Ui_RmsSmallSignalSettingsWidget = Ui_RmsSmallSignalSettingsWidget()
        self.rms_small_signal_ui.setupUi(self.rms_small_signal_widget)

        self.emt_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.emt_ui: Ui_EmtSettingsWidget = Ui_EmtSettingsWidget()
        self.emt_ui.setupUi(self.emt_widget)

        self.emt_small_signal_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.emt_small_signal_ui: Ui_EmtSmallSignalSettingsWidget = Ui_EmtSmallSignalSettingsWidget()
        self.emt_small_signal_ui.setupUi(self.emt_small_signal_widget)

        self.clustering_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.clustering_ui: Ui_ClusteringSettingsWidget = Ui_ClusteringSettingsWidget()
        self.clustering_ui.setupUi(self.clustering_widget)

        self.node_grouping_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.node_grouping_ui: Ui_NodeGroupingSettingsWidget = Ui_NodeGroupingSettingsWidget()
        self.node_grouping_ui.setupUi(self.node_grouping_widget)

        self.investments_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.investments_ui: Ui_InvestmentsSettingsWidget = Ui_InvestmentsSettingsWidget()
        self.investments_ui.setupUi(self.investments_widget)

        self.stochastic_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.stochastic_ui: Ui_StochasticSettingsWidget = Ui_StochasticSettingsWidget()
        self.stochastic_ui.setupUi(self.stochastic_widget)

        self.cascading_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.cascading_ui: Ui_CascadingSettingsWidget = Ui_CascadingSettingsWidget()
        self.cascading_ui.setupUi(self.cascading_widget)

        self.reliability_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.reliability_ui: Ui_ReliabilitySettingsWidget = Ui_ReliabilitySettingsWidget()
        self.reliability_ui.setupUi(self.reliability_widget)

        self.grid_reduction_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.grid_reduction_ui: Ui_GridReductionSettingsWidget = Ui_GridReductionSettingsWidget()
        self.grid_reduction_ui.setupUi(self.grid_reduction_widget)

        self.branch_rating_widget: QtWidgets.QWidget = QtWidgets.QWidget(self)
        self.branch_rating_ui: Ui_BranchRatingSettingsWidget = Ui_BranchRatingSettingsWidget()
        self.branch_rating_ui.setupUi(self.branch_rating_widget)

        self._page_entries: List[Tuple[QtWidgets.QWidget, Any, str]] = [
            (self.general_widget, self.general_ui, "General"),
            (self.ai_connection_widget, self.ai_connection_ui, "AI connection"),
            (self.power_flow_widget, self.power_flow_ui, "Power Flow"),
            (self.linear_widget, self.linear_ui, "Linear / PTDF"),
            (self.harmonics_widget, self.harmonics_ui, "Harmonics"),
            (self.cpf_widget, self.cpf_ui, "Continuation PF"),
            (self.contingencies_widget, self.contingencies_ui, "Contingencies"),
            (self.se_widget, self.se_ui, "State Estimation"),
            (self.opf_general_widget, self.opf_general_ui, "OPF General"),
            (self.opf_linear_widget, self.opf_linear_ui, "OPF Linear"),
            (self.opf_nonlinear_widget, self.opf_nonlinear_ui, "OPF Nonlinear"),
            (self.sddp_widget, self.sddp_ui, "SDDP"),
            (self.ntc_optimization_widget, self.ntc_optimization_ui, "NTC Optimization"),
            (self.ntc_linear_widget, self.ntc_linear_ui, "Linear NTC"),
            (self.transfer_widget, self.transfer_ui, "Area / Zone Transfer"),
            (self.nodal_capacity_widget, self.nodal_capacity_ui, "Nodal Hosting Capacity"),
            (self.rms_widget, self.rms_ui, "RMS Dynamics"),
            (self.rms_small_signal_widget, self.rms_small_signal_ui, "RMS Small-Signal"),
            (self.emt_widget, self.emt_ui, "EMT Dynamics"),
            (self.emt_small_signal_widget, self.emt_small_signal_ui, "EMT Small-Signal"),
            (self.clustering_widget, self.clustering_ui, "Clustering"),
            (self.node_grouping_widget, self.node_grouping_ui, "Node Grouping"),
            (self.investments_widget, self.investments_ui, "Investments"),
            (self.stochastic_widget, self.stochastic_ui, "Stochastic PF"),
            (self.cascading_widget, self.cascading_ui, "Cascading"),
            (self.reliability_widget, self.reliability_ui, "Reliability"),
            (self.grid_reduction_widget, self.grid_reduction_ui, "Grid Reduction"),
            (self.branch_rating_widget, self.branch_rating_ui, "Branch Rating"),
        ]

        self._widget_to_index: Dict[QtWidgets.QWidget, int] = dict()
        page_widget: QtWidgets.QWidget
        _page_ui: Any
        _title: str
        for idx, (page_widget, _page_ui, _title) in enumerate(self._page_entries):
            self.ui.settingsStackedWidget.addWidget(page_widget)
            self._widget_to_index[page_widget] = idx
            self._normalize_page_header_icons(page_widget=page_widget)

        # Build the hierarchical settings tree; every node (parent and child) carries an icon.
        self._tree_items_titles: List[Tuple[QtWidgets.QTreeWidgetItem, str]] = list()

        general_node = self._add_tree_item(None, QtCore.QT_TR_NOOP("General"), ":/Icons/icons/settings.png", self.general_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("AI connection"), ":/Icons/icons/message.png", self.ai_connection_widget)

        self._add_tree_item(None, QtCore.QT_TR_NOOP("Power Flow"), ":/Icons/icons/pf.png", self.power_flow_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Linear / PTDF"), ":/Icons/icons/ptdf.png", self.linear_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Harmonics"), ":/Icons/icons/harmonics_3ph.png", self.harmonics_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Continuation PF"), ":/Icons/icons/continuation_power_flow.png", self.cpf_widget)

        self._add_tree_item(None, QtCore.QT_TR_NOOP("Contingencies"), ":/Icons/icons/otdf.png", self.contingencies_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("State Estimation"), ":/Icons/icons/SE.png", self.se_widget)

        opf_node = self._add_tree_item(None, QtCore.QT_TR_NOOP("Optimal Power Flow"), ":/Icons/icons/dcopf.png", self.opf_general_widget)
        self._add_tree_item(opf_node, QtCore.QT_TR_NOOP("General"), ":/Icons/icons/dcopf.png", self.opf_general_widget)
        self._add_tree_item(opf_node, QtCore.QT_TR_NOOP("Linear"), ":/Icons/icons/dcopf.png", self.opf_linear_widget)
        self._add_tree_item(opf_node, QtCore.QT_TR_NOOP("Nonlinear"), ":/Icons/icons/dcopf.png", self.opf_nonlinear_widget)

        self._add_tree_item(None, QtCore.QT_TR_NOOP("SDDP"), ":/Icons/icons/sddp.png", self.sddp_widget)

        ntc_node = self._add_tree_item(None, QtCore.QT_TR_NOOP("Net Transfer Capacity"), ":/Icons/icons/ntc_opf.png", self.ntc_optimization_widget)
        self._add_tree_item(ntc_node, QtCore.QT_TR_NOOP("Optimization"), ":/Icons/icons/ntc_opf.png", self.ntc_optimization_widget)
        self._add_tree_item(ntc_node, QtCore.QT_TR_NOOP("Linear"), ":/Icons/icons/atc.png", self.ntc_linear_widget)
        self._add_tree_item(ntc_node, QtCore.QT_TR_NOOP("Area / Zone Transfer"), ":/Icons/icons/area_transfer.png", self.transfer_widget)

        self._add_tree_item(None, QtCore.QT_TR_NOOP("Nodal Hosting Capacity"), ":/Icons/icons/nodal_capacity.png", self.nodal_capacity_widget)

        dyn_node = self._add_tree_item(None, QtCore.QT_TR_NOOP("Dynamics"), ":/Icons/icons/dyn.png", self.rms_widget)
        self._add_tree_item(dyn_node, QtCore.QT_TR_NOOP("RMS Dynamics"), ":/Icons/icons/dyn.png", self.rms_widget)
        self._add_tree_item(dyn_node, QtCore.QT_TR_NOOP("RMS Small-Signal"), ":/Icons/icons/ss_icon.png", self.rms_small_signal_widget)
        self._add_tree_item(dyn_node, QtCore.QT_TR_NOOP("EMT Dynamics"), ":/Icons/icons/dyn_emt.png", self.emt_widget)
        self._add_tree_item(dyn_node, QtCore.QT_TR_NOOP("EMT Small-Signal"), ":/Icons/icons/ss_emt_icon.png", self.emt_small_signal_widget)

        self._add_tree_item(None, QtCore.QT_TR_NOOP("Clustering"), ":/Icons/icons/clustering.png", self.clustering_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Node Grouping"), ":/Icons/icons/groups.png", self.node_grouping_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Investments"), ":/Icons/icons/investment.png", self.investments_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Stochastic PF"), ":/Icons/icons/stochastic_pf.png", self.stochastic_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Cascading"), ":/Icons/icons/blackout.png", self.cascading_widget)
        self._add_tree_item(None, QtCore.QT_TR_NOOP("Reliability"), ":/Icons/icons/reliability.png", self.reliability_widget)

        topo_node = self._add_tree_item(None, QtCore.QT_TR_NOOP("Topology"), ":/Icons/icons/grid_icon.png", self.grid_reduction_widget)
        self._add_tree_item(topo_node, QtCore.QT_TR_NOOP("Grid Reduction"), ":/Icons/icons/grid_reduction.png", self.grid_reduction_widget)
        self._add_tree_item(topo_node, QtCore.QT_TR_NOOP("Branch Rating"), ":/Icons/icons/rate_br.png", self.branch_rating_widget)

        self.ui.settingsTreeWidget.expandAll()
        self.ui.settingsTreeWidget.currentItemChanged.connect(self._on_tree_item_changed)
        self.ui.settingsTreeWidget.setCurrentItem(general_node)
        self.ui.settingsSplitter.setStretchFactor(0, 1)
        self.ui.settingsSplitter.setStretchFactor(1, 3)
        self.ui.settingsSplitter.setSizes([240, 720])

        self._initialize_controls()

    def _normalize_page_header_icons(self, page_widget: QtWidgets.QWidget) -> None:
        """
        Scale every header icon pixmap to 24x24 while preserving its aspect ratio.

        :param page_widget: Settings page widget whose icon labels should be normalized.
        :return: None.
        """
        lbl: QtWidgets.QLabel
        for lbl in page_widget.findChildren(QtWidgets.QLabel):
            px: QtGui.QPixmap = lbl.pixmap()
            if not px.isNull():
                lbl.setScaledContents(False)
                lbl.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
                lbl.setFixedSize(24, 24)
                lbl.setPixmap(
                    px.scaled(
                        24,
                        24,
                        QtCore.Qt.AspectRatioMode.KeepAspectRatio,
                        QtCore.Qt.TransformationMode.SmoothTransformation,
                    )
                )
            else:
                pass

    def _add_tree_item(
        self,
        parent: QtWidgets.QTreeWidgetItem | None,
        title: str,
        icon_path: str,
        target_widget: QtWidgets.QWidget,
    ) -> QtWidgets.QTreeWidgetItem:
        """
        Create one icon-decorated tree item mapped to a stacked settings page.

        :param parent: Optional parent tree item for nested sub-pages.
        :param title: Display label for the tree item.
        :param icon_path: Qt resource icon path.
        :param target_widget: Page widget displayed when this item is selected.
        :return: Created QTreeWidgetItem.
        """
        item: QtWidgets.QTreeWidgetItem = QtWidgets.QTreeWidgetItem([self.tr(title)])
        item.setIcon(0, QtGui.QIcon(icon_path))
        item.setData(0, QtCore.Qt.ItemDataRole.UserRole, self._widget_to_index[target_widget])
        if parent is None:
            self.ui.settingsTreeWidget.addTopLevelItem(item)
        else:
            parent.addChild(item)
        self._tree_items_titles.append((item, title))
        return item

    def _on_tree_item_changed(
        self,
        current: QtWidgets.QTreeWidgetItem | None,
        previous: QtWidgets.QTreeWidgetItem | None,
    ) -> None:
        """
        Switch the stacked settings page when the user selects a tree item.

        :param current: Newly selected tree item.
        :param previous: Previously selected tree item.
        :return: None.
        """
        del previous
        if current is not None:
            page_idx: Any = current.data(0, QtCore.Qt.ItemDataRole.UserRole)
            if isinstance(page_idx, int) and 0 <= page_idx < self.ui.settingsStackedWidget.count():
                self.ui.settingsStackedWidget.setCurrentIndex(page_idx)
            else:
                pass
        else:
            pass

    def _initialize_controls(self) -> None:
        """
        Populate combo-box models, default lists, and internal widget signal connections.

        :return: None.
        """
        # General settings
        engine_lst: List[EngineType] = [EngineType.VeraGrid]
        if GSLV_AVAILABLE:
            engine_lst.append(EngineType.GSLV)
        else:
            pass
        if PGM_AVAILABLE:
            engine_lst.append(EngineType.PGM)
        else:
            pass
        self.general_ui.engineComboBox.setModel(
            gf.ComboModel(enum_values=engine_lst, translate=self.tr)
        )
        self.general_ui.engineComboBox.setCurrentIndex(0)
        self.general_ui.dark_mode_checkBox.setChecked(is_dark_mode())
        self.general_ui.language_combo_box.setIconSize(QtCore.QSize(18, 18))
        self.refresh_language_combo_box_texts()

        # State estimation
        self.se_ui.se_solver_comboBox.setModel(
            gf.ComboModel(
                enum_values=[SolverType.NR, SolverType.LM, SolverType.GN],
                translate=self.tr,
            )
        )
        self.se_ui.se_solver_comboBox.setCurrentIndex(0)

        # Power flow
        self.power_flow_ui.solver_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    SolverType.NR,
                    SolverType.IWAMOTO,
                    SolverType.LM,
                    SolverType.PowellDogLeg,
                    SolverType.FASTDECOUPLED,
                    SolverType.HELM,
                    SolverType.GAUSS,
                    SolverType.LACPF,
                    SolverType.Linear,
                ],
                translate=self.tr,
            )
        )
        self.power_flow_ui.solver_comboBox.setCurrentIndex(0)
        self.power_flow_ui.tolerance_spinBox.valueChanged.connect(
            self.adjust_controls_start_tolerance
        )
        self.power_flow_ui.controls_start_tolerance_spinBox.valueChanged.connect(
            self.adjust_controls_start_tolerance
        )

        # Harmonics
        self.harmonics_ui.harmonics_use_spectra_checkBox.toggled.connect(
            self.harmonics_ui.harmonics_selection_widget.setDisabled
        )
        self.harmonics_ui.harmonics_add_order_pushButton.clicked.connect(
            self.add_harmonic_order
        )
        self.harmonics_ui.harmonics_remove_order_pushButton.clicked.connect(
            self.remove_harmonic_orders
        )
        order: float
        for order in (3.0, 5.0, 7.0, 11.0, 13.0):
            self.harmonics_ui.harmonics_order_doubleSpinBox.setValue(order)
            self.add_harmonic_order()
        self.harmonics_ui.harmonics_order_doubleSpinBox.setValue(3.0)

        # Transfer / NTC / Nodal capacity
        self.ntc_optimization_ui.transferMethodComboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    AvailableTransferMode.Generation,
                    AvailableTransferMode.InstalledPower,
                    AvailableTransferMode.Load,
                    AvailableTransferMode.GenerationAndLoad,
                ],
                translate=self.tr,
            )
        )
        self.ntc_optimization_ui.transferMethodComboBox.setCurrentIndex(1)

        exchange_places_mdl: gf.ComboModel = gf.ComboModel(
            enum_values=[
                DeviceType.AreaDevice,
                DeviceType.ZoneDevice,
                DeviceType.SubstationDevice,
                DeviceType.CountryDevice,
            ],
            translate=self.tr,
        )
        self.transfer_ui.fromComboBox.setModel(exchange_places_mdl)
        self.transfer_ui.fromComboBox.setCurrentIndex(0)
        self.transfer_ui.toComboBox.setModel(exchange_places_mdl)
        self.transfer_ui.toComboBox.setCurrentIndex(0)

        self.nodal_capacity_ui.nodal_capacity_method_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    NodalCapacityMethod.LinearOptimization,
                    NodalCapacityMethod.NonlinearOptimization,
                    NodalCapacityMethod.CPF,
                ],
                translate=self.tr,
            )
        )

        # OPF
        self.opf_general_ui.lpf_solver_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    SolverType.LINEAR_OPF,
                    SolverType.NONLINEAR_OPF,
                    SolverType.GREEDY_DISPATCH_OPF,
                ],
                translate=self.tr,
            )
        )
        self.opf_linear_ui.opfDispatchModeComboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    OpfDispatchMode.Normal,
                    OpfDispatchMode.UnitCommitment,
                    OpfDispatchMode.InterAreaRedispatch,
                    OpfDispatchMode.GenerationExpansionPlanning,
                ],
                translate=self.tr,
            )
        )
        self.opf_linear_ui.mip_framework_comboBox.setModel(
            gf.ComboModel(enum_values=get_available_mip_frameworks(), translate=self.tr)
        )
        self.opf_linear_ui.mip_solver_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    MIPSolvers.HIGHS,
                    MIPSolvers.SCIP,
                    MIPSolvers.CPLEX,
                    MIPSolvers.GUROBI,
                    MIPSolvers.XPRESS,
                    MIPSolvers.CBC,
                    MIPSolvers.PDLP,
                ],
                translate=self.tr,
            )
        )
        self.opf_linear_ui.mip_framework_comboBox.currentIndexChanged.connect(
            self.update_available_mip_solvers
        )
        self.opf_nonlinear_ui.ips_method_comboBox.setModel(
            gf.ComboModel(enum_values=[SolverType.NR, SolverType.NR_PC], translate=self.tr)
        )
        self.opf_linear_ui.opf_time_grouping_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    TimeGrouping.NoGrouping,
                    TimeGrouping.Monthly,
                    TimeGrouping.Weekly,
                    TimeGrouping.Daily,
                    TimeGrouping.Hourly,
                ],
                translate=self.tr,
            )
        )
        zonal_grouping_values: List[ZonalGrouping] = [
            ZonalGrouping.NoGrouping,
            ZonalGrouping.All,
            ZonalGrouping.BiddingZone,
            ZonalGrouping.Area,
            ZonalGrouping.Zone,
            ZonalGrouping.Country,
            ZonalGrouping.Region,
            ZonalGrouping.Community,
            ZonalGrouping.Municipality,
            ZonalGrouping.Substation,
            ZonalGrouping.VoltageLevel,
        ]
        self.opf_linear_ui.opfZonalGroupByComboBox.setModel(
            gf.ComboModel(enum_values=zonal_grouping_values, translate=self.tr)
        )

        # SDDP
        self.sddp_ui.sddp_time_grouping_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    TimeGrouping.NoGrouping,
                    TimeGrouping.Monthly,
                    TimeGrouping.Weekly,
                    TimeGrouping.Daily,
                    TimeGrouping.Hourly,
                ],
                translate=self.tr,
            )
        )
        self.sddp_ui.sddp_time_grouping_comboBox.setCurrentIndex(3)
        self.sddp_ui.sddp_zonal_grouping_comboBox.setModel(
            gf.ComboModel(enum_values=zonal_grouping_values, translate=self.tr)
        )
        self.sddp_ui.sddp_zonal_grouping_comboBox.setCurrentIndex(0)
        self.sddp_ui.sddp_dispatch_mode_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    OpfDispatchMode.Normal,
                    OpfDispatchMode.UnitCommitment,
                    OpfDispatchMode.InterAreaRedispatch,
                    OpfDispatchMode.GenerationExpansionPlanning,
                ],
                translate=self.tr,
            )
        )
        self.sddp_ui.sddp_dispatch_mode_comboBox.setCurrentIndex(0)

        # CPF
        self.cpf_ui.vc_stop_at_comboBox.setModel(
            gf.ComboModel(
                enum_values=[sim.CpfStopAt.Nose, sim.CpfStopAt.ExtraOverloads],
                translate=self.tr,
            )
        )
        self.cpf_ui.vc_stop_at_comboBox.setCurrentIndex(0)

        # Contingencies
        self.contingencies_ui.contingencyEngineComboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    ContingencyMethod.PowerFlow,
                    ContingencyMethod.Linear,
                    ContingencyMethod.PTDF_scan,
                ],
                translate=self.tr,
            )
        )
        contingency_pf_solver_items: List[Tuple[str, SolverType | None]] = [
            ("Use Power Flow tab", None),
            (SolverType.Linear.value, SolverType.Linear),
            (SolverType.NR.value, SolverType.NR),
            (SolverType.IWAMOTO.value, SolverType.IWAMOTO),
            (SolverType.LM.value, SolverType.LM),
            (SolverType.PowellDogLeg.value, SolverType.PowellDogLeg),
            (SolverType.FASTDECOUPLED.value, SolverType.FASTDECOUPLED),
            (SolverType.HELM.value, SolverType.HELM),
            (SolverType.GAUSS.value, SolverType.GAUSS),
            (SolverType.LACPF.value, SolverType.LACPF),
        ]
        self.contingencies_ui.contingencyBaseSolverComboBox.setModel(
            gf.ComboModel(text_items=contingency_pf_solver_items, translate=self.tr)
        )
        self.contingencies_ui.contingencySolverComboBox.setModel(
            gf.ComboModel(text_items=contingency_pf_solver_items, translate=self.tr)
        )
        self.contingencies_ui.contingencyEngineComboBox.currentIndexChanged.connect(
            self.on_contingency_engine_changed
        )
        self.on_contingency_engine_changed()
        self.contingencies_ui.contingency_filter_by_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    ContingencyFilteringMethods.AllActive,
                    ContingencyFilteringMethods.Country,
                    ContingencyFilteringMethods.Community,
                    ContingencyFilteringMethods.Region,
                    ContingencyFilteringMethods.Municipality,
                    ContingencyFilteringMethods.Area,
                    ContingencyFilteringMethods.Zone,
                    ContingencyFilteringMethods.SensitiveToMonitored,
                ],
                translate=self.tr,
            )
        )

        # ML / Stochastic / Investments / Reliability
        self.stochastic_ui.stochastic_pf_method_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    sim.StochasticPowerFlowType.LatinHypercube,
                    sim.StochasticPowerFlowType.MonteCarlo,
                ],
                translate=self.tr,
            )
        )
        self.investments_ui.investment_evaluation_method_ComboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    InvestmentEvaluationMethod.CBA_PINT_TOOT,
                    InvestmentEvaluationMethod.PINT_TOOT_NSGA3,
                    InvestmentEvaluationMethod.NSGA3,
                    InvestmentEvaluationMethod.MVRSM,
                    InvestmentEvaluationMethod.MixedVariableGA,
                ],
                translate=self.tr,
            )
        )
        self.investments_ui.investment_evaluation_objfunc_ComboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    InvestmentsEvaluationObjectives.PowerFlow,
                    InvestmentsEvaluationObjectives.TimeSeriesPowerFlow,
                    InvestmentsEvaluationObjectives.LinearOptimalPowerFlowTimeSeries,
                    InvestmentsEvaluationObjectives.OptimalPowerFlowThenPowerFlowTimeSeries,
                    InvestmentsEvaluationObjectives.GenerationAdequacy,
                    InvestmentsEvaluationObjectives.SimpleDispatch,
                ],
                translate=self.tr,
            )
        )
        self.reliability_ui.reliability_method_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    ReliabilityMode.GenerationAdequacy,
                    ReliabilityMode.GridMetrics,
                ],
                translate=self.tr,
            )
        )

        # RMS
        self.rms_ui.rms_integration_method_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    DynamicIntegrationMethod.DaeBackEuler,
                    DynamicIntegrationMethod.DaeTrapezoidal,
                    DynamicIntegrationMethod.DaeMidpoint,
                    DynamicIntegrationMethod.DaeAdaptiveBdf12,
                    DynamicIntegrationMethod.DaeAdaptiveBdf15,
                ],
                translate=self.tr,
            )
        )
        self.rms_ui.rms_initialization_method_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    RmsInitializationMethod.Explicit,
                    RmsInitializationMethod.PseudoTransient,
                    RmsInitializationMethod.ConsistentNewton,
                    RmsInitializationMethod.Auto,
                ],
                translate=self.tr,
            )
        )
        self.rms_ui.rms_problem_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    RmsProblemTypes.PowerBalance,
                    RmsProblemTypes.PowerBalanceVectorized,
                ],
                translate=self.tr,
            )
        )

        # Sparse LU solvers with a factorisation-reusing provider for the dynamic Newton corrections
        dynamic_sparse_solvers: List[SparseSolver] = [
            SparseSolver.CLU_Numba,
            SparseSolver.SuperLU,
            SparseSolver.KLU,
            SparseSolver.CLU,
            SparseSolver.Pardiso,
        ]
        self.rms_ui.rms_sparse_solver_comboBox.setModel(
            gf.ComboModel(enum_values=dynamic_sparse_solvers, translate=self.tr)
        )
        self.rms_ui.rms_bdf_linear_solver_comboBox.setModel(
            gf.ComboModel(
                text_items=[("sparse", "sparse"), ("dense", "dense"), ("gmres", "gmres")],
                translate=self.tr,
            )
        )

        # EMT
        self.emt_ui.emt_integration_method_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    DynamicIntegrationMethod.DaeTrapezoidal,
                    DynamicIntegrationMethod.DaeBackEuler,
                    DynamicIntegrationMethod.DaeBDF2,
                ],
                translate=self.tr,
            )
        )
        self.emt_ui.emt_initialization_method_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    EmtInitializationMethod.Explicit,
                    EmtInitializationMethod.ConsistentNewton,
                    EmtInitializationMethod.PseudoTransient,
                    EmtInitializationMethod.Auto,
                ],
                translate=self.tr,
            )
        )
        self.emt_ui.emt_problem_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    EmtProblemTypes.CurrentBalance,
                ],
                translate=self.tr,
            )
        )
        self.emt_ui.emt_solver_type_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    EmtSolverTypes.Symbolic,
                    EmtSolverTypes.StructuralAD,
                    EmtSolverTypes.StructuralCompiled,
                    EmtSolverTypes.Automatic,
                ],
                translate=self.tr,
            )
        )
        # The EMT combos start on the EmtOptions defaults so GUI and scripting runs match
        self.emt_ui.emt_initialization_method_comboBox.setCurrentIndex(
            self.emt_ui.emt_initialization_method_comboBox.findData(EmtInitializationMethod.Auto)
        )
        self.emt_ui.emt_solver_type_comboBox.setCurrentIndex(
            self.emt_ui.emt_solver_type_comboBox.findData(EmtSolverTypes.StructuralAD)
        )
        self.emt_ui.emt_sparse_solver_comboBox.setModel(
            gf.ComboModel(enum_values=dynamic_sparse_solvers, translate=self.tr)
        )
        self.emt_ui.emt_compiled_warmup_policy_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    StructuralCompiledWarmupPolicy.Adaptive,
                    StructuralCompiledWarmupPolicy.Off,
                    StructuralCompiledWarmupPolicy.Full,
                ],
                translate=self.tr,
            )
        )
        self.emt_small_signal_ui.emt_sss_build_type_comboBox.setModel(
            gf.ComboModel(
                enum_values=[
                    SmallSignalEmtBuildTypes.Arnoldi,
                    SmallSignalEmtBuildTypes.HybridArnoldi,
                ],
                translate=self.tr,
            )
        )

        # Dynamic advanced settings start folded and unfold from their arrow header
        self.rms_ui.rms_advanced_frame.setVisible(False)
        self.rms_ui.rms_advanced_toolButton.toggled.connect(self.update_rms_advanced_section)
        self.emt_ui.emt_advanced_frame.setVisible(False)
        self.emt_ui.emt_advanced_toolButton.toggled.connect(self.update_emt_advanced_section)
        self.emt_small_signal_ui.emt_sss_advanced_frame.setVisible(False)
        self.emt_small_signal_ui.emt_sss_advanced_toolButton.toggled.connect(self.update_emt_sss_advanced_section)

        # The Floquet target frequency is optional: its value only applies when checked
        self.emt_small_signal_ui.emt_sss_target_frequency_checkBox.toggled.connect(
            self.emt_small_signal_ui.emt_sss_target_frequency_spinBox.setEnabled
        )

        # Settings that only apply to one integration method or solver backend follow that selection
        self.rms_ui.rms_integration_method_comboBox.currentIndexChanged.connect(self.update_rms_bdf_settings_state)
        self.update_rms_bdf_settings_state()
        self.emt_ui.emt_solver_type_comboBox.currentIndexChanged.connect(self.update_emt_compiled_warmup_state)
        self.update_emt_compiled_warmup_state()
        self.emt_ui.emt_initialization_method_comboBox.currentIndexChanged.connect(
            self.update_emt_initialization_settings_state
        )
        self.update_emt_initialization_settings_state()

        # The adaptive BDF minimum and initial steps may not exceed the maximum step
        self.rms_ui.rms_bdf_max_step_spinBox.valueChanged.connect(self.update_rms_bdf_step_limits)
        self.update_rms_bdf_step_limits()

        # Grid reduction
        mdl = gf.get_list_model(
            [DeviceType.LineDevice.value, DeviceType.SwitchDevice.value],
            checks=True,
        )
        self.grid_reduction_ui.removeByTypeListView.setModel(mdl)

        # Engine-dependent solver options
        self.general_ui.engineComboBox.currentIndexChanged.connect(
            self.modify_ui_options_according_to_the_engine
        )
        self.modify_ui_options_according_to_the_engine()

    # ------------------------------------------------------------------
    # Window lifecycle & translation
    # ------------------------------------------------------------------

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        """
        Synchronize the main toolbar action state when the settings tab becomes visible.

        :param event: Qt show event.
        :return: None.
        """
        QtWidgets.QWidget.showEvent(self, event)
        total_width: int = self.ui.settingsSplitter.width()
        if total_width > 0:
            tree_width: int = max(180, total_width // 4)
            if tree_width > total_width // 3:
                tree_width = total_width // 3
            else:
                pass
            self.ui.settingsSplitter.setSizes([tree_width, max(1, total_width - tree_width)])
        else:
            pass

    def hideEvent(self, event: QtGui.QHideEvent) -> None:
        """
        Handle Qt hide events for the settings widget.

        :param event: Qt hide event.
        :return: None.
        """
        QtWidgets.QWidget.hideEvent(self, event)

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        """
        Forward close events to QtWidgets.QWidget when closed directly.

        :param event: Qt close event.
        :return: None.
        """
        QtWidgets.QWidget.closeEvent(self, event)

    def retranslate_ui(self) -> None:
        """
        Reapply Qt translations to the settings window, tree items, and all setting pages.

        :return: None.
        """
        self.ui.retranslateUi(self)
        page_widget: QtWidgets.QWidget
        page_ui: Any
        _title: str
        for page_widget, page_ui, _title in self._page_entries:
            page_ui.retranslateUi(page_widget)
        if self.ai_connection_ui.connect_button.isEnabled():
            self.ai_connection_ui.status_label.setText(self.tr("Disconnected"))
        else:
            self.ai_connection_ui.status_label.setText(self.tr("Connected"))
        item: QtWidgets.QTreeWidgetItem
        title: str
        for item, title in self._tree_items_titles:
            item.setText(0, self.tr(title))
        self.refresh_language_combo_box_texts()

    # ------------------------------------------------------------------
    # Language & Theme helpers
    # ------------------------------------------------------------------

    def get_selected_language(self) -> ApplicationLanguage:
        """
        Return the language currently selected in the settings selector.

        :return: Selected application language enum value.
        """
        selected_data: Any = self.general_ui.language_combo_box.currentData()
        if isinstance(selected_data, ApplicationLanguage):
            return selected_data
        else:
            return ApplicationLanguage.SYSTEM

    def set_selected_language(self, language: ApplicationLanguage) -> None:
        """
        Select a language in the settings selector without triggering a reload loop.

        :param language: Target application language.
        :return: None.
        """
        target_index: int = self.general_ui.language_combo_box.findData(language)
        if target_index < 0:
            target_index = 0
        else:
            pass
        self.general_ui.language_combo_box.blockSignals(True)
        self.general_ui.language_combo_box.setCurrentIndex(target_index)
        self.general_ui.language_combo_box.blockSignals(False)

    def refresh_language_combo_box_texts(self) -> None:
        """
        Rebuild the language selector labels in the currently active language.

        :return: None.
        """
        current_language: ApplicationLanguage = self.get_selected_language()
        available_languages: List[ApplicationLanguage] = [
            ApplicationLanguage.SYSTEM,
            ApplicationLanguage.ENGLISH,
            ApplicationLanguage.SPANISH,
            ApplicationLanguage.CATALAN,
            ApplicationLanguage.BASQUE,
            ApplicationLanguage.GALICIAN,
            ApplicationLanguage.ITALIAN,
            ApplicationLanguage.PORTUGUESE,
            ApplicationLanguage.FRENCH,
            ApplicationLanguage.GERMAN,
            ApplicationLanguage.DUTCH,
            ApplicationLanguage.GREEK,
            ApplicationLanguage.CHINESE,
            ApplicationLanguage.CANTONESE,
            ApplicationLanguage.JAPANESE,
            ApplicationLanguage.KOREAN,
            ApplicationLanguage.HINDI,
            ApplicationLanguage.POLISH,
            ApplicationLanguage.ARABIC,
            ApplicationLanguage.TURKISH,
        ]

        self.general_ui.language_label.setText(self.tr("Language"))
        self.general_ui.language_combo_box.blockSignals(True)
        self.general_ui.language_combo_box.clear()

        language: ApplicationLanguage
        for language in available_languages:
            display_text: str = get_language_display_text(language, self.tr)
            self.general_ui.language_combo_box.addItem(
                QtGui.QIcon(get_language_flag_icon_path(language)),
                display_text,
                language,
            )

        selected_index: int = self.general_ui.language_combo_box.findData(current_language)
        if selected_index >= 0:
            self.general_ui.language_combo_box.setCurrentIndex(selected_index)
        else:
            self.general_ui.language_combo_box.setCurrentIndex(0)

        self.general_ui.language_combo_box.blockSignals(False)

    def is_dark_mode_checked(self) -> bool:
        """
        Return whether dark mode is checked in the general settings page.

        :return: True if dark mode is checked.
        """
        return self.general_ui.dark_mode_checkBox.isChecked()

    def set_dark_mode_checked(self, checked: bool) -> None:
        """
        Set the dark mode checkbox state.

        :param checked: Target checked state.
        :return: None.
        """
        self.general_ui.dark_mode_checkBox.setChecked(checked)

    # ------------------------------------------------------------------
    # Dynamic UI updates
    # ------------------------------------------------------------------

    def get_selected_engine(self) -> EngineType:
        """
        Return the selected calculation engine.

        :return: Selected EngineType.
        """
        return self.general_ui.engineComboBox.currentData()

    def modify_ui_options_according_to_the_engine(self) -> None:
        """
        Update solver combo-boxes when the selected calculation engine changes.

        :return: None.
        """
        eng: EngineType = self.get_selected_engine()

        if eng == EngineType.GSLV:
            self.opf_general_ui.lpf_solver_comboBox.setModel(
                gf.ComboModel(
                    enum_values=[
                        SolverType.LINEAR_OPF,
                        SolverType.NONLINEAR_OPF,
                        SolverType.GREEDY_DISPATCH_OPF,
                    ],
                    translate=self.tr,
                )
            )
            self.power_flow_ui.solver_comboBox.setModel(
                gf.ComboModel(
                    enum_values=[
                        SolverType.NR,
                        SolverType.IWAMOTO,
                        SolverType.LM,
                        SolverType.FASTDECOUPLED,
                        SolverType.HELM,
                        SolverType.GAUSS,
                        SolverType.LACPF,
                        SolverType.Linear,
                    ],
                    translate=self.tr,
                )
            )
            self.power_flow_ui.solver_comboBox.setCurrentIndex(0)
            self.update_available_mip_solvers()

        elif eng == EngineType.VeraGrid:
            self.opf_general_ui.lpf_solver_comboBox.setModel(
                gf.ComboModel(
                    enum_values=[
                        SolverType.LINEAR_OPF,
                        SolverType.NONLINEAR_OPF,
                        SolverType.GREEDY_DISPATCH_OPF,
                    ],
                    translate=self.tr,
                )
            )
            self.power_flow_ui.solver_comboBox.setModel(
                gf.ComboModel(
                    enum_values=[
                        SolverType.NR,
                        SolverType.IWAMOTO,
                        SolverType.LM,
                        SolverType.PowellDogLeg,
                        SolverType.FASTDECOUPLED,
                        SolverType.HELM,
                        SolverType.GAUSS,
                        SolverType.LACPF,
                        SolverType.Linear,
                    ],
                    translate=self.tr,
                )
            )
            self.power_flow_ui.solver_comboBox.setCurrentIndex(0)
            self.update_available_mip_solvers()

        elif eng == EngineType.PGM:
            self.opf_general_ui.lpf_solver_comboBox.setModel(
                gf.ComboModel(
                    enum_values=[
                        SolverType.LINEAR_OPF,
                        SolverType.GREEDY_DISPATCH_OPF,
                    ],
                    translate=self.tr,
                )
            )
            self.power_flow_ui.solver_comboBox.setModel(
                gf.ComboModel(
                    enum_values=[
                        SolverType.NR,
                        SolverType.BFS,
                        SolverType.BFS_linear,
                        SolverType.Constant_Impedance_linear,
                    ],
                    translate=self.tr,
                )
            )
            self.power_flow_ui.solver_comboBox.setCurrentIndex(0)
        else:
            pass

    def update_available_mip_solvers(self) -> None:
        """
        Refresh the MIP solver combo-box options based on the selected MIP framework.

        :return: None.
        """
        current_mip_framework: Any = self.opf_linear_ui.mip_framework_comboBox.currentData()
        if not isinstance(current_mip_framework, MIPFramework):
            return
        else:
            pass
        mip_solvers: List[str] = get_available_mip_solvers(tpe=current_mip_framework)
        mip_solver_enums: List[MIPSolvers] = list()
        mip_solver_lookup: Dict[str, MIPSolvers] = {solver.value: solver for solver in MIPSolvers}
        solver_name: str
        for solver_name in mip_solvers:
            mip_solver: MIPSolvers | None = mip_solver_lookup.get(solver_name, None)
            if mip_solver is None:
                pass
            else:
                mip_solver_enums.append(mip_solver)

        if len(mip_solver_enums) == 0:
            mip_solver_enums.append(MIPSolvers.HIGHS)
        else:
            pass

        self.opf_linear_ui.mip_solver_comboBox.setModel(
            gf.ComboModel(enum_values=mip_solver_enums, translate=self.tr)
        )

    def update_rms_advanced_section(self, expanded: bool) -> None:
        """
        Unfold or fold the RMS advanced settings and point the header arrow accordingly.

        :param expanded: Whether the advanced settings must be visible.
        :return: None.
        """
        if expanded:
            self.rms_ui.rms_advanced_toolButton.setArrowType(QtCore.Qt.ArrowType.DownArrow)
        else:
            self.rms_ui.rms_advanced_toolButton.setArrowType(QtCore.Qt.ArrowType.RightArrow)
        self.rms_ui.rms_advanced_frame.setVisible(expanded)

    def update_emt_advanced_section(self, expanded: bool) -> None:
        """
        Unfold or fold the EMT advanced settings and point the header arrow accordingly.

        :param expanded: Whether the advanced settings must be visible.
        :return: None.
        """
        if expanded:
            self.emt_ui.emt_advanced_toolButton.setArrowType(QtCore.Qt.ArrowType.DownArrow)
        else:
            self.emt_ui.emt_advanced_toolButton.setArrowType(QtCore.Qt.ArrowType.RightArrow)
        self.emt_ui.emt_advanced_frame.setVisible(expanded)

    def update_emt_sss_advanced_section(self, expanded: bool) -> None:
        """
        Unfold or fold the EMT small-signal advanced settings and point the header arrow accordingly.

        :param expanded: Whether the advanced settings must be visible.
        :return: None.
        """
        if expanded:
            self.emt_small_signal_ui.emt_sss_advanced_toolButton.setArrowType(QtCore.Qt.ArrowType.DownArrow)
        else:
            self.emt_small_signal_ui.emt_sss_advanced_toolButton.setArrowType(QtCore.Qt.ArrowType.RightArrow)
        self.emt_small_signal_ui.emt_sss_advanced_frame.setVisible(expanded)

    def update_rms_bdf_settings_state(self, index: int | None = None) -> None:
        """
        Enable the adaptive BDF settings that the selected integration method reads:
        both adaptive methods read the two error tolerances, only BDF1-5 reads the rest.

        :param index: Selected combo index sent by Qt; unused.
        :return: None.
        """
        method: DynamicIntegrationMethod = self.rms_ui.rms_integration_method_comboBox.currentData()
        uses_bdf15: bool = method == DynamicIntegrationMethod.DaeAdaptiveBdf15
        uses_adaptive_bdf: bool = uses_bdf15 or method == DynamicIntegrationMethod.DaeAdaptiveBdf12

        # The adaptive BDF section is a run of grid rows, so each of its widgets follows the selection
        tolerance_widgets: List[QtWidgets.QWidget] = [
            self.rms_ui.rms_bdf_title_label,
            self.rms_ui.rms_bdf_absolute_tolerance_label,
            self.rms_ui.rms_bdf_absolute_tolerance_spinBox,
            self.rms_ui.rms_bdf_relative_tolerance_label,
            self.rms_ui.rms_bdf_relative_tolerance_spinBox,
        ]
        widget: QtWidgets.QWidget
        for widget in tolerance_widgets:
            widget.setEnabled(uses_adaptive_bdf)

        # The step, order, failure and linear-solver controls are passed only to the BDF1-5 solver
        bdf15_widgets: List[QtWidgets.QWidget] = [
            self.rms_ui.rms_bdf_max_step_label,
            self.rms_ui.rms_bdf_max_step_spinBox,
            self.rms_ui.rms_bdf_initial_step_label,
            self.rms_ui.rms_bdf_initial_step_spinBox,
            self.rms_ui.rms_bdf_min_step_label,
            self.rms_ui.rms_bdf_min_step_spinBox,
            self.rms_ui.rms_bdf_max_order_label,
            self.rms_ui.rms_bdf_max_order_spinBox,
            self.rms_ui.rms_bdf_max_steps_label,
            self.rms_ui.rms_bdf_max_steps_spinBox,
            self.rms_ui.rms_bdf_max_failures_label,
            self.rms_ui.rms_bdf_max_failures_spinBox,
            self.rms_ui.rms_bdf_suppress_algebraic_checkBox,
            self.rms_ui.rms_bdf_linear_solver_label,
            self.rms_ui.rms_bdf_linear_solver_comboBox,
        ]
        for widget in bdf15_widgets:
            widget.setEnabled(uses_bdf15)

    def update_emt_compiled_warmup_state(self, index: int | None = None) -> None:
        """
        Enable the compiled warm-up policy only while the structural compiled backend is selected.

        :param index: Selected combo index sent by Qt; unused.
        :return: None.
        """
        solver_type: EmtSolverTypes = self.emt_ui.emt_solver_type_comboBox.currentData()
        self.emt_ui.emt_compiled_warmup_policy_comboBox.setEnabled(solver_type == EmtSolverTypes.StructuralCompiled)

    def update_emt_initialization_settings_state(self, index: int | None = None) -> None:
        """
        Enable the Newton line search and the pseudo-transient settings only for the
        initialization methods that run those stages.

        :param index: Selected combo index sent by Qt; unused.
        :return: None.
        """
        method: EmtInitializationMethod = self.emt_ui.emt_initialization_method_comboBox.currentData()

        # ConsistentNewton runs the Newton stage, PseudoTransient the pseudo-transient one, Auto tries both
        uses_newton: bool = method == EmtInitializationMethod.ConsistentNewton or method == EmtInitializationMethod.Auto
        uses_ptc: bool = method == EmtInitializationMethod.PseudoTransient or method == EmtInitializationMethod.Auto
        self.emt_ui.emt_init_newton_backtracking_checkBox.setEnabled(uses_newton)
        self.emt_ui.emt_init_ptc_dtau0_spinBox.setEnabled(uses_ptc)
        self.emt_ui.emt_init_ptc_dtau_min_spinBox.setEnabled(uses_ptc)
        self.emt_ui.emt_init_ptc_dtau_max_spinBox.setEnabled(uses_ptc)
        self.emt_ui.emt_init_ptc_max_iter_spinBox.setEnabled(uses_ptc)
        self.emt_ui.emt_init_ptc_backward_euler_residual_checkBox.setEnabled(uses_ptc)

    def update_rms_bdf_step_limits(self, value: float | None = None) -> None:
        """
        Cap the adaptive BDF minimum and initial steps at the maximum step, as RmsOptions requires.

        :param value: New maximum step sent by Qt; unused.
        :return: None.
        """
        max_step: float = self.rms_ui.rms_bdf_max_step_spinBox.value()
        self.rms_ui.rms_bdf_min_step_spinBox.setMaximum(max_step)
        self.rms_ui.rms_bdf_initial_step_spinBox.setMaximum(max_step)

    def adjust_controls_start_tolerance(self, value: int | None = None) -> None:
        """
        Keep the controls activation tolerance consistent with the solver tolerance.

        :param value: Qt signal payload, unused.
        :return: None.
        """
        del value

        tolerance_idx: int = self.power_flow_ui.tolerance_spinBox.value()
        controls_start_tolerance_idx: int = (
            self.power_flow_ui.controls_start_tolerance_spinBox.value()
        )
        adjusted_idx: int = get_valid_controls_start_tolerance_index(
            tolerance_idx=tolerance_idx,
            controls_start_tolerance_idx=controls_start_tolerance_idx,
            controls_start_tolerance_min_idx=self.power_flow_ui.controls_start_tolerance_spinBox.minimum(),
        )

        if adjusted_idx != controls_start_tolerance_idx:
            self.power_flow_ui.controls_start_tolerance_spinBox.setValue(adjusted_idx)
        else:
            pass

    def on_contingency_engine_changed(self) -> None:
        """
        Update contingency base/post-contingency solver selectors when the contingency engine changes.

        :return: None.
        """
        method: ContingencyMethod = self.contingencies_ui.contingencyEngineComboBox.currentData()
        if method == ContingencyMethod.Linear:
            idx_lin: int = self.contingencies_ui.contingencyBaseSolverComboBox.findData(
                SolverType.Linear
            )
            if idx_lin >= 0:
                self.contingencies_ui.contingencyBaseSolverComboBox.setCurrentIndex(idx_lin)
            else:
                pass
            self.contingencies_ui.contingencySolverComboBox.setEnabled(False)
        else:
            self.contingencies_ui.contingencySolverComboBox.setEnabled(
                method == ContingencyMethod.PowerFlow
            )

    def add_harmonic_order(self) -> None:
        """
        Add a checked harmonic order, preserving the numeric value independently of its label.

        :return: None.
        """
        order: float = self.harmonics_ui.harmonics_order_doubleSpinBox.value()
        orders_list: QtWidgets.QListWidget = self.harmonics_ui.harmonics_orders_listWidget
        existing: List[float] = [
            float(orders_list.item(index).data(QtCore.Qt.ItemDataRole.UserRole))
            for index in range(orders_list.count())
        ]
        if order not in existing:
            item: QtWidgets.QListWidgetItem = QtWidgets.QListWidgetItem(f"{order:g}")
            item.setData(QtCore.Qt.ItemDataRole.UserRole, order)
            item.setFlags(item.flags() | QtCore.Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(QtCore.Qt.CheckState.Checked)
            orders_list.addItem(item)
        else:
            pass

    def remove_harmonic_orders(self) -> None:
        """
        Remove the selected harmonic orders from the harmonics list widget.

        :return: None.
        """
        item: QtWidgets.QListWidgetItem
        for item in self.harmonics_ui.harmonics_orders_listWidget.selectedItems():
            row: int = self.harmonics_ui.harmonics_orders_listWidget.row(item)
            self.harmonics_ui.harmonics_orders_listWidget.takeItem(row)

    # ------------------------------------------------------------------
    # Simulation option getters
    # ------------------------------------------------------------------

    def get_selected_power_flow_options(self) -> sim.PowerFlowOptions:
        """
        Gather power flow run options from the Power Flow settings page.

        :return: Configured PowerFlowOptions.
        """
        self.adjust_controls_start_tolerance()

        tolerance: float = 1.0 / (10.0 ** self.power_flow_ui.tolerance_spinBox.value())
        controls_start_tolerance: float = 1.0 / (
            10.0 ** self.power_flow_ui.controls_start_tolerance_spinBox.value()
        )

        if self.power_flow_ui.apply_impedance_tolerances_checkBox.isChecked():
            branch_impedance_tolerance_mode = BranchImpedanceMode.Upper
        else:
            branch_impedance_tolerance_mode = BranchImpedanceMode.Specified

        return sim.PowerFlowOptions(
            solver_type=self.power_flow_ui.solver_comboBox.currentData(),
            retry_with_other_methods=self.power_flow_ui.helm_retry_checkBox.isChecked(),
            verbose=self.power_flow_ui.verbositySpinBox.value(),
            tolerance=tolerance,
            controls_start_tolerance=controls_start_tolerance,
            max_iter=self.power_flow_ui.max_iterations_spinBox.value(),
            control_q=self.power_flow_ui.control_q_checkBox.isChecked(),
            control_taps_phase=self.power_flow_ui.control_tap_phase_checkBox.isChecked(),
            control_taps_modules=self.power_flow_ui.control_tap_modules_checkBox.isChecked(),
            control_remote_voltage=self.power_flow_ui.control_remote_voltage_checkBox.isChecked(),
            orthogonalize_controls=self.power_flow_ui.orthogonalize_pf_controls_checkBox.isChecked(),
            apply_temperature_correction=self.power_flow_ui.temperature_correction_checkBox.isChecked(),
            branch_impedance_tolerance_mode=branch_impedance_tolerance_mode,
            distributed_slack=self.power_flow_ui.distributed_slack_checkBox.isChecked(),
            ignore_single_node_islands=self.power_flow_ui.ignore_single_node_islands_checkBox.isChecked(),
            trust_radius=self.power_flow_ui.muSpinBox.value(),
            use_stored_guess=self.power_flow_ui.use_voltage_guess_checkBox.isChecked(),
            initialize_angles=self.power_flow_ui.initialize_pf_angles_checkBox.isChecked(),
            generate_report=self.power_flow_ui.addPowerFlowReportCheckBox.isChecked(),
        )

    def get_selected_rms_simulation_options(self) -> sim.RmsOptions:
        """
        Gather RMS simulation run options from the RMS settings page.

        :return: Configured RmsOptions.
        """
        return sim.RmsOptions(
            time_step=self.rms_ui.rms_h_spinBox.value(),
            simulation_time=self.rms_ui.rms_sim_time_spinBox.value(),
            tolerance=1.0 / (10.0 ** self.rms_ui.tolerance_rms_spinBox.value()),
            integration_method=self.rms_ui.rms_integration_method_comboBox.currentData(),
            initialization_method=self.rms_ui.rms_initialization_method_comboBox.currentData(),
            problem_type=self.rms_ui.rms_problem_comboBox.currentData(),
            max_iter=self.rms_ui.rms_max_iter_spinBox.value(),
            limit_newton_correction=self.rms_ui.rms_limit_newton_correction_checkBox.isChecked(),
            sparse_solver=self.rms_ui.rms_sparse_solver_comboBox.currentData(),
            init_fix_pf_bus_voltages=self.rms_ui.rms_init_fix_pf_bus_voltages_checkBox.isChecked(),
            locate_logic_events=self.rms_ui.rms_locate_logic_events_checkBox.isChecked(),
            logic_event_time_tolerance=1.0 / (10.0 ** self.rms_ui.rms_logic_event_time_tolerance_spinBox.value()),
            exclude_ac_deenergised_buses=self.rms_ui.rms_exclude_ac_deenergised_buses_checkBox.isChecked(),
            bdf_absolute_tolerance=1.0 / (10.0 ** self.rms_ui.rms_bdf_absolute_tolerance_spinBox.value()),
            bdf_relative_tolerance=1.0 / (10.0 ** self.rms_ui.rms_bdf_relative_tolerance_spinBox.value()),
            bdf_max_step=self.rms_ui.rms_bdf_max_step_spinBox.value(),
            bdf_initial_step=self.rms_ui.rms_bdf_initial_step_spinBox.value(),
            bdf_min_step=self.rms_ui.rms_bdf_min_step_spinBox.value(),
            bdf_max_order=self.rms_ui.rms_bdf_max_order_spinBox.value(),
            bdf_max_steps=self.rms_ui.rms_bdf_max_steps_spinBox.value(),
            bdf_max_failures=self.rms_ui.rms_bdf_max_failures_spinBox.value(),
            bdf_suppress_algebraic=self.rms_ui.rms_bdf_suppress_algebraic_checkBox.isChecked(),
            bdf_linear_solver=self.rms_ui.rms_bdf_linear_solver_comboBox.currentData(),
            fmi_state_event_time_tolerance=1.0 / (10.0 ** self.rms_ui.rms_fmi_state_event_time_tolerance_spinBox.value()),
            fmi_state_event_max_iterations=self.rms_ui.rms_fmi_state_event_max_iterations_spinBox.value(),
            fmi_me_newton_absolute_tolerance=1.0 / (10.0 ** self.rms_ui.rms_fmi_me_newton_absolute_tolerance_spinBox.value()),
            fmi_me_newton_relative_tolerance=1.0 / (10.0 ** self.rms_ui.rms_fmi_me_newton_relative_tolerance_spinBox.value()),
            fmi_me_newton_max_iterations=self.rms_ui.rms_fmi_me_newton_max_iterations_spinBox.value(),
            fmi_me_max_continuous_states=self.rms_ui.rms_fmi_me_max_continuous_states_spinBox.value(),
            fmi_me_max_runtime_evaluations_per_step=self.rms_ui.rms_fmi_me_max_runtime_evaluations_per_step_spinBox.value(),
        )

    def get_selected_rms_small_signal_stability_options(self) -> sim.RmsSmallSignalStabilityOptions:
        """
        Gather RMS small-signal stability options from the RMS settings page.

        :return: Configured RmsSmallSignalStabilityOptions.
        """
        return sim.RmsSmallSignalStabilityOptions(
            k=self.rms_small_signal_ui.rms_small_signal_modes_number_spinBox.value(),
            ss_assessment_time=self.rms_small_signal_ui.rms_ss_assessment_time_spinBox.value(),
        )

    def get_selected_emt_simulation_options(self) -> sim.EmtOptions:
        """
        Gather EMT simulation run options from the EMT settings page.

        :return: Configured EmtOptions.
        """
        return sim.EmtOptions(
            time_step=self.emt_ui.emt_h_spinBox.value(),
            simulation_time=self.emt_ui.emt_sim_time_spinBox.value(),
            tolerance=1.0 / (10.0 ** self.emt_ui.tolerance_emt_spinBox.value()),
            integration_method=self.emt_ui.emt_integration_method_comboBox.currentData(),
            initialization_method=self.emt_ui.emt_initialization_method_comboBox.currentData(),
            solver_type=self.emt_ui.emt_solver_type_comboBox.currentData(),
            problem_type=self.emt_ui.emt_problem_comboBox.currentData(),
            sparse_solver=self.emt_ui.emt_sparse_solver_comboBox.currentData(),
            compiled_warmup_policy=self.emt_ui.emt_compiled_warmup_policy_comboBox.currentData(),
            init_newton_tol=1.0 / (10.0 ** self.emt_ui.emt_init_newton_tol_spinBox.value()),
            init_newton_max_iter=self.emt_ui.emt_init_newton_max_iter_spinBox.value(),
            init_newton_backtracking=self.emt_ui.emt_init_newton_backtracking_checkBox.isChecked(),
            init_ptc_dtau0=self.emt_ui.emt_init_ptc_dtau0_spinBox.value(),
            init_ptc_dtau_min=1.0 / (10.0 ** self.emt_ui.emt_init_ptc_dtau_min_spinBox.value()),
            init_ptc_dtau_max=self.emt_ui.emt_init_ptc_dtau_max_spinBox.value(),
            init_ptc_max_iter=self.emt_ui.emt_init_ptc_max_iter_spinBox.value(),
            init_ptc_backward_euler_residual=self.emt_ui.emt_init_ptc_backward_euler_residual_checkBox.isChecked(),
            init_allow_state_equilibrium=self.emt_ui.emt_init_allow_state_equilibrium_checkBox.isChecked(),
            init_fix_pf_bus_voltages=self.emt_ui.emt_init_fix_pf_bus_voltages_checkBox.isChecked(),
            init_fix_seeded_states=self.emt_ui.emt_init_fix_seeded_states_checkBox.isChecked(),
            newton_enable_backtracking=self.emt_ui.emt_newton_enable_backtracking_checkBox.isChecked(),
            newton_backtracking_beta=self.emt_ui.emt_newton_backtracking_beta_spinBox.value(),
            newton_backtracking_min_alpha=1.0 / (10.0 ** self.emt_ui.emt_newton_backtracking_min_alpha_spinBox.value()),
            newton_backtracking_max_iter=self.emt_ui.emt_newton_backtracking_max_iter_spinBox.value(),
            newton_enable_fallback=self.emt_ui.emt_newton_enable_fallback_checkBox.isChecked(),
            fmi_state_event_time_tolerance=1.0 / (10.0 ** self.emt_ui.emt_fmi_state_event_time_tolerance_spinBox.value()),
            fmi_state_event_max_iterations=self.emt_ui.emt_fmi_state_event_max_iterations_spinBox.value(),
            fmi_me_newton_absolute_tolerance=1.0 / (10.0 ** self.emt_ui.emt_fmi_me_newton_absolute_tolerance_spinBox.value()),
            fmi_me_newton_relative_tolerance=1.0 / (10.0 ** self.emt_ui.emt_fmi_me_newton_relative_tolerance_spinBox.value()),
            fmi_me_newton_max_iterations=self.emt_ui.emt_fmi_me_newton_max_iterations_spinBox.value(),
            fmi_me_max_continuous_states=self.emt_ui.emt_fmi_me_max_continuous_states_spinBox.value(),
            fmi_me_max_runtime_evaluations_per_step=self.emt_ui.emt_fmi_me_max_runtime_evaluations_per_step_spinBox.value(),
        )

    def get_selected_emt_small_signal_stability_options(self) -> sim.SmallSignalStabilityEmtOptions:
        """
        Gather EMT small-signal stability options from the EMT settings page.

        :return: Configured SmallSignalStabilityEmtOptions.
        """
        # Unchecked target frequency means the standard analysis without a target
        target_frequency_hz: float | None = None
        if self.emt_small_signal_ui.emt_sss_target_frequency_checkBox.isChecked():
            target_frequency_hz = self.emt_small_signal_ui.emt_sss_target_frequency_spinBox.value()
        else:
            pass

        # A zero spin box value is shown as "auto" and leaves the size to the Arnoldi driver
        max_krylov_dim_cap: int | None = None
        if self.emt_small_signal_ui.emt_sss_max_krylov_dim_cap_spinBox.value() > 0:
            max_krylov_dim_cap = self.emt_small_signal_ui.emt_sss_max_krylov_dim_cap_spinBox.value()
        else:
            pass
        min_block_size: int | None = None
        if self.emt_small_signal_ui.emt_sss_min_block_size_spinBox.value() > 0:
            min_block_size = self.emt_small_signal_ui.emt_sss_min_block_size_spinBox.value()
        else:
            pass
        max_block_size: int | None = None
        if self.emt_small_signal_ui.emt_sss_max_block_size_spinBox.value() > 0:
            max_block_size = self.emt_small_signal_ui.emt_sss_max_block_size_spinBox.value()
        else:
            pass

        return sim.SmallSignalStabilityEmtOptions(
            k=int(self.emt_small_signal_ui.emt_small_signal_modes_number_spinBox.value()),
            target_period=self.emt_small_signal_ui.emt_sss_target_period_spinBox.value(),
            target_frequency_hz=target_frequency_hz,
            ss_assessment_time=self.emt_small_signal_ui.emt_ss_assessment_time_spinBox.value(),
            build_type=self.emt_small_signal_ui.emt_sss_build_type_comboBox.currentData(),
            max_krylov_dim=self.emt_small_signal_ui.emt_sss_max_krylov_dim_spinBox.value(),
            max_krylov_dim_cap=max_krylov_dim_cap,
            min_block_size=min_block_size,
            max_block_size=max_block_size,
            max_restarts=self.emt_small_signal_ui.emt_sss_max_restarts_spinBox.value(),
            restart_tol=1.0 / (10.0 ** self.emt_small_signal_ui.emt_sss_restart_tol_spinBox.value()),
            adaptive_restart=self.emt_small_signal_ui.emt_sss_adaptive_restart_checkBox.isChecked(),
            use_refined_ritz=self.emt_small_signal_ui.emt_sss_use_refined_ritz_checkBox.isChecked(),
            stagnation_improve_ratio=self.emt_small_signal_ui.emt_sss_stagnation_improve_ratio_spinBox.value(),
            stagnation_patience=self.emt_small_signal_ui.emt_sss_stagnation_patience_spinBox.value(),
        )

    def get_se_options(self) -> sim.StateEstimationOptions:
        """
        Gather State Estimation options from the State Estimation settings page.

        :return: Configured StateEstimationOptions.
        """
        return sim.StateEstimationOptions(
            solver=self.se_ui.se_solver_comboBox.currentData(),
            tol=self.se_ui.se_tolerance_spinBox.value(),
            max_iter=self.se_ui.se_max_iterations_spinBox.value(),
            verbose=0,
            prefer_correct=self.se_ui.se_prefer_correct_checkBox.isChecked(),
            c_threshold=4.0,
            fixed_slack=self.se_ui.se_fixed_slack_checkBox.isChecked(),
            run_observability_analyis=self.se_ui.se_observability_analysis_checkBox.isChecked(),
            add_pseudo_measurements=self.se_ui.se_add_pseudo_measurements_checkBox.isChecked(),
            run_measurement_profiling=self.se_ui.se_measurements_profiling_checkBox.isChecked(),
            include_line_measurements_on_both_ends=True,
            pseudo_meas_std=1.0,
        )

    def get_linear_options(self) -> sim.LinearAnalysisOptions:
        """
        Get the LinearAnalysisOptions defined by the Linear settings page.

        :return: Configured LinearAnalysisOptions.
        """
        return sim.LinearAnalysisOptions(
            distribute_slack=self.linear_ui.ptdf_distributed_slack_checkBox.isChecked(),
            correct_values=self.linear_ui.ptdf_correct_nonsense_values_checkBox.isChecked(),
            ptdf_threshold=self.linear_ui.ptdf_threshold_doubleSpinBox.value(),
            lodf_threshold=self.linear_ui.lodf_threshold_doubleSpinBox.value(),
            use_jacobian_ptdf=self.linear_ui.ptdf_use_jacobian_checkBox.isChecked(),
        )

    def _build_contingency_pf_options(
        self,
        selected_solver: SolverType | None,
        distributed_slack: bool,
    ) -> sim.PowerFlowOptions:
        """
        Build PowerFlowOptions for base or post-contingency solves from the Contingency page.

        :param selected_solver: Selected SolverType or None to inherit from the Power Flow page.
        :param distributed_slack: Distributed slack setting from the Contingency page.
        :return: Configured PowerFlowOptions.
        """
        opts: sim.PowerFlowOptions = self.get_selected_power_flow_options()
        if selected_solver is not None:
            opts.solver_type = selected_solver
        else:
            pass
        opts.distributed_slack = distributed_slack
        return opts

    def get_contingency_options(
        self,
        contingency_groups: List[dev.ContingencyGroup],
    ) -> sim.ContingencyAnalysisOptions:
        """
        Collect contingency analysis options from the Contingencies settings page.

        :param contingency_groups: Filtered contingency groups from the circuit.
        :return: ContingencyAnalysisOptions instance.
        """
        dist_slack: bool = self.contingencies_ui.contingency_distributed_slack_checkBox.isChecked()
        base_pf_options: sim.PowerFlowOptions = self._build_contingency_pf_options(
            selected_solver=self.contingencies_ui.contingencyBaseSolverComboBox.currentData(),
            distributed_slack=dist_slack,
        )
        con_pf_options: sim.PowerFlowOptions = self._build_contingency_pf_options(
            selected_solver=self.contingencies_ui.contingencySolverComboBox.currentData(),
            distributed_slack=dist_slack,
        )
        lin_options: sim.LinearAnalysisOptions = self.get_linear_options()
        lin_options.distribute_slack = dist_slack

        return sim.ContingencyAnalysisOptions(
            pf_options=con_pf_options,
            base_pf_options=base_pf_options,
            lin_options=lin_options,
            use_srap=self.contingencies_ui.use_srap_checkBox.isChecked(),
            srap_max_power=self.contingencies_ui.srap_limit_doubleSpinBox.value(),
            srap_top_n=self.contingencies_ui.srap_top_n_SpinBox.value(),
            srap_deadband=self.contingencies_ui.srap_deadband_doubleSpinBox.value(),
            srap_rever_to_nominal_rating=self.contingencies_ui.srap_revert_to_nominal_rating_checkBox.isChecked(),
            detailed_massive_report=self.contingencies_ui.contingency_detailed_massive_report_checkBox.isChecked(),
            contingency_deadband=self.contingencies_ui.contingency_deadband_SpinBox.value(),
            contingency_method=self.contingencies_ui.contingencyEngineComboBox.currentData(),
            contingency_groups=contingency_groups,
        )

    def get_opf_options(
        self,
        contingency_groups_used: List[dev.ContingencyGroup],
        pf_results: Any,
        sddp_results: Any,
        get_inter_aggregation_info: Callable[[], dev.InterAggregationInfo],
        on_error: Callable[[str], int] | Callable[[str], None] | None = None,
        on_warning: Callable[[str], None] | None = None,
    ) -> Union[None, sim.OptimalPowerFlowOptions]:
        """
        Build OptimalPowerFlowOptions from the OPF settings page and session state.

        :param contingency_groups_used: Contingency groups selected by the current filter.
        :param pf_results: Existing power flow results for ACOPF initialization, if any.
        :param sddp_results: Existing SDDP results for cut export, if any.
        :param get_inter_aggregation_info: Callback returning inter-area aggregation info.
        :param on_error: Optional error callback.
        :param on_warning: Optional warning callback.
        :return: OptimalPowerFlowOptions or None when validation fails.
        """
        solver: SolverType = self.opf_general_ui.lpf_solver_comboBox.currentData()
        dispatch_mode: OpfDispatchMode = self.opf_linear_ui.opfDispatchModeComboBox.currentData()
        mip_solver: MIPSolvers = self.opf_linear_ui.mip_solver_comboBox.currentData() or MIPSolvers.HIGHS
        time_grouping: TimeGrouping = self.opf_linear_ui.opf_time_grouping_comboBox.currentData()
        zonal_grouping: ZonalGrouping = self.opf_linear_ui.opfZonalGroupByComboBox.currentData()
        pf_options: sim.PowerFlowOptions = self.get_selected_power_flow_options()
        consider_contingencies: bool = self.opf_linear_ui.considerContingenciesOpfCheckBox.isChecked()
        skip_generation_limits: bool = self.opf_general_ui.skipOpfGenerationLimitsCheckBox.isChecked()
        lodf_tolerance: float = self.opf_linear_ui.opfContingencyToleranceSpinBox.value()
        consider_ramps: bool = self.opf_linear_ui.opfConsiderRampsCheckBox.isChecked()
        consider_time_up_down: bool = self.opf_linear_ui.opfConsiderUpDownTimeCheckBox.isChecked()
        area_spinning_reserve: bool = self.opf_linear_ui.opfSpinningReserveCheckBox.isChecked()
        generate_report: bool = self.opf_general_ui.addOptimalPowerFlowReportCheckBox.isChecked()
        robust: bool = self.opf_linear_ui.fixOpfCheckBox.isChecked()
        use_glsk_as_cost: bool = self.opf_linear_ui.useGslkAsCostsOpfCheckBox.isChecked()
        quadratic_costs: bool = self.opf_linear_ui.quadraticCostsOpfCheckBox.isChecked()
        add_losses_approximation: bool = self.opf_linear_ui.approximateLossesOpfCheckBox.isChecked()
        consider_branch_angle_limits: bool = self.opf_linear_ui.considerBranchAngleLimitsOpfCheckBox.isChecked()
        consider_ancillary_services: bool = self.opf_linear_ui.considerAncillaryServicesOpfCheckBox.isChecked()
        report_formulation: bool = self.opf_linear_ui.save_mip_checkBox.isChecked()

        inter_aggregation_info: dev.InterAggregationInfo | None
        if dispatch_mode == OpfDispatchMode.InterAreaRedispatch:
            inter_aggregation_info = get_inter_aggregation_info()
            if len(inter_aggregation_info.lst_from) == 0:
                if on_error is not None:
                    on_error(self.tr('The area "from" has no buses!'))
                else:
                    pass
                return None
            else:
                pass
            if len(inter_aggregation_info.lst_to) == 0:
                if on_error is not None:
                    on_error(self.tr('The area "to" has no buses!'))
                else:
                    pass
                return None
            else:
                pass
        else:
            inter_aggregation_info = None

        ips_method: SolverType = self.opf_nonlinear_ui.ips_method_comboBox.currentData()
        ips_tolerance: float = 1.0 / (10.0 ** self.opf_nonlinear_ui.ips_tolerance_spinBox.value())
        ips_iterations: int = self.opf_nonlinear_ui.ips_iterations_spinBox.value()
        ips_trust_radius: float = self.opf_nonlinear_ui.ips_trust_radius_doubleSpinBox.value()
        ips_init_with_pf: bool = self.opf_nonlinear_ui.ips_initialize_with_pf_checkBox.isChecked()
        ips_control_q_limits: bool = self.opf_nonlinear_ui.ips_control_Qlimits_checkBox.isChecked()

        if pf_results is not None:
            acopf_v0 = pf_results.voltage
            acopf_S0 = pf_results.Sbus
            acopf_pf_converged = bool(pf_results.converged)
        else:
            if ips_init_with_pf and solver == SolverType.NONLINEAR_OPF:
                if on_warning is not None:
                    on_warning("Run a power flow first")
                else:
                    pass
                ips_init_with_pf = False
            else:
                pass
            acopf_v0 = None
            acopf_S0 = None
            acopf_pf_converged = False

        verbose: int = self.opf_general_ui.ips_verbose_spinBox.value()
        mip_framework: MIPFramework = self.opf_linear_ui.mip_framework_comboBox.currentData()

        sddp_cuts: Union[List[sim.SddpCut], None] = None
        sddp_discount_factor: float = 1.0
        if self.sddp_ui.sddp_use_cuts_in_opf_checkBox.isChecked():
            sddp_discount_factor = float(self.sddp_ui.sddp_discount_factor_doubleSpinBox.value())
            if sddp_results is not None and len(sddp_results.stage_cuts) > 0:
                sddp_cuts = sddp_results.export_cuts_for_stage(stage_idx=0)
            else:
                pass
        else:
            pass

        return sim.OptimalPowerFlowOptions(
            solver=solver,
            dispatch_mode=dispatch_mode,
            time_grouping=time_grouping,
            zonal_grouping=zonal_grouping,
            mip_solver=mip_solver,
            power_flow_options=pf_options,
            consider_contingencies=consider_contingencies,
            contingency_groups_used=contingency_groups_used,
            skip_generation_limits=skip_generation_limits,
            lodf_tolerance=lodf_tolerance,
            inter_aggregation_info=inter_aggregation_info,
            consider_ramps=consider_ramps,
            consider_time_up_down=consider_time_up_down,
            area_spinning_reserve=area_spinning_reserve,
            report_formulation=report_formulation,
            generate_report=generate_report,
            use_glsk_as_cost=use_glsk_as_cost,
            quadratic_costs=quadratic_costs,
            add_losses_approximation=add_losses_approximation,
            consider_branch_angle_limits=consider_branch_angle_limits,
            consider_ancillary_services=consider_ancillary_services,
            ips_method=ips_method,
            ips_tolerance=ips_tolerance,
            ips_iterations=ips_iterations,
            ips_trust_radius=ips_trust_radius,
            ips_init_with_pf=ips_init_with_pf,
            ips_control_q_limits=ips_control_q_limits,
            acopf_v0=acopf_v0,
            acopf_S0=acopf_S0,
            acopf_pf_converged=acopf_pf_converged,
            robust=robust,
            verbose=verbose,
            mip_framework=mip_framework,
            sddp_cuts=sddp_cuts,
            sddp_discount_factor=sddp_discount_factor,
        )

    def get_sddp_options(
        self,
        opf_options: sim.OptimalPowerFlowOptions | None,
    ) -> Union[None, sim.SddpOptions]:
        """
        Get the SDDP options from the SDDP settings page.

        :param opf_options: OPF options built from the OPF page, or None if invalid.
        :return: SddpOptions or None.
        """
        if opf_options is None:
            return None
        else:
            pass

        time_grouping: TimeGrouping = self.sddp_ui.sddp_time_grouping_comboBox.currentData()
        stage_length: int = int(self.sddp_ui.sddp_stage_length_spinBox.value())
        if time_grouping == TimeGrouping.NoGrouping and stage_length == 0:
            time_grouping = TimeGrouping.Daily
        else:
            pass

        zonal_grouping: ZonalGrouping = self.sddp_ui.sddp_zonal_grouping_comboBox.currentData()
        mip_solver: MIPSolvers = MIPSolvers.HIGHS
        mip_framework: MIPFramework = MIPFramework.PuLP
        dispatch_mode: OpfDispatchMode = self.sddp_ui.sddp_dispatch_mode_comboBox.currentData()
        max_iterations: int = int(self.sddp_ui.sddp_max_iterations_spinBox.value())
        n_forward_samples: int = int(self.sddp_ui.sddp_forward_samples_spinBox.value())
        convergence_tol: float = 1.0 / (10.0 ** float(self.sddp_ui.sddp_tolerance_spinBox.value()))
        risk_measure_lambda: float = float(self.sddp_ui.sddp_risk_lambda_doubleSpinBox.value())
        cvar_alpha: float = float(self.sddp_ui.sddp_cvar_alpha_doubleSpinBox.value())
        discount_factor: float = float(self.sddp_ui.sddp_discount_factor_doubleSpinBox.value())
        random_seed: int = int(self.sddp_ui.sddp_random_seed_spinBox.value())
        terminal_water_value: float = float(self.sddp_ui.sddp_terminal_water_value_doubleSpinBox.value())
        terminal_battery_value: float = float(self.sddp_ui.sddp_terminal_battery_value_doubleSpinBox.value())
        max_cuts_per_stage: int = int(self.sddp_ui.sddp_max_cuts_per_stage_spinBox.value())
        cyclic_horizon: bool = bool(self.sddp_ui.sddp_cyclic_horizon_checkBox.isChecked())
        prune_cuts: bool = bool(self.sddp_ui.sddp_prune_cuts_checkBox.isChecked())
        verbose: int = int(self.opf_general_ui.ips_verbose_spinBox.value())

        return sim.SddpOptions(
            time_grouping=time_grouping,
            stage_length=stage_length,
            zonal_grouping=zonal_grouping,
            mip_solver=mip_solver,
            mip_framework=mip_framework,
            dispatch_mode=dispatch_mode,
            max_iterations=max_iterations,
            n_forward_samples=n_forward_samples,
            convergence_tol=convergence_tol,
            risk_measure_lambda=risk_measure_lambda,
            cvar_alpha=cvar_alpha,
            discount_factor=discount_factor,
            random_seed=random_seed,
            terminal_water_value=terminal_water_value,
            terminal_battery_value=terminal_battery_value,
            max_cuts_per_stage=max_cuts_per_stage,
            cyclic_horizon=cyclic_horizon,
            prune_cuts=prune_cuts,
            opf_options=opf_options,
            verbose=verbose,
        )

    def get_opf_ntc_options(
        self,
        info: dev.InterAggregationInfo,
        opf_options: sim.OptimalPowerFlowOptions | None,
        on_error: Callable[[str], int] | Callable[[str], None] | None = None,
    ) -> Union[None, sim.OptimalNetTransferCapacityOptions]:
        """
        Get the NTC options from the NTC settings page.

        :param info: Inter-aggregation bus and branch indices.
        :param opf_options: OPF options for the NTC optimization.
        :param on_error: Optional error callback.
        :return: OptimalNetTransferCapacityOptions or None if invalid.
        """
        if not info.valid:
            if on_error is not None:
                on_error(self.tr('There are no compatible areas'))
            else:
                pass
            return None
        else:
            pass

        idx_from = info.idx_bus_from
        idx_to = info.idx_bus_to
        idx_br = info.idx_branches
        idx_hvdc_br = info.idx_hvdc

        if len(idx_from) == 0:
            if on_error is not None:
                on_error(self.tr('The "from" aggregation has no buses!'))
            else:
                pass
            return None
        else:
            pass

        if len(idx_to) == 0:
            if on_error is not None:
                on_error(self.tr('The area "to" has no buses!'))
            else:
                pass
            return None
        else:
            pass

        if (len(idx_br) + len(idx_hvdc_br)) == 0:
            if on_error is not None:
                on_error(self.tr('There are no inter-area Branches!'))
            else:
                pass
            return None
        else:
            pass

        return sim.OptimalNetTransferCapacityOptions(
            sending_bus_idx=idx_from,
            receiving_bus_idx=idx_to,
            transfer_method=self.ntc_optimization_ui.transferMethodComboBox.currentData(),
            loading_threshold_to_report=self.ntc_optimization_ui.ntcReportLoadingThresholdSpinBox.value(),
            skip_generation_limits=self.ntc_optimization_ui.skipNtcGenerationLimitsCheckBox.isChecked(),
            transmission_reliability_margin=self.ntc_optimization_ui.trmSpinBox.value(),
            branch_exchange_sensitivity=self.ntc_optimization_ui.ntcAlphaSpinBox.value() / 100.0,
            use_branch_exchange_sensitivity=self.ntc_optimization_ui.ntcSelectBasedOnExchangeSensitivityCheckBox.isChecked(),
            branch_rating_contribution=self.ntc_optimization_ui.ntcLoadRuleSpinBox.value() / 100.0,
            monitor_only_ntc_load_rule_branches=self.ntc_optimization_ui.ntcSelectBasedOnAcerCriteriaCheckBox.isChecked(),
            consider_contingencies=self.ntc_optimization_ui.consider_ntc_contingencies_checkBox.isChecked(),
            corrective_contingencies=self.ntc_optimization_ui.corrective_ntc_contingencies_checkBox.isChecked(),
            consider_slacks=not self.ntc_optimization_ui.strict_ntc_formulation_checkBox.isChecked(),
            include_hvdc_exchange_sensitivity=self.ntc_optimization_ui.include_hvdc_exchange_sensitivity_checkBox.isChecked(),
            opf_options=opf_options,
            lin_options=self.get_linear_options(),
        )

    def get_nodal_capacity_options(
        self,
        capacity_nodes_idx: np.ndarray,
        opf_options: sim.OptimalPowerFlowOptions | None,
    ) -> sim.NodalCapacityOptions:
        """
        Get the nodal capacity options from the Nodal Capacity settings page.

        :param capacity_nodes_idx: Indices of selected capacity nodes.
        :param opf_options: OPF options for nodal capacity optimization.
        :return: NodalCapacityOptions.
        """
        method: NodalCapacityMethod = self.nodal_capacity_ui.nodal_capacity_method_comboBox.currentData()
        nodal_capacity_sign: float = self.nodal_capacity_ui.nodal_capacity_sense_SpinBox.value()

        return sim.NodalCapacityOptions(
            opf_options=opf_options,
            capacity_nodes_idx=capacity_nodes_idx,
            nodal_capacity_sign=nodal_capacity_sign,
            method=method,
        )

    # ------------------------------------------------------------------
    # Additional typed setting getters / setters
    # ------------------------------------------------------------------

    def get_sbase(self) -> float:
        """Return base power Sbase (MVA) from the General settings page."""
        return float(self.general_ui.sbase_doubleSpinBox.value())

    def set_sbase(self, value: float) -> None:
        """Set base power Sbase (MVA) on the General settings page."""
        self.general_ui.sbase_doubleSpinBox.setValue(value)

    def get_fbase(self) -> float:
        """Return base frequency fBase (Hz) from the General settings page."""
        return float(self.general_ui.fbase_doubleSpinBox.value())

    def set_fbase(self, value: float) -> None:
        """Set base frequency fBase (Hz) on the General settings page."""
        self.general_ui.fbase_doubleSpinBox.setValue(value)

    def get_grid_name(self) -> str:
        """Return the grid name text from the General settings page."""
        return self.general_ui.grid_name_line_edit.text()

    def set_grid_name(self, name: str) -> None:
        """Set the grid name text on the General settings page."""
        self.general_ui.grid_name_line_edit.setText(name)

    def set_snapshot_datetime(self, value: datetime | QtCore.QDateTime) -> None:
        """Set the snapshot date-time editor value on the General settings page."""
        if isinstance(value, datetime):
            qt_value = QtCore.QDateTime(value.year, value.month, value.day, value.hour, value.minute, value.second)
        else:
            qt_value = value
        self.general_ui.snapshot_dateTimeEdit.setDateTime(qt_value)

    def get_save_results_in_file(self) -> bool:
        """Return whether simulation results should be saved in ``.veragrid`` files."""
        return self.general_ui.saveResultsCheckBox.isChecked()

    def set_file_info_text(self, text: str) -> None:
        """Set the file information label text on the File settings page."""
        self.general_ui.file_information_label.setText(text)

    def set_model_version_text(self, text: str) -> None:
        """Set the model version label text on the File settings page."""
        self.general_ui.model_version_label.setText(text)

    def set_grid_idtag_text(self, text: str) -> None:
        """Set the grid idtag label text on the File settings page."""
        self.general_ui.grid_idtag_label.setText(text)

    def get_apply_impedance_tolerances(self) -> bool:
        """Return whether impedance tolerances should be applied."""
        return self.power_flow_ui.apply_impedance_tolerances_checkBox.isChecked()

    def get_distributed_slack(self) -> bool:
        """Return whether distributed slack is enabled in Power Flow settings."""
        return self.power_flow_ui.distributed_slack_checkBox.isChecked()

    def set_tolerance_index(self, value: int) -> None:
        """Set the power flow tolerance exponent spinbox value."""
        self.power_flow_ui.tolerance_spinBox.setValue(value)

    def get_harmonics_use_spectra(self) -> bool:
        """Return whether harmonics should use orders from device spectra."""
        return self.harmonics_ui.harmonics_use_spectra_checkBox.isChecked()

    def get_harmonic_orders(self) -> List[float]:
        """Return the configured list of harmonic orders."""
        orders: List[float] = list()
        row: int
        for row in range(self.harmonics_ui.harmonics_orders_listWidget.count()):
            item: QtWidgets.QListWidgetItem | None = (
                self.harmonics_ui.harmonics_orders_listWidget.item(row)
            )
            if item is not None:
                val: Any = item.data(QtCore.Qt.ItemDataRole.UserRole)
                orders.append(float(val) if val is not None else float(item.text()))
            else:
                pass
        return orders

    def get_rx_threshold_info(self) -> Tuple[bool, float]:
        """Return ``(enabled, threshold)`` for grid reduction r+x filtering."""
        enabled: bool = self.grid_reduction_ui.rxThresholdCheckBox.isChecked()
        val: float = 1.0 / (10.0 ** self.grid_reduction_ui.rxThresholdSpinBox.value())
        return enabled, val

    def get_remove_by_type_selected(self) -> List[str]:
        """Return checked device type names in the grid reduction list."""
        model = self.grid_reduction_ui.removeByTypeListView.model()
        selected: List[str] = list()
        if isinstance(model, QtGui.QStandardItemModel):
            row: int
            for row in range(model.rowCount()):
                item = model.item(row)
                if item is not None and item.checkState() == QtCore.Qt.CheckState.Checked:
                    selected.append(item.text())
                else:
                    pass
        else:
            pass
        return selected

    def get_branch_rating_info(self) -> Tuple[float, bool]:
        """Return ``(rating_factor, override_values)`` from the Branch Rating page."""
        return (
            float(self.branch_rating_ui.branch_rating_doubleSpinBox.value()),
            bool(self.branch_rating_ui.rating_override_checkBox.isChecked()),
        )

    def get_cluster_number(self) -> int:
        """Return the configured number of clusters."""
        return int(self.clustering_ui.cluster_number_spinBox.value())

    def set_cluster_number(self, value: int) -> None:
        """Set the number of clusters spinbox value."""
        self.clustering_ui.cluster_number_spinBox.setValue(value)

    def get_node_grouping_params(self) -> Tuple[float, int]:
        """Return ``(sigma, min_group_size)`` from the Node Grouping page."""
        return (
            float(self.node_grouping_ui.node_distances_sigma_doubleSpinBox.value()),
            int(self.node_grouping_ui.node_distances_elements_spinBox.value()),
        )

    def get_stochastic_params(self) -> Tuple[Any, float, int]:
        """Return ``(method, voltage_variance_tol, samples)`` from the Stochastic PF page."""
        tol: float = 1.0 / (10.0 ** self.stochastic_ui.tolerance_stochastic_spinBox.value())
        return (
            self.stochastic_ui.stochastic_pf_method_comboBox.currentData(),
            tol,
            int(self.stochastic_ui.max_iterations_stochastic_spinBox.value()),
        )

    def get_cascading_additional_islands(self) -> int:
        """Return the additional islands count from the Cascading page."""
        return int(self.cascading_ui.cascading_islands_spinBox.value())

    def get_reliability_params(self) -> Tuple[ReliabilityMode, int]:
        """Return ``(method, samples)`` from the Reliability page."""
        return (
            self.reliability_ui.reliability_method_comboBox.currentData(),
            int(self.reliability_ui.max_iterations_reliability_spinBox.value()),
        )

    def get_investments_params(self) -> Tuple[InvestmentEvaluationMethod, InvestmentsEvaluationObjectives, int, int]:
        """Return ``(method, objective, max_evaluations, firm_capacity_share)`` from Investments page."""
        return (
            self.investments_ui.investment_evaluation_method_ComboBox.currentData(),
            self.investments_ui.investment_evaluation_objfunc_ComboBox.currentData(),
            int(self.investments_ui.max_investments_evluation_number_spinBox.value()),
            int(self.investments_ui.firmCapacityShareSpinBox.value()),
        )

    def get_sddp_stage_length(self) -> int:
        """Return SDDP stage length."""
        return int(self.sddp_ui.sddp_stage_length_spinBox.value())

    def get_sddp_random_seed(self) -> int:
        """Return SDDP random seed."""
        return int(self.sddp_ui.sddp_random_seed_spinBox.value())

    def get_cpf_params(self) -> Dict[str, Any]:
        """Return Continuation Power Flow settings dictionary."""
        return {
            "max_iterations": int(self.cpf_ui.vs_max_iterations_spinBox.value()),
            "stop_at": self.cpf_ui.vc_stop_at_comboBox.currentData(),
            "start_from_default": self.cpf_ui.start_vs_from_default_radioButton.isChecked(),
            "start_from_selected": self.cpf_ui.start_vs_from_selected_radioButton.isChecked(),
            "atc_mode": self.cpf_ui.atcRadioButton.isChecked(),
            "alpha": float(self.cpf_ui.alpha_doubleSpinBox.value()),
            "departure_idx": int(self.cpf_ui.vs_departure_comboBox.currentIndex()),
            "target_idx": int(self.cpf_ui.vs_target_comboBox.currentIndex()),
        }

    def set_vs_departure_target_model(self, model: QtCore.QAbstractItemModel) -> None:
        """Set the item model for CPF departure and target combo-boxes."""
        self.cpf_ui.vs_departure_comboBox.setModel(model)
        self.cpf_ui.vs_target_comboBox.setModel(model)

    def get_atc_params(self) -> Dict[str, Any]:
        """Return ATC / NTC linear settings."""
        return {
            "threshold": float(self.ntc_linear_ui.atcThresholdSpinBox.value()),
            "transfer_method": self.ntc_optimization_ui.transferMethodComboBox.currentData(),
            "use_pf_values": self.ntc_linear_ui.usePfValuesForAtcCheckBox.isChecked(),
            "distributed_slack": self.power_flow_ui.distributed_slack_checkBox.isChecked(),
            "n1_consideration": self.ntc_linear_ui.n1ConsiderationCheckBox.isChecked(),
        }

    def get_contingency_filter_by(self) -> ContingencyFilteringMethods:
        """Return the selected contingency filtering method."""
        return self.contingencies_ui.contingency_filter_by_comboBox.currentData()

    def set_lodf_threshold_enabled(self, enabled: bool) -> None:
        """Enable or disable the LODF threshold spinbox."""
        self.linear_ui.lodf_threshold_doubleSpinBox.setEnabled(enabled)

    def set_contingency_groups_filter_model(self, model: QtCore.QAbstractItemModel | None) -> None:
        """Set the item model for the contingency group filter list view."""
        self.contingencies_ui.contingency_group_filter_listView.setModel(model)

    def get_contingency_groups_filter_selected_indices(self) -> List[int]:
        """Return selected row indices from the contingency group filter list view."""
        return [
            idx.row()
            for idx in self.contingencies_ui.contingency_group_filter_listView.selectedIndexes()
        ]

    def get_from_to_exchange_types(self) -> Tuple[DeviceType, DeviceType]:
        """Return ``(from_device_type, to_device_type)`` from the Transfer settings page."""
        return (
            self.transfer_ui.fromComboBox.currentData(),
            self.transfer_ui.toComboBox.currentData(),
        )

    def set_from_to_list_models(
        self,
        from_model: QtCore.QAbstractItemModel,
        to_model: QtCore.QAbstractItemModel,
    ) -> None:
        """Set the item models for the Transfer from/to list views."""
        self.transfer_ui.fromListView.setModel(from_model)
        self.transfer_ui.toListView.setModel(to_model)

    def get_from_to_checked_indices(self) -> Tuple[List[int], List[int]]:
        """Return checked row indices for ``fromListView`` and ``toListView``."""
        from_idx: List[int] = list()
        to_idx: List[int] = list()
        from_model = self.transfer_ui.fromListView.model()
        to_model = self.transfer_ui.toListView.model()
        if isinstance(from_model, QtGui.QStandardItemModel):
            r: int
            for r in range(from_model.rowCount()):
                item = from_model.item(r)
                if item is not None and item.checkState() == QtCore.Qt.CheckState.Checked:
                    from_idx.append(r)
                else:
                    pass
        else:
            pass
        if isinstance(to_model, QtGui.QStandardItemModel):
            r2: int
            for r2 in range(to_model.rowCount()):
                item2 = to_model.item(r2)
                if item2 is not None and item2.checkState() == QtCore.Qt.CheckState.Checked:
                    to_idx.append(r2)
                else:
                    pass
        else:
            pass
        return from_idx, to_idx

    def get_config_structure(self) -> Dict[str, Dict[str, Any]]:
        """
        Return the persistent GUI preferences mapping for all settings pages.

        :return: Settings sections mapped to their GUI controls.
        """
        return {
            "graphics": {
                "dark_mode": self.general_ui.dark_mode_checkBox,
            },
            "general": {
                "base_power": self.general_ui.sbase_doubleSpinBox,
                "frequency": self.general_ui.fbase_doubleSpinBox,
                "engine": self.general_ui.engineComboBox,
            },
            "machine_learning": {
                "clustering": {
                    "cluster_number": self.clustering_ui.cluster_number_spinBox,
                },
                "node_grouping": {
                    "sigma": self.node_grouping_ui.node_distances_sigma_doubleSpinBox,
                    "n_elements": self.node_grouping_ui.node_distances_elements_spinBox,
                },
                "investments_evaluation": {
                    "investment_evaluation_method": self.investments_ui.investment_evaluation_method_ComboBox,
                    "max_investments_evluation_number": self.investments_ui.max_investments_evluation_number_spinBox,
                    "investment_evaluation_obj_func": self.investments_ui.investment_evaluation_objfunc_ComboBox,
                    "firm_capacity_share": self.investments_ui.firmCapacityShareSpinBox,
                },
                "stochastic": {
                    "method": self.stochastic_ui.stochastic_pf_method_comboBox,
                    "voltage_variance": self.stochastic_ui.tolerance_stochastic_spinBox,
                    "number_of_samples": self.stochastic_ui.max_iterations_stochastic_spinBox,
                },
                "cascading": {
                    "additional_islands": self.cascading_ui.cascading_islands_spinBox,
                },
                "reliability": {
                    "method": self.reliability_ui.reliability_method_comboBox,
                    "number_of_samples": self.reliability_ui.max_iterations_reliability_spinBox,
                },
            },
            "linear": {
                "ptdf_threshold": self.linear_ui.ptdf_threshold_doubleSpinBox,
                "lodf_threshold": self.linear_ui.lodf_threshold_doubleSpinBox,
                "correct_nonsense_values": self.linear_ui.ptdf_correct_nonsense_values_checkBox,
                "distributed_slack": self.linear_ui.ptdf_distributed_slack_checkBox,
                "use_jacobian": self.linear_ui.ptdf_use_jacobian_checkBox,
            },
            "power_flow": {
                "solver": self.power_flow_ui.solver_comboBox,
                "retry": self.power_flow_ui.helm_retry_checkBox,
                "distributed_slack": self.power_flow_ui.distributed_slack_checkBox,
                "ignore_single_node_islands": self.power_flow_ui.ignore_single_node_islands_checkBox,
                "use_voltage_guess": self.power_flow_ui.use_voltage_guess_checkBox,
                "precision": self.power_flow_ui.tolerance_spinBox,
                "acceleration": self.power_flow_ui.muSpinBox,
                "max_iterations": self.power_flow_ui.max_iterations_spinBox,
                "verbosity": self.power_flow_ui.verbositySpinBox,
                "reactive_power_control_mode": self.power_flow_ui.control_q_checkBox,
                "transformer_taps_module_control": self.power_flow_ui.control_tap_modules_checkBox,
                "transformer_taps_phase_control": self.power_flow_ui.control_tap_phase_checkBox,
                "remote_voltage_controls_switch": self.power_flow_ui.control_remote_voltage_checkBox,
                "orthogonalize_controls": self.power_flow_ui.orthogonalize_pf_controls_checkBox,
                "apply_temperature_correction": self.power_flow_ui.temperature_correction_checkBox,
                "apply_impedance_tolerances": self.power_flow_ui.apply_impedance_tolerances_checkBox,
                "add_pf_report": self.power_flow_ui.addPowerFlowReportCheckBox,
                "initialize_angles": self.power_flow_ui.initialize_pf_angles_checkBox,
                "controls_start_tolerance": self.power_flow_ui.controls_start_tolerance_spinBox,
            },
            "harmonics": {
                "use_spectra": self.harmonics_ui.harmonics_use_spectra_checkBox,
                "order": self.harmonics_ui.harmonics_order_doubleSpinBox,
            },
            "state_estimation": {
                "solver": self.se_ui.se_solver_comboBox,
                "tolerance": self.se_ui.se_tolerance_spinBox,
                "max_iter": self.se_ui.se_max_iterations_spinBox,
                "prefer_correct": self.se_ui.se_prefer_correct_checkBox,
                "fixed_slack": self.se_ui.se_fixed_slack_checkBox,
                "run_observability_analyis": self.se_ui.se_observability_analysis_checkBox,
                "add_pseudo_measurements": self.se_ui.se_add_pseudo_measurements_checkBox,
                "run_measurement_profiling": self.se_ui.se_measurements_profiling_checkBox,
            },
            "optimal_power_flow": {
                "method": self.opf_general_ui.lpf_solver_comboBox,
                "time_grouping": self.opf_linear_ui.opf_time_grouping_comboBox,
                "zone_grouping": self.opf_linear_ui.opfZonalGroupByComboBox,
                "mip_framework": self.opf_linear_ui.mip_framework_comboBox,
                "mip_solver": self.opf_linear_ui.mip_solver_comboBox,
                "contingency_tolerance": self.opf_linear_ui.opfContingencyToleranceSpinBox,
                "skip_generation_limits": self.opf_general_ui.skipOpfGenerationLimitsCheckBox,
                "consider_contingencies": self.opf_linear_ui.considerContingenciesOpfCheckBox,
                "dispatch_mode": self.opf_linear_ui.opfDispatchModeComboBox,
                "consider_ramps": self.opf_linear_ui.opfConsiderRampsCheckBox,
                "consider_time_up_down": self.opf_linear_ui.opfConsiderUpDownTimeCheckBox,
                "area_spinning_reserve": self.opf_linear_ui.opfSpinningReserveCheckBox,
                "add_opf_report": self.opf_general_ui.addOptimalPowerFlowReportCheckBox,
                "robust_mip": self.opf_linear_ui.fixOpfCheckBox,
                "save_mip": self.opf_linear_ui.save_mip_checkBox,
                "use_glsk_as_cost": self.opf_linear_ui.useGslkAsCostsOpfCheckBox,
                "quadratic_costs": self.opf_linear_ui.quadraticCostsOpfCheckBox,
                "add_losses_approximation": self.opf_linear_ui.approximateLossesOpfCheckBox,
                "consider_branch_angle_limits": self.opf_linear_ui.considerBranchAngleLimitsOpfCheckBox,
                "consider_ancillary_services": self.opf_linear_ui.considerAncillaryServicesOpfCheckBox,
                "ips_method": self.opf_nonlinear_ui.ips_method_comboBox,
                "ips_tolerance": self.opf_nonlinear_ui.ips_tolerance_spinBox,
                "ips_iterations": self.opf_nonlinear_ui.ips_iterations_spinBox,
                "ips_trust_radius": self.opf_nonlinear_ui.ips_trust_radius_doubleSpinBox,
                "ips_init_with_pf": self.opf_nonlinear_ui.ips_initialize_with_pf_checkBox,
                "ips_control_Qlimits": self.opf_nonlinear_ui.ips_control_Qlimits_checkBox,
                "ips_verbose": self.opf_general_ui.ips_verbose_spinBox,
            },
            "sddp": {
                "time_grouping": self.sddp_ui.sddp_time_grouping_comboBox,
                "stage_length": self.sddp_ui.sddp_stage_length_spinBox,
                "zone_grouping": self.sddp_ui.sddp_zonal_grouping_comboBox,
                "dispatch_mode": self.sddp_ui.sddp_dispatch_mode_comboBox,
                "max_iterations": self.sddp_ui.sddp_max_iterations_spinBox,
                "forward_samples": self.sddp_ui.sddp_forward_samples_spinBox,
                "convergence_tol": self.sddp_ui.sddp_tolerance_spinBox,
                "discount_factor": self.sddp_ui.sddp_discount_factor_doubleSpinBox,
                "random_seed": self.sddp_ui.sddp_random_seed_spinBox,
                "risk_measure_lambda": self.sddp_ui.sddp_risk_lambda_doubleSpinBox,
                "cvar_alpha": self.sddp_ui.sddp_cvar_alpha_doubleSpinBox,
                "terminal_water_value": self.sddp_ui.sddp_terminal_water_value_doubleSpinBox,
                "terminal_battery_value": self.sddp_ui.sddp_terminal_battery_value_doubleSpinBox,
                "max_cuts_per_stage": self.sddp_ui.sddp_max_cuts_per_stage_spinBox,
                "cyclic_horizon": self.sddp_ui.sddp_cyclic_horizon_checkBox,
                "prune_cuts": self.sddp_ui.sddp_prune_cuts_checkBox,
                "use_cuts_in_opf": self.sddp_ui.sddp_use_cuts_in_opf_checkBox,
            },
            "continuation_power_flow": {
                "max_iterations": self.cpf_ui.vs_max_iterations_spinBox,
                "stop_at": self.cpf_ui.vc_stop_at_comboBox,
                "increase_system_loading": self.cpf_ui.start_vs_from_default_radioButton,
                "lambda_factor": self.cpf_ui.alpha_doubleSpinBox,
                "points_from_time_series": self.cpf_ui.start_vs_from_selected_radioButton,
                "now": self.cpf_ui.vs_departure_comboBox,
                "target": self.cpf_ui.vs_target_comboBox,
                "available_transfer_capacity": self.cpf_ui.atcRadioButton,
            },
            "net_transfer_capacity": {
                "transfer_sensitivity_threshold": self.ntc_linear_ui.atcThresholdSpinBox,
                "transfer_method": self.ntc_optimization_ui.transferMethodComboBox,
                "Loading_threshold_to_report": self.ntc_optimization_ui.ntcReportLoadingThresholdSpinBox,
                "ntc_linear_consider_contingencies": self.ntc_linear_ui.n1ConsiderationCheckBox,
                "skip_generation_limits": self.ntc_optimization_ui.skipNtcGenerationLimitsCheckBox,
                "transmission_reliability_margin": self.ntc_optimization_ui.trmSpinBox,
                "use_branch_exchange_sensitivity": self.ntc_optimization_ui.ntcSelectBasedOnExchangeSensitivityCheckBox,
                "branch_exchange_sensitivity": self.ntc_optimization_ui.ntcAlphaSpinBox,
                "use_branch_rating_contribution": self.ntc_optimization_ui.ntcSelectBasedOnAcerCriteriaCheckBox,
                "branch_rating_contribution": self.ntc_optimization_ui.ntcLoadRuleSpinBox,
                "ntc_opt_consider_contingencies": self.ntc_optimization_ui.consider_ntc_contingencies_checkBox,
                "corrective_contingencies": self.ntc_optimization_ui.corrective_ntc_contingencies_checkBox,
                "strict_formulation": self.ntc_optimization_ui.strict_ntc_formulation_checkBox,
                "include_hvdc_exchange_sensitivity": self.ntc_optimization_ui.include_hvdc_exchange_sensitivity_checkBox,
                "use_pf_values_for_atc": self.ntc_linear_ui.usePfValuesForAtcCheckBox,
            },
            "nodal_hosting_capacity": {
                "method": self.nodal_capacity_ui.nodal_capacity_method_comboBox,
                "sense": self.nodal_capacity_ui.nodal_capacity_sense_SpinBox,
            },
            "contingencies": {
                "contingencies_engine": self.contingencies_ui.contingencyEngineComboBox,
                "base_power_flow": self.contingencies_ui.contingencyBaseSolverComboBox,
                "contingency_power_flow": self.contingencies_ui.contingencySolverComboBox,
                "distributed_slack": self.contingencies_ui.contingency_distributed_slack_checkBox,
                "filter_by": self.contingencies_ui.contingency_filter_by_comboBox,
                "use_srap": self.contingencies_ui.use_srap_checkBox,
                "srap_max_power": self.contingencies_ui.srap_limit_doubleSpinBox,
                "srap_top_n": self.contingencies_ui.srap_top_n_SpinBox,
                "srap_deadband": self.contingencies_ui.srap_deadband_doubleSpinBox,
                "contingency_deadband": self.contingencies_ui.contingency_deadband_SpinBox,
                "srap_revert_to_nominal_rating": self.contingencies_ui.srap_revert_to_nominal_rating_checkBox,
                "contingency_massive_report": self.contingencies_ui.contingency_detailed_massive_report_checkBox,
            },
            "file": {
                "store_results_in_file": self.general_ui.saveResultsCheckBox,
            },
            "dyn": {
                "problem": self.rms_ui.rms_problem_comboBox,
                "small_signal_modes_number": self.rms_small_signal_ui.rms_small_signal_modes_number_spinBox,
                "rms_int_method_comboBox": self.rms_ui.rms_integration_method_comboBox,
                "rms_initialization_method": self.rms_ui.rms_initialization_method_comboBox,
                "tolerance_rms_spinBox": self.rms_ui.tolerance_rms_spinBox,
                "sim_time_spinBox": self.rms_ui.rms_sim_time_spinBox,
                "h_spinBox": self.rms_ui.rms_h_spinBox,
                "ss_assessment_time_spinBox_2": self.rms_small_signal_ui.rms_ss_assessment_time_spinBox,
                "max_iter": self.rms_ui.rms_max_iter_spinBox,
                "limit_newton_correction": self.rms_ui.rms_limit_newton_correction_checkBox,
                "sparse_solver": self.rms_ui.rms_sparse_solver_comboBox,
                "init_fix_pf_bus_voltages": self.rms_ui.rms_init_fix_pf_bus_voltages_checkBox,
                "locate_logic_events": self.rms_ui.rms_locate_logic_events_checkBox,
                "logic_event_time_tolerance": self.rms_ui.rms_logic_event_time_tolerance_spinBox,
                "exclude_ac_deenergised_buses": self.rms_ui.rms_exclude_ac_deenergised_buses_checkBox,
                "bdf_absolute_tolerance": self.rms_ui.rms_bdf_absolute_tolerance_spinBox,
                "bdf_relative_tolerance": self.rms_ui.rms_bdf_relative_tolerance_spinBox,
                "bdf_max_step": self.rms_ui.rms_bdf_max_step_spinBox,
                "bdf_initial_step": self.rms_ui.rms_bdf_initial_step_spinBox,
                "bdf_min_step": self.rms_ui.rms_bdf_min_step_spinBox,
                "bdf_max_order": self.rms_ui.rms_bdf_max_order_spinBox,
                "bdf_max_steps": self.rms_ui.rms_bdf_max_steps_spinBox,
                "bdf_max_failures": self.rms_ui.rms_bdf_max_failures_spinBox,
                "bdf_suppress_algebraic": self.rms_ui.rms_bdf_suppress_algebraic_checkBox,
                "bdf_linear_solver": self.rms_ui.rms_bdf_linear_solver_comboBox,
                "fmi_state_event_time_tolerance": self.rms_ui.rms_fmi_state_event_time_tolerance_spinBox,
                "fmi_state_event_max_iterations": self.rms_ui.rms_fmi_state_event_max_iterations_spinBox,
                "fmi_me_newton_absolute_tolerance": self.rms_ui.rms_fmi_me_newton_absolute_tolerance_spinBox,
                "fmi_me_newton_relative_tolerance": self.rms_ui.rms_fmi_me_newton_relative_tolerance_spinBox,
                "fmi_me_newton_max_iterations": self.rms_ui.rms_fmi_me_newton_max_iterations_spinBox,
                "fmi_me_max_continuous_states": self.rms_ui.rms_fmi_me_max_continuous_states_spinBox,
                "fmi_me_max_runtime_evaluations_per_step": self.rms_ui.rms_fmi_me_max_runtime_evaluations_per_step_spinBox,
            },
            "emt": {
                "integration_method": self.emt_ui.emt_integration_method_comboBox,
                "initialization_method": self.emt_ui.emt_initialization_method_comboBox,
                "problem": self.emt_ui.emt_problem_comboBox,
                "solver_type": self.emt_ui.emt_solver_type_comboBox,
                "tolerance": self.emt_ui.tolerance_emt_spinBox,
                "simulation_time": self.emt_ui.emt_sim_time_spinBox,
                "step_size": self.emt_ui.emt_h_spinBox,
                "ss_assessment_time": self.emt_small_signal_ui.emt_ss_assessment_time_spinBox,
                "small_signal_modes_number": self.emt_small_signal_ui.emt_small_signal_modes_number_spinBox,
                "sss_target_period": self.emt_small_signal_ui.emt_sss_target_period_spinBox,
                "sss_build_type": self.emt_small_signal_ui.emt_sss_build_type_comboBox,
                "sparse_solver": self.emt_ui.emt_sparse_solver_comboBox,
                "compiled_warmup_policy": self.emt_ui.emt_compiled_warmup_policy_comboBox,
                "init_newton_tol": self.emt_ui.emt_init_newton_tol_spinBox,
                "init_newton_max_iter": self.emt_ui.emt_init_newton_max_iter_spinBox,
                "init_newton_backtracking": self.emt_ui.emt_init_newton_backtracking_checkBox,
                "init_ptc_dtau0": self.emt_ui.emt_init_ptc_dtau0_spinBox,
                "init_ptc_dtau_min": self.emt_ui.emt_init_ptc_dtau_min_spinBox,
                "init_ptc_dtau_max": self.emt_ui.emt_init_ptc_dtau_max_spinBox,
                "init_ptc_max_iter": self.emt_ui.emt_init_ptc_max_iter_spinBox,
                "init_ptc_backward_euler_residual": self.emt_ui.emt_init_ptc_backward_euler_residual_checkBox,
                "init_allow_state_equilibrium": self.emt_ui.emt_init_allow_state_equilibrium_checkBox,
                "init_fix_pf_bus_voltages": self.emt_ui.emt_init_fix_pf_bus_voltages_checkBox,
                "init_fix_seeded_states": self.emt_ui.emt_init_fix_seeded_states_checkBox,
                "newton_enable_backtracking": self.emt_ui.emt_newton_enable_backtracking_checkBox,
                "newton_backtracking_beta": self.emt_ui.emt_newton_backtracking_beta_spinBox,
                "newton_backtracking_min_alpha": self.emt_ui.emt_newton_backtracking_min_alpha_spinBox,
                "newton_backtracking_max_iter": self.emt_ui.emt_newton_backtracking_max_iter_spinBox,
                "newton_enable_fallback": self.emt_ui.emt_newton_enable_fallback_checkBox,
                "fmi_state_event_time_tolerance": self.emt_ui.emt_fmi_state_event_time_tolerance_spinBox,
                "fmi_state_event_max_iterations": self.emt_ui.emt_fmi_state_event_max_iterations_spinBox,
                "fmi_me_newton_absolute_tolerance": self.emt_ui.emt_fmi_me_newton_absolute_tolerance_spinBox,
                "fmi_me_newton_relative_tolerance": self.emt_ui.emt_fmi_me_newton_relative_tolerance_spinBox,
                "fmi_me_newton_max_iterations": self.emt_ui.emt_fmi_me_newton_max_iterations_spinBox,
                "fmi_me_max_continuous_states": self.emt_ui.emt_fmi_me_max_continuous_states_spinBox,
                "fmi_me_max_runtime_evaluations_per_step": self.emt_ui.emt_fmi_me_max_runtime_evaluations_per_step_spinBox,
                "sss_target_frequency_enabled": self.emt_small_signal_ui.emt_sss_target_frequency_checkBox,
                "sss_target_frequency": self.emt_small_signal_ui.emt_sss_target_frequency_spinBox,
                "sss_max_krylov_dim": self.emt_small_signal_ui.emt_sss_max_krylov_dim_spinBox,
                "sss_max_krylov_dim_cap": self.emt_small_signal_ui.emt_sss_max_krylov_dim_cap_spinBox,
                "sss_min_block_size": self.emt_small_signal_ui.emt_sss_min_block_size_spinBox,
                "sss_max_block_size": self.emt_small_signal_ui.emt_sss_max_block_size_spinBox,
                "sss_max_restarts": self.emt_small_signal_ui.emt_sss_max_restarts_spinBox,
                "sss_restart_tol": self.emt_small_signal_ui.emt_sss_restart_tol_spinBox,
                "sss_adaptive_restart": self.emt_small_signal_ui.emt_sss_adaptive_restart_checkBox,
                "sss_use_refined_ritz": self.emt_small_signal_ui.emt_sss_use_refined_ritz_checkBox,
                "sss_stagnation_improve_ratio": self.emt_small_signal_ui.emt_sss_stagnation_improve_ratio_spinBox,
                "sss_stagnation_patience": self.emt_small_signal_ui.emt_sss_stagnation_patience_spinBox,
            },
            "topology": {
                "use_rx_threshold": self.grid_reduction_ui.rxThresholdCheckBox,
                "rx_threshold": self.grid_reduction_ui.rxThresholdSpinBox,
                "branch_rating": self.branch_rating_ui.branch_rating_doubleSpinBox,
                "rating_override": self.branch_rating_ui.rating_override_checkBox,
            },
        }
