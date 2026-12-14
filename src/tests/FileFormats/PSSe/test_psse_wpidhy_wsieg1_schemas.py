# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Direct-record field preservation for hydro and steam governors."""
import pytest

from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord


@pytest.mark.parametrize('version', (33, 34, 35))
def test_wpidhy_and_wsieg1_preserve_complete_fields(version: int) -> None:
    """Keep every governor constant in source order without truncation.

    :param version: DYR grammar version.
    :return: None.
    """
    source: str = (
        "1 'WPIDHY' '01' 1 -.05 2 .5 0 .025 .1 .1 -.132 1 0 2.3 1 0 2 .08 .3 .25 .75 .75 1 /\n"
        "1 'WSIEG1' '01' 30.32 .5 0 .1 .4 -.4 1.5 0 .25 .307 0 10 0 .23 .588 .2315 .2315 "
        "0 0 0 .0006 0 0 0 0 .25 .25 .5 .5 .75 .75 2 2 0 /\n"
    )
    records: tuple[DyrRecord, ...] = parse_dyr(source, version=version).records
    assert len(records) == 2
    assert all(record.status is RecordStatus.VALID for record in records)
    hydro: dict[str, float] = dict((item.name, item.value) for item in records[0].parameters)
    steam: dict[str, float] = dict((item.name, item.value) for item in records[1].parameters)
    assert len(hydro) == 21 and hydro['TB'] == .1 and hydro['TW'] == 2.3
    assert hydro['G1'] == .3 and hydro['P1'] == .25 and hydro['G2'] == .75
    assert len(steam) == 34 and steam['K1'] == .307 and steam['T6'] == .588
    assert steam['GV4'] == .75 and steam['PGV4'] == .75 and steam['IBLOCK'] == 0.


@pytest.mark.parametrize('model,values', (('WPIDHY', ' '.join('1' for _ in range(20))),
                                         ('WSIEG1', ' '.join('1' for _ in range(33)))))
def test_governors_reject_truncated_records(model: str, values: str) -> None:
    """A missing final constant must not produce a valid model assignment.

    :param model: Source governor identifier.
    :param values: Truncated constants.
    :return: None.
    """
    record: DyrRecord = parse_dyr("1 '" + model + "' '01' " + values + ' /', version=33).records[0]
    assert record.status is RecordStatus.INVALID
