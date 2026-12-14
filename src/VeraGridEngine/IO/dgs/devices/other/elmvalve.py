# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmValve(DGSElement):
    """Retain the physical state needed to recognize an open DC IGBT."""

    __slots__ = ('ID', 'OP', 'loc_name', 'for_name', 'fold_id', 'outserv',
                 'swtch', 'iblock', 'igate', 'iopt_apdiode', 'iopt_snubber',
                 'Ron', 'Uf', 'Goff', 'Cp', 'Gp', 'inom', 'iblock_apd', 'Ron_apd', 'Goff_apd',
                 'Uf_apd', 'dat_src', 'commissionDate', 'gnrl_modif', 'appr_modif', 'chr_name', 'gnrl_modby',
                 'sernum', 'manuf', 'appr_modby', 'iSchemeStatus', 'iZoneBus', 'iAreaBus', 'constr',
                 'appr_status', 'GPSlat', 'GPSlon', 'desc', 'root_id', 'bus1', 'bus2', 'doc_id', 'pOwner', 'pOperator',
                 'raw_pfd_payload')
    element_type = 'ElmValve'
    properties_list = [
        DgsProperty('FID', 'a:40', 'Unique identifier', py_name='ID'),
        DgsExactOptionalProperty('chr_name', 'a:80', 'Stored characteristic name', py_name='chr_name', optional=True),
        DgsExactOptionalProperty('gnrl_modby', 'a:80', 'Stored modifying user', py_name='gnrl_modby', optional=True),
        DgsExactOptionalProperty('sernum', 'a:80', 'Stored serial number', py_name='sernum', optional=True),
        DgsExactOptionalProperty('manuf', 'a:80', 'Stored manufacturer', py_name='manuf', optional=True),
        DgsExactOptionalProperty('appr_modby', 'a:80', 'Stored approving user', py_name='appr_modby', optional=True),
        DgsExactOptionalProperty('iSchemeStatus', 'i', 'Stored scheme status', py_name='iSchemeStatus', optional=True),
        DgsExactOptionalProperty('iZoneBus', 'i', 'Stored zone option', py_name='iZoneBus', optional=True),
        DgsExactOptionalProperty('iAreaBus', 'i', 'Stored area option', py_name='iAreaBus', optional=True),
        DgsExactOptionalProperty('constr', 'i', 'Stored construction state', py_name='constr', optional=True),
        DgsExactOptionalProperty('appr_status', 'i', 'Stored approval status', py_name='appr_status', optional=True),
        DgsExactOptionalProperty('GPSlat', 'r', 'Stored latitude', py_name='GPSlat', optional=True),
        DgsExactOptionalProperty('GPSlon', 'r', 'Stored longitude', py_name='GPSlon', optional=True),
        DgsExactOptionalProperty('desc', 'a:2048', 'Stored description', py_name='desc', optional=True),
        DgsProperty('root_id', 'p', 'Source root', py_name='root_id', optional=True),
        DgsProperty('bus1', 'p', 'First terminal cubicle', py_name='bus1', optional=True),
        DgsProperty('bus2', 'p', 'Second terminal cubicle', py_name='bus2', optional=True),
        DgsProperty('doc_id', 'p', 'Documentation', py_name='doc_id', optional=True),
        DgsProperty('pOwner', 'p', 'Owner', py_name='pOwner', optional=True),
        DgsProperty('pOperator', 'p', 'Operator', py_name='pOperator', optional=True),
        DgsProperty('OP', 'a:1', 'Operation', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name', py_name='loc_name'),
        DgsProperty('for_name', 'a:100', 'Foreign key', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'Parent folder', py_name='fold_id'),
        DgsProperty('outserv', 'i', 'Out of service', py_name='outserv'),
        DgsProperty('swtch', 'i', 'Native valve topology', py_name='swtch', optional=True),
        DgsProperty('iblock', 'i', 'Initial blocked state', py_name='iblock', optional=True),
        DgsProperty('igate', 'i', 'Initial gate signal', py_name='igate', optional=True),
        DgsProperty('iopt_apdiode', 'i', 'Antiparallel diode enabled', py_name='iopt_apdiode', optional=True),
        DgsProperty('iopt_snubber', 'i', 'Snubber enabled', py_name='iopt_snubber', optional=True),
        DgsProperty('Ron', 'r', 'On resistance in Ohm', py_name='Ron', optional=True),
        DgsProperty('Uf', 'r', 'Forward voltage in V', py_name='Uf', optional=True),
        DgsProperty('Goff', 'r', 'Off conductance in S', py_name='Goff', optional=True),
        DgsProperty('Cp', 'r', 'Snubber capacitance in uF', py_name='Cp', optional=True),
        DgsProperty('Gp', 'r', 'Snubber conductance in S', py_name='Gp', optional=True),
        DgsProperty('inom', 'r', 'Rated current in A', py_name='inom', optional=True),
        DgsExactOptionalProperty('iblock_apd', 'i', 'Stored antiparallel diode blocked state', py_name='iblock_apd', optional=True),
        DgsExactOptionalProperty('Ron_apd', 'r', 'Stored antiparallel diode on resistance', py_name='Ron_apd', optional=True),
        DgsExactOptionalProperty('Goff_apd', 'r', 'Stored antiparallel diode off conductance', py_name='Goff_apd', optional=True),
        DgsExactOptionalProperty('Uf_apd', 'r', 'Stored antiparallel diode forward voltage', py_name='Uf_apd', optional=True),
        DgsExactOptionalProperty('dat_src', 'a:6', 'Stored data source', py_name='dat_src', optional=True),
        DgsExactOptionalProperty('commissionDate', 'a:80', 'Stored commissioning date', py_name='commissionDate', optional=True),
        DgsExactOptionalProperty('gnrl_modif', 'i', 'Stored modification timestamp', py_name='gnrl_modif', optional=True),
        DgsExactOptionalProperty('appr_modif', 'i', 'Stored approval timestamp', py_name='appr_modif', optional=True),
    ]

    def __init__(self) -> None:
        """Initialize an unclassified valve without assuming its state.

        :return: None.
        """
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.for_name: str = ''
        self.fold_id: str = ''
        self.outserv: int = 0
        self.swtch: int | None = None
        self.iblock: int | None = None
        self.igate: int | None = None
        self.iopt_apdiode: int | None = None
        self.iopt_snubber: int | None = None
        self.Ron: float | None = None
        self.Uf: float | None = None
        self.Goff: float | None = None
        self.Cp: float | None = None
        self.Gp: float | None = None
        self.inom: float | None = None
        self.iblock_apd: int | None = None
        self.Ron_apd: float | None = None
        self.Goff_apd: float | None = None
        self.Uf_apd: float | None = None
        self.dat_src: str | None = None
        self.commissionDate: str | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.chr_name: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.desc: str | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.bus2: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.raw_pfd_payload: bytes | None = None
