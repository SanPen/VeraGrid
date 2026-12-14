# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
import time
import requests
import asyncio
from uuid import uuid4
from warnings import warn
from urllib3 import disable_warnings, exceptions
from typing import Callable, Dict, Union, List, Any
from PySide6.QtCore import QThread, Signal
from PySide6 import QtCore
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Simulations.driver_handler import create_driver
from VeraGridEngine.IO.veragrid.remote import (gather_model_as_jsons_for_communication, RemoteInstruction, RemoteJob,
                                               send_json_data, get_certificate_path, get_certificate)
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Simulations.Reliability.blackout_driver import CascadingResults
from VeraGridEngine.Simulations.types import DRIVER_OBJECTS

disable_warnings(exceptions.InsecureRequestWarning)


class JobsModel(QtCore.QAbstractTableModel):
    """
    Class to populate a Qt table view with a pandas data frame
    """

    def __init__(self) -> None:
        """
        """
        QtCore.QAbstractTableModel.__init__(self)
        self.jobs: List[RemoteJob] = list()
        self.headers = ["Job id", "User", "Grid name", "Job Type", "Status", "Progress"]

    def clear(self):
        """
        Clear jobs
        """
        self.jobs.clear()

    def parse_data(self, data: List[Dict[str, Union[str, Dict[str, Any]]]]):
        """
        Parse the data from the server
        :param data:
        :return:
        """
        self.beginResetModel()
        self.jobs.clear()
        for job_data in data:
            job = RemoteJob(data=job_data)
            self.jobs.append(job)

        self.endResetModel()

    def flags(self, index: QtCore.QModelIndex):
        """

        :param index:
        :return:
        """
        return QtCore.Qt.ItemFlag.ItemIsEnabled | QtCore.Qt.ItemFlag.ItemIsSelectable

    def rowCount(self, parent: Union[QtCore.QModelIndex, QtCore.QPersistentModelIndex] = QtCore.QModelIndex()) -> int:
        """

        :param parent:
        :return:
        """
        return len(self.jobs)

    def columnCount(self, parent: Union[QtCore.QModelIndex, QtCore.QPersistentModelIndex] = QtCore.QModelIndex()) -> int:
        """

        :param parent:
        :return:
        """
        return len(self.headers)

    def data(self, index: QtCore.QModelIndex, role: int = QtCore.Qt.ItemDataRole.DisplayRole) -> Any:
        """

        :param index:
        :param role:
        :return:
        """
        if index.isValid() and role == QtCore.Qt.ItemDataRole.DisplayRole:

            job = self.jobs[index.row()]

            # "id_tag", "Grid name", "Job Type", "Status"
            if index.column() == 0:
                return job.id_tag
            elif index.column() == 1:
                return job.instruction.user
            elif index.column() == 2:
                return job.grid_name
            elif index.column() == 3:
                return job.instruction.operation.value if job.instruction.operation is not None else ""
            elif index.column() == 4:
                return job.status.value
            elif index.column() == 5:
                return job.progress
            else:
                return ""
        return None

    def setData(self, index, value, role=QtCore.Qt.ItemDataRole.DisplayRole):
        """

        :param index:
        :param value:
        :param role:
        :return:
        """
        return None

    def headerData(self,
                   section: int,
                   orientation: QtCore.Qt.Orientation,
                   role=QtCore.Qt.ItemDataRole.DisplayRole):
        """

        :param section:
        :param orientation:
        :param role:
        :return:
        """
        if role == QtCore.Qt.ItemDataRole.DisplayRole:
            if orientation == QtCore.Qt.Orientation.Horizontal:
                return self.headers[section]
            # elif orientation == QtCore.Qt.Orientation.Vertical:
            #     return self.jobs[section].id_tag

        return None


