# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from uuid import uuid4
import pandas as pd
import numpy as np
from PySide6.QtCore import QObject, QThread, Signal, Slot
from typing import Dict, Union, List, Tuple, Generator, TypeVar
from collections.abc import Callable
from warnings import warn

from VeraGridEngine.Simulations.driver_template import DriverTemplate

from VeraGridEngine.Simulations.ATC.available_transfer_capacity_driver import (AvailableTransferCapacityDriver,
                                                                               AvailableTransferCapacityResults)
from VeraGridEngine.Simulations.ATC.available_transfer_capacity_ts_driver import (
    AvailableTransferCapacityTimeSeriesDriver, AvailableTransferCapacityTimeSeriesResults
)
from VeraGridEngine.Simulations.ContingencyAnalysis.contingency_analysis_driver import (ContingencyAnalysisDriver,
                                                                                        ContingencyAnalysisResults)
from VeraGridEngine.Simulations.ContingencyAnalysis.contingency_analysis_ts_driver import (
    ContingencyAnalysisTimeSeriesDriver, ContingencyAnalysisTimeSeriesResults
)
from VeraGridEngine.Simulations.ContinuationPowerFlow.continuation_power_flow_driver import (
    ContinuationPowerFlowDriver, ContinuationPowerFlowResults
)
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_driver import LinearAnalysisDriver, LinearAnalysisResults
from VeraGridEngine.Simulations.LinearFactors.linear_analysis_ts_driver import (LinearAnalysisTimeSeriesDriver,
                                                                                LinearAnalysisTimeSeriesResults)
from VeraGridEngine.Simulations.OPF.opf_driver import OptimalPowerFlowDriver, OptimalPowerFlowResults
from VeraGridEngine.Simulations.OPF.opf_ts_driver import (OptimalPowerFlowTimeSeriesDriver,
                                                          OptimalPowerFlowTimeSeriesResults)
from VeraGridEngine.Simulations.Sddp.sddp_driver import SddpDriver
from VeraGridEngine.Simulations.Sddp.sddp_results import SddpResults
from VeraGridEngine.Simulations.PowerFlow.power_flow_driver import PowerFlowDriver, PowerFlowResults
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_driver_3ph import PowerFlowDriver3Ph, PowerFlowResults3Ph
from VeraGridEngine.Simulations.PowerFlow3ph.power_flow_ts_driver_3ph import (
    PowerFlowTimeSeriesDriver3Ph, PowerFlowTimeSeriesResults3Ph)
from VeraGridEngine.Simulations.PowerFlow.power_flow_ts_driver import (PowerFlowTimeSeriesDriver,
                                                                       PowerFlowTimeSeriesResults)
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver, ShortCircuitResults
from VeraGridEngine.Simulations.Stochastic.stochastic_power_flow_driver import (StochasticPowerFlowDriver,
                                                                                StochasticPowerFlowResults)
from VeraGridEngine.Simulations.Clustering.clustering_driver import ClusteringDriver, ClusteringResults
from VeraGridEngine.Simulations.Reliability.blackout_driver import CascadingResults, CascadingDriver
from VeraGridEngine.Simulations.InputsAnalysis.inputs_analysis_driver import InputsAnalysisResults, InputsAnalysisDriver
from VeraGridEngine.Simulations.InvestmentsEvaluation.investments_evaluation_driver import (InvestmentsEvaluationDriver,
                                                                                            InvestmentsEvaluationResults)
from VeraGridEngine.Simulations.CatalogueOptimization.catalogue_optimization_driver import (
    CatalogueOptimizationDriver,
)
from VeraGridEngine.Simulations.SigmaAnalysis.sigma_analysis_driver import (SigmaAnalysisDriver,
                                                                          SigmaAnalysisResults)
from VeraGridEngine.Simulations.NTC.ntc_driver import (OptimalNetTransferCapacityResults,
                                                       OptimalNetTransferCapacityDriver)
from VeraGridEngine.Simulations.NTC.ntc_ts_driver import (
    OptimalNetTransferCapacityTimeSeriesDriver,
    OptimalNetTransferCapacityTimeSeriesResults,
)
from VeraGridEngine.Simulations.NodalCapacity.nodal_capacity_driver import (NodalCapacityDriver,
                                                                            NodalCapacityResults)
