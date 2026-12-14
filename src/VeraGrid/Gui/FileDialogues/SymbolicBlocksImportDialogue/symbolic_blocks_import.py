# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING
from PySide6 import QtWidgets
from VeraGrid.Gui.FileDialogues.file_selection_dialogue import FileSelectionDialogue
from VeraGrid.Gui.FileDialogues.SymbolicBlocksImportDialogue.symbolic_blocks_import_gui import Ui_Form as Ui_SymbolicBlocksImportDialogue

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class SymbolicBlocksImportDialogue(FileSelectionDialogue):
    """Present the SymbolicBlocksImportDialogue action."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_SymbolicBlocksImportDialogue = Ui_SymbolicBlocksImportDialogue()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr("Symbolic Blocks Import"))
        self.ui.title_label.setText(self.tr("Symbolic Blocks Import"))
        self.ui.description_label.setText(self.tr("Import symbolic templates from .vgblock or .veragrid files."))
        self.ui.merge_checkbox.hide()
        self.setModal(True)
        self._app: VeraGridMainGUI = app
        self.selected_files: list[str] = list()
        self._setup_file_list(self.ui.files_list_view, self.ui.path_edit, (".vgblock", ".veragrid"))
        self.ui.browse_button.clicked.connect(self._select_file)
        self.ui.clear_button.clicked.connect(self._clear_files)
        self.ui.import_button.clicked.connect(self._on_import)

    def _select_file(self) -> None:
        """Select a symbolic source.

        :return: None.
        """
        filenames: list[str]
        selected_filter: str
        filenames, selected_filter = QtWidgets.QFileDialog.getOpenFileNames(
            self, self.tr("Select symbolic templates"), self._app.project_directory or "",
            self.tr("Symbolic sources (*.vgblock *.VGBLOCK *.veragrid *.VERAGRID)"),
        )
        self._add_files(filenames)

    def _on_import(self) -> None:
        """Open the template configuration for the selected source.

        :return: None.
        """
        if self.selected_files:
            remaining: list[str] = list()
            for filename in self.selected_files:
                if self._app.import_symbolic_blocks(filename):
                    pass
                else:
                    remaining.append(filename)
            self.selected_files = remaining
            self._sync_file_list()
            if not remaining:
                self.accept()
            else:
                pass
        else:
            self._app.show_warning_toast(self.tr("Select a symbolic source first."))
