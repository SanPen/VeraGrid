# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Callable, TYPE_CHECKING

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.VeraGridDialogue.veragrid_import_gui import Ui_Form
from VeraGridEngine.enumerations import FileType
from VeraGridEngine.IO.file_open import FileOpenOptions

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class VeraGridImportDialogue(QtWidgets.QDialog):
    """Select a native VeraGrid or legacy GridCal project."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the project import page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr("VeraGrid Project Import"))
        self.ui.title_label.setText(self.tr("VeraGrid Project Import"))
        self.ui.description_label.setText(self.tr("Import a VeraGrid or legacy GridCal project."))
        self._app: VeraGridMainGUI = app
        self.setModal(True)
        self.ui.browse_button.clicked.connect(self._select_file)
        self.ui.import_button.clicked.connect(self._on_import)

    def _select_file(self) -> None:
        """Select a project file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.windowTitle(), self._app.project_directory or "",
            self.tr("VeraGrid projects (*.veragrid *.VERAGRID *.gridcal *.GRIDCAL)"),
        )
        if filename:
            self.ui.path_edit.setText(filename)
        else:
            pass

    def _on_import(self) -> None:
        """Load the selected project, optionally merging it into the current circuit.

        :return: None.
        """
        filename: str = self.ui.path_edit.text().strip()
        if filename:
            options: FileOpenOptions = FileOpenOptions(file_type=FileType.VeraGrid)
            post_fn: Callable[[], None] | None = (
                self._app.post_import_circuit if self.ui.merge_checkbox.isChecked() else None
            )
            started: bool = self._app.open_file_now(filenames=filename, post_function=post_fn, options=options)
            if started:
                self.accept()
            else:
                pass
        else:
            self._app.show_warning_toast(self.tr("Select a VeraGrid project first."))
