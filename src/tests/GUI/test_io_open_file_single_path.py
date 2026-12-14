# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, List
from PySide6 import QtCore, QtWidgets

from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGrid.Session.file_handler import FileOpenThread
from VeraGridEngine.enumerations import SimulationTypes


class FakeSignal:
    """
    Minimal Qt-like signal used to record signal connections in tests.
    """

    __slots__ = ("callbacks",)

    def __init__(self) -> None:
        """
        Build the fake signal.

        :return: None.
        """
        self.callbacks: List[Callable[..., Any]] = list()

    def connect(self, callback: Callable[..., Any]) -> None:
        """
        Record one connected callback.

        :param callback: Connected callable.
        :return: None.
        """
        self.callbacks.append(callback)


class FakeThreadObject:
    """
    Minimal file-open thread used to capture the normalized input path.
    """

    __slots__ = ("file_name", "options", "progress_signal", "progress_text", "done_signal", "finished", "started", "parent")

    def __init__(self, file_name: str | list[str], previous_circuit: Any, options: Any) -> None:
        """
        Build the fake thread object.

        :param file_name: Normalized file name payload passed by ``open_file_now``.
        :param previous_circuit: Unused previous circuit placeholder.
        :param options: File-open options.
        :return: None.
        """
        del previous_circuit
        self.file_name: str | list[str] = file_name
        self.options: Any = options
        self.progress_signal: FakeSignal = FakeSignal()
        self.progress_text: FakeSignal = FakeSignal()
        self.done_signal: FakeSignal = FakeSignal()
        self.finished: FakeSignal = FakeSignal()
        self.started: bool = False
        self.parent: Any = None

    def setParent(self, parent: Any) -> None:
        """
        Store the owner assigned by the production Qt workflow.

        :param parent: Owning GUI object.
        :return: None.
        """
        self.parent = parent

    def start(self) -> None:
        """
        Mark the fake thread as started.

        :return: None.
        """
        self.started = True

    def isRunning(self) -> bool:
        """Report whether the fake open is still running.

        :return: Whether the thread has been started.
        """
        return self.started


class FakeProgressBar:
    """
    Minimal progress bar sink used for signal connections.
    """

    __slots__ = ("values",)

    def __init__(self) -> None:
        """
        Build the fake progress bar.

        :return: None.
        """
        self.values: List[float] = list()

    def setValue(self, value: float) -> None:
        """
        Record one progress value.

        :param value: Progress value.
        :return: None.
        """
        self.values.append(value)


class FakeProgressLabel:
    """
    Minimal progress label sink used for signal connections.
    """

    __slots__ = ("texts",)

    def __init__(self) -> None:
        """
        Build the fake progress label.

        :return: None.
        """
        self.texts: List[str] = list()

    def setText(self, text: str) -> None:
        """
        Record one progress label update.

        :param text: Progress text.
        :return: None.
        """
        self.texts.append(text)


class FakeUi:
    """
    Minimal UI container required by ``open_file_now``.
    """

    __slots__ = ("progressBar", "progress_label")

    def __init__(self) -> None:
        """
        Build the fake UI.

        :return: None.
        """
        self.progressBar: FakeProgressBar = FakeProgressBar()
        self.progress_label: FakeProgressLabel = FakeProgressLabel()


class FakeIoHarness:
    """
    Minimal ``VeraGridMainGUI`` harness with only the state used by ``open_file_now``.
    """

    __slots__ = (
        "project_directory",
        "file_name",
        "circuit",
        "ui",
        "stuff_running_now",
        "open_file_thread_object",
        "last_file_driver",
        "LOCK",
        "UNLOCK",
        "post_open_file",
        "tr",
        "warnings",
        "_file_open_finishing",
        "_file_open_callback",
    )

    def __init__(self) -> None:
        """
        Build the fake harness.

        :return: None.
        """
        self.project_directory: str = ""
        self.file_name: str = ""
        self.circuit: Any = object()
        self.ui: FakeUi = FakeUi()
        self.stuff_running_now: List[SimulationTypes] = list()
        self.open_file_thread_object: FakeThreadObject | None = None
        self.last_file_driver: FakeThreadObject | None = None
        self.LOCK: Callable[[], None] = lambda: None
        self.UNLOCK: Callable[[], None] = lambda: None
        self.post_open_file: Callable[[], None] = lambda: None
        self.tr: Callable[[str], str] = lambda text: text
        self.warnings: list[str] = list()
        self._file_open_finishing: bool = False
        self._file_open_callback: Callable[[], None] | None = None

    def finish_file_open(self) -> None:
        """Run the production file-open completion wrapper.

        :return: None.
        """
        VeraGridMainGUI.finish_file_open(self)

    def show_warning_toast(self, text: str) -> None:
        """Record a warning shown by the open workflow.

        :param text: Warning text.
        :return: None.
        """
        self.warnings.append(text)


