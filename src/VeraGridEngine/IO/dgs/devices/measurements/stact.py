# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class StaCt(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "chr_name",
        "ptapset",
        "stapset",
        "outserv",
        "typ_id",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "stapcon",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iorient",
        "iphase",
        "it2p1",
        "it2p2",
        "iconsat",
        "itrmt",
        "constr",
        "appr_status",
        "Zburd",
        "cosburd",
        "Rs",
        "curmg",
        "bmsat",
        "Vs",
        "ksat",
        "gnrl_modif",
        "appr_modif",
    )
    element_type = 'StaCt'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the current transformer', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the current transformer', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the current transformer', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Cubicle or parent object containing the current transformer', py_name='fold_id'),
        DgsProperty('chr_name', 'a:40', 'Short display name of the current transformer', py_name='chr_name'),
        DgsProperty('ptapset', 'r', 'Selected primary tap ratio multiplier', py_name='ptapset'),
        DgsProperty('stapset', 'r', 'Selected secondary tap ratio multiplier', py_name='stapset'),
        DgsProperty('outserv', 'i', 'Out-of-service flag of the current transformer', py_name='outserv'),
        DgsProperty('typ_id', 'p', 'Referenced current transformer type', py_name='typ_id'),
        DgsExactOptionalProperty("for_name", "a:100", "Stored StaCt field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored StaCt field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored StaCt field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("stapcon", "a:4", "Stored StaCt field stapcon", py_name="stapcon", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored StaCt field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored StaCt field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored StaCt field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored StaCt field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iorient", "i", "Stored StaCt field iorient", py_name="iorient", optional=True),
        DgsExactOptionalProperty("iphase", "i", "Stored StaCt field iphase", py_name="iphase", optional=True),
        DgsExactOptionalProperty("it2p1", "i", "Stored StaCt field it2p1", py_name="it2p1", optional=True),
        DgsExactOptionalProperty("it2p2", "i", "Stored StaCt field it2p2", py_name="it2p2", optional=True),
        DgsExactOptionalProperty("iconsat", "i", "Stored StaCt field iconsat", py_name="iconsat", optional=True),
        DgsExactOptionalProperty("itrmt", "i", "Stored StaCt field itrmt", py_name="itrmt", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored StaCt field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored StaCt field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("Zburd", "r", "Stored StaCt field Zburd", py_name="Zburd", optional=True),
        DgsExactOptionalProperty("cosburd", "r", "Stored StaCt field cosburd", py_name="cosburd", optional=True),
        DgsExactOptionalProperty("Rs", "r", "Stored StaCt field Rs", py_name="Rs", optional=True),
        DgsExactOptionalProperty("curmg", "r", "Stored StaCt field curmg", py_name="curmg", optional=True),
        DgsExactOptionalProperty("bmsat", "r", "Stored StaCt field bmsat", py_name="bmsat", optional=True),
        DgsExactOptionalProperty("Vs", "r", "Stored StaCt field Vs", py_name="Vs", optional=True),
        DgsExactOptionalProperty("ksat", "r", "Stored StaCt field ksat", py_name="ksat", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored StaCt field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored StaCt field appr_modif", py_name="appr_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.ptapset: float = 0.0
        self.stapset: float = 0.0
        self.outserv: int = 0
        self.typ_id: str = ""
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.stapcon: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iorient: int | None = None
        self.iphase: int | None = None
        self.it2p1: int | None = None
        self.it2p2: int | None = None
        self.iconsat: int | None = None
        self.itrmt: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.Zburd: float | None = None
        self.cosburd: float | None = None
        self.Rs: float | None = None
        self.curmg: float | None = None
        self.bmsat: float | None = None
        self.Vs: float | None = None
        self.ksat: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
