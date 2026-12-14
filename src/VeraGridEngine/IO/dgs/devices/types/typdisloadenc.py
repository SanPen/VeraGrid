# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypDisloadenc(DGSElement):
    """Distance load encroachment type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "aunit",
        "rdR",
        "rkR",
        "rkRFw",
        "rkRRv",
        "rZLF",
        "rZLR",
        "rPLAF",
        "rNLAF",
        "rPLAR",
        "rNLAR",
        "rRloadphph",
        "rRloadphe",
        "rphiloadphph",
        "rphiloadphe",
        "rRloadfw",
        "rRloadrev",
        "rphiload",
        "rReach",
        "rAngle",
        "rBFR",
        "rBFL",
        "rBRR",
        "rBRL",
        "rBFLang",
        "rBRLang",
        "rBND",
        "rBNDang",
        "iSchemeStatus",
        "iphases",
        "ichatp",
        "Ts",
        "Tr",
        "Kr",
        "gnrl_modif",
        "prefblock",
    )
    element_type = "TypDisloadenc"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aunit", "a:5", "aunit", py_name="aunit"),
        DgsProperty("rdR", "a:80", "rdR", py_name="rdR"),
        DgsProperty("rkR", "a:80", "rkR", py_name="rkR"),
        DgsProperty("rkRFw", "a:80", "rkRFw", py_name="rkRFw"),
        DgsProperty("rkRRv", "a:80", "rkRRv", py_name="rkRRv"),
        DgsProperty("rZLF", "a:80", "rZLF", py_name="rZLF"),
        DgsProperty("rZLR", "a:80", "rZLR", py_name="rZLR"),
        DgsProperty("rPLAF", "a:80", "rPLAF", py_name="rPLAF"),
        DgsProperty("rNLAF", "a:80", "rNLAF", py_name="rNLAF"),
        DgsProperty("rPLAR", "a:80", "rPLAR", py_name="rPLAR"),
        DgsProperty("rNLAR", "a:80", "rNLAR", py_name="rNLAR"),
        DgsProperty("rRloadphph", "a:80", "rRloadphph", py_name="rRloadphph"),
        DgsProperty("rRloadphe", "a:80", "rRloadphe", py_name="rRloadphe"),
        DgsProperty("rphiloadphph", "a:80", "rphiloadphph", py_name="rphiloadphph"),
        DgsProperty("rphiloadphe", "a:80", "rphiloadphe", py_name="rphiloadphe"),
        DgsProperty("rRloadfw", "a:80", "rRloadfw", py_name="rRloadfw"),
        DgsProperty("rRloadrev", "a:80", "rRloadrev", py_name="rRloadrev"),
        DgsProperty("rphiload", "a:80", "rphiload", py_name="rphiload"),
        DgsProperty("rReach", "a:80", "rReach", py_name="rReach"),
        DgsProperty("rAngle", "a:80", "rAngle", py_name="rAngle"),
        DgsProperty("rBFR", "a:80", "rBFR", py_name="rBFR"),
        DgsProperty("rBFL", "a:80", "rBFL", py_name="rBFL"),
        DgsProperty("rBRR", "a:80", "rBRR", py_name="rBRR"),
        DgsProperty("rBRL", "a:80", "rBRL", py_name="rBRL"),
        DgsProperty("rBFLang", "a:80", "rBFLang", py_name="rBFLang"),
        DgsProperty("rBRLang", "a:80", "rBRLang", py_name="rBRLang"),
        DgsProperty("rBND", "a:80", "rBND", py_name="rBND"),
        DgsProperty("rBNDang", "a:80", "rBNDang", py_name="rBNDang"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iphases", "i", "iphases", py_name="iphases"),
        DgsProperty("ichatp", "i", "ichatp", py_name="ichatp"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("prefblock", "p", "prefblock", py_name="prefblock"),
    ]

    def __init__(self) -> None:
        """Initialize the distance load encroachment type fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aunit: str = ""
        self.rdR: str = ""
        self.rkR: str = ""
        self.rkRFw: str = ""
        self.rkRRv: str = ""
        self.rZLF: str = ""
        self.rZLR: str = ""
        self.rPLAF: str = ""
        self.rNLAF: str = ""
        self.rPLAR: str = ""
        self.rNLAR: str = ""
        self.rRloadphph: str = ""
        self.rRloadphe: str = ""
        self.rphiloadphph: str = ""
        self.rphiloadphe: str = ""
        self.rRloadfw: str = ""
        self.rRloadrev: str = ""
        self.rphiload: str = ""
        self.rReach: str = ""
        self.rAngle: str = ""
        self.rBFR: str = ""
        self.rBFL: str = ""
        self.rBRR: str = ""
        self.rBRL: str = ""
        self.rBFLang: str = ""
        self.rBRLang: str = ""
        self.rBND: str = ""
        self.rBNDang: str = ""
        self.iSchemeStatus: int = 0
        self.iphases: int = 0
        self.ichatp: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0
        self.prefblock: str | None = None
