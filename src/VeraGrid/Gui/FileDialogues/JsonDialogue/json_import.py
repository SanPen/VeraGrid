# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.JsonDialogue.json_import_gui import Ui_Form
from VeraGridEngine.IO.file_open import FileOpenOptions
import os
from typing import Callable
from VeraGridEngine.enumerations import FileType

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class JsonImportDialogue(QtWidgets.QDialog):
    """
    Import dialogue for Electrical Json V3 (``.ejson3`` / ``.json``) files.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the JSON import dialogue.

        :param app: Main VeraGrid GUI controller.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('JSON Import'))
        self.ui.title_label.setText(self.tr('JSON Import'))
        self.ui.description_label.setText(self.tr('Import an Electrical JSON v3 (.ejson3) or legacy JSON (.json) file.'))
        self.setModal(True)
        self._app = app
        self._file_filter = self.tr('Electrical Json (*.ejson3 *.json)')
        self._file_type = FileType.VeraGrid_json
        self.path_edit = self.ui.path_edit
        self.browse_button = self.ui.browse_button
        self.merge_checkbox = self.ui.merge_checkbox
        self.import_button = self.ui.import_button
        self.browse_button.clicked.connect(self._on_browse)
        self.import_button.clicked.connect(self._on_import)

    def _on_browse(self) -> None:
        """
        Open a file-picker dialog and populate the input path line edit.

        :return: None.
        """
        project_dir: str = self._app.project_directory if self._app.project_directory is not None else ""
        filename: str
        _selected: str
        filename, _selected = QtWidgets.QFileDialog.getOpenFileName(
            self,
            self.windowTitle(),
            project_dir,
            self._file_filter,
        )
        if filename != "":
            self.path_edit.setText(filename)
        else:
            pass

    def _on_import(self) -> None:
        """
        Validate the selected input file and start the threaded file-open workflow.

        :return: None.
        """
        filename: str = self.path_edit.text().strip()
        if filename != "":
            file_type: FileType = FileType.VeraGrid_ejson3 if filename.lower().endswith(".ejson3") else FileType.VeraGrid_json
            options: FileOpenOptions = FileOpenOptions(file_type=file_type)
            post_fn: Callable[[], None] | None = (
                self._app.post_import_circuit if self.merge_checkbox.isChecked() else None
            )
            started: bool = self._app.open_file_now(
                filenames=filename,
                post_function=post_fn,
                options=options,
            )
            if started:
                self.accept()
            else:
                pass
        else:
            self._app.show_warning_toast(self.tr("Select a JSON file first."))
