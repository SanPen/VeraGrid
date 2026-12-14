# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Any, Callable, Dict, TYPE_CHECKING, Tuple, Union
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtWidgets import QMainWindow

from VeraGrid.Gui.Server.server_window_ui import Ui_ServerWindow

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class ServerWindow(QMainWindow):
    """
    Standalone window for configuring and monitoring the VeraGrid server connection.
    """

    def __init__(self,
                 main_gui: VeraGridMainGUI | None = None,
                 parent: QtWidgets.QWidget | None = None) -> None:
        """
        Initialize the server window UI and keep it hidden until requested.

        :param main_gui: Main VeraGrid window used to synchronize visibility actions.
        :param parent: Optional Qt parent widget.
        :return: None.
        """
        QMainWindow.__init__(self, parent)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.ui: Ui_ServerWindow = Ui_ServerWindow()
        self.ui.setupUi(self)
        self._main_gui: VeraGridMainGUI | None = main_gui

    def showEvent(self, event: QtGui.QShowEvent) -> None:
        """
        Synchronize the main window action state when the server window becomes visible.

        :param event: Qt show event.
        :return: None.
        """
        QMainWindow.showEvent(self, event)
        if self._main_gui is not None and isinstance(self._main_gui, QtWidgets.QMainWindow):
            self._main_gui.set_server_window_action_checked(is_checked=True)
        else:
            pass

    def hideEvent(self, event: QtGui.QHideEvent) -> None:
        """
        Synchronize the main window action state when the server window is hidden.

        :param event: Qt hide event.
        :return: None.
        """
        if self._main_gui is not None and isinstance(self._main_gui, QtWidgets.QMainWindow):
            self._main_gui.set_server_window_action_checked(is_checked=False)
        else:
            pass
        QMainWindow.hideEvent(self, event)

    def closeEvent(self, event: QtGui.QCloseEvent) -> None:
        """
        Hide the pre-loaded server window instead of destroying its widgets on user close.

        :param event: Qt close event.
        :return: None.
        """
        # Keep the pre-loaded window alive (WA_DeleteOnClose=False) while accepting close
        # so WindowManager.close_all() can close the main application cleanly.
        self.hide()
        event.accept()

    def retranslate_ui(self) -> None:
        """
        Reapply Qt translations to the server window after a runtime language change.

        :return: None.
        """
        self.ui.retranslateUi(self)

    def set_table_model(self, model: QtCore.QAbstractItemModel) -> None:
        """
        Attach the server job table model to the jobs table view.

        :param model: Qt item model representing queued server jobs.
        :return: None.
        """
        self.ui.server_tableView.setModel(model)

    def connect_table_double_clicked(self, slot: Callable[..., Any]) -> None:
        """
        Connect a handler for double-clicking a job row in the server jobs table.

        :param slot: Callable invoked when a table cell is double-clicked.
        :return: None.
        """
        self.ui.server_tableView.doubleClicked.connect(slot)

    def set_status_text(self, text: str) -> None:
        """
        Update the server connection status label text.

        :param text: Status text to display.
        :return: None.
        """
        self.ui.server_status_label.setText(text)

    def get_gui_server_config_data(self) -> Dict[str, Union[str, int, bool]]:
        """
        Read the current server connection settings from the window widgets.

        :return: Dictionary of server configuration values.
        """
        return {
            "url": self.ui.server_url_lineEdit.text(),
            "port": self.ui.server_port_spinBox.value(),
            "user": "",
            "pwd": self.ui.server_pwd_lineEdit.text(),
            "secure": self.ui.secureServerConnectionCheckBox.isChecked(),
        }

    def apply_server_config(self, data: Dict[str, Union[str, int, bool]]) -> None:
        """
        Populate the server window widgets from a configuration dictionary.

        :param data: Dictionary of server configuration values.
        :return: None.
        """
        self.ui.server_url_lineEdit.setText(str(data.get("url", "localhost")))
        self.ui.server_port_spinBox.setValue(int(data.get("port", 8080)))
        self.ui.server_pwd_lineEdit.setText(str(data.get("pwd", "1234")))
        self.ui.secureServerConnectionCheckBox.setChecked(bool(data.get("secure", True)))

    def get_server_connection_values(self) -> Tuple[str, int, str, bool]:
        """
        Return the trimmed connection parameters needed to start the server driver.

        :return: Tuple of ``(url, port, password, secure)``.
        """
        url: str = self.ui.server_url_lineEdit.text().strip()
        port: int = self.ui.server_port_spinBox.value()
        pwd: str = self.ui.server_pwd_lineEdit.text().strip()
        secure: bool = self.ui.secureServerConnectionCheckBox.isChecked()
        return url, port, pwd, secure

    def get_selected_job_row(self) -> int | None:
        """
        Return the row index when exactly one job cell is selected in the table.

        :return: Selected row index, or ``None`` if selection is empty or multi-cell.
        """
        indices: list[QtCore.QModelIndex] = self.ui.server_tableView.selectedIndexes()
        if len(indices) == 1:
            return indices[0].row()
        else:
            return None
