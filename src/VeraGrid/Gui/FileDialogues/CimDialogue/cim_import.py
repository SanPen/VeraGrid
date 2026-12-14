# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6 import QtGui, QtWidgets

from VeraGrid.Gui.FileDialogues.CimDialogue.cim_import_gui import Ui_Form
from VeraGridEngine.IO.file_open import FileOpenOptions
import os
import zipfile
from typing import Callable
from VeraGridEngine.enumerations import FileType

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class CimImportDialogue(QtWidgets.QDialog):
    """
    Import dialogue for CIM16 XML files.
    """

    def __init__(
        self,
        app: VeraGridMainGUI,
        parent: QtWidgets.QWidget | None = None,
    ) -> None:
        """
        Initialize the CIM import dialogue.

        :param app: Main VeraGrid GUI controller.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_Form = Ui_Form()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('CIM Import'))
        self.ui.title_label.setText(self.tr('CIM Import'))
        self.ui.description_label.setText(self.tr('Import CIM XML files (.xml) or ZIP archives (.zip) into VeraGrid.'))
        self.selected_files: list[str] = list()
        self.ui.path_edit.setReadOnly(True)
        self.setModal(True)
        self._app = app
        self._file_filter = self.tr('CIM (*.xml *.zip)')
        self._file_type = FileType.CIM
        self.path_edit = self.ui.path_edit
        self.browse_button = self.ui.browse_button
        self.merge_checkbox = self.ui.merge_checkbox
        self.import_button = self.ui.import_button
        self.browse_button.clicked.connect(self._on_browse)
        self.ui.clear_button.clicked.connect(self._clear_files)
        self.import_button.clicked.connect(self._on_import)

    def _on_browse(self) -> None:
        """
        Open a file-picker dialog and populate the input path line edit.

        :return: None.
        """
        project_dir: str = self._app.project_directory if self._app.project_directory is not None else ""
        filenames: list[str]
        _selected: str
        filenames, _selected = QtWidgets.QFileDialog.getOpenFileNames(
            self,
            self.windowTitle(),
            project_dir,
            self._file_filter,
        )
        if filenames:
            for filename in filenames:
                if filename not in self.selected_files:
                    self.selected_files.append(filename)
                else:
                    pass
            self.path_edit.setText("; ".join(self.selected_files))
            self.path_edit.setToolTip("\n".join(self.selected_files))
        else:
            pass

    def _clear_files(self) -> None:
        """Clear the selected CIM files.

        :return: None.
        """
        self.selected_files.clear()
        self.path_edit.clear()
        self.path_edit.setToolTip("")

    def _on_import(self) -> None:
        """
        Validate the selected input file and start the threaded file-open workflow.

        :return: None.
        """
        xml_names: list[str] = [os.path.basename(path) for path in self.selected_files if path.endswith('.xml')]
        archive_names: list[str] = list()
        uppercase_xml: bool = False
        empty_archive: str = ""
        for path in self.selected_files:
            if path.endswith('.zip'):
                try:
                    with zipfile.ZipFile(path) as archive:
                        archive_xml_count: int = 0
                        for name in archive.namelist():
                            if name.endswith('.xml'):
                                archive_names.append(os.path.splitext(name)[0])
                                archive_xml_count += 1
                            elif name.lower().endswith('.xml'):
                                uppercase_xml = True
                            else:
                                pass
                        if archive_xml_count == 0:
                            empty_archive = path
                        else:
                            pass
                except (OSError, zipfile.BadZipFile):
                    # The import worker reports unreadable archives in its log.
                    pass
            else:
                pass
        if len(xml_names) != len(set(xml_names)):
            self._app.show_warning_toast(self.tr("CIM XML files must have different names, even when selected from different folders."))
        elif uppercase_xml:
            self._app.show_warning_toast(self.tr("CIM ZIP archives must use the lowercase .xml extension for every XML file."))
        elif empty_archive:
            self._app.show_warning_toast(self.tr("No CIM XML files found in {file_name}.").format(file_name=empty_archive))
        elif len(xml_names) + len(archive_names) != len(set(xml_names).union(archive_names)):
            self._app.show_warning_toast(self.tr("Selected CIM files contain XML entries with the same path. Choose files with distinct XML paths."))
        elif self.selected_files:
            options: FileOpenOptions = FileOpenOptions(file_type=self._file_type)
            post_fn: Callable[[], None] | None = (
                self._app.post_import_circuit if self.merge_checkbox.isChecked() else None
            )
            started: bool = self._app.open_file_now(
                filenames=self.selected_files,
                post_function=post_fn,
                options=options,
            )
            if started:
                self.accept()
            else:
                pass
        else:
            self._app.show_warning_toast(self.tr("Select CIM files first."))
