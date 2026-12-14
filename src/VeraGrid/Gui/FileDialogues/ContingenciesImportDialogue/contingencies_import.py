# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING
from PySide6 import QtGui, QtWidgets
from VeraGrid.Gui.FileDialogues.ContingenciesImportDialogue.contingencies_import_gui import Ui_Form as Ui_ContingenciesImportDialogue

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class ContingenciesImportDialogue(QtWidgets.QDialog):
    """Present the ContingenciesImportDialogue action."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ContingenciesImportDialogue = Ui_ContingenciesImportDialogue()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr("Contingencies Import"))
        self.ui.title_label.setText(self.tr("Contingencies Import"))
        self.ui.description_label.setText(self.tr("Import contingencies and contingency groups from a JSON file."))
        self.ui.merge_checkbox.hide()
        self.setModal(True)
        self._app: VeraGridMainGUI = app
        self.ui.browse_button.clicked.connect(self._select_file)
        self.ui.import_button.clicked.connect(self._on_import)

    def _select_file(self) -> None:
        """Select a contingencies file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select contingencies"), self._app.project_directory or "", self.tr("JSON (*.json)"),
        )
        if filename:
            self.ui.path_edit.setText(filename)
        else:
            pass

    def _on_import(self) -> None:
        """Import the selected contingencies.

        :return: None.
        """
        filename: str = self.ui.path_edit.text().strip()
        if filename:
            if self._app.import_contingencies(filename):
                self.accept()
            else:
                pass
        else:
            self._app.show_warning_toast(self.tr("Select a contingencies file first."))