class ServerDriver(QThread):
    """
    Server driver
    """
    progress_signal = Signal(float)
    progress_text = Signal(str)
    done_signal = Signal()
    connected_signal = Signal()
    status_signal = Signal(str)
    jobs_data_signal = Signal(object)
    sync_event = Signal()
    items_processed_event = Signal()

    def __init__(self, url: str, port: int, pwd: str, sleep_time: int = 2, status_func: Callable[[str], None] | None = None,
                 secure: bool = False, request_timeout_s: float = 30.0):
        """
        Constructor
        :param url: Server URL
        :param port: Server port
        :param pwd: Server password
        :param sleep_time: Sleep time (s)
        :param status_func: a text function pointer
        :param request_timeout_s: Request timeout in seconds
        """
        QThread.__init__(self)

        self.url = url
        self.port = port
        self.pwd = pwd
        self.sleep_time = sleep_time
        self.request_timeout_s = request_timeout_s
        self.status_func: Callable[[str], None] | None = status_func
        self.secure = secure
        self.__running__ = False

        self.logger = Logger()

        self.data_model = JobsModel()
        self.data_model.setParent(self)

        self._loaded_certificate = False
        self._certificate_path = get_certificate_path()

        self.__cancel__ = False
        self.__pause__ = False
        self.last_error_message: str = ""

    def set_values(self, url: str, port: int, pwd: str, sleep_time: int = 2,
                   secure: bool = False,
                   status_func: Callable[[str], None] | None = None,
                   request_timeout_s: float = 30.0) -> None:
        """
        Set the values
        :param url: Server URL
        :param port: Server port
        :param pwd: Server password
        :param sleep_time: Sleep time (s)
        :param secure: Use https?
        :param status_func: a text function pointer
        :param request_timeout_s: Request timeout in seconds
        """
        self.url = url
        self.port = port
        self.pwd = pwd
        self.sleep_time = sleep_time
        self.request_timeout_s = request_timeout_s
        self.secure = secure
        self.status_func: Callable[[str], None] | None = status_func
        self.__running__ = False
        self.logger = Logger()
        self.last_error_message = ""

    def report_status(self, txt: str):
        """

        :param txt:
        :return:
        """
        self.status_signal.emit(txt)

    def base_url(self):
        """
        Base URL of the service
        :return:
        """
        if self.secure:
            return f"https://{self.url}:{self.port}"
        else:
            return f"http://{self.url}:{self.port}"

    def get_certificate_path(self):

        return self._certificate_path

    def get_request_verify_argument(self) -> str | bool:
        """
        Resolve the TLS verification argument for one requests call.

        :return: Certificate path when TLS is enabled, ``False`` otherwise.
        """
        if self.secure:
            return self._certificate_path
        else:
            return False

    def is_running(self) -> bool:
        """
        Check if the server is running
        :return:
        """
        return self.__running__

    def get_server_certificate(self) -> bool:
        """
        Try get the server certificate
        :return: ok?
        """

        return get_certificate(base_url=self.base_url(),
                               certificate_path=self._certificate_path,
                               pwd=self.pwd,
                               logger=self.logger)

    def server_connect(self) -> bool:
        """
        Try connecting to the server
        :return: ok?
        """

        # get the SSL certificate (only once per class instance)
        self._loaded_certificate = self.get_server_certificate()
        self.__running__ = False

        # Make a GET request to the root endpoint
        try:
            response = requests.get(f"{self.base_url()}/",
                                    headers={"API-Key": self.pwd},
                                    verify=self.get_request_verify_argument(),
                                    timeout=2)

            # Check if the request was successful
            if response.status_code == 200:
                # Print the response body
                # print("Response Body:", response.json())
                self.__running__ = True
                self.last_error_message = ""
                return True
            else:
                # Print error message
                self.last_error_message = f"Response error: {response.status_code} {response.text}"
                self.logger.add_error(msg="Response error", value=self.last_error_message)
                self.report_status(self.last_error_message)
                return False
        except requests.exceptions.RequestException as e:
            self.last_error_message = str(e)
            self.logger.add_error(msg="Connection error", value=self.last_error_message)
            self.report_status(self.last_error_message)
            return False

    def get_request_headers(self) -> Dict[str, str]:
        """
        Build the common API-key headers for one server request.

        :return: Request headers.
        """
        return {"API-Key": self.pwd}

    def get_last_error_message(self) -> str:
        """
        Return the last server connection or synchronization error text.

        :return: Last error text, or an empty string when none is stored.
        """
        return self.last_error_message

    def list_database_files_tree(self) -> List[Dict[str, Any]]:
        """
        List the stored database files and their nested models.

        :return: JSON-like file tree payload.
        """
        response = requests.get(
            url=f"{self.base_url()}/api/db/files",
            headers=self.get_request_headers(),
            verify=self.get_request_verify_argument(),
            timeout=20,
        )
        response.raise_for_status()
        payload: Any = response.json()

        if isinstance(payload, list):
            return payload
        else:
            raise ValueError("Unexpected database file tree response")

    def download_database_file(self,
                               file_idtag: str,
                               target_path: str,
                               model_idtag: str = "",
                               base_only: bool = False) -> None:
        """
        Download one stored file or model into one local VeraGrid archive.

        :param file_idtag: File identifier.
        :param target_path: Local output file path.
        :param model_idtag: Optional model identifier.
        :param base_only: Download only the base model when ``True``.
        :return: None.
        """
        params: Dict[str, Union[str, bool]] = dict()

        if len(model_idtag.strip()) > 0:
            params["model_idtag"] = model_idtag.strip()
        else:
            pass

        if base_only:
            params["base_only"] = True
        else:
            pass

        response = requests.get(
            url=f"{self.base_url()}/api/db/files/{file_idtag}/download",
            headers=self.get_request_headers(),
            params=params,
            stream=True,
            verify=self.get_request_verify_argument(),
            timeout=300,
        )
        response.raise_for_status()

        with open(target_path, "wb") as file_pointer:
            chunk: bytes
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if len(chunk) > 0:
                    file_pointer.write(chunk)
                else:
                    pass

    def replace_database_file(self,
                              file_idtag: str,
                              source_path: str,
                              upload_file_name: str) -> Dict[str, Any]:
        """
        Replace one stored file contents from one local VeraGrid archive.

        :param file_idtag: File identifier.
        :param source_path: Local archive path.
        :param upload_file_name: Human-readable file name to persist.
        :return: JSON response payload.
        """
        with open(source_path, "rb") as file_pointer:
            response = requests.post(
                url=f"{self.base_url()}/api/db/files/{file_idtag}/replace",
                headers={
                    "API-Key": self.pwd,
                    "Content-Type": "application/octet-stream",
                    "X-VeraGrid-File-Name": upload_file_name,
                },
                data=file_pointer,
                verify=self.get_request_verify_argument(),
                timeout=300,
            )

        response.raise_for_status()
        payload: Any = response.json()

        if isinstance(payload, dict):
            return payload
        else:
            raise ValueError("Unexpected replace-file response")

    def delete_database_file(self, file_idtag: str) -> Dict[str, Any]:
        """
        Delete one stored file.

        :param file_idtag: File identifier.
        :return: JSON response payload.
        """
        response = requests.delete(
            url=f"{self.base_url()}/api/db/files/{file_idtag}",
            headers=self.get_request_headers(),
            verify=self.get_request_verify_argument(),
            timeout=20,
        )
        response.raise_for_status()
        payload: Any = response.json()

        if isinstance(payload, dict):
            return payload
        else:
            raise ValueError("Unexpected delete-file response")

    def delete_database_model(self, file_idtag: str, model_idtag: str) -> Dict[str, Any]:
        """
        Delete one stored model.

        :param file_idtag: File identifier.
        :param model_idtag: Model identifier.
        :return: JSON response payload.
        """
        response = requests.delete(
            url=f"{self.base_url()}/api/db/files/{file_idtag}/models/{model_idtag}",
            headers=self.get_request_headers(),
            verify=self.get_request_verify_argument(),
            timeout=20,
        )
        response.raise_for_status()
        payload: Any = response.json()

        if isinstance(payload, dict):
            return payload
        else:
            raise ValueError("Unexpected delete-model response")

    def get_jobs(self) -> bool:
        """
        Try connecting to the server
        :return: ok?
        """
        # Make a GET request to the root endpoint
        try:
            response = requests.get(f"{self.base_url()}/jobs_list",
                                    headers={"API-Key": self.pwd},
                                    verify=self._certificate_path,
                                    timeout=2)

            # Check if the request was successful
            if response.status_code == 200:
                # Parse the response body
                self.jobs_data_signal.emit(response.json())
                return True
            else:
                # Print error message
                self.logger.add_error(msg=f"Response error", value=response.text)
                return False
        except ConnectionError as e:
            self.logger.add_error(msg=f"Connection error", value=str(e))
            return False
        except Exception as e:
            self.logger.add_error(msg=f"General exception error", value=str(e))
            return False

    def send_job(self, grid: MultiCircuit, instruction: RemoteInstruction) -> Dict[str, Any] | None:
        """
        
        :param grid:
        :param instruction:
        :return: 
        """
        websocket_url = f"{self.base_url()}/upload_job"

        if self.is_running():
            model_data = gather_model_as_jsons_for_communication(circuit=grid, instruction=instruction)

            response = asyncio.get_event_loop().run_until_complete(
                send_json_data(json_data=model_data,
                               endpoint_url=websocket_url,
                               certificate=self._certificate_path,
                               timeout=self.request_timeout_s)
            )

            return response

        else:
            return None

    def delete_job(self, job_id: str, api_key: str) -> dict:
        """
        Delete a specific job by ID using the REST API.

        :param job_id: The ID of the job to delete_with_dialogue
        :param api_key: The API key for authentication
        :return: Response from the server
        """
        url = f"{self.base_url()}/jobs/{job_id}"
        headers = {
            "accept": "application/json",
            "API-Key": api_key
        }
        response = requests.delete(url, headers=headers, verify=self._certificate_path, timeout=30)

        if response.status_code == 200:
            return response.json()
        else:
            response.raise_for_status()
            return dict()

    def download_results(self, job_id: str, api_key: str, local_filename: str):
        """

        :param job_id:
        :param api_key:
        :param local_filename:
        :return:
        """
        url = f"{self.base_url()}/download_results/{job_id}"

        headers = {
            "accept": "application/json",
            "API-Key": api_key
        }

        print("Started download...")

        chunk_size = 1024 * 1024  # 1 MB
        sent = 0
        # Stream the download to avoid loading the entire file into memory
        with requests.get(url, headers=headers, stream=True, verify=self._certificate_path, timeout=30) as response:

            if response.status_code == 200:

                with open(local_filename, "wb") as file:
                    for chunk in response.iter_content(chunk_size=chunk_size):  # 1MB chunks
                        if chunk:  # Filter out keep-alive chunks
                            file.write(chunk)
                            sent += chunk_size
                            self.progress_text.emit(f"Sent {sent / chunk_size} MBytes")

            else:
                print(response.status_code, response.text)

        self.progress_text.emit(f"Downloaded file saved as {local_filename}")
        print(f"Downloaded file saved as {local_filename}")

    def cancel_job(self, job_id: str, api_key: str) -> dict:
        """
        Cancel a specific job by ID using the REST API.

        :param job_id: The ID of the job to cancel
        :param api_key: The API key for authentication
        :return: Response from the server
        """
        url = f"{self.base_url()}/jobs/{job_id}/cancel"
        headers = {
            "accept": "application/json",
            "API-Key": api_key
        }
        response = requests.post(url, headers=headers, verify=self._certificate_path, timeout=30)

        if response.status_code == 200:
            return response.json()
        else:
            response.raise_for_status()
            return dict()

    def run(self) -> None:
        """
        run the file save procedure
        """
        self.__cancel__ = False
        self.__pause__ = False

        try:
            self.report_status("Trying to connect")
            self._loaded_certificate = False  # set to false, so that we force re-download
            ok = self.server_connect()

            if ok:

                # get the running jobs
                self.get_jobs()

                self.report_status("Sync")
                self.connected_signal.emit()

            else:
                # bad connection
                if len(self.last_error_message) == 0:
                    self.report_status("Could not connect")
                else:
                    pass
                self.__running__ = False
                self.done_signal.emit()
                return None
        except requests.exceptions.RequestException as e:
            self.last_error_message = str(e)
            self.logger.add_error(msg="Connection error", value=self.last_error_message)
            self.report_status(self.last_error_message)
            self.__running__ = False
            self.done_signal.emit()
            return None
        except Exception as e:
            self.last_error_message = str(e)
            self.logger.add_error(msg="Unexpected server error", value=self.last_error_message)
            self.report_status(self.last_error_message)
            self.__running__ = False
            self.done_signal.emit()
            return None

        # self.data_model.clear()
        # self.report_status("Sync stop")
        # self.__running__ = False
        # self.done_signal.emit()

    def cancel(self) -> None:
        """
        Cancel the sync checking
        """
        self.__running__ = False
        self.__cancel__ = True

    def pause(self):
        """
        Pause the sync checking
        """
        self.__pause__ = True

    def resume(self):
        """
        Resume the sync checking
        """
        self.__pause__ = False

    def process_issues(self):
        """
        Process all the issues
        :return:
        """

        self.items_processed_event.emit()


