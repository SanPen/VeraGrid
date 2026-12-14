# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import pytest

import VeraGridEngine.api as vge
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI as SimulationsMain
from VeraGrid.Session.session import GcThread, SimulationSession
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import SimulationTypes


class _ProgressLabel:
    """
    Minimal progress-label stand-in for the three-phase post callback.
    """

    __slots__ = ("text",)

    def __init__(self) -> None:
        """
        Build the fake label.

        :return: None.
        """
        self.text: str = ""

    def setText(self, text: str) -> None:
        """
        Store the last progress text written by the callback.

        :param text: Progress text.
        :return: None.
        """
        self.text = text


class _Ui:
    """
    Minimal UI holder for the three-phase post callback.
    """

    __slots__ = ("progress_label",)

    def __init__(self) -> None:
        """
        Build the fake UI holder.

        :return: None.
        """
        self.progress_label: _ProgressLabel = _ProgressLabel()


class _Results:
    """
    Minimal power-flow results stand-in.
    """

    __slots__ = ("converged",)

    def __init__(self) -> None:
        """
        Build converged fake results.

        :return: None.
        """
        self.converged: bool = True


class _Session:
    """
    Minimal session stand-in for a completed three-phase worker.
    """

    __slots__ = ("results",)

    def __init__(self, results: _Results) -> None:
        """
        Build the fake session.

        :param results: Results returned by the session property.
        :return: None.
        """
        self.results: _Results = results

    @property
    def power_flow_3ph(self) -> tuple[None, _Results]:
        """
        Return the completed three-phase results.

        :return: Driver placeholder and results.
        """
        return None, self.results

    @property
    def short_circuit(self) -> tuple[None, _Results]:
        """
        Return the completed short-circuit results.

        :return: Driver placeholder and results.
        """
        return None, self.results

    def is_anything_running(self) -> bool:
        """
        Report that the worker has finished.

        :return: Always ``False``.
        """
        return False


class _Main:
    """
    Small object carrying only the state used by ``post_power_flow3ph``.
    """

    __slots__ = ("session", "stuff_running_now", "ui", "unlocked", "shown_logger", "fail_post_processing")

    def __init__(self, *, fail_post_processing: bool = True) -> None:
        """
        Build the fake main window state.

        :param fail_post_processing: Raise when the callback updates results.
        :return: None.
        """
        self.session: _Session | SimulationSession = _Session(results=_Results())
        self.stuff_running_now: list[SimulationTypes] = list()
        self.stuff_running_now.append(SimulationTypes.PowerFlow3ph_run)
        self.ui: _Ui = _Ui()
        self.unlocked: bool = False
        self.shown_logger: Logger | None = None
        self.fail_post_processing: bool = fail_post_processing

    def show_logs(self, logger: Logger, name: str) -> None:
        """Capture the diagnostic selected for the user-facing error dialog.

        :param logger: Engine diagnostics retained by the failed worker.
        :param name: Dialog title.
        :return: None.
        """
        assert name == "Power flow 3ph failed"
        self.shown_logger = logger

    def remove_simulation(self, val: SimulationTypes) -> None:
        """
        Remove the finished simulation marker.

        :param val: Simulation type to remove.
        :return: None.
        """
        while val in self.stuff_running_now:
            self.stuff_running_now.remove(val)

    def update_available_results(self, completed_study: SimulationTypes | None = None) -> None:
        """
        Simulate a GUI post-processing failure after the worker has finished.

        :param completed_study: Study selected after the worker finishes.
        :return: None.
        """
        if self.fail_post_processing:
            raise RuntimeError("post-processing failed")

    def colour_diagrams(self) -> None:
        """
        Stand in for diagram colouring.

        :return: None.
        """
        return None

    def show_info_toast(self, text: str) -> None:
        """
        Stand in for the success toast.

        :param text: Toast text.
        :return: None.
        """
        return None

    def show_warning_toast(self, text: str) -> None:
        """
        Stand in for the warning toast.

        :param text: Toast text.
        :return: None.
        """
        return None

    def sender(self) -> None:
        """
        Stand in for QObject.sender() when the callback is called directly.

        :return: No Qt sender.
        """
        return None

    def tr(self, text: str) -> str:
        """
        Return untranslated text.

        :param text: Source text.
        :return: Same text.
        """
        return text

    def UNLOCK(self) -> None:
        """
        Record that the post callback unlocked the GUI.

        :return: None.
        """
        self.unlocked = True


