# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.EurostagDialogue.eurostag_import_gui import Ui_Form
from VeraGridEngine.IO.file_open import FileOpenOptions
import os
from typing import Callable
from VeraGridEngine.enumerations import FileType

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class EurostagImportDialogue(QtWidgets.QDialog):
    """
    Import dialogue for MATPOWER ``.m`` case files.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the Eurostag import dialogue.

        :param app: Main VeraGrid GUI controller.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('Eurostag Import'))
        self.ui.title_label.setText(self.tr('Eurostag Import'))
        self.ui.description_label.setText(self.tr('Select the Eurostag network (.ech) and dynamic (.dta) files.'))
        self.setModal(True)
        self._app = app
        self._file_type = FileType.Eurostag
        self.merge_checkbox = self.ui.merge_checkbox
        self.import_button = self.ui.import_button
        self.ui.ech_browse_button.clicked.connect(self._select_ech)
        self.ui.dta_browse_button.clicked.connect(self._select_dta)
        self.import_button.clicked.connect(self._on_import)

    def _select_ech(self) -> None:
        """Select the Eurostag network file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select Eurostag network"), self._app.project_directory or "",
            self.tr("Eurostag network (*.ech *.ECH)"),
        )
        if filename:
            self.ui.ech_edit.setText(filename)
        else:
            pass

    def _select_dta(self) -> None:
        """Select the Eurostag dynamic data file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select Eurostag dynamic data"), self._app.project_directory or "",
            self.tr("Eurostag dynamic data (*.dta *.DTA)"),
        )
        if filename:
            self.ui.dta_edit.setText(filename)
        else:
            pass

    def _on_import(self) -> None:
        """
        Validate the selected input file and start the threaded file-open workflow.

        :return: None.
        """
        ech_file: str = self.ui.ech_edit.text().strip()
        dta_file: str = self.ui.dta_edit.text().strip()
        if os.path.splitext(ech_file)[1].lower() == ".ech" and os.path.splitext(dta_file)[1].lower() == ".dta":
            options: FileOpenOptions = FileOpenOptions(file_type=self._file_type)
            post_fn: Callable[[], None] | None = (
                self._app.post_import_circuit if self.merge_checkbox.isChecked() else None
            )
            started: bool = self._app.open_file_now(
                filenames=[ech_file, dta_file],
                post_function=post_fn,
                options=options,
            )
            if started:
                self.accept()
            else:
                pass
        else:
            self._app.show_warning_toast(self.tr("Select one .ech file and one .dta file."))
