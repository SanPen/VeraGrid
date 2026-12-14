# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6 import QtWidgets

from VeraGrid.Gui.FileDialogues.PgmDialogue.pgm_export_gui import Ui_Form
from VeraGridEngine.IO.file_open import FileOpenOptions
from VeraGridEngine.IO.file_save import FileSavingOptions
import os
from typing import Callable
from VeraGridEngine.Compilers.circuit_to_pgm import PGM_AVAILABLE, PGM_UNAVAILABLE_REASON
from VeraGridEngine.enumerations import FileType

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class PgmExportDialogue(QtWidgets.QDialog):
    """
    Export dialogue for Power Grid Model (``.pgm``) files.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the Power Grid Models export dialogue.

        :param app: Main VeraGrid GUI controller.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('Power Grid Models Export'))
        self.ui.title_label.setText(self.tr('Power Grid Models Export'))
        self.ui.description_label.setText(self.tr('Export the active circuit to a Power Grid Model file (.pgm).'))
        self.setModal(True)
        self._app = app
        self._file_filter = self.tr('Power Grid Models (*.pgm)')
        self._file_type = FileType.PGM
        self._default_extension = '.pgm'
        self.path_edit = self.ui.path_edit
        self.browse_button = self.ui.browse_button
        self.export_button = self.ui.export_button
        self.browse_button.clicked.connect(self._on_browse)
        self.export_button.clicked.connect(self._on_export)

    def _on_export(self) -> None:
        """
        Verify PGM availability before running the file export.

        :return: None.
        """
        if PGM_AVAILABLE:
            self._perform_export()
        else:
            self._app.show_warning_toast(
                self.tr("Power Grid Model unavailable: {reason}").format(reason=PGM_UNAVAILABLE_REASON)
            )

    def _default_output_path(self) -> str:
        """
        Build a default output path from the active project directory and grid name.

        :return: Suggested file path without forcing an extension.
        """
        project_dir: str = self._app.project_directory if self._app.project_directory is not None else ""
        grid_name: str = self._app.settings_window.get_grid_name()
        return os.path.join(project_dir, grid_name)

    def _on_browse(self) -> None:
        """
        Open a save-file dialog and populate the output path line edit.

        :return: None.
        """
        suggested: str = self.path_edit.text().strip() or self._default_output_path()
        filename: str
        _selected: str
        filename, _selected = QtWidgets.QFileDialog.getSaveFileName(
            self,
            self.windowTitle(),
            suggested,
            self._file_filter,
        )
        if filename != "":
            self.path_edit.setText(filename)
        else:
            pass

    def _perform_export(self) -> None:
        """
        Validate the destination path and trigger the circuit export on the main window.

        :return: None.
        """
        filename: str = self.path_edit.text().strip()
        if filename == "":
            self._on_browse()
            filename = self.path_edit.text().strip()
        else:
            pass

        if filename != "":
            name: str
            ext: str
            name, ext = os.path.splitext(filename)
            if ext == "":
                filename = name + self._default_extension
            else:
                pass
            self._app.file_name = filename
            self._app.save_file_now(
                filename=filename,
                type_selected=self._file_filter,
                options=FileSavingOptions(
                    file_type=self._file_type,
                    scn_idx=self._app.database_tab.get_time_series_scn_idx(),
                ),
            )
            self.accept()
        else:
            pass
