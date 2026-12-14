# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Any, Dict, List, TYPE_CHECKING

from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.FileDialogues.CGMESDialogue.cgmes_import import CgmesImportDialogue
from VeraGrid.Gui.FileDialogues.CimDialogue.cim_import import CimImportDialogue
from VeraGrid.Gui.FileDialogues.CoordinatesInput.coordinates_dialogue import CoordinatesInputGUI
from VeraGrid.Gui.FileDialogues.ContingenciesImportDialogue.contingencies_import import ContingenciesImportDialogue
from VeraGrid.Gui.FileDialogues.SymbolicBlocksImportDialogue.symbolic_blocks_import import SymbolicBlocksImportDialogue
from VeraGrid.Gui.FileDialogues.FmuImportDialogue.fmu_import import FmuImportDialogue
from VeraGrid.Gui.FileDialogues.NativeDllImportDialogue.native_dll_import import NativeDllImportDialogue
from VeraGrid.Gui.FileDialogues.DgsDialogue.dgs_import import DgsImportDialogue
from VeraGrid.Gui.FileDialogues.ExcelDialogue.excel_import import ExcelImportDialogue
from VeraGrid.Gui.FileDialogues.H5Dialogue.h5_import import H5ImportDialogue
from VeraGrid.Gui.FileDialogues.IidmDialogue.iidm_import import IidmImportDialogue
from VeraGrid.Gui.FileDialogues.JsonDialogue.json_import import JsonImportDialogue
from VeraGrid.Gui.FileDialogues.DeltaDialogue.delta_import import DeltaImportDialogue
from VeraGrid.Gui.FileDialogues.VeraGridDialogue.veragrid_import import VeraGridImportDialogue
from VeraGrid.Gui.FileDialogues.ComponentCatalogueImportDialogue.component_catalogue_import import ComponentCatalogueImportDialogue
from VeraGrid.Gui.FileDialogues.MatpowerDialogue.matpower_import import MatpowerImportDialogue
from VeraGrid.Gui.FileDialogues.PandapowerDialogue.pandapower_import import PandapowerImportDialogue
from VeraGrid.Gui.FileDialogues.PgmDialogue.pgm_import import PgmImportDialogue
from VeraGrid.Gui.FileDialogues.PsseDialogue.psse_import import PsseImportDialogue
from VeraGrid.Gui.FileDialogues.SqliteDialogue.sqlite_import import SqliteImportDialogue
from VeraGrid.Gui.FileDialogues.UcteDialogue.ucte_import import UcteImportDialogue
from VeraGrid.Gui.FileDialogues.PypsaDialogue.pypsa_import import PypsaImportDialogue
from VeraGrid.Gui.FileDialogues.OpenDssDialogue.opendss_import import OpenDssImportDialogue
from VeraGrid.Gui.FileDialogues.EurostagDialogue.eurostag_import import EurostagImportDialogue
from VeraGrid.Gui.FileDialogues.DpxDialogue.dpx_import import DpxImportDialogue
from VeraGrid.Gui.FileDialogues.PwfDialogue.pwf_import import PwfImportDialogue
from VeraGrid.Gui.FileDialogues.PlexosDialogue.plexos_import import PlexosImportDialogue
from VeraGrid.Gui.FileDialogues.EpcDialogue.epc_import import EpcImportDialogue
from VeraGrid.Gui.FileDialogues.import_shell_ui import Ui_ImportShell
from VeraGridEngine.IO.file_open import FileOpenOptions

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI



