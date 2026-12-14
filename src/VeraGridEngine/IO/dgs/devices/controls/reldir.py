# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelDir(DGSElement):
    """Directional protection element."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "outserv",
        "idir",
        "imeasure",
        "idpol",
        "mtau",
        "mtac",
        "phisec",
        "phimax",
        "phimin",
        "phimaxrev",
        "phiminrev",
        "curopu",
        "curopur",
        "upolu",
        "upolur",
        "produ",
        "produr",
        "curopc",
        "curopcr",
        "cpolc",
        "cpolcr",
        "memuse",
        "memsync",
        "Tmem",
        "gnrl_modif",
        "typ_id",
    )
    element_type = "RelDir"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("idir", "i", "idir", py_name="idir"),
        DgsProperty("imeasure", "i", "imeasure", py_name="imeasure"),
        DgsProperty("idpol", "i", "idpol", py_name="idpol"),
        DgsProperty("mtau", "r", "mtau", py_name="mtau"),
        DgsProperty("mtac", "r", "mtac", py_name="mtac"),
        DgsProperty("phisec", "r", "phisec", py_name="phisec"),
        DgsProperty("phimax", "r", "phimax", py_name="phimax"),
        DgsProperty("phimin", "r", "phimin", py_name="phimin"),
        DgsProperty("phimaxrev", "r", "phimaxrev", py_name="phimaxrev"),
        DgsProperty("phiminrev", "r", "phiminrev", py_name="phiminrev"),
        DgsProperty("curopu", "r", "curopu", py_name="curopu"),
        DgsProperty("curopur", "r", "curopur", py_name="curopur"),
        DgsProperty("upolu", "r", "upolu", py_name="upolu"),
        DgsProperty("upolur", "r", "upolur", py_name="upolur"),
        DgsProperty("produ", "r", "produ", py_name="produ"),
        DgsProperty("produr", "r", "produr", py_name="produr"),
        DgsProperty("curopc", "r", "curopc", py_name="curopc"),
        DgsProperty("curopcr", "r", "curopcr", py_name="curopcr"),
        DgsProperty("cpolc", "r", "cpolc", py_name="cpolc"),
        DgsProperty("cpolcr", "r", "cpolcr", py_name="cpolcr"),
        DgsProperty("memuse", "r", "memuse", py_name="memuse"),
        DgsProperty("memsync", "r", "memsync", py_name="memsync"),
        DgsProperty("Tmem", "r", "Tmem", py_name="Tmem"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "Protection type", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the directional protection element fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.idir: int = 0
        self.imeasure: int = 0
        self.idpol: int = 0
        self.mtau: float = 0.0
        self.mtac: float = 0.0
        self.phisec: float = 0.0
        self.phimax: float = 0.0
        self.phimin: float = 0.0
        self.phimaxrev: float = 0.0
        self.phiminrev: float = 0.0
        self.curopu: float = 0.0
        self.curopur: float = 0.0
        self.upolu: float = 0.0
        self.upolur: float = 0.0
        self.produ: float = 0.0
        self.produr: float = 0.0
        self.curopc: float = 0.0
        self.curopcr: float = 0.0
        self.cpolc: float = 0.0
        self.cpolcr: float = 0.0
        self.memuse: float = 0.0
        self.memsync: float = 0.0
        self.Tmem: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None
