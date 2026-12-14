# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import TYPE_CHECKING

from PySide6.QtWidgets import QDialog

import VeraGrid.Gui.gui_functions as gf
from VeraGrid.Gui.Diagrams.LayoutSettings.layout_settings import Ui_LayoutSettingsWindow

if TYPE_CHECKING:
    from VeraGrid.Gui.Diagrams.SchematicWidget.schematic_widget import SchematicWidget


class LayoutSettingsWindow(QDialog):
    """Automatic-layout controls owned by one schematic diagram."""

    def __init__(self, editor: "SchematicWidget") -> None:
        """Create the layout controls for a schematic editor.

        :param editor: Schematic editor that receives the selected layout.
        :return: None.
        """
        QDialog.__init__(self, parent=editor)
        self.editor: SchematicWidget = editor
        self.ui: Ui_LayoutSettingsWindow = Ui_LayoutSettingsWindow()
        self.ui.setupUi(self)
        self.ui.layout_algorithm_comboBox.setModel(
            gf.ComboModel(text_items=[(name, name) for name in editor.gui.diagrams_tab.layout_algorithms_dict.keys()])
        )
        self.ui.layout_algorithm_comboBox.setCurrentIndex(
            self.ui.layout_algorithm_comboBox.findData('power_system_layout')
        )
        self.ui.apply_pushButton.clicked.connect(self.apply_layout)
        self.ui.close_pushButton.clicked.connect(self.close)

    def apply_layout(self) -> None:
        """Apply the selected layout to the owned schematic.

        :return: None.
        """
        layout_name: str | None = self.ui.layout_algorithm_comboBox.currentData()
        if layout_name is not None:
            self.editor.auto_layout(sel=layout_name)
        else:
            pass