class ReentrantOpen:
    """Attempt a second open while the first completion callback is running."""

    __slots__ = ('harness', 'file_name')

    def __init__(self, harness: FakeIoHarness, file_name: str) -> None:
        """Record the open workflow and file to request.

        :param harness: Active file-open owner.
        :param file_name: File to open during completion.
        :return: None.
        """
        self.harness: FakeIoHarness = harness
        self.file_name: str = file_name

    def finish(self) -> None:
        """Simulate the completion handler entering a nested dialog.

        :return: None.
        """
        self.harness.stuff_running_now.remove(SimulationTypes.FileOpen)
        VeraGridMainGUI.open_file_now(self.harness, filenames=self.file_name)


def reject_active_dialogue() -> None:
    """Reject the current modal dialog during its event loop.

    :return: None.
    """
    dialogue: QtWidgets.QWidget | None = QtWidgets.QApplication.activeModalWidget()
    if isinstance(dialogue, QtWidgets.QDialog):
        dialogue.reject()
    else:
        pass


def test_rejected_import_options_do_not_start_worker(qt_app: object, tmp_path: Path) -> None:
    """A dismissed format-options window cancels the file open.

    :param qt_app: Shared Qt application fixture.
    :param tmp_path: Temporary directory.
    :return: None.
    """
    del qt_app
    file_path: Path = tmp_path / "case.raw"
    file_path.write_text("", encoding="utf-8")
    harness: FakeIoHarness = FakeIoHarness()
    QtCore.QTimer.singleShot(0, reject_active_dialogue)
    assert not VeraGridMainGUI.open_file_now(harness, filenames=str(file_path))
    assert harness.open_file_thread_object is None


def test_open_file_now_accepts_one_string_path_without_iterating_characters(monkeypatch: Any,
                                                                             tmp_path: Path) -> None:
    """
    Verify ``open_file_now`` treats one string path as one file instead of a character sequence.

    :param monkeypatch: Pytest monkeypatch fixture.
    :param tmp_path: Temporary directory.
    :return: None.
    """
    file_path: Path = tmp_path / "single.veragrid"
    file_path.write_text("dummy", encoding="utf-8")

    captured_errors: List[dict[str, str]] = list()

    monkeypatch.setattr(
        "VeraGrid.Gui.Main.VeraGridMain.filedrv.FileOpenThread",
        FakeThreadObject,
    )
    monkeypatch.setattr(
        "VeraGrid.Gui.Main.VeraGridMain.error_msg",
        lambda text, title: captured_errors.append({"text": text, "title": title}),
    )

    harness: FakeIoHarness = FakeIoHarness()

    VeraGridMainGUI.open_file_now(harness, filenames=str(file_path))

    assert captured_errors == list()
    # The visible project identity changes only after the loaded circuit has
    # passed the project-replacement guards in ``post_open_file``.
    assert harness.file_name == ""
    assert harness.project_directory == str(file_path.parent)
    assert isinstance(harness.open_file_thread_object, FakeThreadObject)
    assert harness.open_file_thread_object.file_name == str(file_path)
    assert harness.open_file_thread_object.started is True
    assert harness.last_file_driver is harness.open_file_thread_object
    assert harness.stuff_running_now == [SimulationTypes.FileOpen]

    VeraGridMainGUI.open_file_now(harness, filenames=str(file_path))
    assert harness.last_file_driver is harness.open_file_thread_object
    assert harness.stuff_running_now == [SimulationTypes.FileOpen]
    assert len(harness.warnings) == 1

    completion: ReentrantOpen = ReentrantOpen(harness, str(file_path))
    harness._file_open_callback = completion.finish
    harness.open_file_thread_object.started = False
    harness.finish_file_open()
    assert len(harness.warnings) == 2
    assert harness.last_file_driver is harness.open_file_thread_object
    assert not harness._file_open_finishing


def test_missing_file_warns_without_starting_worker(tmp_path: Path) -> None:
    """Keep the existing circuit when a selected path does not exist.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    harness: FakeIoHarness = FakeIoHarness()
    original: Any = harness.circuit
    assert not VeraGridMainGUI.open_file_now(harness, str(tmp_path / 'missing.pgm'))
    assert harness.open_file_thread_object is None
    assert harness.circuit is original
    assert len(harness.warnings) == 1


def test_cancelled_file_worker_does_not_publish_parsed_circuit() -> None:
    """Discard a successfully parsed circuit when cancellation was requested.

    :return: None.
    """
    path: Path = Path(__file__).resolve().parents[1] / 'data/grids/5bus_Saadat.xlsx'
    worker: FileOpenThread = FileOpenThread(str(path))
    worker.cancel()
    worker.run()
    assert worker.circuit is not None
    assert not worker.valid
    assert worker.is_cancelled()


def test_save_file_overwrites_only_native_veragrid_files() -> None:
    """
    Check that imported non-VeraGrid files are not treated as direct save targets.

    :return: None.
    """
    assert VeraGridMainGUI.is_direct_veragrid_save_path(file_name="/tmp/grid.veragrid")
    assert VeraGridMainGUI.is_direct_veragrid_save_path(file_name="/tmp/grid.gridcal")
    assert not VeraGridMainGUI.is_direct_veragrid_save_path(file_name="/tmp/grid.raw")
    assert not VeraGridMainGUI.is_direct_veragrid_save_path(file_name="/tmp/grid.xml")