from VeraGridEngine.Simulations.NodalCapacity.nodal_capacity_ts_driver import (NodalCapacityTimeSeriesDriver,
                                                                               NodalCapacityTimeSeriesResults)
from VeraGridEngine.Simulations.Reliability.reliability_driver import ReliabilityStudyDriver, ReliabilityResults
from VeraGridEngine.Simulations.StateEstimation.state_stimation_driver import (StateEstimationDriver,
                                                                               StateEstimationResults)
from VeraGridEngine.Simulations.SmallSignalStabilityRms.small_signal_driver import (SmallSignalStabilityRmsDriver,
                                                                                    SmallSignalStabilityRmsResults)
from VeraGridEngine.Simulations.Rms.rms_driver import RmsSimulationDriver, RmsResults
from VeraGridEngine.Simulations.EMT.emt_driver import EmtSimulationDriver, EmtResults
from VeraGridEngine.Simulations.Topology.node_groups_driver import NodeGroupsDriver
from VeraGridEngine.Simulations.Topology.node_groups_results import NodeGroupsResults
from VeraGridEngine.Simulations.driver_template import DriverTemplate, DriverToSave
from VeraGridEngine.Simulations.results_template import ResultsTemplate
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import ResultTypes, SimulationTypes
from VeraGridEngine.Simulations.driver_handler import create_driver
from VeraGridEngine.Simulations.types import DRIVER_OBJECTS, RESULTS_OBJECTS
from VeraGridEngine.basic_structures import Logger
from VeraGrid.Gui.results_model import ResultsModel


# Qt threads must have at least 16 MB, or they'll crash on some systems like OSX
QT_WORKER_STACK_SIZE_BYTES: int = 16 * 1024 * 1024
_TDriver = TypeVar("_TDriver", bound=DriverTemplate)
_TResults = TypeVar("_TResults")


class GcThread(QThread):
    """
    Generic VeraGrid Thread
    this is used as a template for a Qt Thread
    """
    progress_signal = Signal(float)
    progress_text = Signal(str)
    completed_signal = Signal()

    def __init__(self, driver: DriverTemplate):
        QThread.__init__(self)
        self.setStackSize(QT_WORKER_STACK_SIZE_BYTES)

        # assign the driver and set the driver's reporting functions
        self.driver: DriverTemplate = driver
        self.driver.progress_signal = self.progress_signal
        self.driver.progress_text = self.progress_text
        self.tpe = driver.tpe

        self.results = None

        self.elapsed = 0

        self.logger = Logger()
        self._failed: bool = False

        self.__cancel__ = False

    def get_steps(self) -> List[str]:
        """

        :return:
        """
        return list()

    def run(self) -> None:
        """
        Run driver
        """
        self.progress_signal.emit(0.0)

        try:
            self.driver.run()
        except Exception as e:
            error_message: str = str(e)
            self._failed = True

            # A driver's constructor may expose an empty result shell before
            # the numerical run starts.  Once execution fails that shell is
            # not a valid study result and must not remain available to the UI.
            self.driver.results = None

            # Preserve diagnostics emitted by the engine before the exception.
            # The post-processing GUI owns the presentation, while the generic
            # worker only transports the engine logger across the thread
            # boundary.
            self.logger += self.driver.logger
            self.driver.logger.add_error(error_message)
            self.logger.add_error(error_message)
            self.progress_text.emit(f"Error: {error_message}")

        self.progress_signal.emit(0.0)
        if self.__cancel__:
            self.progress_text.emit('Cancelled!')
        else:
            if self._failed:
                self.progress_text.emit('Failed!')
            else:
                self.progress_text.emit('Done!')

    def has_failed(self) -> bool:
        """
        Return whether the driver execution raised an exception.

        :return: ``True`` when the worker caught a driver exception.
        """
        return self._failed

    def cancel(self) -> None:
        """
        Cancel the simulation
        """
        self.__cancel__ = True
        self.driver.cancel()


