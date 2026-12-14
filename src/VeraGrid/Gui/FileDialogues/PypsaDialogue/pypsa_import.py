# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from pathlib import Path
from typing import Callable, TYPE_CHECKING

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.PypsaDialogue.pypsa_import_gui import Ui_Form
from VeraGridEngine.enumerations import FileType
from VeraGridEngine.IO.file_open import FileOpenOptions

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class PypsaImportDialogue(QtWidgets.QDialog):
    """Import a PyPSA NetCDF or HDF5 network."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the PyPSA import page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr("PyPSA Import"))
        self.ui.title_label.setText(self.tr("PyPSA Import"))
        self.ui.description_label.setText(self.tr("Import a PyPSA NetCDF or HDF5 network. HDF5 requires PyTables."))
        self._app: VeraGridMainGUI = app
        self.setModal(True)
        self.ui.browse_button.clicked.connect(self._select_file)
        self.ui.import_button.clicked.connect(self._on_import)

    def _select_file(self) -> None:
        """Select a PyPSA network.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.windowTitle(), self._app.project_directory or "",
            self.tr("PyPSA networks (*.nc *.NC *.hdf5 *.HDF5 *.h5 *.H5 *.hdf *.HDF)"),
        )
        if filename:
            self.ui.path_edit.setText(filename)
        else:
            pass

    def _on_import(self) -> None:
        """Start the reader matching the selected network's extension.

        :return: None.
        """
        filename: str = self.ui.path_edit.text().strip()
        suffix: str = Path(filename).suffix.casefold()
        if suffix == '.nc':
            file_type: FileType = FileType.PyPsa
        elif suffix in ('.hdf5', '.h5', '.hdf'):
            file_type = FileType.PyPsa_h5
        else:
            self._app.show_warning_toast(self.tr("Select a PyPSA NetCDF or HDF5 file."))
            return
        options: FileOpenOptions = FileOpenOptions(file_type=file_type)
        post_fn: Callable[[], None] | None = (
            self._app.post_import_circuit if self.ui.merge_checkbox.isChecked() else None
        )
        started: bool = self._app.open_file_now(filenames=filename, post_function=post_fn, options=options)
        if started:
            self.accept()
        else:
            pass
