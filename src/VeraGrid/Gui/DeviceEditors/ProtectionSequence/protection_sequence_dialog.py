# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Choose a fault and devices for a protection operation sequence."""

import math

from PySide6 import QtCore, QtWidgets
from VeraGrid.Gui.DeviceEditors.ProtectionSequence.protection_sequence_dialog_gui import Ui_ProtectionSequenceForm

from VeraGridEngine.Devices.Protection.relay_device import OvercurrentRelayDevice
from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Events.short_cirtcuit_event import ShortCircuitEvent
from VeraGridEngine.enumerations import MethodShortCircuit


class ProtectionSequenceDialog(QtWidgets.QDialog):
    """Select one fault and the relays participating in the sequence."""

    def __init__(self, faults: list[ShortCircuitEvent], relays: list[OvercurrentRelayDevice | FuseDevice],
                 parent: QtWidgets.QWidget | None = None) -> None:
        """Populate the fault and relay selection controls.

        :param faults: Short-circuit events in study order.
        :param relays: Available relays and reclosers.
        :param parent: Parent widget.
        :return: None.
        """
        QtWidgets.QDialog.__init__(self, parent)
        self.ui: Ui_ProtectionSequenceForm = Ui_ProtectionSequenceForm()
        self.ui.setupUi(self)
        self.fault_events: list[ShortCircuitEvent] = faults
        self.faults: QtWidgets.QComboBox = self.ui.faults
        for index, fault in enumerate(faults):
            self.faults.addItem(f'{fault.name} ({fault.idtag})', index)
        self.temporary_fault: QtWidgets.QCheckBox = self.ui.temporary_fault
        self.clearing_time: QtWidgets.QDoubleSpinBox = self.ui.clearing_time
        self.temporary_fault.toggled.connect(self.clearing_time.setEnabled)
        self.devices: QtWidgets.QListWidget = self.ui.devices
        for relay in relays:
            if relay.active:
                item: QtWidgets.QListWidgetItem = QtWidgets.QListWidgetItem(f'{relay.name} ({relay.idtag})')
                item.setData(QtCore.Qt.ItemDataRole.UserRole, relay)
                self.devices.addItem(item)
            else:
                pass
        self.message: QtWidgets.QLabel = self.ui.message
        self.ui.acceptButton.clicked.connect(self.accept_selection)

    def selected_relays(self) -> list[OvercurrentRelayDevice | FuseDevice]:
        """Return the selected relay objects.

        :return: Selected relays and reclosers.
        """
        relays: list[OvercurrentRelayDevice | FuseDevice] = list()
        for item in self.devices.selectedItems():
            relay = item.data(QtCore.Qt.ItemDataRole.UserRole)
            if isinstance(relay, (OvercurrentRelayDevice, FuseDevice)):
                relays.append(relay)
            else:
                pass
        return relays

    def accept_selection(self) -> None:
        """Accept a nonempty selection with a fault and controlled breakers.

        :return: None.
        """
        relays: list[OvercurrentRelayDevice | FuseDevice] = self.selected_relays()
        if self.faults.currentIndex() < 0:
            self.message.setText(self.tr('Select a fault.'))
        elif len(relays) == 0:
            self.message.setText(self.tr('Select at least one protection device.'))
        elif any(relay.breaker is None for relay in relays):
            self.message.setText(self.tr('Every selected device needs a controlled breaker.'))
        elif (any(isinstance(relay, FuseDevice) for relay in relays)
              and self.fault_events[self.faults.currentIndex()].method != MethodShortCircuit.phases):
            self.message.setText(self.tr('Fuse pole operation requires a phase-domain fault study.'))
        elif any(event.method != self.fault_events[self.faults.currentIndex()].method for event in self.fault_events):
            self.message.setText(self.tr('All faults in a sequence must use the same calculation method.'))
        elif (self.fault_events[self.faults.currentIndex()].method == MethodShortCircuit.phases
              and any(relay.breaker is None or not math.isfinite(relay.breaker.R) or not math.isfinite(relay.breaker.X)
                      for relay in relays)):
            self.message.setText(self.tr('Each controlled switch needs finite impedance.'))
        elif (self.fault_events[self.faults.currentIndex()].method == MethodShortCircuit.phases
              and any(isinstance(relay, FuseDevice) and relay.breaker is not None and (relay.breaker.reducible
                      or abs(complex(relay.breaker.R, relay.breaker.X)) < 1e-10) for relay in relays)):
            self.message.setText(self.tr('Each fuse switch needs nonzero impedance and Reducible disabled.'))
        else:
            self.accept()
