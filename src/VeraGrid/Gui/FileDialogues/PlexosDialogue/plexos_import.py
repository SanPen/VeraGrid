# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.PlexosDialogue.plexos_import_gui import Ui_Form
from VeraGridEngine.IO.file_open import FileOpenOptions
import os
from typing import Callable
from VeraGridEngine.enumerations import FileType

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class PlexosImportDialogue(QtWidgets.QDialog):
    """
    Import dialogue for PLEXOS projects and results.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the PLEXOS import dialogue.

        :param app: Main VeraGrid GUI controller.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('PLEXOS Import'))
        self.ui.title_label.setText(self.tr('PLEXOS Import'))
        self.ui.description_label.setText(self.tr(
            'Select a PLEXOS project. An exported results folder is optional; '
            'if provided, it must contain interval generation and node-load CSV files.'
        ))
        self.setModal(True)
        self._app = app
        self._file_type = FileType.Plexos
        self.merge_checkbox = self.ui.merge_checkbox
        self.import_button = self.ui.import_button
        self.ui.ech_browse_button.clicked.connect(self._select_ech)
        self.ui.dta_browse_button.clicked.connect(self._select_dta)
        self.ui.dta_clear_button.clicked.connect(self.ui.dta_edit.clear)
        self.import_button.clicked.connect(self._on_import)

    def _select_ech(self) -> None:
        """Select the PLEXOS project file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select PLEXOS project"), self._app.project_directory or "",
            self.tr("PLEXOS project (*.xml *.zip *.xlsx)"),
        )
        if filename:
            self.ui.ech_edit.setText(filename)
        else:
            pass

    def _select_dta(self) -> None:
        """Select the PLEXOS results folder.

        :return: None.
        """
        directory: str = QtWidgets.QFileDialog.getExistingDirectory(
            self, self.tr("Select PLEXOS results folder"), self._app.project_directory or "",
        )
        if directory:
            self.ui.dta_edit.setText(directory)
        else:
            pass

    def _on_import(self) -> None:
        """
        Validate the selected input file and start the threaded file-open workflow.

        :return: None.
        """
        ech_file: str = self.ui.ech_edit.text().strip()
        dta_file: str = self.ui.dta_edit.text().strip()
        generation_file: str = os.path.join(dta_file, "Interval", "ST Generator.Generation Sent Out.csv")
        load_file: str = os.path.join(dta_file, "Interval", "ST Node.Load.csv")
        if not os.path.isfile(ech_file):
            self._app.show_warning_toast(self.tr("Select an existing PLEXOS project file."))
        elif dta_file and not (os.path.isfile(generation_file) and os.path.isfile(load_file)):
            self._app.show_warning_toast(self.tr("The results folder must contain the generation and node-load CSV files."))
        else:
            options: FileOpenOptions = FileOpenOptions(file_type=self._file_type, plexos_results_folder=dta_file)
            post_fn: Callable[[], None] | None = (
                self._app.post_import_circuit if self.merge_checkbox.isChecked() else None
            )
            started: bool = self._app.open_file_now(
                filenames=ech_file,
                post_function=post_fn,
                options=options,
            )
            if started:
                self.accept()
            else:
                pass
