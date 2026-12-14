# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QDialog

from VeraGrid.Gui.Diagrams.VideoSettings.video_settings import Ui_VideoSettingsWindow

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.base_diagram_widget import BaseDiagramWidget


class VideoSettingsWindow(QDialog):
    """Video-export controls owned by one diagram editor."""

    def __init__(self, editor: "BaseDiagramWidget") -> None:
        """Create video-export controls for one diagram editor.

        :param editor: Diagram editor that owns this settings window.
        :return: None.
        """
        QDialog.__init__(self, parent=editor)
        self.editor: BaseDiagramWidget = editor
        self.ui: Ui_VideoSettingsWindow = Ui_VideoSettingsWindow()
        self.ui.setupUi(self)
        self.ui.record_video_pushButton.clicked.connect(self.record_video)

    def record_video(self) -> None:
        """Open the video export workflow for the owned diagram.

        :return: None.
        """
        self.editor.gui.diagrams_tab.record_video()
