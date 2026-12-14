# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmSubstat(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "Unom",
        "pRA",
        "for_name",
        "sShort",
        "sType",
        "GPSlat",
        "GPSlon",
        "cpArea",
        "cpZone",
        "pZone",
        "pArea",
        "pDiagram",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "Electrodes",
        "iSchemeStatus",
        "appr_status",
        "icolor",
        "constr",
        "iBoxed",
        "DcBoxType",
        "Hmax",
        "AccessTime",
        "LocAccTime",
        "CondGap",
        "Xfactor",
        "WorkDist",
        "BoxWidth",
        "BoxHeight",
        "BoxDepth",
        "arcLength",
        "nFactor",
        "gnrl_modif",
        "appr_modif",
        "pSwSc",
        "pMeteo",
        "pOwner",
        "pOperator",
        "stoLoad",
        "root_id",
        "desc",
        "cimRdfId",
    )
    element_type = 'ElmSubstat'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'Operation flag', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'DGS field loc_name (a)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('Unom', 'r', 'DGS field Unom (r)', py_name='Unom'),
        DgsProperty('pRA', 'p', 'DGS field pRA (p)', py_name='pRA'),
        DgsProperty('for_name', 'a:50', 'DGS field for_name (a:50)', py_name='for_name'),
        DgsProperty('sShort', 'a:24', 'DGS field sShort (a:6)', py_name='sShort'),
        DgsProperty('sType', 'a:160', 'DGS field sType (a:80)', py_name='sType'),
        DgsProperty('GPSlat', 'r', 'Latitude / Northing in deg', py_name='GPSlat'),
        DgsProperty('GPSlon', 'r', 'Longitude / Easting in deg', py_name='GPSlon'),
        DgsProperty('cpArea', 'p', 'Default Area in ElmArea', py_name='cpArea'),
        DgsProperty('cpZone', 'p', 'Default Zone in ElmZone', py_name='cpZone'),
        DgsProperty('pZone', 'p', 'Stored default zone', py_name='pZone', optional=True),
        DgsProperty('pArea', 'p', 'Stored default area', py_name='pArea', optional=True),
        DgsProperty('pDiagram', 'p', 'Preferred static diagram in IntGrfnet', py_name='pDiagram'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmSubstat field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmSubstat field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmSubstat field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmSubstat field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("Electrodes", "a:8", "Stored ElmSubstat field Electrodes", py_name="Electrodes", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmSubstat field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmSubstat field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("icolor", "i", "Stored ElmSubstat field icolor", py_name="icolor", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmSubstat field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("iBoxed", "i", "Stored ElmSubstat field iBoxed", py_name="iBoxed", optional=True),
        DgsExactOptionalProperty("DcBoxType", "i", "Stored ElmSubstat field DcBoxType", py_name="DcBoxType", optional=True),
        DgsExactOptionalProperty("Hmax", "r", "Stored ElmSubstat field Hmax", py_name="Hmax", optional=True),
        DgsExactOptionalProperty("AccessTime", "r", "Stored ElmSubstat field AccessTime", py_name="AccessTime", optional=True),
        DgsExactOptionalProperty("LocAccTime", "r", "Stored ElmSubstat field LocAccTime", py_name="LocAccTime", optional=True),
        DgsExactOptionalProperty("CondGap", "r", "Stored ElmSubstat field CondGap", py_name="CondGap", optional=True),
        DgsExactOptionalProperty("Xfactor", "r", "Stored ElmSubstat field Xfactor", py_name="Xfactor", optional=True),
        DgsExactOptionalProperty("WorkDist", "r", "Stored ElmSubstat field WorkDist", py_name="WorkDist", optional=True),
        DgsExactOptionalProperty("BoxWidth", "r", "Stored ElmSubstat field BoxWidth", py_name="BoxWidth", optional=True),
        DgsExactOptionalProperty("BoxHeight", "r", "Stored ElmSubstat field BoxHeight", py_name="BoxHeight", optional=True),
        DgsExactOptionalProperty("BoxDepth", "r", "Stored ElmSubstat field BoxDepth", py_name="BoxDepth", optional=True),
        DgsExactOptionalProperty("arcLength", "r", "Stored ElmSubstat field arcLength", py_name="arcLength", optional=True),
        DgsExactOptionalProperty("nFactor", "r", "Stored ElmSubstat field nFactor", py_name="nFactor", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmSubstat field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmSubstat field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("pSwSc", "p", "Stored ElmSubstat reference pSwSc", py_name="pSwSc", optional=True),
        DgsProperty("pMeteo", "p", "Stored ElmSubstat reference pMeteo", py_name="pMeteo", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmSubstat reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmSubstat reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("stoLoad", "p", "Stored ElmSubstat reference stoLoad", py_name="stoLoad", optional=True),
        DgsProperty("root_id", "p", "Stored ElmSubstat reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmSubstat desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmSubstat cimRdfId", py_name="cimRdfId", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.Unom: float = 0.0
        self.pRA: str = ""
        self.for_name: str = ""
        self.sShort: str = ""
        self.sType: str = ""
        self.GPSlat: float = 0.0
        self.GPSlon: float = 0.0
        self.cpArea: str = ""
        self.cpZone: str = ""
        self.pZone: str | None = None
        self.pArea: str | None = None
        self.pDiagram: str = ""
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.Electrodes: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.icolor: int | None = None
        self.constr: int | None = None
        self.iBoxed: int | None = None
        self.DcBoxType: int | None = None
        self.Hmax: float | None = None
        self.AccessTime: float | None = None
        self.LocAccTime: float | None = None
        self.CondGap: float | None = None
        self.Xfactor: float | None = None
        self.WorkDist: float | None = None
        self.BoxWidth: float | None = None
        self.BoxHeight: float | None = None
        self.BoxDepth: float | None = None
        self.arcLength: float | None = None
        self.nFactor: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.pSwSc: str | None = None
        self.pMeteo: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.stoLoad: str | None = None
        self.root_id: str | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None
