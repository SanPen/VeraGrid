# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComCimexp(DGSElement):
    """PowerFactory ComCimexp command."""

    pfd_reference_names = ()
    __slots__ = (
        'ID',
        'fold_id',
        'loc_name',
        'chr_name',
        'for_name',
        'dat_src',
        'gnrl_modby',
        'addoptions',
        'aProfile',
        'iSchemeStatus',
        'iopt_reduce',
        'iopt_mot',
        'iopt_svstogen',
        'order',
        'gnrl_modif',
        'selectedGrids',
        'fileName',
        'root_id',
        'raw_pfd_payload',
    )
    element_type = 'ComCimexp'
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsExactOptionalProperty('loc_name', 'a:2048', "Stored command field", py_name='loc_name', optional=True),
        DgsExactOptionalProperty('chr_name', 'a:2048', "Stored command field", py_name='chr_name', optional=True),
        DgsExactOptionalProperty('for_name', 'a:2048', "Stored command field", py_name='for_name', optional=True),
        DgsExactOptionalProperty('dat_src', 'a:2048', "Stored command field", py_name='dat_src', optional=True),
        DgsExactOptionalProperty('gnrl_modby', 'a:2048', "Stored command field", py_name='gnrl_modby', optional=True),
        DgsExactOptionalProperty('addoptions', 'a:2048', "Stored command field", py_name='addoptions', optional=True),
        DgsExactOptionalProperty('aProfile', 'a:2048', "Stored command field", py_name='aProfile', optional=True),
        DgsExactOptionalProperty('iSchemeStatus', 'i', "Stored command field", py_name='iSchemeStatus', optional=True),
        DgsExactOptionalProperty('iopt_reduce', 'i', "Stored command field", py_name='iopt_reduce', optional=True),
        DgsExactOptionalProperty('iopt_mot', 'i', "Stored command field", py_name='iopt_mot', optional=True),
        DgsExactOptionalProperty('iopt_svstogen', 'i', "Stored command field", py_name='iopt_svstogen', optional=True),
        DgsExactOptionalProperty('order', 'r', "Stored command field", py_name='order', optional=True),
        DgsExactOptionalProperty('gnrl_modif', 'i', "Stored command field", py_name='gnrl_modif', optional=True),
        DgsExactOptionalProperty('selectedGrids', 'a:2048', "Stored command field", py_name='selectedGrids', optional=True),
        DgsExactOptionalProperty('fileName', 'a:2048', "Stored command field", py_name='fileName', optional=True),
        DgsProperty('root_id', "p", "Stored command reference", py_name='root_id', optional=True),
    ]

    def __init__(self) -> None:
        """Initialize command fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.addoptions: str | None = None
        self.aProfile: str | None = None
        self.iSchemeStatus: int | None = None
        self.iopt_reduce: int | None = None
        self.iopt_mot: int | None = None
        self.iopt_svstogen: int | None = None
        self.order: float | None = None
        self.gnrl_modif: int | None = None
        self.selectedGrids: str | None = None
        self.fileName: str | None = None
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
