# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from copy import copy
from pathlib import Path
from typing import TYPE_CHECKING

from PySide6 import QtCore, QtGui, QtWidgets

import VeraGrid.Gui.gui_functions as gf
from VeraGrid.Gui.FileDialogues.CGMESDialogue.cgmes_import_gui import Ui_CgmesImportDialog
from VeraGrid.Gui.FileDialogues.RosetaExplorer.RosetaExplorer import RosetaExplorerGUI
from VeraGrid.Session.file_handler import FileOpenThread
from VeraGridEngine.IO.file_open import FileOpenOptions
from VeraGridEngine.enumerations import CGMESVersions, CgmesTopologyMode, FileType
from VeraGridEngine.IO.cim.cgmes.cgmes_enums import CgmesRecoveryMode

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class CgmesImportDialogue(QtWidgets.QDialog):
    """CGMES import options dialogue bound to :class:`FileOpenOptions`."""

    def __init__(self, app: VeraGridMainGUI, options: FileOpenOptions, select_files: bool = False,
                 filenames: list[str] | None = None) -> None:
        """Initialize the CGMES import options dialogue.

        :param app: Main I/O application controller.
        :param options: Mutable file-open options object.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self)
        self.ui = Ui_CgmesImportDialog()
        self.ui.setupUi(self)
        self.setModal(True)

        self.app: VeraGridMainGUI = app
        self.options: FileOpenOptions = options
        self.select_files: bool = select_files
        self.selected_files: list[str] = list(filenames) if filenames is not None else list()
        self.files_model: QtCore.QStringListModel = QtCore.QStringListModel(self.selected_files, self)
        self.ui.listView.setModel(self.files_model)
        self.ui.listView.viewport().installEventFilter(self)
        self.view_thread: FileOpenThread | None = None
        self.cgmes_explorer: RosetaExplorerGUI | None = None
        self.ui.selectFilesButton.setVisible(select_files)
        self.ui.clearFilesButton.setVisible(select_files)
        self.ui.filesLineEdit.setVisible(select_files)
        self.ui.selectFilesButton.clicked.connect(self._select_files)
        self.ui.clearFilesButton.clicked.connect(self._clear_files)

        self._version_values = list(CGMESVersions)
        self._topology_values = list(CgmesTopologyMode)
        self._recovery_values = list(CgmesRecoveryMode)

        self.ui.cgmesVersionComboBox.setModel(gf.ComboModel(enum_values=self._version_values, translate=self.tr))
        self.ui.cgmesTopologyComboBox.setModel(gf.ComboModel(enum_values=self._topology_values, translate=self.tr))
        self.ui.cgmesRecoveryComboBox.setModel(gf.ComboModel(enum_values=self._recovery_values, translate=self.tr))

        self._set_initial_values()
        self.ui.importButton.clicked.connect(self.do_it)

        self.ui.openCgmesDataButton.clicked.connect(self._open_cgmes_data)

    def _open_cgmes_data(self) -> None:
        """Read the selected files in the background for the CGMES explorer.

        :return: None.
        """
        if self.selected_files:
            self._store_options()
            options: FileOpenOptions = copy(self.options)
            options.file_type = FileType.CGMES
            self.view_thread = FileOpenThread(file_name=list(self.selected_files), options=options)
            self.view_thread.setParent(self.app)
            self.view_thread.finished.connect(self._show_cgmes_data)
            self.view_thread.finished.connect(self.view_thread.deleteLater)
            self.ui.openCgmesDataButton.setEnabled(False)
            self.view_thread.start()
        else:
            self.app.show_warning_toast(self.tr("Select CGMES files first."))

    def _show_cgmes_data(self) -> None:
        """Display the loaded CGMES model or report a reading failure.

        :return: None.
        """
        self.ui.openCgmesDataButton.setEnabled(True)
        thread: FileOpenThread | None = self.view_thread
        if thread is not None and thread.cgmes_circuit is not None:
            self.cgmes_explorer = RosetaExplorerGUI(parent=self)
            self.cgmes_explorer.set_grid_model(thread.cgmes_circuit)
            self.cgmes_explorer.set_logger(thread.cgmes_logger, message=False)
            self.cgmes_explorer.show()
        elif thread is not None:
            self.app.show_warning_toast(self.tr("Could not read CGMES files: {error}").format(error=str(thread.logger)))
        else:
            pass
        if thread is not None:
            self.view_thread = None
        else:
            pass

    def _set_initial_values(self) -> None:
        """Populate widgets from current :class:`FileOpenOptions` values.

        :return: None.
        """
        version = self.options.cgmes_version if self.options.cgmes_version is not None else CGMESVersions.v3_0_0
        self.ui.cgmesVersionComboBox.setCurrentIndex(self.ui.cgmesVersionComboBox.findData(version))
        self.ui.cgmesTopologyComboBox.setCurrentIndex(
            self.ui.cgmesTopologyComboBox.findData(self.options.cgmes_topology_mode)
        )
        self.ui.cgmesRecoveryComboBox.setCurrentIndex(
            self.ui.cgmesRecoveryComboBox.findData(self.options.cgmes_recovery_mode)
        )
        self.ui.cgmesMapAreasLikeRawCheckBox.setChecked(self.options.cgmes_map_areas_like_raw)
        self.ui.cgmesTryMapDcToHvdcCheckBox.setChecked(self.options.cgmes_try_to_map_dc_to_hvdc_line)
        self.ui.cgmesCreateBusbarPerCnCheckBox.setChecked(
            self.options.cgmes_create_busbar_section_for_every_connectivity_node
        )

    def _select_files(self) -> None:
        """Select CGMES archives or XML files.

        :return: None.
        """
        filenames: list[str]
        selected_filter: str
        filenames, selected_filter = QtWidgets.QFileDialog.getOpenFileNames(
            self, self.tr("Select CGMES files"), self.app.project_directory or "",
            self.tr("CGMES files (*.zip *.xml *.rdf);;All files (*)"),
        )
        self._add_files(filenames)

    def _add_files(self, filenames: list[str]) -> None:
        """Append files without duplicating existing entries.

        :param filenames: Files to add to the import selection.
        :return: None.
        """
        for filename in filenames:
            if filename not in self.selected_files:
                self.selected_files.append(filename)
            else:
                pass
        self.files_model.setStringList(self.selected_files)
        self.ui.filesLineEdit.setText("; ".join(self.selected_files))
        self.ui.filesLineEdit.setToolTip("\n".join(self.selected_files))

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        """Accept local CGMES files dropped onto the file list.

        :param watched: Object receiving the event.
        :param event: Qt event to process.
        :return: Whether the event was handled.
        """
        if watched is self.ui.listView.viewport() and isinstance(event, (QtGui.QDragEnterEvent, QtGui.QDropEvent)):
            filenames: list[str] = list()
            for url in event.mimeData().urls():
                path: Path = Path(url.toLocalFile())
                if url.isLocalFile() and path.is_file() and path.suffix.lower() in (".zip", ".xml", ".rdf"):
                    filenames.append(str(path))
                else:
                    pass
            if filenames:
                if event.type() == QtCore.QEvent.Type.Drop:
                    self._add_files(filenames)
                else:
                    pass
                event.setDropAction(QtCore.Qt.DropAction.CopyAction)
                event.accept()
            else:
                event.ignore()
            return True
        else:
            return super().eventFilter(watched, event)

    def _clear_files(self) -> None:
        """Clear the selected CGMES files.

        :return: None.
        """
        indexes: list[QtCore.QModelIndex] = self.ui.listView.selectionModel().selectedIndexes()
        if indexes:
            for index in sorted(indexes, key=QtCore.QModelIndex.row, reverse=True):
                del self.selected_files[index.row()]
        elif self.selected_files:
            answer: QtWidgets.QMessageBox.StandardButton = QtWidgets.QMessageBox.question(
                self, self.tr("Clear CGMES files"), self.tr("Remove all selected CGMES files?")
            )
            if answer == QtWidgets.QMessageBox.StandardButton.Yes:
                self.selected_files.clear()
            else:
                pass
        else:
            pass
        self.files_model.setStringList(self.selected_files)
        self.ui.filesLineEdit.setText("; ".join(self.selected_files))
        self.ui.filesLineEdit.setToolTip("\n".join(self.selected_files))

    def _store_options(self) -> None:
        """Store GUI values into :class:`FileOpenOptions`.

        :return: None.
        """
        self.options.cgmes_version = self.ui.cgmesVersionComboBox.currentData()
        self.options.cgmes_topology_mode = self.ui.cgmesTopologyComboBox.currentData()
        self.options.cgmes_recovery_mode = self.ui.cgmesRecoveryComboBox.currentData()
        self.options.cgmes_map_areas_like_raw = self.ui.cgmesMapAreasLikeRawCheckBox.isChecked()
        self.options.cgmes_try_to_map_dc_to_hvdc_line = self.ui.cgmesTryMapDcToHvdcCheckBox.isChecked()
        self.options.cgmes_create_busbar_section_for_every_connectivity_node = (
            self.ui.cgmesCreateBusbarPerCnCheckBox.isChecked()
        )

    def do_it(self) -> None:
        """Store the options and start the import or accept the dialogue.

        :return: None.
        """
        self._store_options()
        if self.select_files:
            if self.selected_files:
                self.options.file_type = FileType.CGMES
                started: bool = self.app.open_file_now(filenames=self.selected_files, options=self.options)
                if started:
                    self.accept()
                else:
                    pass
            else:
                self.app.show_warning_toast(self.tr("Select CGMES files first."))
        else:
            self.accept()
