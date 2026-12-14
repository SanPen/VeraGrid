# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComFmuexport(DGSElement):
    """PowerFactory ComFmuexport command."""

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
        'paramSampNameTime',
        'paramSampNameFreq',
        'iSchemeStatus',
        'exportscr',
        'printComp',
        'exportMod',
        'sampleType',
        'fmuVersion',
        'hideModelLogic',
        'order',
        'paramSampDefTime',
        'paramSampValTime',
        'paramSampDefFreq',
        'paramSampValFreq',
        'gnrl_modif',
        'path',
        'root_id',
        'typMdl',
        'raw_pfd_payload',
    )
    element_type = 'ComFmuexport'
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsExactOptionalProperty('loc_name', 'a:2048', "Stored command field", py_name='loc_name', optional=True),
        DgsExactOptionalProperty('chr_name', 'a:2048', "Stored command field", py_name='chr_name', optional=True),
        DgsExactOptionalProperty('for_name', 'a:2048', "Stored command field", py_name='for_name', optional=True),
        DgsExactOptionalProperty('dat_src', 'a:2048', "Stored command field", py_name='dat_src', optional=True),
        DgsExactOptionalProperty('gnrl_modby', 'a:2048', "Stored command field", py_name='gnrl_modby', optional=True),
        DgsExactOptionalProperty('addoptions', 'a:2048', "Stored command field", py_name='addoptions', optional=True),
        DgsExactOptionalProperty('paramSampNameTime', 'a:2048', "Stored command field", py_name='paramSampNameTime', optional=True),
        DgsExactOptionalProperty('paramSampNameFreq', 'a:2048', "Stored command field", py_name='paramSampNameFreq', optional=True),
        DgsExactOptionalProperty('iSchemeStatus', 'i', "Stored command field", py_name='iSchemeStatus', optional=True),
        DgsExactOptionalProperty('exportscr', 'i', "Stored command field", py_name='exportscr', optional=True),
        DgsExactOptionalProperty('printComp', 'i', "Stored command field", py_name='printComp', optional=True),
        DgsExactOptionalProperty('exportMod', 'i', "Stored command field", py_name='exportMod', optional=True),
        DgsExactOptionalProperty('sampleType', 'i', "Stored command field", py_name='sampleType', optional=True),
        DgsExactOptionalProperty('fmuVersion', 'i', "Stored command field", py_name='fmuVersion', optional=True),
        DgsExactOptionalProperty('hideModelLogic', 'i', "Stored command field", py_name='hideModelLogic', optional=True),
        DgsExactOptionalProperty('order', 'r', "Stored command field", py_name='order', optional=True),
        DgsExactOptionalProperty('paramSampDefTime', 'r', "Stored command field", py_name='paramSampDefTime', optional=True),
        DgsExactOptionalProperty('paramSampValTime', 'r', "Stored command field", py_name='paramSampValTime', optional=True),
        DgsExactOptionalProperty('paramSampDefFreq', 'r', "Stored command field", py_name='paramSampDefFreq', optional=True),
        DgsExactOptionalProperty('paramSampValFreq', 'r', "Stored command field", py_name='paramSampValFreq', optional=True),
        DgsExactOptionalProperty('gnrl_modif', 'i', "Stored command field", py_name='gnrl_modif', optional=True),
        DgsExactOptionalProperty('path', 'a:2048', "Stored command field", py_name='path', optional=True),
        DgsProperty('root_id', "p", "Stored command reference", py_name='root_id', optional=True),
        DgsProperty('typMdl', "p", "Stored command reference", py_name='typMdl', optional=True),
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
        self.paramSampNameTime: str | None = None
        self.paramSampNameFreq: str | None = None
        self.iSchemeStatus: int | None = None
        self.exportscr: int | None = None
        self.printComp: int | None = None
        self.exportMod: int | None = None
        self.sampleType: int | None = None
        self.fmuVersion: int | None = None
        self.hideModelLogic: int | None = None
        self.order: float | None = None
        self.paramSampDefTime: float | None = None
        self.paramSampValTime: float | None = None
        self.paramSampDefFreq: float | None = None
        self.paramSampValFreq: float | None = None
        self.gnrl_modif: int | None = None
        self.path: str | None = None
        self.root_id: str | None = None
        self.typMdl: str | None = None
        self.raw_pfd_payload: bytes | None = None