def test_three_phase_post_cleanup_runs_when_gui_post_processing_fails() -> None:
    """
    The completion callback must clear GUI busy state even if colouring fails.

    :return: None.
    """
    main: _Main = _Main()

    with pytest.raises(RuntimeError, match="post-processing failed"):
        SimulationsMain.post_power_flow3ph(main)

    assert main.stuff_running_now == list()
    assert main.unlocked


def test_short_circuit_post_cleanup_runs_when_gui_post_processing_fails() -> None:
    """
    The short-circuit callback must clear GUI busy state even if colouring fails.

    :return: None.
    """
    main: _Main = _Main()
    main.stuff_running_now.clear()
    main.stuff_running_now.append(SimulationTypes.ShortCircuit_run)

    with pytest.raises(RuntimeError, match="post-processing failed"):
        SimulationsMain.post_short_circuit(main)

    assert main.stuff_running_now == list()
    assert main.unlocked


@pytest.mark.parametrize("sequence, impedance, connection", (
    pytest.param(0, 0.0, vge.ShuntConnectionType.GroundedStar, id="zero-z0"),
    pytest.param(2, 0.0, vge.ShuntConnectionType.GroundedStar, id="zero-z2"),
    pytest.param(0, 1e-20, vge.ShuntConnectionType.GroundedStar, id="tiny-z0"),
    pytest.param(2, 1e-20, vge.ShuntConnectionType.GroundedStar, id="tiny-z2"),
    pytest.param(0, 0.0, vge.ShuntConnectionType.NeutralStar, id="explicit-neutral"),
))
def test_three_phase_post_reports_generator_sequence(
        sequence: int, impedance: float, connection: vge.ShuntConnectionType,
) -> None:
    """Show ideal-sequence results or report the unsupported neutral to the user.

    :param sequence: Generator impedance sequence to exercise.
    :param impedance: Zero or a tiny impedance with the same ideal behavior.
    :param connection: Grounded star or explicit neutral connection.
    :return: None.
    """
    grid: vge.MultiCircuit = vge.MultiCircuit()
    slack: vge.Bus = grid.add_bus(vge.Bus(name="Slack", Vnom=20.0, is_slack=True))
    pv: vge.Bus = grid.add_bus(vge.Bus(name="PV", Vnom=20.0))
    grid.add_generator(bus=slack, api_obj=vge.Generator())
    generator: vge.Generator = vge.Generator(name="Sequence test generator",
                                           r0=0.01, x0=0.08, r2=0.02, x2=0.10)
    generator.conn = connection
    grid.add_generator(bus=pv, api_obj=generator)
    grid.add_line(vge.Line(bus_from=slack, bus_to=pv, r=0.02, x=0.08, r0=0.04, x0=0.16))
    if sequence == 0:
        generator.R0, generator.X0 = impedance, impedance
    else:
        generator.R2, generator.X2 = impedance, impedance

    driver: vge.PowerFlowDriver3Ph = vge.PowerFlowDriver3Ph(grid=grid, options=vge.PowerFlowOptions())
    thread: GcThread = GcThread(driver=driver)
    session: SimulationSession = SimulationSession()
    session.register(driver)
    thread.run()

    main: _Main = _Main(fail_post_processing=False)
    main.session = session
    SimulationsMain.post_power_flow3ph(main)
    if connection == vge.ShuntConnectionType.GroundedStar:
        assert not thread.has_failed()
        assert driver.results is not None and driver.results.converged
        assert main.shown_logger is None
        assert main.ui.progress_label.text == "Colouring power flow results in the grid..."
    else:
        assert thread.has_failed()
        assert driver.results is None
        assert main.shown_logger is driver.logger
        diagnostic: str = str(main.shown_logger)
        assert "explicit neutral connection" in diagnostic
        assert generator.name in diagnostic
        assert "Is there any slack bus" not in diagnostic
    assert main.stuff_running_now == list()
    assert main.unlocked