class ImportShell(QtWidgets.QDialog):
    """
    Tree-navigated shell hosting all import-related file dialogues.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        options: FileOpenOptions | None = None,
        initial_page: str | None = None,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the import shell, embed all import dialogue pages, and bind tree navigation.

        :param app: Main VeraGrid GUI controller.
        :param options: Mutable file-open options shared across format import pages.
        :param initial_page: Optional page title to select initially.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ImportShell = Ui_ImportShell()
        self.ui.setupUi(self)
        self.setModal(True)

        self._app: VeraGridMainGUI = app
        self._options: FileOpenOptions = options if options is not None else FileOpenOptions()

        # Grid format dialogues
        self.cgmes_dialogue: CgmesImportDialogue = CgmesImportDialogue(app=self._app, options=self._options, select_files=True)
        self.cim_dialogue: CimImportDialogue = CimImportDialogue(app=self._app, parent=self)
        self.psse_dialogue: PsseImportDialogue = PsseImportDialogue(app=self._app, options=self._options, select_files=True)
        self.dgs_dialogue: DgsImportDialogue = DgsImportDialogue(options=self._options, app=self._app)
        self.matpower_dialogue: MatpowerImportDialogue = MatpowerImportDialogue(app=self._app, parent=self)
        self.ucte_dialogue: UcteImportDialogue = UcteImportDialogue(app=self._app, parent=self)
        self.iidm_dialogue: IidmImportDialogue = IidmImportDialogue(app=self._app, parent=self)
        self.pandapower_dialogue: PandapowerImportDialogue = PandapowerImportDialogue(app=self._app, parent=self)
        self.pgm_dialogue: PgmImportDialogue = PgmImportDialogue(app=self._app, parent=self)

        self.pypsa_dialogue: PypsaImportDialogue = PypsaImportDialogue(app=self._app, parent=self)

        self.opendss_dialogue: OpenDssImportDialogue = OpenDssImportDialogue(app=self._app, parent=self)

        self.eurostag_dialogue: EurostagImportDialogue = EurostagImportDialogue(app=self._app, parent=self)

        self.dpx_dialogue: DpxImportDialogue = DpxImportDialogue(app=self._app, parent=self)

        self.pwf_dialogue: PwfImportDialogue = PwfImportDialogue(app=self._app, parent=self)

        self.epc_dialogue: EpcImportDialogue = EpcImportDialogue(app=self._app, parent=self)



        self.plexos_dialogue: PlexosImportDialogue = PlexosImportDialogue(app=self._app, parent=self)

        # VeraGrid native/exchange format dialogues
        self.json_dialogue: JsonImportDialogue = JsonImportDialogue(app=self._app, parent=self)
        self.delta_dialogue: DeltaImportDialogue = DeltaImportDialogue(app=self._app, parent=self)
        self.veragrid_dialogue: VeraGridImportDialogue = VeraGridImportDialogue(app=self._app, parent=self)
        self.h5_dialogue: H5ImportDialogue = H5ImportDialogue(app=self._app, parent=self)
        self.excel_dialogue: ExcelImportDialogue = ExcelImportDialogue(app=self._app, parent=self)
        self.sqlite_dialogue: SqliteImportDialogue = SqliteImportDialogue(app=self._app, parent=self)

        # Data & catalogue dialogues
        self.coordinates_dialogue: CoordinatesInputGUI = CoordinatesInputGUI(grid=self._app.circuit, parent=self)
        self.contingencies_dialogue: ContingenciesImportDialogue = ContingenciesImportDialogue(app=self._app, parent=self)
        self.catalogue_dialogue: ComponentCatalogueImportDialogue = ComponentCatalogueImportDialogue(app=self._app, parent=self)

        # Dynamic model dialogues
        self.symbolic_blocks_dialogue: SymbolicBlocksImportDialogue = SymbolicBlocksImportDialogue(app=self._app, parent=self)
        self.fmu_dialogue: FmuImportDialogue = FmuImportDialogue(app=self._app, parent=self)
        self.native_dll_dialogue: NativeDllImportDialogue = NativeDllImportDialogue(app=self._app, parent=self)

        self._page_entries: List[QtWidgets.QWidget] = [
            self.cgmes_dialogue,
            self.cim_dialogue,
            self.psse_dialogue,
            self.dgs_dialogue,
            self.matpower_dialogue,
            self.ucte_dialogue,
            self.iidm_dialogue,
            self.pandapower_dialogue,
            self.pgm_dialogue,
            self.pypsa_dialogue,
            self.opendss_dialogue,
            self.eurostag_dialogue,
            self.dpx_dialogue,
            self.pwf_dialogue,
            self.epc_dialogue,
            self.plexos_dialogue,
            self.json_dialogue,
            self.delta_dialogue,
            self.veragrid_dialogue,
            self.h5_dialogue,
            self.excel_dialogue,
            self.sqlite_dialogue,
            self.coordinates_dialogue,
            self.contingencies_dialogue,
            self.catalogue_dialogue,
            self.symbolic_blocks_dialogue,
            self.fmu_dialogue,
            self.native_dll_dialogue,
        ]

        self._widget_to_index: Dict[QtWidgets.QWidget, int] = dict()
        self._title_to_item: Dict[str, QtWidgets.QTreeWidgetItem] = dict()

        # Embed every dialogue inside the stacked widget and forward accept/reject signals.
        idx: int
        page_widget: QtWidgets.QWidget
        for idx, page_widget in enumerate(self._page_entries):
            page_widget.setWindowFlags(QtCore.Qt.WindowType.Widget)
            if isinstance(page_widget, QtWidgets.QDialog):
                page_widget.setSizeGripEnabled(False)
                page_widget.accepted.connect(self.accept)
                page_widget.rejected.connect(self.reject)
            else:
                pass
            self.ui.importStackedWidget.addWidget(page_widget)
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
            (0, 6, 'IIDM (PowSyBl)', self.iidm_dialogue),
            (0, 7, 'Pandapower', self.pandapower_dialogue),
            (0, 8, 'Power Grid Models', self.pgm_dialogue),
            (0, 9, 'PyPSA', self.pypsa_dialogue),
            (0, 10, 'OpenDSS', self.opendss_dialogue),
            (0, 11, 'Eurostag', self.eurostag_dialogue),
            (0, 12, 'DPX', self.dpx_dialogue),
            (0, 13, 'ANAREDE PWF', self.pwf_dialogue),
            (0, 14, 'GE PSLF EPC', self.epc_dialogue),
            (0, 15, 'PLEXOS', self.plexos_dialogue),
            (1, -1, 'VeraGrid Formats', self.json_dialogue),
            (1, 0, 'JSON (ejson3)', self.json_dialogue),
            (1, 1, 'VeraGrid Differential', self.delta_dialogue),
            (1, 2, 'VeraGrid Project', self.veragrid_dialogue),
            (1, 3, 'HDF5 (gch5)', self.h5_dialogue),
            (1, 4, 'Microsoft Excel', self.excel_dialogue),
            (1, 5, 'SQLite', self.sqlite_dialogue),
            (2, -1, 'Data & Catalogues', self.coordinates_dialogue),
            (2, 0, 'Bus Coordinates', self.coordinates_dialogue),
            (2, 1, 'Contingencies', self.contingencies_dialogue),
            (2, 2, 'Component Catalogue', self.catalogue_dialogue),
            (3, -1, 'Dynamic Models', self.symbolic_blocks_dialogue),
            (3, 0, 'Symbolic Blocks', self.symbolic_blocks_dialogue),
            (3, 1, 'FMU Model', self.fmu_dialogue),
            (3, 2, 'IEEE / CIGRE DLL', self.native_dll_dialogue),
        ]
        for group_index, child_index, title, target_widget in tree_entries:
            item: QtWidgets.QTreeWidgetItem = self.ui.importTreeWidget.topLevelItem(group_index)
            if child_index >= 0:
                item = item.child(child_index)
            else:
                pass
            item.setData(0, QtCore.Qt.ItemDataRole.UserRole, self._widget_to_index[target_widget])
            self._title_to_item[title] = item

        self.ui.importTreeWidget.expandAll()
        self.ui.importTreeWidget.currentItemChanged.connect(self._on_tree_item_changed)
        self.ui.importSplitter.setStretchFactor(0, 1)
        self.ui.importSplitter.setStretchFactor(1, 3)
        self.ui.importSplitter.setSizes([230, 690])

        if initial_page is not None and initial_page in self._title_to_item:
            self.ui.importTreeWidget.setCurrentItem(self._title_to_item[initial_page])
        else:
            self.ui.importTreeWidget.setCurrentItem(self._title_to_item["CGMES"])

    def _on_tree_item_changed(
        self,
        current: QtWidgets.QTreeWidgetItem | None,
        previous: QtWidgets.QTreeWidgetItem | None,
    ) -> None:
        """
        Switch the stacked import page when the user selects a tree item.

        :param current: Newly selected tree item.
        :param previous: Previously selected tree item.
        :return: None.
        """
        del previous
        if current is not None:
            page_idx: Any = current.data(0, QtCore.Qt.ItemDataRole.UserRole)
            if isinstance(page_idx, int) and 0 <= page_idx < self.ui.importStackedWidget.count():
                self.ui.importStackedWidget.setCurrentIndex(page_idx)
            else:
                pass
        else:
            pass

    def select_page(self, title: str) -> bool:
        """
        Select an import page by its tree title.

        :param title: Page title registered in the navigation tree.
        :return: True if the page exists and was selected, False otherwise.
        """
        item: QtWidgets.QTreeWidgetItem | None = self._title_to_item.get(title, None)
        if item is not None:
            self.ui.importTreeWidget.setCurrentItem(item)
            return True
        else:
            return False
