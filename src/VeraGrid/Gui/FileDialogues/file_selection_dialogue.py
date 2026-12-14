# SPDX-License-Identifier: MPL-2.0
"""Shared file list behavior for multi-file import dialogues."""

from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets


class FileSelectionDialogue(QtWidgets.QDialog):
    """Provide file selection, removal, and drag and drop for an import page."""

    def _setup_file_list(self, view: QtWidgets.QListView, path_edit: QtWidgets.QLineEdit,
                         extensions: tuple[str, ...]) -> None:
        """Connect the Designer list to the selected file paths.

        :param view: File list view.
        :param path_edit: File summary field.
        :param extensions: Supported lowercase filename extensions.
        :return: None.
        """
        self.file_list: QtWidgets.QListView = view
        self.file_path_edit: QtWidgets.QLineEdit = path_edit
        self.file_extensions: tuple[str, ...] = extensions
        self.files_model: QtCore.QStringListModel = QtCore.QStringListModel(self.selected_files, self)
        self.file_list.setModel(self.files_model)
        self.file_list.viewport().installEventFilter(self)

    def _sync_file_list(self) -> None:
        """Update the list and summary after the file selection changes.

        :return: None.
        """
        self.files_model.setStringList(self.selected_files)
        self.file_path_edit.setText("; ".join(self.selected_files))
        self.file_path_edit.setToolTip("\n".join(self.selected_files))

    def _add_files(self, filenames: list[str]) -> None:
        """Add paths to the selection without duplicates.

        :param filenames: Files to add.
        :return: None.
        """
        for filename in filenames:
            if filename not in self.selected_files:
                self.selected_files.append(filename)
            else:
                pass
        self._sync_file_list()

    def _clear_files(self) -> None:
        """Remove selected rows, or confirm removal of all files.

        :return: None.
        """
        indexes: list[QtCore.QModelIndex] = self.file_list.selectionModel().selectedIndexes()
        if indexes:
            for index in sorted(indexes, key=QtCore.QModelIndex.row, reverse=True):
                del self.selected_files[index.row()]
        elif self.selected_files:
            answer: QtWidgets.QMessageBox.StandardButton = QtWidgets.QMessageBox.question(
                self, self.tr("Clear files"), self.tr("Remove all selected files?")
            )
            if answer == QtWidgets.QMessageBox.StandardButton.Yes:
                self.selected_files.clear()
            else:
                pass
        else:
            pass
        self._sync_file_list()

    def eventFilter(self, watched: QtCore.QObject, event: QtCore.QEvent) -> bool:
        """Add supported local files dropped onto the list.

        :param watched: Object receiving the event.
        :param event: Qt event to process.
        :return: Whether the event was handled.
        """
        if watched is self.file_list.viewport() and isinstance(event, (QtGui.QDragEnterEvent, QtGui.QDropEvent)):
            filenames: list[str] = list()
            for url in event.mimeData().urls():
                path: Path = Path(url.toLocalFile())
                if url.isLocalFile() and path.is_file() and path.suffix.casefold() in self.file_extensions:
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