class RemoteJobDriver(QThread):
    """
    Server driver
    """
    progress_signal = Signal(float)
    progress_text = Signal(str)
    done_signal = Signal(str)
    result_driver_signal = Signal(object)
    sync_event = Signal()
    items_processed_event = Signal()

    def __init__(self,
                 grid: MultiCircuit,
                 instruction: RemoteInstruction,
                 base_url: str,
                 certificate_path: str,
                 request_timeout_s: float) -> None:
        """

        :param grid:
        :param instruction:
        :param base_url:
        :param certificate_path:
        :param request_timeout_s: Request timeout in seconds.
        """
        QThread.__init__(self)

        self.idtag = uuid4().hex

        self.grid = grid
        self.instruction = instruction
        self.result_registered: bool = False
        self.base_url = base_url
        self.certificate_path = certificate_path
        self.request_timeout_s = request_timeout_s

        self.logger = Logger()
        self.__cancel__ = False

    def is_cancel(self) -> bool:
        """
        Check whether cancellation was requested.

        :return: ``True`` when the remote job must stop publishing results.
        """
        return self.__cancel__

    def cancel(self) -> None:
        """
        Request remote-job cancellation.

        :return: None
        """
        self.__cancel__ = True

    def run(self) -> None:
        """
        Upload the job and publish results unless cancellation was requested.

        :return: None
        """
        websocket_url = f"{self.base_url}/upload_job"

        model_data = gather_model_as_jsons_for_communication(circuit=self.grid, instruction=self.instruction)

        if self.is_cancel():
            response = None
        else:
            try:
                response, ok = send_json_data(json_data=model_data,
                                              endpoint_url=websocket_url,
                                              certificate=self.certificate_path,
                                              timeout=self.request_timeout_s)

                if not ok:
                    response_text = response
                    self.logger.add_error("Response error", value=response_text)
                    response = None
                else:
                    pass

            except requests.exceptions.RequestException as e:
                warn(str(e))
                response = None
                self.logger.add_error("Remote end closed connection without response")

        if response is not None and not self.is_cancel():

            success = response.get("success", False)

            if success:
                results_data = response["results"]

                time_indices = results_data.get('time_indices', self.grid.get_all_time_indices())
                if self.instruction.operation is not None:
                    driver = create_driver(grid=self.grid,
                                           driver_tpe=self.instruction.operation,
                                           time_indices=time_indices,
                                           scn_idx=0)
                else:
                    driver = None

                if driver is not None and driver.results is not None and not isinstance(driver.results, CascadingResults):
                    driver.results.parse_data(data=results_data)
                    self.result_driver_signal.emit(driver)
                else:
                    pass
            else:
                self.logger.add_error(msg=response.get("msg", "No message"))
        else:
            pass

        self.done_signal.emit(self.idtag)
