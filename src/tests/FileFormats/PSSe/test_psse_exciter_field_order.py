# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check exciter parameter positions against independent model examples."""

import pytest

from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.versioned.base.auxiliary import RecordStatus
from VeraGridEngine.IO.raw.versioned.base.dyr import DyrRecord


@pytest.mark.parametrize(('source', 'expected'), (
    ("1 'ESAC1A' 1 .04 2 10 400 .02 9 -5.34 .8 .03 1 .2 .48 1 5.25 .03 7 .1 3 -3 /",
     {'TB': 2., 'TC': 10., 'KA': 400., 'VAMAX': 9., 'KC': .2,
      'E1': 5.25, 'SE1': .03, 'E2': 7., 'SE2': .1}),
    ("1 'ESST1A' 1 1 1 .1 .3 -.3 2 10 .08 .083 300 .1 7 -7 5.2 -5.2 .38 1 1 1 0 /",
     {'TC': 2., 'TB': 10., 'TC1': .08, 'TB1': .083, 'KA': 300.,
      'VAMAX': 7., 'KC': .38, 'KF': 1., 'KLR': 1., 'ILR': 0.}),
))
def test_version33_exciter_field_attribution(source: str, expected: dict[str, float]) -> None:
    """Check positions against the corresponding OpenIPSL test configurations.

    :param source: Direct exciter record with source example parameters.
    :param expected: Parameter names and their expected values.
    :return: None.
    """
    record: DyrRecord = parse_dyr(source, version=33).records[0]
    actual: dict[str, float] = {parameter.name: parameter.value for parameter in record.parameters}
    assert record.status is RecordStatus.VALID
    for name, value in expected.items():
        assert actual[name] == value
