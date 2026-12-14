# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFuse(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "frq",
        "irat",
        "urat",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iopt_typ",
        "manuf",
        "appr_modby",
        "iSchemeStatus",
        "itype",
        "chartype",
        "interpol",
        "useLtChar",
        "typeEmtMod",
        "optAdvPars",
        "optPreMelt",
        "appr_status",
        "Ibnom",
        "Ipnom",
        "relMelt",
        "Uarc",
        "rarc",
        "Tarc",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "pmelt",
        "doc_id",
    )
    element_type = 'TypFuse'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a', 'DGS field loc_name (a)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('frq', 'r', 'DGS field frq (r)', py_name='frq'),
        DgsProperty('irat', 'r', 'DGS field irat (r)', py_name='irat'),
        DgsProperty('urat', 'r', 'DGS field urat (r)', py_name='urat'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored TypFuse field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored TypFuse field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored TypFuse field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored TypFuse field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iopt_typ", "a:4", "Stored TypFuse field iopt_typ", py_name="iopt_typ", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored TypFuse field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored TypFuse field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored TypFuse field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("itype", "i", "Stored TypFuse field itype", py_name="itype", optional=True),
        DgsExactOptionalProperty("chartype", "i", "Stored TypFuse field chartype", py_name="chartype", optional=True),
        DgsExactOptionalProperty("interpol", "i", "Stored TypFuse field interpol", py_name="interpol", optional=True),
        DgsExactOptionalProperty("useLtChar", "i", "Stored TypFuse field useLtChar", py_name="useLtChar", optional=True),
        DgsExactOptionalProperty("typeEmtMod", "i", "Stored TypFuse field typeEmtMod", py_name="typeEmtMod", optional=True),
        DgsExactOptionalProperty("optAdvPars", "i", "Stored TypFuse field optAdvPars", py_name="optAdvPars", optional=True),
        DgsExactOptionalProperty("optPreMelt", "i", "Stored TypFuse field optPreMelt", py_name="optPreMelt", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored TypFuse field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("Ibnom", "r", "Stored TypFuse field Ibnom", py_name="Ibnom", optional=True),
        DgsExactOptionalProperty("Ipnom", "r", "Stored TypFuse field Ipnom", py_name="Ipnom", optional=True),
        DgsExactOptionalProperty("relMelt", "r", "Stored TypFuse field relMelt", py_name="relMelt", optional=True),
        DgsExactOptionalProperty("Uarc", "r", "Stored TypFuse field Uarc", py_name="Uarc", optional=True),
        DgsExactOptionalProperty("rarc", "r", "Stored TypFuse field rarc", py_name="rarc", optional=True),
        DgsExactOptionalProperty("Tarc", "r", "Stored TypFuse field Tarc", py_name="Tarc", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored TypFuse field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored TypFuse field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored TypFuse reference root_id", py_name="root_id", optional=True),
        DgsProperty("pmelt", "p", "Stored TypFuse reference pmelt", py_name="pmelt", optional=True),
        DgsProperty("doc_id", "p", "Stored TypFuse reference doc_id", py_name="doc_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.frq: float = 0.0
        self.irat: float = 0.0
        self.urat: float = 0.0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iopt_typ: str | None = None
        self.manuf: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.itype: int | None = None
        self.chartype: int | None = None
        self.interpol: int | None = None
        self.useLtChar: int | None = None
        self.typeEmtMod: int | None = None
        self.optAdvPars: int | None = None
        self.optPreMelt: int | None = None
        self.appr_status: int | None = None
        self.Ibnom: float | None = None
        self.Ipnom: float | None = None
        self.relMelt: float | None = None
        self.Uarc: float | None = None
        self.rarc: float | None = None
        self.Tarc: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.pmelt: str | None = None
        self.doc_id: str | None = None
