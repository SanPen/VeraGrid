# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import TYPE_CHECKING
from PySide6 import QtGui, QtWidgets
from VeraGrid.Gui.FileDialogues.PsseDialogue.psse_import_gui import Ui_PsseImportDialog
from VeraGridEngine.IO.file_open import FileOpenOptions, determine_file_type
from VeraGridEngine.basic_structures import Logger

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class PsseImportDialogue(QtWidgets.QDialog):
    """
    GridMergeDialogue
    """

    def __init__(self, app: VeraGridMainGUI, options: FileOpenOptions, select_files: bool = False) -> None:
        """
        GridMergeDialogue
        :param app: App pointer
        """
        QtWidgets.QDialog.__init__(self)
        self.ui = Ui_PsseImportDialog()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('PSS/e import'))
        self.ui.fileLineEdit.setVisible(select_files)
        self.ui.selectFileButton.setVisible(select_files)
        self.ui.selectFileButton.clicked.connect(self._select_file)
        self.ui.selectConButton.clicked.connect(self._select_con_file)
        self.ui.selectDyrButton.clicked.connect(self._select_dyr_file)
        self.select_files: bool = select_files
        self.setModal(True)

        self.app = app

        self.logger = Logger()

        self.options = options
        self.ui.conFileLineEdit.setText(options.psse_con_file)
        self.ui.dyrFileLineEdit.setText(options.psse_dyr_file)
        self.ui.adjust_taps_to_discrete_positions_checkBox.setChecked(options.psse_adjust_taps_to_discrete_positions)
        self.ui.use_short_names_checkBox.setChecked(options.psse_use_short_names)
        self.ui.flatten_virtual_taps_checkBox.setChecked(options.psse_flatten_virtual_taps)

        self.ui.importButton.clicked.connect(self.do_it)

    def _select_file(self) -> None:
        """Select a PSS/e RAW or RAWX file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select PSS/e file"), self.app.project_directory or "",
            self.tr("PSS/e files (*.raw *.RAW *.rawx *.RAWX)"),
        )
        if filename:
            self.ui.fileLineEdit.setText(filename)
        else:
            pass

    def _select_con_file(self) -> None:
        """Select an optional PSS/E contingency file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select contingency file"), self.app.project_directory or "",
            self.tr("PSS/e contingency files (*.con *.CON)"))
        if filename:
            self.ui.conFileLineEdit.setText(filename)
        else:
            pass

    def _select_dyr_file(self) -> None:
        """Select an optional PSS/E dynamics file.

        :return: None.
        """
        filename: str
        selected_filter: str
        filename, selected_filter = QtWidgets.QFileDialog.getOpenFileName(
            self, self.tr("Select dynamics file"), self.app.project_directory or "",
            self.tr("PSS/e dynamics files (*.dyr *.DYR)"))
        if filename:
            self.ui.dyrFileLineEdit.setText(filename)
        else:
            pass

    def do_it(self) -> None:
        """

        :return:
        """
        self.options.psse_adjust_taps_to_discrete_positions = self.ui.adjust_taps_to_discrete_positions_checkBox.isChecked()
        self.options.psse_use_short_names = self.ui.use_short_names_checkBox.isChecked()
        self.options.psse_flatten_virtual_taps = self.ui.flatten_virtual_taps_checkBox.isChecked()
        self.options.psse_con_file = self.ui.conFileLineEdit.text().strip()
        self.options.psse_dyr_file = self.ui.dyrFileLineEdit.text().strip()
        if self.select_files:
            filename: str = self.ui.fileLineEdit.text()
            if filename:
                self.options.file_type = determine_file_type(filename)
                started: bool = self.app.open_file_now(filenames=filename, options=self.options)
                if started:
                    self.accept()
                else:
                    pass
            else:
                self.app.show_warning_toast(self.tr("Select a PSS/e file first."))
        else:
            self.accept()
