# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""URST5T source-record parsing checks."""
import pytest

from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord


@pytest.mark.parametrize('version', (33, 34, 35))
def test_urst5t_preserves_all_parameters(version: int) -> None:
    """The ten controller coefficients retain their order and signed limits.

    :param version: DYR format version.
    :return: None.
    """
    source: str = "38 'URST5T' '1' .025 .063 .16 .029 .017 .04 4 -4 .58 .3 /"
    record: DyrRecord = parse_dyr(source, version=version).records[0]
    assert record.status is RecordStatus.VALID
    assert tuple(parameter.name for parameter in record.parameters) == (
        'TR', 'TC1', 'TB1', 'TC2', 'TB2', 'KR', 'VRMAX', 'VRMIN', 'T1', 'KC')
    assert tuple(parameter.value for parameter in record.parameters) == (
        .025, .063, .16, .029, .017, .04, 4., -4., .58, .3)


def test_urst5t_rejects_truncated_record() -> None:
    """An incomplete record cannot silently create an incomplete controller.

    :return: None.
    """
    record: DyrRecord = parse_dyr("38 'URST5T' '1' .025 .063 .16 .029 .017 .04 4 -4 .58 /", version=33).records[0]
    assert record.status is RecordStatus.INVALID
