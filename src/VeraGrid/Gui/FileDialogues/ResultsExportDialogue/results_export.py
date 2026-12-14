# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING
from PySide6 import QtWidgets
from VeraGrid.Gui.FileDialogues.ResultsExportDialogue.results_export_gui import Ui_Form as Ui_ResultsExportDialogue

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class ResultsExportDialogue(QtWidgets.QDialog):
    """Present the ResultsExportDialogue action."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ResultsExportDialogue = Ui_ResultsExportDialogue()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('Simulation Results Export'))
        self.ui.title_label.setText(self.tr('Simulation Results Export'))
        self.ui.description_label.setText(self.tr('Export all available simulation results into a single ZIP archive (.zip).'))
        self.ui.launch_button.setText(self.tr('Export'))
        self.setModal(True)
        self._callback = app.export_all
        self.ui.launch_button.clicked.connect(self._on_launch)

    def _on_launch(self) -> None:
        """Run the action.

        :return: None.
        """
        self._callback()
        self.accept()
