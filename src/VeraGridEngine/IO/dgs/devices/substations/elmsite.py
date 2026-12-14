# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmSite(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "for_name",
        "fold_id",
        "sType",
        "GPSlat",
        "GPSlon",
        "pDiagram",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "iSchemeStatus",
        "appr_status",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "pZone",
        "pArea",
        "pMeteo",
    )
    element_type = 'ElmSite'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('for_name', 'a:50', 'DGS field for_name (a:50)', py_name='for_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('sType', 'a:80', 'DGS field sType (a:80)', py_name='sType'),
        DgsProperty('GPSlat', 'r', 'DGS field GPSlat (r)', py_name='GPSlat'),
        DgsProperty('GPSlon', 'r', 'DGS field GPSlon (r)', py_name='GPSlon'),
        DgsProperty('pDiagram', 'p', 'Preferred static diagram in IntGrfnet', py_name='pDiagram'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmSite field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmSite field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmSite field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmSite field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmSite field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmSite field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmSite field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmSite field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmSite reference root_id", py_name="root_id", optional=True),
        DgsProperty("pZone", "p", "Stored ElmSite reference pZone", py_name="pZone", optional=True),
        DgsProperty("pArea", "p", "Stored ElmSite reference pArea", py_name="pArea", optional=True),
        DgsProperty("pMeteo", "p", "Stored ElmSite reference pMeteo", py_name="pMeteo", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""
        self.sType: str = ""
        self.GPSlat: float = 0.0
        self.GPSlon: float = 0.0
        self.pDiagram: str = ""
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.pZone: str | None = None
        self.pArea: str | None = None
        self.pMeteo: str | None = None
