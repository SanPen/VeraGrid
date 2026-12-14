# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.PgmDialogue.pgm_import_gui import Ui_Form
from VeraGridEngine.IO.file_open import FileOpenOptions
from typing import Callable
from VeraGridEngine.enumerations import FileType

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class PgmImportDialogue(QtWidgets.QDialog):
    """
    Import dialogue for Power Grid Model (``.pgm``) files.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the Power Grid Models import dialogue.

        :param app: Main VeraGrid GUI controller.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('Power Grid Models Import'))
        self.ui.title_label.setText(self.tr('Power Grid Models Import'))
        self.ui.description_label.setText(self.tr(
            'Import a VeraGrid-exported Power Grid Model file (.pgm). '
            'The file does not contain base power, frequency or profile timestamps; '
            'enter those values below.'
        ))
        self.setModal(True)
        self._app = app
        self._file_filter = self.tr('Power Grid Models (*.pgm *.PGM)')
        self._file_type = FileType.PGM
        self.path_edit = self.ui.path_edit
        self.browse_button = self.ui.browse_button
        self.merge_checkbox = self.ui.merge_checkbox
        self.import_button = self.ui.import_button
        self.browse_button.clicked.connect(self._on_browse)
        self.import_button.clicked.connect(self._on_import)

    def _on_import(self) -> None:
        """
        Start the file import with the selected conversion settings.

        :return: None.
        """
        self._perform_import()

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

    def _perform_import(self) -> None:
        """
        Validate the selected input file and start the threaded file-open workflow.

        :return: None.
        """
        filename: str = self.path_edit.text().strip()
        if filename != "":
            options: FileOpenOptions = FileOpenOptions(
                file_type=self._file_type,
                pgm_base_mva=self.ui.base_spin.value(),
                pgm_frequency_hz=self.ui.frequency_spin.value(),
                pgm_profile_start=self.ui.start_edit.dateTime().toString('yyyy-MM-dd HH:mm:ss'),
                pgm_profile_interval_minutes=self.ui.interval_spin.value(),
            )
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
            self._app.show_warning_toast(self.tr('Select a Power Grid Model file first.'))
