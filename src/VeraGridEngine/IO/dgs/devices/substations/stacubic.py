# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class StaCubic(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "chr_name",
        "obj_bus",
        "obj_id",
        "for_name",
        "it2p1",
        "it2p2",
        "it2p3",
        "cPhInfo",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "iNode",
        "iType",
        "iStopFeed",
        "gnrl_modif",
        "root_id",
    )
    element_type = 'StaCubic'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('obj_bus', 'i', 'Bus Terminal Index within the Connected Device', py_name='obj_bus'),
        DgsProperty('obj_id', 'p', 'Connected PowerFactory Object', py_name='obj_id'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('it2p1', 'i', 'Phase-to-Phase Connection Flag 1', py_name='it2p1'),
        DgsProperty('it2p2', 'i', 'Phase-to-Phase Connection Flag 2', py_name='it2p2'),
        DgsProperty('it2p3', 'i', 'Phase-to-Phase Connection Flag 3', py_name='it2p3'),
        DgsProperty('cPhInfo', 'a', 'Connected phases information', py_name='cPhInfo'),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored StaCubic field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored StaCubic field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored StaCubic field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iNode", "i", "Stored StaCubic field iNode", py_name="iNode", optional=True),
        DgsExactOptionalProperty("iType", "i", "Stored StaCubic field iType", py_name="iType", optional=True),
        DgsExactOptionalProperty("iStopFeed", "i", "Stored StaCubic field iStopFeed", py_name="iStopFeed", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored StaCubic field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("root_id", "p", "Stored StaCubic reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.obj_bus: int = 0
        self.obj_id: str = ""
        self.for_name: str = ""
        self.it2p1: int = 0
        self.it2p2: int = 0
        self.it2p3: int = 0
        self.cPhInfo: str = ""
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iNode: int | None = None
        self.iType: int | None = None
        self.iStopFeed: int | None = None
        self.gnrl_modif: int | None = None
        self.root_id: str | None = None
