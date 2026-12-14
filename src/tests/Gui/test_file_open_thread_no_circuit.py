# SPDX-License-Identifier: MPL-2.0
"""Check worker status when a reader returns no circuit."""

from pathlib import Path

from VeraGrid.Session.file_handler import FileOpenThread
from VeraGridEngine.IO.file_open import FileOpenOptions
from VeraGridEngine.enumerations import FileType


def test_worker_does_not_report_success_without_circuit(tmp_path: Path) -> None:
    """A reader returning no circuit must not report a successful import.

    :param tmp_path: Temporary directory.
    :return: None.
    """
    path: Path = tmp_path / "empty.pgm"
    path.write_text("{}", encoding="utf-8")
    worker: FileOpenThread = FileOpenThread([str(path), str(path)], options=FileOpenOptions(file_type=FileType.PGM))
    worker.run()
    assert worker.circuit is None
    assert not worker.valid
