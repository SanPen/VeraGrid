# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty
from VeraGridEngine.IO.dgs.devices.base.dgswildcardproperty import DgsWildcardProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class IntFolder(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "iopt_typ",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "owner",
        "filter",
        "iSchemeStatus",
        "iopt_sys",
        "gnrl_modif",
        "desc",
        "cimRdfId",
    )
    element_type = 'IntFolder'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a', 'DGS field loc_name (a)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('iopt_typ', 'i', 'DGS field iopt_typ (i)', py_name='iopt_typ'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntFolder field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntFolder field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntFolder field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntFolder field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("owner", "a:80", "Stored IntFolder field owner", py_name="owner", optional=True),
        DgsWildcardProperty("filter", "a:80", "Stored IntFolder field filter", py_name="filter", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntFolder field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iopt_sys", "i", "Stored IntFolder field iopt_sys", py_name="iopt_sys", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntFolder field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored IntFolder desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored IntFolder cimRdfId", py_name="cimRdfId", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.iopt_typ: int = 0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.owner: str | None = None
        self.filter: str | None = None
        self.iSchemeStatus: int | None = None
        self.iopt_sys: int | None = None
        self.gnrl_modif: int | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None