class SimulationCompletion(QObject):
    """Deliver completion only while the worker still belongs to its session."""

    __slots__ = ('session', 'thread')

    def __init__(self, session: SimulationSession, thread: GcThread) -> None:
        """Bind a GUI-thread completion to its originating worker.

        :param session: Session that owns the worker.
        :param thread: Worker whose result is ready.
        :return: None.
        """
        super().__init__(thread)
        self.session: SimulationSession = session
        self.thread: GcThread = thread

    @Slot()
    def deliver(self) -> None:
        """Ignore completion queued before a session or driver was replaced.

        :return: None.
        """
        if (self.session.threads.get(self.thread.tpe, None) is self.thread
                and self.session.drivers.get(self.thread.tpe, None) is self.thread.driver):
            self.thread.completed_signal.emit()
        else:
            pass


class SimulationSession:
    """
    The simulation session is the simulation manager
    it serves to orchestrate the threads and to store the drivers and their results
    """

    def __init__(self, name: str = 'Session', idtag: str | None = None):
        """
        Constructor
        :param name: Session name
        :param idtag: Unique identifier
        """
        self.idtag: str = uuid4().hex if idtag is None else idtag

        # name of the session
        self.name: str = name

        # dictionary of drivers
        self._drivers: Dict[SimulationTypes, DRIVER_OBJECTS] = dict()
        self.threads: Dict[SimulationTypes, GcThread] = dict()

    @property
    def drivers(self) -> Dict[SimulationTypes, DRIVER_OBJECTS]:
        """
        get the drivers dictionary
        :return: Dict[SimulationTypes, DRIVER_OBJECTS]
        """
        return self._drivers

    @drivers.setter
    def drivers(self, value: Dict[SimulationTypes, DRIVER_OBJECTS]):
        """
        set the drivers
        :param value: Dict[SimulationTypes, DRIVER_OBJECTS]
        """
        self._drivers: Dict[SimulationTypes, DRIVER_OBJECTS] = value

    def __str__(self):
        return self.name

    def clear(self) -> None:
        """
        Delete all the drivers
        """
        self.drivers = dict()

    def register(self, driver: DRIVER_OBJECTS):
        """
        Register driver
        :param driver: driver to register (must have a tpe variable in it)
        """
        # register
        self.drivers[driver.tpe] = driver

    def get_save_data(self) -> List[DriverToSave]:
        """
        Get data to be saved
        :return: List[DriverToSave]
        """
        data = list()
        for tpe, drv in self.drivers.items():
            data.append(drv.get_save_data())
        return data

    def run(self,
            driver: DRIVER_OBJECTS,
            post_func: Union[None, Callable] = None,
            prog_func: Union[None, Callable] = None,
            text_func: Union[None, Callable] = None) -> None:
        """
        Register driver
        :param driver: driver to register (must have a tpe variable in it)
        :param post_func: Function to run after it is done
        :param prog_func: Function to display the progress
        :param text_func: Function to display text
        """

        # create a process
        thr: GcThread = GcThread(driver)
        if prog_func is not None:
            thr.progress_signal.connect(prog_func)
        else:
            pass

        if text_func is not None:
            thr.progress_text.connect(text_func)
        else:
            pass

        if post_func is not None:
            completion: SimulationCompletion = SimulationCompletion(session=self, thread=thr)
            thr.completed_signal.connect(post_func)
            thr.finished.connect(completion.deliver)
        else:
            pass

        previous_driver: DRIVER_OBJECTS | None = self.drivers.get(driver.tpe, None)
        previous_thread: GcThread | None = self.threads.get(driver.tpe, None)
        restore_previous_state: bool = False

        # check previous state without killing live Python/native work
        if previous_driver is not None:
            # Loaded sessions or reset flows can leave a stored driver without a
            # matching live thread entry. Re-runs must tolerate that state and
            # only stop a thread when one is actually registered.
            if previous_thread is not None:
                if previous_thread.isRunning():
                    if text_func is not None:
                        text_func("A simulation of this type is still finishing. Try again after it stops.")
                    else:
                        pass
                    return
                else:
                    restore_previous_state = True
                del self.threads[driver.tpe]
            else:
                restore_previous_state = True
            del self.drivers[driver.tpe]
        else:
            if previous_thread is not None:
                if previous_thread.isRunning():
                    if text_func is not None:
                        text_func("A simulation of this type is still finishing. Try again after it stops.")
                    else:
                        pass
                    return
                else:
                    pass
                del self.threads[driver.tpe]
            else:
                pass

        # register
        self.drivers[driver.tpe] = driver
        self.threads[driver.tpe] = thr

        # run!
        try:
            thr.start()
        except Exception:
            if self.drivers.get(driver.tpe, None) is driver:
                del self.drivers[driver.tpe]
            else:
                pass

            if self.threads.get(driver.tpe, None) is thr:
                del self.threads[driver.tpe]
            else:
                pass

            if restore_previous_state:
                if previous_driver is not None:
                    self.drivers[driver.tpe] = previous_driver
                else:
                    pass

                if previous_thread is not None:
                    self.threads[driver.tpe] = previous_thread
                else:
                    pass
            else:
                pass

            raise

    def register_driver(self, driver: DRIVER_OBJECTS):
        """
        Register driver
        :param driver:
        :return:
        """
        self.drivers[driver.tpe] = driver

    def get_available_drivers(self):
        """
        Get a list of the available driver objects
        :return: List[Driver]
        """
        return [drv for driver_type, drv in self.drivers.items() if drv is not None]

    def drivers_results_iter(self) -> Generator[Tuple[DRIVER_OBJECTS | None, RESULTS_OBJECTS | None]]:
        """
        Iterator returning driver and result types
        :return: driver, result (both can be None)
        """
        for driver_type, drv in self.drivers.items():
            if isinstance(drv, DriverTemplate):
                yield drv, drv.results
            else:
                yield drv, None

    def exists(self, driver_type: SimulationTypes):
        """
        Get the results of the driver
        :param driver_type: driver type to look for
        :return: True / False
        """
        return driver_type in self.drivers.keys()

    def get_driver_results(
            self,
            driver_type: SimulationTypes
    ) -> Tuple[Union[None, DRIVER_OBJECTS], Union[None, RESULTS_OBJECTS]]:
        """
        Get the results of the driver
        :param driver_type: driver type
        :return: driver, results (None, None if not found)
        """

        drv: DRIVER_OBJECTS | None = self.drivers.get(driver_type, None)

        if drv is not None:
            if isinstance(drv, DriverTemplate):
                return drv, drv.results
            else:
                return drv, None
        else:
            return None, None

    def get_results(self, driver_type: SimulationTypes) -> RESULTS_OBJECTS | None:
        """
        Get the results of the driver
        :param driver_type: driver type
        :return: driver, results (None, None if not found)
        """
        if driver_type in self.drivers.keys():
            drv = self.drivers[driver_type]
            if isinstance(drv, DriverTemplate):
                return drv.results
            else:
                return None
        else:
            return None

    def get_driver(self, driver_type: SimulationTypes) -> Union[DRIVER_OBJECTS, None]:
        """
        Get the driver by simulation type.

        :param driver_type: Driver simulation type.
        :return: Driver instance or None.
        """
        return self.drivers.get(driver_type, None)

    def delete_driver(self, driver_type: SimulationTypes) -> None:
        """
        Get the results of the driver
        :param driver_type: driver type to delete_with_dialogue
        """
        if driver_type in self.drivers.keys():
            del self.drivers[driver_type]

    def delete_driver_by_name(self, study_name: str) -> None:
        """
        Delete the driver by it's name
        :param study_name: driver name
        """
        for driver_type, drv in self.drivers.items():
            if study_name == drv.tpe.value:
                del self.drivers[driver_type]
                return
            if study_name == drv.name:
                del self.drivers[driver_type]
                return

    def get_driver_by_name(self,
                           study_name: str) -> Union[DRIVER_OBJECTS, None]:
        """
        Get the driver by it's name
        :param study_name: driver name
        """
        for driver_type, drv in self.drivers.items():
            if study_name == drv.name:
                return self.drivers[driver_type]
            if study_name == drv.tpe.value:
                return self.drivers[driver_type]
        return None

    def get_results_model(self,
                          driver_type: SimulationTypes,
                          result_type: ResultTypes) -> Union[ResultsModel, None]:
        """
        Get the results model by simulation type and result type.

        :param driver_type: Driver simulation type.
        :param result_type: Result type.
        :return: ResultsModel instance or None if not found.
        """
        drv: DRIVER_OBJECTS | None = self.drivers.get(driver_type, None)
        if drv is not None:
            thread: GcThread | None = self.threads.get(driver_type, None)
            if thread is not None:
                result_is_available: bool = not thread.isRunning() and not thread.has_failed()
            else:
                result_is_available = True

            if result_is_available:
                if isinstance(drv.results, ResultsTemplate):
                    tbl = drv.results.mdl(result_type=result_type)
                    if tbl is None:
                        return None
                    else:
                        return ResultsModel(tbl)
                else:
                    print('There seem to be no results :(')
                    return None
            else:
                return None
        else:
            return None

    def get_results_model_by_name(self,
                                  study_name: str,
                                  study_type: ResultTypes) -> Union[ResultsModel, None]:
        """
        Get the results model given the study name and study type
        :param study_name: name of the study
        :param study_type: name of the study type
        :return: ResultsModel instance or None if not found
        """
        for driver_type, drv in self.drivers.items():
            if study_name == drv.tpe.value or study_name == drv.name:
                thread: GcThread | None = self.threads.get(driver_type, None)
                if thread is not None:
                    result_is_available: bool = not thread.isRunning() and not thread.has_failed()
                else:
                    result_is_available = True

                # A registered driver owns a placeholder while it is running.
                # Do not let a stale results-tree entry expose that placeholder.
                if result_is_available:
                    if isinstance(drv.results, ResultsTemplate):
                        tbl = drv.results.mdl(result_type=study_type)
                        if tbl is None:
                            return None
                        else:
                            return ResultsModel(tbl)
                    else:
                        print('There seem to be no results :(')
                        return None
                else:
                    return None

        return None

    def register_driver_from_disk_data(self,
                                       grid: MultiCircuit,
                                       study_name: str,
                                       data_dict: Dict[str, Union[pd.DataFrame, np.ndarray]]) -> Logger:
        """
        Create driver with the results
        :param grid: MultiCircuit instance
        :param study_name: name of the study (i.e. Power Flow)
        :param data_dict: dictionary of data coming from the file
        """
        logger = Logger()

        time_indices = data_dict.get('time_indices', grid.get_all_time_indices())

        if isinstance(time_indices, pd.DataFrame):
            time_indices = np.asarray(time_indices.values).reshape(-1).astype(int)
        elif isinstance(time_indices, np.ndarray):
            time_indices = np.asarray(time_indices).reshape(-1).astype(int)
        else:
            pass

        driver_tpe = SimulationTypes(study_name)

        pf_results = None
        if driver_tpe == SimulationTypes.RmsSmallSignal_run:
            _, pf_results = self.power_flow
            if pf_results is None:
                logger.add_warning(
                    msg="Power Flow results must be loaded before RMS Small Signal stability results",
                    device=study_name,
                )
                return logger
        else:
            pass

        drv: DRIVER_OBJECTS | None = create_driver(
            grid=grid,
            driver_tpe=driver_tpe,
            time_indices=time_indices,
            scn_idx=0,
            pf_results=pf_results,
        )

        if drv is not None:
            if drv.results is None:
                if isinstance(drv, RmsSimulationDriver):
                    drv.results = RmsResults(
                        time_array=pd.DatetimeIndex([]),
                        rms_events_group_names=np.array([], dtype=str),
                        rms_events_group_idtags=np.array([], dtype=str),
                        variables=list(),
                        uid2idx=dict(),
                        vars_glob_name2uid=dict(),
                        devices_vars_info=dict(),
                        parameter_value_maps=list(),
                        has_event_group_results=np.array([], dtype=bool),
                    )
                elif isinstance(drv, EmtSimulationDriver):
                    drv.results = EmtResults(
                        time_array=pd.DatetimeIndex([]),
                        emt_events_group_names=np.array([], dtype=str),
                        emt_events_group_idtags=np.array([], dtype=str),
                        variables=list(),
                        diff_variables=list(),
                        uid2idx_vars=dict(),
                        uid2idx_diff=dict(),
                        vars_glob_name2uid=dict(),
                        devices_vars_info=dict(),
                        parameter_value_maps=list(),
                        has_event_group_results=np.array([], dtype=bool),
                    )
                elif isinstance(drv, StateEstimationDriver):
                    drv.results = StateEstimationResults(
                        n=grid.get_bus_number(),
                        m=grid.get_branch_number(add_hvdc=False, add_vsc=False, add_switch=True),
                        n_hvdc=grid.get_hvdc_number(),
                        n_vsc=grid.get_vsc_number(),
                        n_gen=grid.get_generation_like_number(),
                        n_batt=grid.get_batteries_number(),
                        n_sh=grid.get_shunt_like_device_number(),
                        bus_names=grid.get_bus_names(),
                        branch_names=grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
                        hvdc_names=grid.get_hvdc_names(),
                        vsc_names=grid.get_vsc_names(),
                        gen_names=grid.get_generation_like_names(),
                        batt_names=grid.get_battery_names(),
                        sh_names=grid.get_shunt_like_devices_names(),
                        bus_types=np.ones(grid.get_bus_number(), dtype=int),
                    )
                elif isinstance(drv, SigmaAnalysisDriver):
                    drv.results = SigmaAnalysisResults(n=grid.get_bus_number())
                elif isinstance(drv, OptimalNetTransferCapacityDriver):
                    drv.results = OptimalNetTransferCapacityResults(
                        bus_names=grid.get_bus_names(),
                        branch_names=grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
                        hvdc_names=grid.get_hvdc_names(),
                        vsc_names=grid.get_vsc_names(),
                        contingency_group_names=grid.get_contingency_group_names(),
                    )
                elif isinstance(drv, OptimalNetTransferCapacityTimeSeriesDriver):
                    drv.results = OptimalNetTransferCapacityTimeSeriesResults(
                        branch_names=grid.get_branch_names(add_hvdc=False, add_vsc=False, add_switch=True),
                        bus_names=grid.get_bus_names(),
                        hvdc_names=grid.get_hvdc_names(),
                        vsc_names=grid.get_vsc_names(),
                        contingency_group_names=grid.get_contingency_group_names(),
                        time_array=pd.DatetimeIndex([]),
                        time_indices=np.zeros(0, dtype=int),
                        clustering_results=None,
                    )
                else:
                    pass

            # fill in the saved results
            if isinstance(drv.results, ResultsTemplate):
                drv.results.parse_saved_data(grid=grid, data_dict=data_dict, logger=logger)

                if isinstance(drv.results, (RmsResults, EmtResults)):
                    drv.results.restore_dynamic_metadata(grid=grid)
                else:
                    pass

                # perform whatever operations are needed after loading
                drv.results.consolidate_after_loading()
            else:
                pass

            # parse the logger if available
            logger_data = data_dict.get('logger', None)
            if isinstance(logger_data, pd.DataFrame):
                drv.logger.parse_df(df=logger_data)
            else:
                pass

            # register the driver
            self.register(drv)
        else:
            warn(f"Session {study_name} not implemented for disk retrieval :/")

        return logger

    def is_this_running(self, sim_tpe: SimulationTypes) -> bool:
        """
        Check if a simulation type is running
        :param sim_tpe: SimulationTypes
        :return: True / False
        """
        for driver_type, drv in self.threads.items():
            if drv is not None:
                if drv.isRunning():
                    if driver_type == sim_tpe:
                        return True
        return False

    def is_anything_running(self) -> bool:
        """
        Check if anything is running
        :return: True / False
        """

        for driver_type, drv in self.threads.items():
            if drv is not None:
                if drv.isRunning():
                    return True
        return False

    def _get_typed_driver_results(
        self,
        driver_type: SimulationTypes,
        driver_cls: type[_TDriver],
        results_cls: type[_TResults],
    ) -> Tuple[_TDriver | None, _TResults | None]:
        """
        Retrieve and type-narrow the driver and results pair for a simulation type.

        :param driver_type: SimulationTypes entry to look up.
        :param driver_cls: Expected driver class.
        :param results_cls: Expected results class.
        :return: Narrowed (driver, results) pair or (None, None).
        """
        drv, results = self.get_driver_results(driver_type)
        typed_drv: _TDriver | None = drv if isinstance(drv, driver_cls) else None
        typed_res: _TResults | None = results if isinstance(results, results_cls) else None
        return typed_drv, typed_res

    @property
    def clustering(self) -> Tuple[ClusteringDriver | None, ClusteringResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.ClusteringAnalysis_run,
            ClusteringDriver,
            ClusteringResults,
        )

    @property
    def power_flow(self) -> Tuple[PowerFlowDriver | None, PowerFlowResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.PowerFlow_run,
            PowerFlowDriver,
            PowerFlowResults,
        )

    @property
    def power_flow_3ph(self) -> Tuple[PowerFlowDriver3Ph | None, PowerFlowResults3Ph | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.PowerFlow3ph_run,
            PowerFlowDriver3Ph,
            PowerFlowResults3Ph,
        )

    @property
    def power_flow_3ph_ts(self) -> Tuple[PowerFlowTimeSeriesDriver3Ph | None, PowerFlowTimeSeriesResults3Ph | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.PowerFlowTimeSeries3ph_run,
            PowerFlowTimeSeriesDriver3Ph,
            PowerFlowTimeSeriesResults3Ph,
        )

    @property
    def state_estimation(self) -> Tuple[StateEstimationDriver | None, StateEstimationResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.StateEstimation_run,
            StateEstimationDriver,
            StateEstimationResults,
        )

    @property
    def power_flow_ts(self) -> Tuple[PowerFlowTimeSeriesDriver | None, PowerFlowTimeSeriesResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.PowerFlowTimeSeries_run,
            PowerFlowTimeSeriesDriver,
            PowerFlowTimeSeriesResults,
        )

    @property
    def optimal_power_flow(self) -> Tuple[OptimalPowerFlowDriver | None, OptimalPowerFlowResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.OPF_run,
            OptimalPowerFlowDriver,
            OptimalPowerFlowResults,
        )

    @property
    def optimal_power_flow_ts(
        self,
    ) -> Tuple[OptimalPowerFlowTimeSeriesDriver | None, OptimalPowerFlowTimeSeriesResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.OPFTimeSeries_run,
            OptimalPowerFlowTimeSeriesDriver,
            OptimalPowerFlowTimeSeriesResults,
        )

    @property
    def sddp(self) -> Tuple[SddpDriver | None, SddpResults | None]:
        """
        Get SDDP driver and results pair.

        :return: Tuple of (SddpDriver, SddpResults)
        """
        return self._get_typed_driver_results(
            SimulationTypes.SDDP_run,
            SddpDriver,
            SddpResults,
        )

    @property
    def short_circuit(self) -> Tuple[ShortCircuitDriver | None, ShortCircuitResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.ShortCircuit_run,
            ShortCircuitDriver,
            ShortCircuitResults,
        )

    @property
    def linear_power_flow(self) -> Tuple[LinearAnalysisDriver | None, LinearAnalysisResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.LinearAnalysis_run,
            LinearAnalysisDriver,
            LinearAnalysisResults,
        )

    @property
    def linear_power_flow_ts(
        self,
    ) -> Tuple[LinearAnalysisTimeSeriesDriver | None, LinearAnalysisTimeSeriesResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.LinearAnalysis_TS_run,
            LinearAnalysisTimeSeriesDriver,
            LinearAnalysisTimeSeriesResults,
        )

    @property
    def contingency(self) -> Tuple[ContingencyAnalysisDriver | None, ContingencyAnalysisResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.ContingencyAnalysis_run,
            ContingencyAnalysisDriver,
            ContingencyAnalysisResults,
        )

    @property
    def contingency_ts(
        self,
    ) -> Tuple[ContingencyAnalysisTimeSeriesDriver | None, ContingencyAnalysisTimeSeriesResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.ContingencyAnalysisTS_run,
            ContingencyAnalysisTimeSeriesDriver,
            ContingencyAnalysisTimeSeriesResults,
        )

    @property
    def continuation_power_flow(
        self,
    ) -> Tuple[ContinuationPowerFlowDriver | None, ContinuationPowerFlowResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.ContinuationPowerFlow_run,
            ContinuationPowerFlowDriver,
            ContinuationPowerFlowResults,
        )

    @property
    def net_transfer_capacity(
        self,
    ) -> Tuple[AvailableTransferCapacityDriver | None, AvailableTransferCapacityResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.NetTransferCapacity_run,
            AvailableTransferCapacityDriver,
            AvailableTransferCapacityResults,
        )

    @property
    def net_transfer_capacity_ts(
        self,
    ) -> Tuple[AvailableTransferCapacityTimeSeriesDriver | None, AvailableTransferCapacityTimeSeriesResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.NetTransferCapacityTS_run,
            AvailableTransferCapacityTimeSeriesDriver,
            AvailableTransferCapacityTimeSeriesResults,
        )

    @property
    def optimal_net_transfer_capacity(
        self,
    ) -> Tuple[OptimalNetTransferCapacityDriver | None, OptimalNetTransferCapacityResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.OPF_NTC_run,
            OptimalNetTransferCapacityDriver,
            OptimalNetTransferCapacityResults,
        )

    @property
    def optimal_net_transfer_capacity_ts(
        self,
    ) -> Tuple[OptimalNetTransferCapacityTimeSeriesDriver | None, OptimalNetTransferCapacityTimeSeriesResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.OPF_NTC_TS_run,
            OptimalNetTransferCapacityTimeSeriesDriver,
            OptimalNetTransferCapacityTimeSeriesResults,
        )

    @property
    def nodal_capacity_optimization_ts(
        self,
    ) -> Tuple[NodalCapacityTimeSeriesDriver | None, NodalCapacityTimeSeriesResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.NodalCapacityTimeSeries_run,
            NodalCapacityTimeSeriesDriver,
            NodalCapacityTimeSeriesResults,
        )

    @property
    def nodal_capacity_optimization(self) -> Tuple[NodalCapacityDriver | None, NodalCapacityResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.NodalCapacity_run,
            NodalCapacityDriver,
            NodalCapacityResults,
        )

    @property
    def reliability_analysis(self) -> Tuple[ReliabilityStudyDriver | None, ReliabilityResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.Reliability_run,
            ReliabilityStudyDriver,
            ReliabilityResults,
        )

    @property
    def rms_dynamic_simulation(self) -> Tuple[RmsSimulationDriver | None, RmsResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.RmsDynamic_run,
            RmsSimulationDriver,
            RmsResults,
        )

    @property
    def emt_dynamic_simulation(self) -> Tuple[EmtSimulationDriver | None, EmtResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.EmtDynamic_run,
            EmtSimulationDriver,
            EmtResults,
        )

    @property
    def stochastic_power_flow(self) -> Tuple[StochasticPowerFlowDriver | None, StochasticPowerFlowResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.StochasticPowerFlow,
            StochasticPowerFlowDriver,
            StochasticPowerFlowResults,
        )

    @property
    def sigma_analysis(self) -> Tuple[ShortCircuitDriver | None, SigmaAnalysisResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.SigmaAnalysis_run,
            ShortCircuitDriver,
            SigmaAnalysisResults,
        )

    @property
    def cascade(self) -> Tuple[CascadingDriver | None, CascadingResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.Cascade_run,
            CascadingDriver,
            CascadingResults,
        )

    @property
    def inputs_analysis(self) -> Tuple[InputsAnalysisDriver | None, InputsAnalysisResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.InputsAnalysis_run,
            InputsAnalysisDriver,
            InputsAnalysisResults,
        )

    @property
    def investments_evaluation(self) -> Tuple[InvestmentsEvaluationDriver | None, InvestmentsEvaluationResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.InvestmentsEvaluation_run,
            InvestmentsEvaluationDriver,
            InvestmentsEvaluationResults,
        )

    @property
    def catalogue_optimization(self) -> Tuple[CatalogueOptimizationDriver | None, InvestmentsEvaluationResults | None]:
        """
        Catalogue optimization driver / results pair (results reuse the InvestmentsEvaluationResults
        container because both produce the same Pareto-front shape).

        :return: tuple (driver, results) or (None, None) if the simulation has not run.
        """
        return self._get_typed_driver_results(
            SimulationTypes.CatalogueOptimization_run,
            CatalogueOptimizationDriver,
            InvestmentsEvaluationResults,
        )

    @property
    def node_groups_driver(self) -> Tuple[NodeGroupsDriver | None, NodeGroupsResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.NodeGrouping_run,
            NodeGroupsDriver,
            NodeGroupsResults,
        )

    @property
    def small_signal_stability_simulation(
        self,
    ) -> Tuple[SmallSignalStabilityRmsDriver | None, SmallSignalStabilityRmsResults | None]:
        """

        :return:
        """
        return self._get_typed_driver_results(
            SimulationTypes.RmsSmallSignal_run,
            SmallSignalStabilityRmsDriver,
            SmallSignalStabilityRmsResults,
        )
