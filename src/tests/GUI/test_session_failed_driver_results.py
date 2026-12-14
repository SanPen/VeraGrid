# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Session.session import GcThread, SimulationSession
from VeraGrid.Session.server_driver import RemoteJobDriver
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.IO.veragrid.remote import RemoteInstruction
from VeraGridEngine.Simulations.driver_template import DriverTemplate
from VeraGridEngine.enumerations import ResultTypes, SimulationTypes


class FailingResultsDriver(DriverTemplate):
    """
    Minimal driver that fails after exposing a constructor-time result shell.
    """

    __slots__ = tuple()

    name = "Failing results driver"
    tpe = SimulationTypes.RmsSmallSignal_run

    def __init__(self, grid: MultiCircuit) -> None:
        """
        Initialize the driver with a result placeholder.

        :param grid: Empty test grid.
        :return: None.
        """
        DriverTemplate.__init__(self, grid=grid)
        self.results = object()

    def run(self) -> None:
        """
        Simulate a numerical failure after driver registration.

        :return: None.
        """
        raise RuntimeError("intentional numerical failure")


def test_failed_worker_discards_placeholder_and_blocks_result_access() -> None:
    """
    Verify a failed asynchronous study cannot publish its initial result shell.

    :return: None.
    """
    session: SimulationSession = SimulationSession()
    driver: FailingResultsDriver = FailingResultsDriver(grid=MultiCircuit())
    thread: GcThread = GcThread(driver=driver)
    session.drivers[driver.tpe] = driver
    session.threads[driver.tpe] = thread

    thread.run()

    assert thread.has_failed()
    assert driver.results is None
    assert driver.logger.has_errors()
    assert thread.logger.has_errors()
    assert session.get_results_model(
        driver_type=driver.tpe,
        result_type=ResultTypes.Modes,
    ) is None
    assert session.get_results_model_by_name(
        study_name=driver.name,
        study_type=ResultTypes.Modes,
    ) is None


class CompletionRecorder(QtCore.QObject):
    """Record delivery of one GUI simulation completion."""

    __slots__ = ('count', 'worker')

    def __init__(self) -> None:
        """Initialize the completion counter.

        :return: None.
        """
        super().__init__()
        self.count: int = 0
        self.worker: QtCore.QObject | None = None

    def finished(self) -> None:
        """Record a delivered completion.

        :return: None.
        """
        self.count += 1
        self.worker = self.sender()


def test_stale_worker_completion_is_not_delivered(qt_app: QtWidgets.QApplication) -> None:
    """A completion queued before clearing results cannot update the new session.

    :param qt_app: GUI event loop used to deliver queued signals.
    :return: None.
    """
    session: SimulationSession = SimulationSession()
    recorder: CompletionRecorder = CompletionRecorder()
    driver: FailingResultsDriver = FailingResultsDriver(grid=MultiCircuit())
    session.run(driver=driver, post_func=recorder.finished)
    assert session.threads[driver.tpe].wait(5000)
    session.clear()
    qt_app.processEvents()
    assert recorder.count == 0

    session.run(driver=FailingResultsDriver(grid=MultiCircuit()), post_func=recorder.finished)
    assert session.threads[driver.tpe].wait(5000)
    qt_app.processEvents()
    assert recorder.count == 1
    assert recorder.worker is session.threads[driver.tpe]


class RemoteResultReceiver(QtCore.QObject):
    """Run the real remote-result receiver with a minimal session owner."""

    __slots__ = ('circuit', 'session', '_remote_jobs')

    def __init__(self, circuit: MultiCircuit) -> None:
        """Track the active circuit and remote workers.

        :param circuit: Active project circuit.
        :return: None.
        """
        super().__init__()
        self.circuit: MultiCircuit = circuit
        self.session: SimulationSession = SimulationSession()
        self._remote_jobs: dict[str, RemoteJobDriver] = dict()

    @QtCore.Slot(object)
    def receive(self, driver: DriverTemplate) -> None:
        """Deliver the result through the application's receiver.

        :param driver: Received simulation result.
        :return: None.
        """
        VeraGridMainGUI.register_remote_result(self, driver)


def test_queued_remote_result_does_not_cross_projects(qt_app: QtWidgets.QApplication) -> None:
    """Discard remote results queued for a project that has been replaced.

    :param qt_app: GUI event loop used to deliver the queued signal.
    :return: None.
    """
    original: MultiCircuit = MultiCircuit()
    receiver: RemoteResultReceiver = RemoteResultReceiver(original)
    instruction: RemoteInstruction = RemoteInstruction(operation=SimulationTypes.RmsSmallSignal_run, scn_idx=0)
    job: RemoteJobDriver = RemoteJobDriver(grid=original, instruction=instruction, base_url='',
                                           certificate_path='', request_timeout_s=1.0)
    receiver._remote_jobs[job.idtag] = job
    job.result_driver_signal.connect(receiver.receive, QtCore.Qt.ConnectionType.QueuedConnection)
    result: FailingResultsDriver = FailingResultsDriver(original)
    job.result_driver_signal.emit(result)
    receiver.circuit = MultiCircuit()
    qt_app.processEvents()
    assert result.tpe not in receiver.session.drivers

    receiver.circuit = original
    job.result_driver_signal.emit(result)
    qt_app.processEvents()
    assert receiver.session.drivers[result.tpe] is result
