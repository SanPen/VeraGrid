# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelZpol(DGSElement):
    """Impedance polarization element."""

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
        "complexrepr",
        "complexreprm",
        "iSCompenLine",
        "IFsub",
        "k0",
        "phik0",
        "ReRl",
        "XeXl",
        "k0m",
        "phik0m",
        "RmRl",
        "XmXl",
        "PcompRatio",
        "lineangle",
        "memuse",
        "memreset",
        "Tmem",
        "pol2k",
        "pol2k_me",
        "adaptCross",
        "adaptSelf",
        "CompAngle0",
        "CompAngle2",
        "gnrl_modif",
        "typ_id",
    )
    element_type = "RelZpol"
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
        DgsProperty("complexrepr", "i", "complexrepr", py_name="complexrepr"),
        DgsProperty("complexreprm", "i", "complexreprm", py_name="complexreprm"),
        DgsProperty("iSCompenLine", "i", "iSCompenLine", py_name="iSCompenLine"),
        DgsProperty("IFsub", "i", "IFsub", py_name="IFsub"),
        DgsProperty("k0", "r", "k0", py_name="k0"),
        DgsProperty("phik0", "r", "phik0", py_name="phik0"),
        DgsProperty("ReRl", "r", "ReRl", py_name="ReRl"),
        DgsProperty("XeXl", "r", "XeXl", py_name="XeXl"),
        DgsProperty("k0m", "r", "k0m", py_name="k0m"),
        DgsProperty("phik0m", "r", "phik0m", py_name="phik0m"),
        DgsProperty("RmRl", "r", "RmRl", py_name="RmRl"),
        DgsProperty("XmXl", "r", "XmXl", py_name="XmXl"),
        DgsProperty("PcompRatio", "r", "PcompRatio", py_name="PcompRatio"),
        DgsProperty("lineangle", "r", "lineangle", py_name="lineangle"),
        DgsProperty("memuse", "r", "memuse", py_name="memuse"),
        DgsProperty("memreset", "r", "memreset", py_name="memreset"),
        DgsProperty("Tmem", "r", "Tmem", py_name="Tmem"),
        DgsProperty("pol2k", "r", "pol2k", py_name="pol2k"),
        DgsProperty("pol2k_me", "r", "pol2k_me", py_name="pol2k_me"),
        DgsProperty("adaptCross", "r", "adaptCross", py_name="adaptCross"),
        DgsProperty("adaptSelf", "r", "adaptSelf", py_name="adaptSelf"),
        DgsProperty("CompAngle0", "r", "CompAngle0", py_name="CompAngle0"),
        DgsProperty("CompAngle2", "r", "CompAngle2", py_name="CompAngle2"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "Protection type", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the impedance polarization element fields.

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
        self.complexrepr: int = 0
        self.complexreprm: int = 0
        self.iSCompenLine: int = 0
        self.IFsub: int = 0
        self.k0: float = 0.0
        self.phik0: float = 0.0
        self.ReRl: float = 0.0
        self.XeXl: float = 0.0
        self.k0m: float = 0.0
        self.phik0m: float = 0.0
        self.RmRl: float = 0.0
        self.XmXl: float = 0.0
        self.PcompRatio: float = 0.0
        self.lineangle: float = 0.0
        self.memuse: float = 0.0
        self.memreset: float = 0.0
        self.Tmem: float = 0.0
        self.pol2k: float = 0.0
        self.pol2k_me: float = 0.0
        self.adaptCross: float = 0.0
        self.adaptSelf: float = 0.0
        self.CompAngle0: float = 0.0
        self.CompAngle2: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None
