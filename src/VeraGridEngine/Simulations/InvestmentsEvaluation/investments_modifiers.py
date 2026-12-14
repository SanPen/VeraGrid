# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from __future__ import annotations

from typing import Dict, List, Set, Tuple, TYPE_CHECKING
from VeraGridEngine.basic_structures import IntVec, Logger
from VeraGridEngine.DataStructures.investments_modifiers import (
    GroupActiveModifiers,
    InvestmentsModifiers,
    build_group_modifiers,
)
from VeraGridEngine.Devices.Aggregation.investment import Investment

if TYPE_CHECKING:
    from VeraGridEngine.DataStructures.numerical_circuit import NumericalCircuit


_GROUP_BUS: int = 0
_GROUP_PASSIVE_BRANCH: int = 1
_GROUP_GENERATOR: int = 2
_GROUP_BATTERY: int = 3
_GROUP_LOAD: int = 4
_GROUP_SHUNT: int = 5
_GROUP_HVDC: int = 6
_GROUP_CONVERTER: int = 7
_NUM_GROUPS: int = 8


def _index_idtag_array(
    idtag_map: Dict[str, Tuple[int, int]],
    group_id: int,
    idtags: object,
) -> None:
    """
    Register device idtag -> (group_id, index) mappings for one DataStructure idtag array.

    :param idtag_map: Output lookup dictionary.
    :param group_id: NumericalCircuit group constant.
    :param idtags: Sequence/array of idtag strings.
    :return: None.
    """
    idx: int
    idtag: str
    for idx, idtag in enumerate(idtags):  # type: ignore[arg-type]
        idtag_map[str(idtag)] = (group_id, idx)


class InvestmentsModifierBuilder:
    """
    Pre-indexed builder that creates InvestmentsModifiers without mutating MultiCircuit.
    """

    __slots__ = (
        "_idtag_map",
        "_candidate_off_targets",
    )

    def __init__(
        self,
        nc: NumericalCircuit,
        investments_by_group: Dict[int, List[Investment]],
        logger: Logger | None = None,
    ) -> None:
        """
        Index all NumericalCircuit device idtags and record candidate-off targets once.

        :param nc: Baseline compiled NumericalCircuit for the grid.
        :param investments_by_group: Investments grouped by decision-variable index.
        :param logger: Optional logger for missing investment device warnings.
        :return: None.
        """
        self._idtag_map: Dict[str, Tuple[int, int]] = dict()
        _index_idtag_array(self._idtag_map, _GROUP_BUS, nc.bus_data.idtag)
        _index_idtag_array(self._idtag_map, _GROUP_PASSIVE_BRANCH, nc.passive_branch_data.idtag)
        _index_idtag_array(self._idtag_map, _GROUP_GENERATOR, nc.generator_data.idtag)
        _index_idtag_array(self._idtag_map, _GROUP_BATTERY, nc.battery_data.idtag)
        _index_idtag_array(self._idtag_map, _GROUP_LOAD, nc.load_data.idtag)
        _index_idtag_array(self._idtag_map, _GROUP_SHUNT, nc.shunt_data.idtag)
        _index_idtag_array(self._idtag_map, _GROUP_HVDC, nc.hvdc_data.idtag)
        _index_idtag_array(self._idtag_map, _GROUP_CONVERTER, nc.converter_data.idtag)

        self._candidate_off_targets: List[Tuple[int, int]] = list()
        processed_devices: Set[str] = set()
        group_index: int
        investments: List[Investment]
        for group_index, investments in investments_by_group.items():
            inv: Investment
            for inv in investments:
                if inv.status:
                    if inv.device_idtag not in processed_devices:
                        target: Tuple[int, int] | None = self._idtag_map.get(inv.device_idtag, None)
                        if target is None:
                            if logger is not None:
                                logger.add_warning(
                                    "Investment device not found",
                                    device=inv.device_idtag,
                                )
                            else:
                                pass
                        else:
                            self._candidate_off_targets.append(target)
                            processed_devices.add(inv.device_idtag)
                    else:
                        pass
                else:
                    pass

    def _pack_buckets(self, buckets: List[List[Tuple[int, int, bool]]]) -> InvestmentsModifiers:
        """
        Pack per-group override lists into an InvestmentsModifiers object.

        :param buckets: List of 8 per-group override lists.
        :return: InvestmentsModifiers instance.
        """
        return InvestmentsModifiers(
            bus=build_group_modifiers(buckets[_GROUP_BUS]),
            passive_branch=build_group_modifiers(buckets[_GROUP_PASSIVE_BRANCH]),
            generator=build_group_modifiers(buckets[_GROUP_GENERATOR]),
            battery=build_group_modifiers(buckets[_GROUP_BATTERY]),
            load=build_group_modifiers(buckets[_GROUP_LOAD]),
            shunt=build_group_modifiers(buckets[_GROUP_SHUNT]),
            hvdc=build_group_modifiers(buckets[_GROUP_HVDC]),
            converter=build_group_modifiers(buckets[_GROUP_CONVERTER]),
        )

    def build_from_investments_list(self, inv_list: List[Investment]) -> InvestmentsModifiers:
        """
        Build snapshot InvestmentsModifiers for a flat list of active investments.

        :param inv_list: Selected investments for the current candidate.
        :return: InvestmentsModifiers instance.
        """
        buckets: List[List[Tuple[int, int, bool]]] = [list() for _ in range(_NUM_GROUPS)]
        inv: Investment
        for inv in inv_list:
            target: Tuple[int, int] | None = self._idtag_map.get(inv.device_idtag, None)
            if target is not None:
                buckets[target[0]].append((target[1], 0, bool(inv.status)))
            else:
                pass
        return self._pack_buckets(buckets)

    def build_by_year(
        self,
        investments_by_group: Dict[int, List[Investment]],
        x: IntVec,
        years_starts_indices: IntVec,
    ) -> InvestmentsModifiers:
        """
        Build time-series InvestmentsModifiers using year-based entry decisions.

        Candidate devices with ``investment.status == True`` start disabled at ``t = 0``
        and transition according to ``x`` at ``years_starts_indices[entry_year - 1]``.

        :param investments_by_group: Investments grouped by decision-variable index.
        :param x: Decision vector where 0 means not invested and 1..N is the entry year.
        :param years_starts_indices: First time-step index of each year.
        :return: InvestmentsModifiers instance.
        """
        buckets: List[List[Tuple[int, int, bool]]] = [list() for _ in range(_NUM_GROUPS)]

        target: Tuple[int, int]
        for target in self._candidate_off_targets:
            buckets[target[0]].append((target[1], 0, False))

        group_index: int
        for group_index, entry_year_value in enumerate(x):
            if entry_year_value > 0:
                start_index: int = int(years_starts_indices[int(entry_year_value) - 1])
                inv: Investment
                for inv in investments_by_group[group_index]:
                    mapped: Tuple[int, int] | None = self._idtag_map.get(inv.device_idtag, None)
                    if mapped is not None:
                        buckets[mapped[0]].append((mapped[1], start_index, bool(inv.status)))
                    else:
                        pass
            else:
                pass

        return self._pack_buckets(buckets)
