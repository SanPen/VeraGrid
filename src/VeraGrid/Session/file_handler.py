# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0

import os
from typing import Union, List, Dict
from PySide6.QtCore import QThread, Signal

from VeraGrid.Session.session import SimulationSession
from VeraGrid.Session.plexos_model_import import import_plexos_model
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.veragrid.zip_interface import get_session_tree, load_session_driver_objects
from VeraGridEngine.IO.file_open import FileOpen, FileOpenOptions
from VeraGridEngine.IO.file_save import FileSavingOptions, FileSave
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.Devices.multiverse import MultiVerse
from VeraGridEngine.IO.cim.cgmes.cgmes_circuit import CgmesCircuit
from VeraGridEngine.data_logger import DataLogger
from VeraGridEngine.enumerations import FileType
from VeraGridEngine.IO.others.plx_parser import PlxModel


class FileOpenThread(QThread):
    """
    FileOpenThread
    """
    progress_signal = Signal(float)
    progress_text = Signal(str)
    done_signal = Signal()

    def __init__(self,
                 file_name: Union[str, List[str]],
                 previous_circuit: Union[MultiCircuit, None] = None,
                 options: Union[FileOpenOptions, None] = None):
        """
        Constructor
        :param file_name: file name (s)
        :param previous_circuit: we could provide an additional circuit.
                                This is relevant if loading grid incrementals that rely on existing data
        """
        QThread.__init__(self)

        self.file_name: Union[str, List[str]] = file_name

        self.valid = False

        self.logger = Logger()

        self.circuit: Union[MultiCircuit, None] = None
        self.multiverse: Union[MultiVerse, None] = None

        self.options = options if options is not None else FileOpenOptions()

        self.cgmes_circuit: Union[CgmesCircuit, None] = None

        self.cgmes_logger: DataLogger = DataLogger()

        self.json_files = dict()

        self._previous_circuit = previous_circuit

        self.__cancel__ = False

    def get_session_tree(self) -> Dict[str, Dict[str, List[str]]]:
        """
        Get the session tree structure from a VeraGrid file
        :return:
        """
        if isinstance(self.file_name, str):
            if self.file_name.endswith('.gridcal') or self.file_name.endswith('.veragrid'):
                return get_session_tree(self.file_name)
            else:
                return dict()
        else:
            return dict()

    def load_session_objects(self, session_name: str, study_name: str):
        """
        Load the numpy objects of the session
        :param session_name: Name of the session (i.e. GUI Session)
        :param study_name: Name of the study i.e Power Flow)
        :return: Dictionary (name: array)
        """
        if isinstance(self.file_name, str):
            if self.file_name.endswith('.gridcal') or self.file_name.endswith('.veragrid'):
                return load_session_driver_objects(file_name_zip=self.file_name,
                                                   session_name=session_name,
                                                   study_name=study_name)
            else:
                return dict()
        else:
            return dict()

    def run(self) -> None:
        """
        run the file open procedure
        """
        self.valid = False
        self.logger = Logger()
        try:
            self.circuit = MultiCircuit()
            file_name: str = self.file_name[0] if isinstance(self.file_name, list) else self.file_name
            self.progress_text.emit('Loading ' + os.path.basename(file_name) + '...')
            if self.options.file_type == FileType.Plexos and not self.options.plexos_results_folder:
                model: PlxModel = PlxModel(fname=file_name, load_profiles=False, text_func=self.progress_text.emit,
                                           prog_func=self.progress_signal.emit)
                if model.nodes:
                    self.circuit = import_plexos_model(model=model, logger=self.logger)
                else:
                    self.logger.add_error("The PLEXOS project contains no network nodes")
                    self.circuit = None
            else:
                file_handler: FileOpen = FileOpen(file_name=self.file_name,
                                              previous_circuit=self._previous_circuit,
                                              options=self.options)
                self.circuit = file_handler.open(text_func=self.progress_text.emit,
                                             progress_func=self.progress_signal.emit)
                self.json_files = file_handler.json_files
                self.multiverse = file_handler.multiverse
                if self.circuit is None and self.multiverse is not None:
                    self.circuit = self.multiverse.current_model
                else:
                    pass
                self.cgmes_circuit = file_handler.cgmes_circuit
                self.cgmes_logger = file_handler.cgmes_logger
                self.logger += file_handler.logger
            if self.options.file_type == FileType.Plexos and self.circuit is not None and not self.circuit.buses:
                self.logger.add_error("The PLEXOS project contains no network nodes")
                self.circuit = None
            else:
                pass
            # A reader may report a handled error by returning no circuit.
            self.valid = self.circuit is not None and not self.__cancel__
            if self.valid:
                self.progress_text.emit('Done!')
            elif self.__cancel__:
                self.progress_text.emit('Cancelled')
            else:
                self.progress_text.emit('Error loading')
        except Exception as error:
            self.valid = False
            self.logger.add_error(msg=f"File import failed ({type(error).__name__}): {error}",
                                  device=str(self.file_name))
            self.progress_text.emit('Error loading')
        finally:
            # Legacy listeners must also receive completion on every failure path.
            self.done_signal.emit()

    def cancel(self) -> None:
        """
        Set the cancel flag
        """
        self.__cancel__ = True

    def is_cancelled(self) -> bool:
        """Return whether cancellation was requested.

        :return: Cancellation state.
        """
        return self.__cancel__


