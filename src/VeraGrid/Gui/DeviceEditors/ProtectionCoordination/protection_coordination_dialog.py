# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Choose relay pairs for a protection coordination study."""

from PySide6 import QtWidgets
from VeraGrid.Gui.DeviceEditors.ProtectionCoordination.protection_coordination_dialog_gui import Ui_ProtectionCoordinationForm

from VeraGrid.Gui.DeviceEditors.ProtectionCurve.protection_curve_dialog import ProtectionCurveDialog
from VeraGrid.Gui.DeviceEditors.ProtectionVoltageCurve.protection_voltage_curve_dialog import ProtectionVoltageCurveDialog
from VeraGrid.Gui.DeviceEditors.ProtectionDirectional.protection_directional_dialog import ProtectionDirectionalDialog
from VeraGrid.Gui.DeviceEditors.ProtectionDistance.protection_distance_dialog import ProtectionDistanceDialog
from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.coordination_pair import ProtectionCoordinationPair
from VeraGridEngine.Devices.multi_circuit import MultiCircuit
from VeraGridEngine.enumerations import DeviceType
from VeraGridEngine.Simulations.ProtectionCoordination.protection_coordination_driver import CoordinationPair
from VeraGridEngine.Simulations.ShortCircuitStudies.short_circuit_driver import ShortCircuitDriver


