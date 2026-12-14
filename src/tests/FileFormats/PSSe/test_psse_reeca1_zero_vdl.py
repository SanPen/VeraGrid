# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Preserve ambiguous zero VDL records without inventing simulator policy."""
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import named_parameter
from VeraGridEngine.IO.raw.psse_circuit import PsseCircuit
from VeraGridEngine.IO.raw.psse_conversion_report import PsseConversionStatus
from VeraGridEngine.IO.raw.raw_to_veragrid import psse_to_veragrid
from tests.FileFormats.PSSe.test_psse_auxiliary_conversion import make_raw_case


def test_activs_zero_vdl_does_not_invent_limit_override() -> None:
    """The ACTIVS-style record remains inspectable and the assembly stays inactive.

    :return: None.
    """
    case: PsseCircuit = make_raw_case()
    case.REV = 33
    source: str = (
        "1 'REGCA1' '01' 1 .02 10 .9 .5 1.22 1.2 .8 .4 -1.3 .02 .7 0 0 .8 /\n"
        "1 'REECA1' '01' 0 0 0 0 0 0 .85 1.15 .033333 0 0 5 1.1 -1.1 0 0 0 .5 "
        '0 .436 -.436 1.1 .9 0 .1 18 5 0 .033333 99 -99 1 0 1.3 '
        '0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 /'
    )
    document = parse_dyr(source, version=33)
    assert case.add_auxiliary(document)
    grid = psse_to_veragrid(case, logger=Logger())
    assert grid.generators[0].rms_template is None
    assert any(entry.status is PsseConversionStatus.UNRESOLVED and 'VDL' in entry.message
               for entry in case.conversion_report.entries)
    for prefix in ('VQ', 'IQ', 'VP', 'IP'):
        for index in range(1, 5):
            assert named_parameter(document.records[1], prefix + str(index)) == 0.
