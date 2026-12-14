# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelDisloadenc(DGSElement):
    """Distance load encroachment element."""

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
        "ZLF",
        "ZLR",
        "PLAF",
        "NLAF",
        "PLAR",
        "NLAR",
        "Rloadphph",
        "Rloadphe",
        "philoadphph",
        "philoadphe",
        "BFR",
        "BFL",
        "BRR",
        "BRL",
        "BFLang",
        "BRLang",
        "BND",
        "BNDang",
        "kR",
        "dR",
        "kRFw",
        "kRRv",
        "Rloadfw",
        "Rloadrev",
        "phiload",
        "Reach",
        "Angle",
        "gnrl_modif",
        "typ_id",
    )
    element_type = "RelDisloadenc"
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
        DgsProperty("ZLF", "r", "ZLF", py_name="ZLF"),
        DgsProperty("ZLR", "r", "ZLR", py_name="ZLR"),
        DgsProperty("PLAF", "r", "PLAF", py_name="PLAF"),
        DgsProperty("NLAF", "r", "NLAF", py_name="NLAF"),
        DgsProperty("PLAR", "r", "PLAR", py_name="PLAR"),
        DgsProperty("NLAR", "r", "NLAR", py_name="NLAR"),
        DgsProperty("Rloadphph", "r", "Rloadphph", py_name="Rloadphph"),
        DgsProperty("Rloadphe", "r", "Rloadphe", py_name="Rloadphe"),
        DgsProperty("philoadphph", "r", "philoadphph", py_name="philoadphph"),
        DgsProperty("philoadphe", "r", "philoadphe", py_name="philoadphe"),
        DgsProperty("BFR", "r", "BFR", py_name="BFR"),
        DgsProperty("BFL", "r", "BFL", py_name="BFL"),
        DgsProperty("BRR", "r", "BRR", py_name="BRR"),
        DgsProperty("BRL", "r", "BRL", py_name="BRL"),
        DgsProperty("BFLang", "r", "BFLang", py_name="BFLang"),
        DgsProperty("BRLang", "r", "BRLang", py_name="BRLang"),
        DgsProperty("BND", "r", "BND", py_name="BND"),
        DgsProperty("BNDang", "r", "BNDang", py_name="BNDang"),
        DgsProperty("kR", "r", "kR", py_name="kR"),
        DgsProperty("dR", "r", "dR", py_name="dR"),
        DgsProperty("kRFw", "r", "kRFw", py_name="kRFw"),
        DgsProperty("kRRv", "r", "kRRv", py_name="kRRv"),
        DgsProperty("Rloadfw", "r", "Rloadfw", py_name="Rloadfw"),
        DgsProperty("Rloadrev", "r", "Rloadrev", py_name="Rloadrev"),
        DgsProperty("phiload", "r", "phiload", py_name="phiload"),
        DgsProperty("Reach", "r", "Reach", py_name="Reach"),
        DgsProperty("Angle", "r", "Angle", py_name="Angle"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the distance load encroachment element fields.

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
        self.ZLF: float = 0.0
        self.ZLR: float = 0.0
        self.PLAF: float = 0.0
        self.NLAF: float = 0.0
        self.PLAR: float = 0.0
        self.NLAR: float = 0.0
        self.Rloadphph: float = 0.0
        self.Rloadphe: float = 0.0
        self.philoadphph: float = 0.0
        self.philoadphe: float = 0.0
        self.BFR: float = 0.0
        self.BFL: float = 0.0
        self.BRR: float = 0.0
        self.BRL: float = 0.0
        self.BFLang: float = 0.0
        self.BRLang: float = 0.0
        self.BND: float = 0.0
        self.BNDang: float = 0.0
        self.kR: float = 0.0
        self.dR: float = 0.0
        self.kRFw: float = 0.0
        self.kRRv: float = 0.0
        self.Rloadfw: float = 0.0
        self.Rloadrev: float = 0.0
        self.phiload: float = 0.0
        self.Reach: float = 0.0
        self.Angle: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None
