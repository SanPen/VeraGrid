# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmBattery(DGSElement):
    """Native DC battery voltage source with physical internal R/L."""

    __slots__ = ('ID', 'OP', 'loc_name', 'for_name', 'fold_id', 'outserv',
                 'Unom', 'uset', 'Ri', 'Li')
    element_type = 'ElmBattery'
    properties_list = [
        DgsProperty('FID', 'a:40', 'Unique identifier', py_name='ID'),
        DgsProperty('OP', 'a:1', 'Operation', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'Foreign key', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'Parent folder', py_name='fold_id'),
        DgsProperty('outserv', 'i', 'Out of service', py_name='outserv'),
        DgsProperty('Unom', 'r', 'Nominal voltage in kV', py_name='Unom', optional=True),
        DgsProperty('uset', 'r', 'Configured voltage setpoint in pu', py_name='uset', optional=True),
        DgsProperty('Ri', 'r', 'Internal resistance in ohms', py_name='Ri', optional=True),
        DgsProperty('Li', 'r', 'Internal inductance in mH', py_name='Li', optional=True),
    ]

    def __init__(self) -> None:
        """Preserve absent physical fields rather than inventing source data.

        :return: None.
        """
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.for_name: str = ''
        self.fold_id: str = ''
        self.outserv: int = 0
        self.Unom: float | None = None
        self.uset: float | None = None
        self.Ri: float | None = None
        self.Li: float | None = None
