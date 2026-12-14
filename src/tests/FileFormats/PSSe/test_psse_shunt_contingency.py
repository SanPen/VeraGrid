# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Import and execute fixed and switched shunt outages."""
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.Compilers.circuit_to_data import compile_numerical_circuit_at
from VeraGridEngine.DataStructures.numerical_circuit import DataStructType, NumericalCircuit
from VeraGridEngine.IO.raw.con_parser import parse_con
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from VeraGridEngine.IO.raw.versioned.v33.fixed_shunt import RawFixedShuntV33
from VeraGridEngine.IO.raw.versioned.v33.switched_shunt import RawSwitchedShuntV33
from VeraGridEngine.IO.raw.versioned.v35.switched_shunt import RawSwitchedShuntV35
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


def test_legacy_shunt_outages_affect_numerical_circuit() -> None:
    """Both outage types preserve source objects and switch their numerical entries.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    fixed: RawFixedShuntV33 = RawFixedShuntV33()
    fixed.I = 1
    fixed.ID = 'A'
    fixed.BL = 10.0
    fixed.STATUS = 1
    case.fixed_shunts.append(fixed)
    switched: RawSwitchedShuntV33 = RawSwitchedShuntV33()
    switched.I = 2
    switched.BINIT = 5.0
    switched.STAT = 1
    case.switched_shunts.append(switched)
    source: str = ("CONTINGENCY fixed\nREMOVE SHUNT 'A' FROM BUS 1\nEND\n"
                   'CONTINGENCY switched\nREMOVE SWSHUNT FROM BUS 2\nEND')
    assert case.add_auxiliary(parse_con(source, version=33))
    grid = psse_to_veragrid(case, logger=Logger())
    assert len(grid.contingencies) == 2
    numerical: NumericalCircuit = compile_numerical_circuit_at(grid)
    for contingency in grid.contingencies:
        structure, index = numerical.query_idtag(contingency.device_idtag)
        assert structure == DataStructType.SHUNTDATA
        assert numerical.shunt_data.active[index] == 1
        numerical.set_con_or_ra_status([contingency])
        assert numerical.shunt_data.active[index] == 0
        numerical.set_con_or_ra_status([contingency], revert=True)
        assert numerical.shunt_data.active[index] == 1
        assert contingency.device.active


def test_shunt_outage_group_remains_atomic_for_missing_device() -> None:
    """A missing shunt prevents every outage in the same source group.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    fixed: RawFixedShuntV33 = RawFixedShuntV33()
    fixed.I = 1
    fixed.ID = 'A'
    case.fixed_shunts.append(fixed)
    assert case.add_auxiliary(parse_con("CONTINGENCY mixed\nREMOVE SHUNT 'A' FROM BUS 1\n"
                                        "REMOVE SWSHUNT FROM BUS 2\nEND", version=33))
    grid = psse_to_veragrid(case, logger=Logger())
    assert not grid.contingencies and not grid.contingency_groups
    assert any(entry.status == PsseConversionStatus.UNSUPPORTED for entry in case.conversion_report.entries)


def test_unescaped_apostrophe_in_legacy_contingency_label() -> None:
    """An unambiguous source-export label preserves its apostrophe and outage.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    document = parse_con("CONTINGENCY 'G_O'DO'\nREMOVE MACHINE '01' FROM BUS 1\nEND", version=33)
    assert case.add_auxiliary(document)
    grid = psse_to_veragrid(case, logger=Logger())
    assert len(grid.contingencies) == 1
    assert grid.contingency_groups[0].name == "G_O'DO"
    assert document.logger.warning_count() > 0


def test_identified_switched_shunt_outage_is_not_confused_with_another() -> None:
    """Version-35 shunts at one bus retain their distinct source identifiers.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    for shunt_id in ('A', 'B'):
        switched: RawSwitchedShuntV35 = RawSwitchedShuntV35()
        switched.I = 2
        switched.ID = shunt_id
        switched.STAT = 1
        case.switched_shunts.append(switched)
    assert case.add_auxiliary(parse_con("CONTINGENCY shunt\nREMOVE SWSHUNT 'B' FROM BUS 2\nEND", version=35))
    grid = psse_to_veragrid(case, logger=Logger())
    assert len(grid.contingencies) == 1
    assert grid.contingencies[0].device is grid.controllable_shunts[1]
