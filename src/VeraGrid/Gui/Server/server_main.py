# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import os
import json
from typing import Dict, TYPE_CHECKING, Union
from PySide6 import QtCore
from VeraGridEngine.IO.file_system import get_create_veragrid_folder

from VeraGrid.Session.server_driver import ServerDriver
from VeraGrid.Gui.messages import warning_msg, yes_no_question

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class ServerMain(QtCore.QObject):
    """
    Server connection and remote job controller.
    """

    def __init__(self, main: VeraGridMainGUI) -> None:
        """
        Initialize the server controller with a reference to the main window.

        :param main: Main GUI window instance.
        :return: None.
        """
        QtCore.QObject.__init__(self, parent=main)
        self.main: VeraGridMainGUI = main

        # Server driver
        self.server_driver: ServerDriver = ServerDriver(url="", port=0, pwd="", secure=False)
        self.server_driver.setParent(self.main)
        self.server_driver.connected_signal.connect(self.server_connected)
        self.server_driver.finished.connect(self.post_start_stop_server)
        self.server_driver.status_signal.connect(self.main.server_window.set_status_text,
                                                 QtCore.Qt.ConnectionType.QueuedConnection)
        self.server_driver.jobs_data_signal.connect(self.server_driver.data_model.parse_data,
                                                    QtCore.Qt.ConnectionType.QueuedConnection)

        self.main.server_window.set_table_model(self.server_driver.data_model)

        # menu
        self.main.ui.actionEnable_server_mode.triggered.connect(self.server_start_stop)

        # table double click
        self.main.server_window.connect_table_double_clicked(self.get_results)

    @staticmethod
    def server_config_file_path() -> str:
        """
        get the config file path
        :return: config file path
        """
        return os.path.join(get_create_veragrid_folder(), 'server_config.json')

    def server_config_file_exists(self) -> bool:
        """
        Check if the config file exists
        :return: True / False
        """
        return os.path.exists(self.server_config_file_path())

    def get_gui_server_config_data(self):
        """
        Get server data from the GUI
        :return:
        """
        return self.main.server_window.get_gui_server_config_data()

    def save_server_config(self):
        """
        Save the GUI configuration
        :return:
        """
        data = self.get_gui_server_config_data()
        with open(self.server_config_file_path(), "w") as f:
            f.write(json.dumps(data, indent=4))

    def apply_server_config(self, data: Dict[str, Union[str, int]]) -> None:
        """
        Apply the server config
        :param data: Some local data
        """
        self.main.server_window.apply_server_config(data=data)

    def load_server_config(self) -> None:
        """
        Load server configuration from the local user folder
        """
        if self.server_config_file_exists():
            with open(self.server_config_file_path(), "r") as f:
                try:
                    data = json.load(f)
                    self.apply_server_config(data=data)
                except json.decoder.JSONDecodeError as e:
                    print(e)
                    self.save_server_config()
                    self.main.show_error_toast(self.tr("Server config file was erroneous, wrote a new one"))

    def server_start_stop(self):
        """

        :return:
        """
        if self.main.ui.actionEnable_server_mode.isChecked():

            # create a new driver
            url, port, pwd, secure = self.main.server_window.get_server_connection_values()
            self.server_driver.set_values(url=url,
                                          port=port,
                                          pwd=pwd,
                                          secure=secure,
                                          status_func=None)

            # save the last server config
            self.save_server_config()

            # run asynchronously
            self.server_driver.start()

        else:

            ok = yes_no_question(text=self.tr("The server connection is running, are you sure that you want to stop it?"),
                                 title=self.tr("Stop Server"))

            if ok:
                self.server_driver.cancel()
                self.main.ui.actionEnable_server_mode.setChecked(False)
            else:
                self.main.ui.actionEnable_server_mode.setChecked(True)

    def post_start_stop_server(self):
        """
        Post server run
        :return:
        """
        if not self.server_driver.is_running():
            if self.server_driver.logger.has_logs():
                error_message: str = self.server_driver.get_last_error_message().strip()

                if len(error_message) > 0:
                    toast_message: str = self.tr("Could not connect to the server: {error}").format(
                        error=error_message
                    )
                else:
                    toast_message = self.tr("Could not connect to the server :/")

                self.main.show_error_toast(message=toast_message, duration=5000)
                self.main.ui.actionEnable_server_mode.setChecked(False)
            else:
                pass
        else:
            pass

    def server_connected(self):
        """
        Called upon server connection
        :return:
        """
        self.main.show_info_toast(message=self.tr("Connected!"))


    def get_results(self):
        """

        :return:
        """

        row_idx: int | None = self.main.server_window.get_selected_job_row()

        if row_idx is not None:

            job = self.server_driver.data_model.jobs[row_idx]

            self.server_driver.download_results(job_id=job.id_tag,
                                                api_key="",
                                                local_filename=job.id_tag + '.results')

        self.main.show_info_toast(self.tr("Results received!"))
