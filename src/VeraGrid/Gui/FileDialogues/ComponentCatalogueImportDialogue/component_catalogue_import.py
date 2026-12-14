# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
from typing import TYPE_CHECKING
from zipfile import BadZipFile
from PySide6 import QtGui, QtWidgets
from VeraGrid.Gui.FileDialogues.ComponentCatalogueImportDialogue.component_catalogue_import_gui import Ui_Form as Ui_ComponentCatalogueImportDialogue

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class ComponentCatalogueImportDialogue(QtWidgets.QDialog):
    """Present the ComponentCatalogueImportDialogue action."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ComponentCatalogueImportDialogue = Ui_ComponentCatalogueImportDialogue()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr("Component Catalogue Import"))
        self.ui.title_label.setText(self.tr("Component Catalogue Import"))
        self.ui.description_label.setText(self.tr("Import a custom component catalogue from an Excel workbook."))
        self.ui.merge_checkbox.hide()
        self.setModal(True)
        self._app: VeraGridMainGUI = app
        self.ui.browse_button.clicked.connect(self._select_file)
        self.ui.import_button.clicked.connect(self._on_import)

    def _select_file(self) -> None:
        """Select a catalogue workbook.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select component catalogue"), self._app.project_directory or "", self.tr("Catalogue (*.xlsx)"),
        )
        if filename:
            self.ui.path_edit.setText(filename)
        else:
            pass

    def _on_import(self) -> None:
        """Import the selected catalogue.

        :return: None.
        """
        filename: str = self.ui.path_edit.text().strip()
        if filename:
            if os.path.isfile(filename):
                try:
                    imported: bool = self._app.load_custom_catalogue(filename)
                except (OSError, ValueError, KeyError, BadZipFile) as error:
                    self._app.show_warning_toast(self.tr("Could not import catalogue: {error}").format(error=str(error)))
                else:
                    if imported:
                        self.accept()
                    else:
                        pass
            else:
                self._app.show_warning_toast(self.tr("The catalogue file does not exist."))
        else:
            self._app.show_warning_toast(self.tr("Select a catalogue workbook first."))
