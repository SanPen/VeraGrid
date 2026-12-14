# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmDcibi(DGSElement):
    """Retain a two-terminal native DC current source without solved targets."""

    __slots__ = ('ID', 'OP', 'loc_name', 'for_name', 'fold_id', 'outserv',
                 'Inom', 'isetp', 'Gi', 'Ci', 'iBlock', 'c_pmod')
    element_type = 'ElmDcibi'
    properties_list = [
        DgsProperty('FID', 'a:40', 'Unique identifier', py_name='ID'),
        DgsProperty('OP', 'a:1', 'Operation', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'Foreign key', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'Parent folder', py_name='fold_id'),
        DgsProperty('outserv', 'i', 'Out of service', py_name='outserv'),
        DgsProperty('Inom', 'r', 'Nominal current in A', py_name='Inom', optional=True),
        DgsProperty('isetp', 'r', 'Configured current in pu', py_name='isetp', optional=True),
        DgsProperty('Gi', 'r', 'Internal conductance in S', py_name='Gi', optional=True),
        DgsProperty('Ci', 'r', 'Internal capacitance in uF', py_name='Ci', optional=True),
        DgsProperty('iBlock', 'i', 'Block if part of isolated area', py_name='iBlock', optional=True),
        DgsProperty('c_pmod', 'p', 'Optional current-input composite model', py_name='c_pmod', optional=True),
    ]

    def __init__(self) -> None:
        """Initialize empty source data, preserving absent physical values.

        :return: None.
        """
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.for_name: str = ''
        self.fold_id: str = ''
        self.outserv: int = 0
        self.Inom: float | None = None
        self.isetp: float | None = None
        self.Gi: float | None = None
        self.Ci: float | None = None
        self.iBlock: int | None = None
        self.c_pmod: str | None = None
