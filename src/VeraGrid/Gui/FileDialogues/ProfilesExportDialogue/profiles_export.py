# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import TYPE_CHECKING
from PySide6 import QtWidgets
from VeraGrid.Gui.FileDialogues.ProfilesExportDialogue.profiles_export_gui import Ui_Form as Ui_ProfilesExportDialogue

if TYPE_CHECKING:
    from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI


class ProfilesExportDialogue(QtWidgets.QDialog):
    """Present the ProfilesExportDialogue action."""

    def __init__(self, app: VeraGridMainGUI, parent: QtWidgets.QWidget | None = None) -> None:
        """Initialize the page.

        :param app: Main GUI controller.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ProfilesExportDialogue = Ui_ProfilesExportDialogue()
        self.ui.setupUi(self)
        self.setWindowTitle(self.tr('Device Profiles Export'))
        self.ui.title_label.setText(self.tr('Device Profiles Export'))
        self.ui.description_label.setText(self.tr('Export all device time-series profiles to an Excel workbook (.xlsx).'))
        self.ui.launch_button.setText(self.tr('Export'))
        self.setModal(True)
        self._callback = app.export_object_profiles
        self.ui.launch_button.clicked.connect(self._on_launch)

    def _on_launch(self) -> None:
        """Run the action.

        :return: None.
        """
        self._callback()
        self.accept()
