# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Explicit, editable fallback geometries for incomplete infrastructure data."""

from VeraGridEngine.Devices.Branches.overhead_line_type import OverheadLineType
from VeraGridEngine.Devices.Branches.transformer_type import TransformerType
from VeraGridEngine.Devices.Branches.wire import Wire


def estimated_distribution_tower(voltage: float, circuits: int, frequency: float, wire: Wire) -> OverheadLineType:
    """Estimate a horizontal three-phase distribution tower using a catalogue wire.

    :param voltage: Nominal voltage in kV.
    :param circuits: Number of three-phase circuits.
    :param frequency: System frequency in Hz.
    :param wire: Representative phase conductor.
    :return: Computed tower type with assumed 10 m height and 1.5 m phase spacing.
    """
    tower: OverheadLineType = OverheadLineType(name=f'Estimated {voltage:g} kV {circuits}-circuit tower',
                                               Vnom=voltage, frequency=frequency)
    tower.comment = ('Estimated geometry: 10 m height, 1.5 m phase spacing, 6 m circuit spacing, '
                     '100 ohm-m earth resistivity; actual geometry and conductor require review.')
    for circuit_index in range(circuits):
        for phase in range(3):
            tower.add_wire_relationship(wire, circuit_index * 6.0 + phase * 1.5, 10.0,
                                        circuit_index * 3 + phase + 1)
    tower.compute()
    return tower


def estimated_transformer_type(high_voltage: float, low_voltage: float) -> TransformerType:
    """Create a generic transformer type when no matching catalogue type exists.

    :param high_voltage: High-side voltage in kV.
    :param low_voltage: Low-side voltage in kV.
    :return: Assumed 25 MVA transformer with 10% impedance and 1% copper loss.
    """
    transformer: TransformerType = TransformerType(name=f'Estimated {high_voltage:g}/{low_voltage:g} kV',
                                                    hv_nominal_voltage=high_voltage, lv_nominal_voltage=low_voltage,
                                                    nominal_power=25.0, copper_losses=250.0,
                                                    short_circuit_voltage=10.0)
    transformer.comment = 'Assumed 25 MVA, 10% short-circuit voltage and 1% copper losses; replace with actual data.'
    return transformer
