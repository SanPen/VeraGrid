# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from PySide6 import QtCore, QtWidgets
from VeraGrid.Gui.Icons.icon_associations import SIMULATION_ICONS_DICT
from VeraGrid.Gui.Main.VeraGridMain import VeraGridMainGUI
from VeraGridEngine.enumerations import SimulationTypes


def test_select_optimization_results_uses_combobox_with_simulation_icons(qt_app: QtWidgets.QApplication) -> None:
    """
    When multiple optimization results exist, select_optimization_results shows a QComboBox
    with simulation icons from SIMULATION_ICONS_DICT and returns the chosen SimulationTypes.
    """
    gui: VeraGridMainGUI = VeraGridMainGUI()
    computed: list[SimulationTypes] = [
        SimulationTypes.OPF_run,
        SimulationTypes.OPF_NTC_run,
    ]
    observed_items: list[tuple[str, SimulationTypes, bool]] = list()

    def _select_second_item() -> None:
        dialog: QtWidgets.QWidget | None = qt_app.activeModalWidget()
        if isinstance(dialog, QtWidgets.QDialog):
            combo: QtWidgets.QComboBox | None = dialog.findChild(QtWidgets.QComboBox)
            if combo is not None:
                idx: int
                for idx in range(combo.count()):
                    observed_items.append((
                        combo.itemText(idx),
                        combo.itemData(idx),
                        not combo.itemIcon(idx).isNull(),
                    ))
                combo.setCurrentIndex(1)
            dialog.accept()
        else:
            pass

    QtCore.QTimer.singleShot(0, _select_second_item)
    selected: SimulationTypes | None = gui.select_optimization_results(computed=computed)

    assert selected == SimulationTypes.OPF_NTC_run
    assert len(observed_items) == 2
    assert observed_items[0] == (SimulationTypes.OPF_run.value, SimulationTypes.OPF_run, True)
    assert observed_items[1] == (SimulationTypes.OPF_NTC_run.value, SimulationTypes.OPF_NTC_run, True)
    assert SimulationTypes.OPF_run in SIMULATION_ICONS_DICT
    assert SimulationTypes.OPF_NTC_run in SIMULATION_ICONS_DICT
    gui.close()
