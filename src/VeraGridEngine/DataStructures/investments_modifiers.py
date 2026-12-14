# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

import numpy as np
from typing import List, Tuple, TYPE_CHECKING
from VeraGridEngine.basic_structures import BoolVec, IntVec

if TYPE_CHECKING:
    from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit


class GroupActiveModifiers:
    """
    Pre-indexed active-state overrides for one NumericalCircuit DataStructure group.
    """

    __slots__ = (
        "idx",
        "start_t",
        "active",
    )

    def __init__(self, idx: IntVec, start_t: IntVec, active: BoolVec) -> None:
        """
        Initialize group active modifiers.

        :param idx: Array of device indices within the DataStructure.
        :param start_t: Array of starting time-step indices from which each override applies.
        :param active: Array of target boolean active states.
        :return: None.
        """
        self.idx: IntVec = idx
        self.start_t: IntVec = start_t
        self.active: BoolVec = active

    def apply(self, target_active: BoolVec | IntVec, t_idx: int | None) -> None:
        """
        Apply active-state overrides to a DataStructure active array in place.

        :param target_active: Target boolean array on the NumericalCircuit DataStructure.
        :param t_idx: Time-step index, or None for snapshot evaluation.
        :return: None.
        """
        if len(self.idx) == 0:
            return None
        else:
            if t_idx is None:
                target_active[self.idx] = self.active
            else:
                mask: BoolVec = t_idx >= self.start_t
                if np.any(mask):
                    target_active[self.idx[mask]] = self.active[mask]
                else:
                    pass
            return None


def build_group_modifiers(entries: List[Tuple[int, int, bool]]) -> GroupActiveModifiers:
    """
    Convert a list of (device_idx, start_t, active) tuples into packed NumPy arrays.

    :param entries: List of override tuples for one DataStructure group.
    :return: Packed GroupActiveModifiers instance.
    """
    n: int = len(entries)
    if n == 0:
        return GroupActiveModifiers(
            idx=np.empty(0, dtype=int),
            start_t=np.empty(0, dtype=int),
            active=np.empty(0, dtype=bool),
        )
    else:
        idx_arr: IntVec = np.empty(n, dtype=int)
        start_arr: IntVec = np.empty(n, dtype=int)
        active_arr: BoolVec = np.empty(n, dtype=bool)
        i: int
        entry: Tuple[int, int, bool]
        for i, entry in enumerate(entries):
            idx_arr[i] = entry[0]
            start_arr[i] = entry[1]
            active_arr[i] = entry[2]
        return GroupActiveModifiers(idx=idx_arr, start_t=start_arr, active=active_arr)


class InvestmentsModifiers:
    """
    Immutable-grid overrides applied to NumericalCircuit DataStructures during compilation/update.
    """

    __slots__ = (
        "bus",
        "passive_branch",
        "generator",
        "battery",
        "load",
        "shunt",
        "hvdc",
        "converter",
    )

    def __init__(
        self,
        bus: GroupActiveModifiers,
        passive_branch: GroupActiveModifiers,
        generator: GroupActiveModifiers,
        battery: GroupActiveModifiers,
        load: GroupActiveModifiers,
        shunt: GroupActiveModifiers,
        hvdc: GroupActiveModifiers,
        converter: GroupActiveModifiers,
    ) -> None:
        """
        Initialize InvestmentsModifiers for all NumericalCircuit device groups.

        :param bus: Bus active modifiers.
        :param passive_branch: Passive branch active modifiers.
        :param generator: Generator active modifiers.
        :param battery: Battery active modifiers.
        :param load: Load-like active modifiers.
        :param shunt: Shunt-like active modifiers.
        :param hvdc: HVDC active modifiers.
        :param converter: Converter (VSC/LCC) active modifiers.
        :return: None.
        """
        self.bus: GroupActiveModifiers = bus
        self.passive_branch: GroupActiveModifiers = passive_branch
        self.generator: GroupActiveModifiers = generator
        self.battery: GroupActiveModifiers = battery
        self.load: GroupActiveModifiers = load
        self.shunt: GroupActiveModifiers = shunt
        self.hvdc: GroupActiveModifiers = hvdc
        self.converter: GroupActiveModifiers = converter

    def apply_to_nc(self, nc: NumericalCircuit, t_idx: int | None) -> None:
        """
        Apply all configured investment overrides to a compiled or updated NumericalCircuit.

        :param nc: Target NumericalCircuit instance.
        :param t_idx: Time-step index, or None for snapshot evaluation.
        :return: None.
        """
        self.bus.apply(target_active=nc.bus_data.active, t_idx=t_idx)
        self.passive_branch.apply(target_active=nc.passive_branch_data.active, t_idx=t_idx)
        self.generator.apply(target_active=nc.generator_data.active, t_idx=t_idx)
        self.battery.apply(target_active=nc.battery_data.active, t_idx=t_idx)
        self.load.apply(target_active=nc.load_data.active, t_idx=t_idx)
        self.shunt.apply(target_active=nc.shunt_data.active, t_idx=t_idx)
        self.hvdc.apply(target_active=nc.hvdc_data.active, t_idx=t_idx)
        self.converter.apply(target_active=nc.converter_data.active, t_idx=t_idx)
