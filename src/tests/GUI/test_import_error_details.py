# SPDX-License-Identifier: MPL-2.0
"""Check diagnostics shown when an import worker fails."""

from pathlib import Path

from PySide6 import QtWidgets

from VeraGrid.Session.file_handler import FileOpenThread
from VeraGridEngine.enumerations import FileType
from VeraGridEngine.IO.file_open import FileOpenOptions


def test_import_error_identifies_exception_and_file(qt_app: QtWidgets.QApplication, tmp_path: Path) -> None:
    """Keep the failing file and exception type in the import log.

    :param qt_app: Qt application.
    :param tmp_path: Temporary directory for the invalid input.
    :return: None.
    """
    source: Path = tmp_path / "broken.pgm"
    source.write_text("{invalid", encoding="utf-8")
    worker: FileOpenThread = FileOpenThread(str(source), options=FileOpenOptions(file_type=FileType.PGM))
    worker.run()
    assert not worker.valid
    assert worker.logger.error_count() == 1
    assert "JSONDecodeError" in worker.logger.entries[0].msg
    assert worker.logger.entries[0].device == str(source)