class FileSaveThread(QThread):
    """
    Thread to save
    """
    progress_signal = Signal(float)
    progress_text = Signal(str)
    done_signal = Signal()

    def __init__(self,
                 circuit: MultiCircuit,
                 file_name: str,
                 options: FileSavingOptions,
                 multiverse: MultiVerse | None = None,):
        """
        Constructor
        :param circuit: MultiCircuit instance
        :param file_name: name of the file where to save
        :param options: FileSavingOptions
        """
        QThread.__init__(self)

        self.circuit = circuit

        self.multiverse: MultiVerse | None = multiverse

        self.file_name = file_name

        self.valid = False

        self.options = options

        self.logger = Logger()

        self.error_msg = ''

        self.__cancel__ = False

    def get_session_tree(self) -> Dict:
        """
        Get the session tree structure from a VeraGrid file
        :return:
        """
        if isinstance(self.file_name, str):
            if self.file_name.endswith('.gridcal') or self.file_name.endswith('.veragrid'):
                return get_session_tree(self.file_name)
            else:
                return dict()
        else:
            return dict()

    def load_session_objects(self, session_name: str, study_name: str):
        """
        Load the numpy objects of the session
        :param session_name: Name of the session (i.e. GUI Session)
        :param study_name: Name of the study i.e Power Flow)
        :return: Dictionary (name: array)
        """
        if isinstance(self.file_name, str):
            if self.file_name.endswith('.gridcal') or self.file_name.endswith('.veragrid'):
                return load_session_driver_objects(self.file_name, session_name, study_name)
            else:
                return dict()
        else:
            return dict()

    def run(self) -> None:
        """
        run the file save procedure
        @return:
        """

        path, fname = os.path.split(self.file_name)

        self.progress_text.emit('Flushing ' + fname + ' into ' + fname + '...')

        self.logger = Logger()

        file_handler = FileSave(circuit=self.circuit,
                                file_name=self.file_name,
                                options=self.options,
                                multiverse=self.multiverse,
                                text_func=self.progress_text.emit,
                                progress_func=self.progress_signal.emit)
        try:
            self.logger = file_handler.save()
            self.valid = True
            self.progress_text.emit('Done!')
        except PermissionError:
            self.valid = False
            self.logger.add_error("File permission denied. Do you have the file open? Do you have write permissions?")
            self.progress_text.emit('Error saving')
        except Exception as e:
            # Never let the thread die silently; Qt emits finished after run returns,
            # and the legacy done_signal remains available for older callers.
            self.valid = False
            self.logger.add_error(f"Unexpected error while saving: {e}")
            self.progress_text.emit('Error saving')
        finally:
            self.done_signal.emit()

    def cancel(self):
        """
        Activate the cancel flag
        """
        self.__cancel__ = True
