# SPDX-License-Identifier: MPL-2.0
"""Check Power Grid Model import form values."""

from collections.abc import Callable

from PySide6 import QtWidgets

from VeraGrid.Gui.FileDialogues.PgmDialogue.pgm_import import PgmImportDialogue
from VeraGridEngine.IO.file_open import FileOpenOptions


class ImportController:
    """Record options passed to the file-open action."""

    def __init__(self) -> None:
        """Initialize the captured options.

        :return: None.
        """
        self.project_directory: str = ""
        self.options: FileOpenOptions | None = None

    def open_file_now(self, filenames: str, post_function: Callable[[], None] | None,
                      options: FileOpenOptions) -> bool:
        """Capture the requested file-open options.

        :param filenames: Selected file.
        :param post_function: Optional merge callback.
        :param options: Import options from the form.
        :return: True to simulate starting the worker.
        """
        self.options = options
        return True


def test_base_power_remains_positive(qt_app: QtWidgets.QApplication) -> None:
    """Keep the intended minimum when the form clamps a zero input.

    :param qt_app: Qt application.
    :return: None.
    """
    controller: ImportController = ImportController()
    dialogue: PgmImportDialogue = PgmImportDialogue(app=controller)
    dialogue.ui.base_spin.setValue(0.0)
    assert dialogue.ui.base_spin.value() == 0.001
    dialogue.ui.path_edit.setText("model.pgm")
    dialogue.ui.import_button.click()
    assert controller.options is not None
    assert controller.options.pgm_base_mva == 0.001
