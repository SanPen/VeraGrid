# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Non-modal window to repair snapshot data and connect nearby geographic islands."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QWidget

from VeraGrid.Gui.Diagrams.PowerInfrastructure.ui_island_repair_dialog import Ui_IslandRepairDialog
from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Branches.underground_line_type import UndergroundLineType
from VeraGridEngine.Devices.multi_circuit import MultiCircuit


def populate_line_template_combobox(combo_box: QComboBox, circuit: MultiCircuit | None, owner: QWidget) -> None:
    """Populate a line/cable template selector from the circuit catalogue.

    :param combo_box: Target combo box.
    :param circuit: Circuit providing line and cable templates.
    :param owner: Widget providing translation context.
    :return: None.
    """
    combo_box.addItem(owner.tr('No template (unparameterised line)'), None)
    if circuit is not None:
        for group in (circuit.overhead_line_types, circuit.sequence_line_types, circuit.underground_cable_types):
            for template in group:
                if isinstance(template, OverheadLineType):
                    kind: str = owner.tr('Overhead line')
                elif isinstance(template, UndergroundLineType):
                    kind = owner.tr('Underground cable')
                else:
                    kind = owner.tr('Sequence line')
                combo_box.addItem(f'{kind}: {template.name} ({template.Vnom:g} kV)', template)
    else:
        pass


class IslandRepairDialog(QDialog):
    """Collect parameters for connecting nearby geographic islands and repairing snapshots."""

    def __init__(self, parent: QWidget | None = None, circuit: MultiCircuit | None = None) -> None:
        """Create the non-modal island connection and repair window.

        :param parent: Parent window.
        :param circuit: Active circuit providing line and cable templates.
        :return: None.
        """
        super().__init__(parent)
        self.setModal(False)
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.ui: Ui_IslandRepairDialog = Ui_IslandRepairDialog()
        self.ui.setupUi(self)
        populate_line_template_combobox(self.ui.template_comboBox, circuit, self)
        self.ui.remove_small_islands_checkBox.toggled.connect(self.ui.min_island_buses_spinBox.setEnabled)
