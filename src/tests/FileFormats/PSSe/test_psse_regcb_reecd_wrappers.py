# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Check independently documented voltage-source renewable wrapper layouts."""
import pytest
from VeraGridEngine.IO.raw.dyr_parser import parse_dyr
from VeraGridEngine.IO.raw.dyr_to_veragrid import dynamic_record_name, dynamic_binding


@pytest.mark.parametrize('version', (34, 35))
@pytest.mark.parametrize('name,allocation,icons,parameters', (
    ('REGCBU1', '101 1 2 7 5 8', ('RATEFLAG', 'PQPRIORITY'),
     ('TG', 'TFLTR', 'IQRMAX', 'IQRMIN', 'RRPWR', 'TE', 'IMAX')),
    ('REECDU1', '102 0 6 77 7 20', ('PFFLAG', 'VFLAG', 'QFLAG', 'PFLAG', 'PQFLAG', 'VCMPFLAG'),
     ('VDIP', 'VUP', 'TRV', 'DBD1', 'DBD2', 'KQV', 'IQH1', 'IQL1', 'VREF0',
      'IQFRZ', 'THLD', 'THLD2', 'TP', 'QMAX', 'QMIN', 'VMAX', 'VMIN', 'KQP',
      'KQI', 'KVP', 'KVI', 'VBIAS', 'TIQ', 'DPMAX', 'DPMIN', 'PMAX', 'PMIN', 'IMAX', 'TPORD',
      'VQ1', 'IQ1', 'VQ2', 'IQ2', 'VQ3', 'IQ3', 'VQ4', 'IQ4', 'VQ5', 'IQ5',
      'VQ6', 'IQ6', 'VQ7', 'IQ7', 'VQ8', 'IQ8', 'VQ9', 'IQ9', 'VQ10', 'IQ10',
      'VP1', 'IP1', 'VP2', 'IP2', 'VP3', 'IP3', 'VP4', 'IP4', 'VP5', 'IP5',
      'VP6', 'IP6', 'VP7', 'IP7', 'VP8', 'IP8', 'VP9', 'IP9', 'VP10', 'IP10',
      'RC', 'XC', 'TR1', 'KC', 'KE', 'VBLKL', 'VBLKH', 'TBLK')),
))
def test_ordered_user_records(version: int, name: str, allocation: str, icons: tuple[str, ...],
                              parameters: tuple[str, ...]) -> None:
    """All source positions survive parsing; parsing does not imply runtime support.

    :param version: DYR profile.
    :param name: Model name.
    :param allocation: Source allocation header.
    :param icons: Ordered selector names.
    :param parameters: Ordered constant names.
    :return: None.
    """
    icon_values: str = ' '.join(str(i) for i in range(len(icons)))
    constants: str = ' '.join(str(i) for i in range(1, len(parameters) + 1))
    text: str = "1 'USRMDL' '01' '" + name + "' " + allocation + ' ' + icon_values + ' ' + constants + ' /'
    record = parse_dyr(text, version=version).records[0]
    assert record.user_schema is not None
    assert record.user_schema.layout.icon_names == icons
    assert tuple(item.name for item in record.parameters) == parameters
    assert record.constants == tuple(float(i) for i in range(1, len(parameters) + 1))
    assert dynamic_record_name(record) == name
    assert dynamic_binding(name) is None
    assert parse_dyr(text, version=33).records[0].user_schema is None
    assert parse_dyr(text, version=36).records[0].user_schema is None
    wrong: str = allocation.replace(' 5 8', ' 6 8') if name == 'REGCBU1' else allocation.replace(' 7 20', ' 8 20')
    assert parse_dyr(text.replace(allocation, wrong), version=version).records[0].user_schema is None
