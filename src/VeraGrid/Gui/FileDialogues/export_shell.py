# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Any, Dict, List, TYPE_CHECKING

from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.CGMESDialogue.cgmes_export import CgmesExportDialogue
from VeraGrid.Gui.FileDialogues.CimDialogue.cim_export import CimExportDialogue
from VeraGrid.Gui.FileDialogues.ResultsExportDialogue.results_export import ResultsExportDialogue
from VeraGrid.Gui.FileDialogues.ProfilesExportDialogue.profiles_export import ProfilesExportDialogue
from VeraGrid.Gui.FileDialogues.ContingenciesExportDialogue.contingencies_export import ContingenciesExportDialogue
from VeraGrid.Gui.FileDialogues.CatalogueExportDialogue.catalogue_export import CatalogueExportDialogue
from VeraGrid.Gui.FileDialogues.DgsDialogue.dgs_export import DgsExportDialogue
from VeraGrid.Gui.FileDialogues.ExcelDialogue.excel_export import ExcelExportDialogue
from VeraGrid.Gui.FileDialogues.H5Dialogue.h5_export import H5ExportDialogue
from VeraGrid.Gui.FileDialogues.JsonDialogue.json_export import JsonExportDialogue
from VeraGrid.Gui.FileDialogues.MatpowerDialogue.matpower_export import MatpowerExportDialogue
from VeraGrid.Gui.FileDialogues.PgmDialogue.pgm_export import PgmExportDialogue
from VeraGrid.Gui.FileDialogues.PsseDialogue.psse_export import PsseExportDialogue
from VeraGrid.Gui.FileDialogues.ScenarioDialogue.scenario_export import ScenarioExportDialogue
from VeraGrid.Gui.FileDialogues.SqliteDialogue.sqlite_export import SqliteExportDialogue
from VeraGrid.Gui.FileDialogues.UcteDialogue.ucte_export import UcteExportDialogue
from VeraGrid.Gui.FileDialogues.export_shell_ui import Ui_ExportShell

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class ExportShell(QtWidgets.QDialog):
    """
    Tree-navigated shell hosting all export-related file dialogues.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        initial_page: str | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the export shell, embed all export dialogue pages, and bind tree navigation.

        :param app: Main VeraGrid GUI controller.
        :param initial_page: Optional page title to select initially.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ExportShell = Ui_ExportShell()
        self.ui.setupUi(self)
        self.setModal(True)

        self._app: VeraGridMainGUI = app

        # Grid format dialogues
        self.cgmes_dialogue: CgmesExportDialogue = CgmesExportDialogue(app=self._app)
        self.cim_dialogue: CimExportDialogue = CimExportDialogue(app=self._app, parent=self)
        self.psse_dialogue: PsseExportDialogue = PsseExportDialogue(app=self._app)
        self.dgs_dialogue: DgsExportDialogue = DgsExportDialogue(app=self._app)
        self.matpower_dialogue: MatpowerExportDialogue = MatpowerExportDialogue(app=self._app)
        self.ucte_dialogue: UcteExportDialogue = UcteExportDialogue(app=self._app)
        self.pgm_dialogue: PgmExportDialogue = PgmExportDialogue(app=self._app, parent=self)

        # VeraGrid native/exchange format dialogues
        self.json_dialogue: JsonExportDialogue = JsonExportDialogue(app=self._app, parent=self)
        self.h5_dialogue: H5ExportDialogue = H5ExportDialogue(app=self._app, parent=self)
        self.excel_dialogue: ExcelExportDialogue = ExcelExportDialogue(app=self._app, parent=self)
        self.sqlite_dialogue: SqliteExportDialogue = SqliteExportDialogue(app=self._app, parent=self)
        self.scenario_dialogue: ScenarioExportDialogue = ScenarioExportDialogue(app=self._app, parent=self)

        # Data & results export dialogues
        self.results_dialogue: ResultsExportDialogue = ResultsExportDialogue(app=self._app, parent=self)
        self.profiles_dialogue: ProfilesExportDialogue = ProfilesExportDialogue(app=self._app, parent=self)
        self.contingencies_dialogue: ContingenciesExportDialogue = ContingenciesExportDialogue(app=self._app, parent=self)
        self.catalogue_dialogue: CatalogueExportDialogue = CatalogueExportDialogue(app=self._app, parent=self)

        self._page_entries: List[QtWidgets.QWidget] = [
            self.cgmes_dialogue,
            self.cim_dialogue,
            self.psse_dialogue,
            self.dgs_dialogue,
            self.matpower_dialogue,
            self.ucte_dialogue,
            self.pgm_dialogue,
            self.json_dialogue,
            self.h5_dialogue,
            self.excel_dialogue,
            self.sqlite_dialogue,
            self.scenario_dialogue,
            self.results_dialogue,
            self.profiles_dialogue,
            self.contingencies_dialogue,
            self.catalogue_dialogue,
        ]

        self._widget_to_index: Dict[QtWidgets.QWidget, int] = dict()
        self._title_to_item: Dict[str, QtWidgets.QTreeWidgetItem] = dict()

        # Embed every dialogue inside the stacked widget and forward accept/reject signals.
        idx: int
        page_widget: QtWidgets.QDialog
        for idx, page_widget in enumerate(self._page_entries):
            page_widget.setWindowFlags(QtCore.Qt.WindowType.Widget)
            page_widget.setSizeGripEnabled(False)
            page_widget.accepted.connect(self.accept)
            page_widget.rejected.connect(self.reject)
            self.ui.exportStackedWidget.addWidget(page_widget)
            self._widget_to_index[page_widget] = idx

        # Bind the Designer tree items to their corresponding pages.
        tree_entries = [
            (0, -1, 'Grid Formats', self.cgmes_dialogue),
            (0, 0, 'CGMES', self.cgmes_dialogue),
            (0, 1, 'UCTE', self.ucte_dialogue),
            (0, 2, 'CIM', self.cim_dialogue),
            (0, 3, 'PSS/e (RAW / RAWX)', self.psse_dialogue),
            (0, 4, 'PowerFactory (DGS)', self.dgs_dialogue),
            (0, 5, 'MATPOWER', self.matpower_dialogue),
            (0, 6, 'Power Grid Models', self.pgm_dialogue),
            (1, -1, 'VeraGrid Formats', self.json_dialogue),
            (1, 0, 'JSON (ejson3)', self.json_dialogue),
            (1, 1, 'HDF5 (gch5)', self.h5_dialogue),
            (1, 2, 'Microsoft Excel', self.excel_dialogue),
            (1, 3, 'SQLite', self.sqlite_dialogue),
            (1, 4, 'VeraGrid Scenario', self.scenario_dialogue),
            (2, -1, 'Data & Results', self.results_dialogue),
            (2, 0, 'Simulation Results (ZIP)', self.results_dialogue),
            (2, 1, 'Device Profiles (Excel)', self.profiles_dialogue),
            (2, 2, 'Contingencies (JSON)', self.contingencies_dialogue),
            (2, 3, 'Custom Catalogue', self.catalogue_dialogue),
        ]
        for group_index, child_index, title, target_widget in tree_entries:
            item: QtWidgets.QTreeWidgetItem = self.ui.exportTreeWidget.topLevelItem(group_index)
            if child_index >= 0:
                item = item.child(child_index)
            else:
                pass
            item.setData(0, QtCore.Qt.ItemDataRole.UserRole, self._widget_to_index[target_widget])
            self._title_to_item[title] = item

        self.ui.exportTreeWidget.expandAll()
        self.ui.exportTreeWidget.currentItemChanged.connect(self._on_tree_item_changed)
        self.ui.exportSplitter.setStretchFactor(0, 1)
        self.ui.exportSplitter.setStretchFactor(1, 3)
        self.ui.exportSplitter.setSizes([230, 690])

        if initial_page is not None and initial_page in self._title_to_item:
            self.ui.exportTreeWidget.setCurrentItem(self._title_to_item[initial_page])
        else:
            self.ui.exportTreeWidget.setCurrentItem(self._title_to_item["CGMES"])

    def _on_tree_item_changed(
        self,
        current: QtWidgets.QTreeWidgetItem | None,
        previous: QtWidgets.QTreeWidgetItem | None,
    ) -> None:
        """
        Switch the stacked export page when the user selects a tree item.

        :param current: Newly selected tree item.
        :param previous: Previously selected tree item.
        :return: None.
        """
        del previous
        if current is not None:
            page_idx: Any = current.data(0, QtCore.Qt.ItemDataRole.UserRole)
            if isinstance(page_idx, int) and 0 <= page_idx < self.ui.exportStackedWidget.count():
                self.ui.exportStackedWidget.setCurrentIndex(page_idx)
            else:
                pass
        else:
            pass

    def select_page(self, title: str) -> bool:
        """
        Select an export page by its tree title.

        :param title: Page title registered in the navigation tree.
        :return: True if the page exists and was selected, False otherwise.
        """
        item: QtWidgets.QTreeWidgetItem | None = self._title_to_item.get(title, None)
        if item is not None:
            self.ui.exportTreeWidget.setCurrentItem(item)
            return True
        else:
            return False
