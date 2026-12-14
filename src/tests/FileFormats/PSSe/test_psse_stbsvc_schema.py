# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""STBSVC source-record parsing checks."""

from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord


def test_stbsvc_preserves_remote_reference_and_parameters() -> None:
    """Keep the selected remote branch identity and all controller constants.

    :return: None.
    """
    source: str = "38 'STBSVC' '1' 2 1 101 102 '01' 103 1 .1 .2 .3 .4 .5 2 .6 3 .7 .8 .9 /"
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    assert record.status is RecordStatus.VALID
    assert record.icons == (2, 1, 101, 102, '01', 103)
    assert tuple(parameter.name for parameter in record.parameters) == (
        'KS1', 'TS7', 'TS8', 'TS9', 'TS13', 'TS14', 'KS3', 'VSCS', 'KS2', 'TS10', 'TS11', 'TS12')
    assert tuple(parameter.value for parameter in record.parameters) == (1., .1, .2, .3, .4, .5, 2., .6, 3., .7, .8, .9)


def test_stbsvc_rejects_truncated_record() -> None:
    """Reject an incomplete controller rather than dropping its final constant.

    :return: None.
    """
    source: str = "38 'STBSVC' '1' 2 1 101 102 '01' 103 1 .1 .2 .3 .4 .5 2 .6 3 .7 .8 /"
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    assert record.status is RecordStatus.INVALID
