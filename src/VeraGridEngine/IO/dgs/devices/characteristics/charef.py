# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ChaRef(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "outserv",
        "gnrl_modif",
        "root_id",
        "typ_id",
    )
    element_type = 'ChaRef'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ChaRef field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ChaRef field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ChaRef field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ChaRef field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ChaRef field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("outserv", "i", "Stored ChaRef field outserv", py_name="outserv", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ChaRef field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ChaRef reference root_id", py_name="root_id", optional=True),
        DgsProperty("typ_id", "p", "Stored ChaRef reference typ_id", py_name="typ_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.outserv: int | None = None
        self.gnrl_modif: int | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