class ProtectionCoordinationDialog(QtWidgets.QDialog):
    """Build an explicit set of primary and backup pairs."""

    def __init__(self, relays: list[OvercurrentRelayDevice | FuseDevice], parent: QtWidgets.QWidget | None = None,
                 circuit: MultiCircuit | None = None, short_circuit: ShortCircuitDriver | None = None) -> None:
        """Populate the available relay selectors.

        :param relays: Relays in the active circuit.
        :param parent: Parent widget.
        :param circuit: Circuit whose stored active pairs should be edited.
        :param short_circuit: Optional solved fault study for curve markers.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ProtectionCoordinationForm = Ui_ProtectionCoordinationForm()
        self.ui.setupUi(self)
        self.pairs: list[CoordinationPair] = list()
        self.circuit: MultiCircuit | None = circuit
        self.short_circuit: ShortCircuitDriver | None = short_circuit
        self.sources: list[ProtectionCoordinationPair | None] = list()
        self.removed: list[ProtectionCoordinationPair] = list()
        self.curve_dialogs: list[ProtectionCurveDialog] = list()
        self.voltage_curve_dialogs: list[ProtectionVoltageCurveDialog] = list()
        self.directional_dialogs: list[ProtectionDirectionalDialog] = list()
        self.distance_dialogs: list[ProtectionDistanceDialog] = list()
        self.primary: QtWidgets.QComboBox = self.ui.primary
        self.backup: QtWidgets.QComboBox = self.ui.backup
        for relay in relays:
            if relay.active:
                self.primary.addItem(f'{relay.name} ({relay.idtag})', relay)
                self.backup.addItem(f'{relay.name} ({relay.idtag})', relay)
            else:
                pass
        if self.backup.count() > 1:
            self.backup.setCurrentIndex(1)
        else:
            pass
        self.margin: QtWidgets.QDoubleSpinBox = self.ui.margin
        self.ui.add_button.clicked.connect(self.add_pair)
        self.ui.update_button.clicked.connect(self.update_pair)
        self.ui.remove_button.clicked.connect(self.remove_pair)
        self.ui.plot_button.clicked.connect(self.plot_pair)
        self.ui.voltage_plot_button.clicked.connect(self.plot_voltage_pair)
        self.ui.directional_plot_button.clicked.connect(self.plot_directional_pair)
        self.ui.distance_plot_button.clicked.connect(self.plot_distance_pair)
        self.pair_list: QtWidgets.QListWidget = self.ui.pair_list
        if self.circuit is not None:
            stored: list[ProtectionCoordinationPair] = [
                elm for elm in self.circuit.get_elements_by_type(DeviceType.ProtectionCoordinationPairDevice)
                if isinstance(elm, ProtectionCoordinationPair)
            ]
            for source in stored:
                if (source.active and source.primary in relays and source.backup in relays
                        and source.primary is not None and source.backup is not None
                        and source.primary is not source.backup and source.primary.active and source.backup.active):
                    pair: CoordinationPair = CoordinationPair(source.primary, source.backup, source.minimum_margin)
                    self.pairs.append(pair)
                    self.sources.append(source)
                    self.pair_list.addItem(f'{source.primary.name} → {source.backup.name}  ({source.minimum_margin:g} s)')
                else:
                    pass
        else:
            pass
        self.pair_list.currentRowChanged.connect(self.select_pair)
        self.message: QtWidgets.QLabel = self.ui.message
        self.ui.acceptButton.clicked.connect(self.accept_pairs)

    def add_pair(self) -> None:
        """Add the selected pair if it is valid and not already present.

        :return: None.
        """
        primary: OvercurrentRelayDevice | FuseDevice | None = self.primary.currentData()
        backup: OvercurrentRelayDevice | FuseDevice | None = self.backup.currentData()
        if not isinstance(primary, (OvercurrentRelayDevice, FuseDevice)) or not isinstance(backup, (OvercurrentRelayDevice, FuseDevice)):
            self.message.setText(self.tr('Select two active protection devices.'))
        elif primary is backup:
            self.message.setText(self.tr('Choose different primary and backup relays.'))
        elif any(pair.primary is primary and pair.backup is backup for pair in self.pairs):
            self.message.setText(self.tr('This pair is already in the study.'))
        else:
            pair: CoordinationPair = CoordinationPair(primary, backup, self.margin.value())
            self.pairs.append(pair)
            self.sources.append(None)
            self.pair_list.addItem(f'{primary.name} → {backup.name}  ({pair.minimum_margin:g} s)')
            self.message.clear()

    def remove_pair(self) -> None:
        """Remove the selected pair.

        :return: None.
        """
        index: int = self.pair_list.currentRow()
        if 0 <= index < len(self.pairs):
            self.pairs.pop(index)
            source: ProtectionCoordinationPair | None = self.sources.pop(index)
            if source is not None:
                self.removed.append(source)
            else:
                pass
            self.pair_list.takeItem(index)
        else:
            pass

    def select_pair(self, index: int) -> None:
        """Load the selected pair into the editing controls.

        :param index: Selected row, or -1 when nothing is selected.
        :return: None.
        """
        if 0 <= index < len(self.pairs):
            pair: CoordinationPair = self.pairs[index]
            for item in range(self.primary.count()):
                if self.primary.itemData(item) is pair.primary:
                    self.primary.setCurrentIndex(item)
                else:
                    pass
                if self.backup.itemData(item) is pair.backup:
                    self.backup.setCurrentIndex(item)
                else:
                    pass
            self.margin.setValue(pair.minimum_margin)
        else:
            pass

    def update_pair(self) -> None:
        """Replace the selected study pair without changing the circuit yet.

        :return: None.
        """
        index: int = self.pair_list.currentRow()
        primary: OvercurrentRelayDevice | FuseDevice | None = self.primary.currentData()
        backup: OvercurrentRelayDevice | FuseDevice | None = self.backup.currentData()
        if not 0 <= index < len(self.pairs):
            self.message.setText(self.tr('Select a pair to update.'))
        elif not isinstance(primary, (OvercurrentRelayDevice, FuseDevice)) or not isinstance(backup, (OvercurrentRelayDevice, FuseDevice)):
            self.message.setText(self.tr('Select two active protection devices.'))
        elif primary is backup:
            self.message.setText(self.tr('Choose different primary and backup relays.'))
        elif any(other != index and pair.primary is primary and pair.backup is backup
                 for other, pair in enumerate(self.pairs)):
            self.message.setText(self.tr('This pair is already in the study.'))
        else:
            self.pairs[index] = CoordinationPair(primary, backup, self.margin.value())
            self.pair_list.item(index).setText(f'{primary.name} → {backup.name}  ({self.margin.value():g} s)')
            self.message.clear()

    def plot_pair(self) -> None:
        """Show the selected pair's time-current characteristics.

        :return: None.
        """
        index: int = self.pair_list.currentRow()
        if 0 <= index < len(self.pairs):
            pair: CoordinationPair = self.pairs[index]
            try:
                dialog: ProtectionCurveDialog = ProtectionCurveDialog(pair.primary, pair.backup, self,
                                                                       self.short_circuit)
            except ValueError as error:
                self.message.setText(str(error))
            else:
                self.curve_dialogs.append(dialog)
                self.message.clear()
                dialog.show()
        else:
            self.message.setText(self.tr('Select a pair to plot.'))

    def plot_voltage_pair(self) -> None:
        """Show the selected pair's voltage-time characteristics.

        :return: None.
        """
        index: int = self.pair_list.currentRow()
        if 0 <= index < len(self.pairs):
            pair: CoordinationPair = self.pairs[index]
            try:
                dialog: ProtectionVoltageCurveDialog = ProtectionVoltageCurveDialog(
                    pair.primary, pair.backup, self, self.short_circuit)
            except ValueError as error:
                self.message.setText(str(error))
            else:
                self.voltage_curve_dialogs.append(dialog)
                self.message.clear()
                dialog.show()
        else:
            self.message.setText(self.tr('Select a pair to plot.'))

    def plot_directional_pair(self) -> None:
        """Show the selected pair's directional current-plane characteristics.

        :return: None.
        """
        index: int = self.pair_list.currentRow()
        if 0 <= index < len(self.pairs):
            pair: CoordinationPair = self.pairs[index]
            try:
                dialog: ProtectionDirectionalDialog = ProtectionDirectionalDialog(
                    pair.primary, pair.backup, self, self.short_circuit)
            except ValueError as error:
                self.message.setText(str(error))
            else:
                self.directional_dialogs.append(dialog)
                self.message.clear()
                dialog.show()
        else:
            self.message.setText(self.tr('Select a pair to plot.'))

    def plot_distance_pair(self) -> None:
        """Show the selected pair's distance relay reaches and fault impedances.

        :return: None.
        """
        index: int = self.pair_list.currentRow()
        if 0 <= index < len(self.pairs):
            pair: CoordinationPair = self.pairs[index]
            try:
                dialog: ProtectionDistanceDialog = ProtectionDistanceDialog(
                    pair.primary, pair.backup, self, self.short_circuit)
            except ValueError as error:
                self.message.setText(str(error))
            else:
                self.distance_dialogs.append(dialog)
                self.message.clear()
                dialog.show()
        else:
            self.message.setText(self.tr('Select a pair to plot.'))

    def accept_pairs(self) -> None:
        """Accept only a study with at least one pair.

        :return: None.
        """
        if len(self.pairs) > 0:
            if self.circuit is not None:
                for source in self.removed:
                    self.circuit.delete_element(source)
                for index, pair in enumerate(self.pairs):
                    if self.sources[index] is None:
                        source = ProtectionCoordinationPair(primary=pair.primary, backup=pair.backup,
                                                            minimum_margin=pair.minimum_margin,
                                                            name=f'{pair.primary.name} → {pair.backup.name}')
                        self.circuit.add_element(source)
                    else:
                        source = self.sources[index]
                        if source is not None:
                            if (source.primary is not None and source.backup is not None
                                    and source.name == f'{source.primary.name} → {source.backup.name}'):
                                source.name = f'{pair.primary.name} → {pair.backup.name}'
                            else:
                                pass
                            source.primary = pair.primary
                            source.backup = pair.backup
                            source.minimum_margin = pair.minimum_margin
                        else:
                            pass
            else:
                pass
            self.accept()
        else:
            self.message.setText(self.tr('Add at least one pair.'))
