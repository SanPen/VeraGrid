# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelDismho(DGSElement):
    """Mho distance protection element."""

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
        "arcen",
        "Zm",
        "Xm",
        "Rm",
        "Zres",
        "Restraint",
        "phi",
        "alpha",
        "Zoff",
        "koff",
        "offang",
        "xpos",
        "xneg",
        "arcalpha",
        "arck",
        "kZ",
        "dZ",
        "sqwvthresh",
        "gnrl_modif",
        "typ_id",
    )
    element_type = "RelDismho"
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
        DgsProperty("arcen", "i", "arcen", py_name="arcen"),
        DgsProperty("Zm", "r", "Zm", py_name="Zm"),
        DgsProperty("Xm", "r", "Xm", py_name="Xm"),
        DgsProperty("Rm", "r", "Rm", py_name="Rm"),
        DgsProperty("Zres", "r", "Zres", py_name="Zres"),
        DgsProperty("Restraint", "r", "Restraint", py_name="Restraint"),
        DgsProperty("phi", "r", "phi", py_name="phi"),
        DgsProperty("alpha", "r", "alpha", py_name="alpha"),
        DgsProperty("Zoff", "r", "Zoff", py_name="Zoff"),
        DgsProperty("koff", "r", "koff", py_name="koff"),
        DgsProperty("offang", "r", "offang", py_name="offang"),
        DgsProperty("xpos", "r", "xpos", py_name="xpos"),
        DgsProperty("xneg", "r", "xneg", py_name="xneg"),
        DgsProperty("arcalpha", "r", "arcalpha", py_name="arcalpha"),
        DgsProperty("arck", "r", "arck", py_name="arck"),
        DgsProperty("kZ", "r", "kZ", py_name="kZ"),
        DgsProperty("dZ", "r", "dZ", py_name="dZ"),
        DgsProperty("sqwvthresh", "r", "sqwvthresh", py_name="sqwvthresh"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the mho distance protection element fields.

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
        self.arcen: int = 0
        self.Zm: float = 0.0
        self.Xm: float = 0.0
        self.Rm: float = 0.0
        self.Zres: float = 0.0
        self.Restraint: float = 0.0
        self.phi: float = 0.0
        self.alpha: float = 0.0
        self.Zoff: float = 0.0
        self.koff: float = 0.0
        self.offang: float = 0.0
        self.xpos: float = 0.0
        self.xneg: float = 0.0
        self.arcalpha: float = 0.0
        self.arck: float = 0.0
        self.kZ: float = 0.0
        self.dZ: float = 0.0
        self.sqwvthresh: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None
