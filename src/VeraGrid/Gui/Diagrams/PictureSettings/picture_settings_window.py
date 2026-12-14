# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QDialog

from VeraGrid.Gui.Diagrams.PictureSettings.picture_settings import Ui_PictureSettingsWindow

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.base_diagram_widget import BaseDiagramWidget


class PictureSettingsWindow(QDialog):
    """Picture-export controls owned by one diagram editor."""

    def __init__(self, editor: "BaseDiagramWidget") -> None:
        """Create picture-export controls for one diagram editor.

        :param editor: Diagram editor that owns this settings window.
        :return: None.
        """
        QDialog.__init__(self, parent=editor)
        self.editor: BaseDiagramWidget = editor
        self.ui: Ui_PictureSettingsWindow = Ui_PictureSettingsWindow()
        self.ui.setupUi(self)
        self.ui.colour_results_pushButton.clicked.connect(self.colour_results)
        self.ui.take_picture_pushButton.clicked.connect(self.take_picture)

    def colour_results(self) -> None:
        """Refresh result colouring before exporting the owned diagram.

        :return: None.
        """
        self.editor.colour_diagram()

    def take_picture(self) -> None:
        """Open the picture export workflow for the owned diagram.

        :return: None.
        """
        self.editor.gui.diagrams_tab.take_picture()
