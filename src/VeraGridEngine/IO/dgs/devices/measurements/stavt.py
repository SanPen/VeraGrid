# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class StaVt(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "chr_name",
        "ptapset",
        "stapset",
        "typ_id",
        "outserv",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "stapcon",
        "iSchemeStatus",
        "constr",
        "appr_status",
        "iphase",
        "it2p1",
        "it2p2",
        "detailed",
        "Rb",
        "Lb",
        "Ct",
        "Ccomp",
        "gnrl_modif",
        "appr_modif",
        "doc_id",
        "pOwner",
        "pOperator",
        "pbusbar",
        "staptyp",
        "root_id",
    )
    element_type = 'StaVt'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the voltage transformer', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the voltage transformer', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the voltage transformer', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Cubicle or parent object containing the voltage transformer', py_name='fold_id'),
        DgsProperty('chr_name', 'a:40', 'Short display name of the voltage transformer', py_name='chr_name'),
        DgsProperty('ptapset', 'r', 'Selected primary tap ratio multiplier', py_name='ptapset'),
        DgsProperty('stapset', 'r', 'Selected secondary tap ratio multiplier', py_name='stapset'),
        DgsProperty('typ_id', 'p', 'Referenced voltage transformer type', py_name='typ_id'),
        DgsProperty('outserv', 'i', 'Out-of-service flag of the voltage transformer', py_name='outserv'),
        DgsExactOptionalProperty("for_name", "a:100", "Stored StaVt field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored StaVt field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored StaVt field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored StaVt field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored StaVt field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored StaVt field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("stapcon", "a:4", "Stored StaVt field stapcon", py_name="stapcon", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored StaVt field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored StaVt field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored StaVt field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iphase", "i", "Stored StaVt field iphase", py_name="iphase", optional=True),
        DgsExactOptionalProperty("it2p1", "i", "Stored StaVt field it2p1", py_name="it2p1", optional=True),
        DgsExactOptionalProperty("it2p2", "i", "Stored StaVt field it2p2", py_name="it2p2", optional=True),
        DgsExactOptionalProperty("detailed", "i", "Stored StaVt field detailed", py_name="detailed", optional=True),
        DgsExactOptionalProperty("Rb", "r", "Stored StaVt field Rb", py_name="Rb", optional=True),
        DgsExactOptionalProperty("Lb", "r", "Stored StaVt field Lb", py_name="Lb", optional=True),
        DgsExactOptionalProperty("Ct", "r", "Stored StaVt field Ct", py_name="Ct", optional=True),
        DgsExactOptionalProperty("Ccomp", "r", "Stored StaVt field Ccomp", py_name="Ccomp", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored StaVt field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored StaVt field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("doc_id", "p", "Stored StaVt reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored StaVt reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored StaVt reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pbusbar", "p", "Stored StaVt reference pbusbar", py_name="pbusbar", optional=True),
        DgsProperty("staptyp", "p", "Stored StaVt reference staptyp", py_name="staptyp", optional=True),
        DgsProperty("root_id", "p", "Stored StaVt reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.ptapset: float = 0.0
        self.stapset: float = 0.0
        self.typ_id: str = ""
        self.outserv: int = 0
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.stapcon: str | None = None
        self.iSchemeStatus: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iphase: int | None = None
        self.it2p1: int | None = None
        self.it2p2: int | None = None
        self.detailed: int | None = None
        self.Rb: float | None = None
        self.Lb: float | None = None
        self.Ct: float | None = None
        self.Ccomp: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pbusbar: str | None = None
        self.staptyp: str | None = None
        self.root_id: str | None = None
