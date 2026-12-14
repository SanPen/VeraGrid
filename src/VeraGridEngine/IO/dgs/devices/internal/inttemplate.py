# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class IntTemplate(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "shortDesc",
        "iSchemeStatus",
        "share",
        "docuQDS",
        "docuRMSbal",
        "docuRMSunbal",
        "docuEMT",
        "docuEMTdet",
        "gnrl_modif",
        "desc",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
    )
    element_type = 'IntTemplate'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the internal template', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the internal template', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the internal template object', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Folder containing the internal template object', py_name='fold_id'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntTemplate field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntTemplate field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntTemplate field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntTemplate field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("shortDesc", "a:120", "Stored IntTemplate field shortDesc", py_name="shortDesc", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntTemplate field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("share", "i", "Stored IntTemplate field share", py_name="share", optional=True),
        DgsExactOptionalProperty("docuQDS", "i", "Stored IntTemplate field docuQDS", py_name="docuQDS", optional=True),
        DgsExactOptionalProperty("docuRMSbal", "i", "Stored IntTemplate field docuRMSbal", py_name="docuRMSbal", optional=True),
        DgsExactOptionalProperty("docuRMSunbal", "i", "Stored IntTemplate field docuRMSunbal", py_name="docuRMSunbal", optional=True),
        DgsExactOptionalProperty("docuEMT", "i", "Stored IntTemplate field docuEMT", py_name="docuEMT", optional=True),
        DgsExactOptionalProperty("docuEMTdet", "i", "Stored IntTemplate field docuEMTdet", py_name="docuEMTdet", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntTemplate field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored IntTemplate desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("typemetadata_version", "a:2048", "Stored IntTemplate typemetadata_version", py_name="typemetadata_version", optional=True),
        DgsExactOptionalProperty("typemetadata_key", "a:2048", "Stored IntTemplate typemetadata_key", py_name="typemetadata_key", optional=True),
        DgsExactOptionalProperty("typemetadata_changeLog", "a:2048", "Stored IntTemplate typemetadata_changeLog", py_name="typemetadata_changeLog", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.shortDesc: str | None = None
        self.iSchemeStatus: int | None = None
        self.share: int | None = None
        self.docuQDS: int | None = None
        self.docuRMSbal: int | None = None
        self.docuRMSunbal: int | None = None
        self.docuEMT: int | None = None
        self.docuEMTdet: int | None = None
        self.gnrl_modif: int | None = None
        self.desc: str | None = None
        self.typemetadata_version: str | None = None
        self.typemetadata_key: str | None = None
        self.typemetadata_changeLog: str | None = None
