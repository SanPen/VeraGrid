# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypDispoly(DGSElement):
    """Polygonal distance protection type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "aunit",
        "sfiec",
        "sfansi",
        "rXmax",
        "rX1PP",
        "rX1RvPP",
        "rX1PE",
        "rX1RvPE",
        "rZmax",
        "rXmin",
        "rkxmin",
        "rRmax",
        "rR1PP",
        "rR1PE",
        "rX0RvPE",
        "rREmax",
        "rRFPP",
        "rRFRvPP",
        "rRFPE",
        "rRFRvPE",
        "rkrmax",
        "rRmin",
        "rkrmin",
        "rphi",
        "ralpha",
        "rbeta",
        "rkrzmaxrev",
        "rX0PE",
        "rR0PE",
        "rRtilt",
        "rkrtilt",
        "rk0",
        "rphik0",
        "rdR",
        "rdX",
        "rkR",
        "rkX",
        "rdZ",
        "rZmaxrev",
        "rphi2",
        "rgamma",
        "rgamma2",
        "rnonhomogang",
        "rR1z",
        "rR2z",
        "rR3z",
        "rR4z",
        "iSchemeStatus",
        "iusage",
        "iphases",
        "izone",
        "ichatp",
        "iextdir",
        "idirpos",
        "isiemrx",
        "iRmax",
        "iXmin",
        "iRmin",
        "iRtilt",
        "iZmaxrev",
        "hsalgconf",
        "iz1loadcomp",
        "iR1",
        "iR2",
        "iR3",
        "iR4",
        "Ts",
        "Tr",
        "Kr",
        "gnrl_modif",
        "prefblock",
    )
    element_type = "TypDispoly"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aunit", "a:5", "aunit", py_name="aunit"),
        DgsProperty("sfiec", "a:20", "sfiec", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "sfansi", py_name="sfansi"),
        DgsProperty("rXmax", "a:80", "rXmax", py_name="rXmax"),
        DgsProperty("rX1PP", "a:80", "rX1PP", py_name="rX1PP"),
        DgsProperty("rX1RvPP", "a:80", "rX1RvPP", py_name="rX1RvPP"),
        DgsProperty("rX1PE", "a:80", "rX1PE", py_name="rX1PE"),
        DgsProperty("rX1RvPE", "a:80", "rX1RvPE", py_name="rX1RvPE"),
        DgsProperty("rZmax", "a:80", "rZmax", py_name="rZmax"),
        DgsProperty("rXmin", "a:80", "rXmin", py_name="rXmin"),
        DgsProperty("rkxmin", "a:80", "rkxmin", py_name="rkxmin"),
        DgsProperty("rRmax", "a:80", "rRmax", py_name="rRmax"),
        DgsProperty("rR1PP", "a:80", "rR1PP", py_name="rR1PP"),
        DgsProperty("rR1PE", "a:80", "rR1PE", py_name="rR1PE"),
        DgsProperty("rX0RvPE", "a:80", "rX0RvPE", py_name="rX0RvPE"),
        DgsProperty("rREmax", "a:80", "rREmax", py_name="rREmax"),
        DgsProperty("rRFPP", "a:80", "rRFPP", py_name="rRFPP"),
        DgsProperty("rRFRvPP", "a:80", "rRFRvPP", py_name="rRFRvPP"),
        DgsProperty("rRFPE", "a:80", "rRFPE", py_name="rRFPE"),
        DgsProperty("rRFRvPE", "a:80", "rRFRvPE", py_name="rRFRvPE"),
        DgsProperty("rkrmax", "a:80", "rkrmax", py_name="rkrmax"),
        DgsProperty("rRmin", "a:80", "rRmin", py_name="rRmin"),
        DgsProperty("rkrmin", "a:80", "rkrmin", py_name="rkrmin"),
        DgsProperty("rphi", "a:80", "rphi", py_name="rphi"),
        DgsProperty("ralpha", "a:80", "ralpha", py_name="ralpha"),
        DgsProperty("rbeta", "a:80", "rbeta", py_name="rbeta"),
        DgsProperty("rkrzmaxrev", "a:80", "rkrzmaxrev", py_name="rkrzmaxrev"),
        DgsProperty("rX0PE", "a:80", "rX0PE", py_name="rX0PE"),
        DgsProperty("rR0PE", "a:80", "rR0PE", py_name="rR0PE"),
        DgsProperty("rRtilt", "a:80", "rRtilt", py_name="rRtilt"),
        DgsProperty("rkrtilt", "a:80", "rkrtilt", py_name="rkrtilt"),
        DgsProperty("rk0", "a:80", "rk0", py_name="rk0"),
        DgsProperty("rphik0", "a:80", "rphik0", py_name="rphik0"),
        DgsProperty("rdR", "a:80", "rdR", py_name="rdR"),
        DgsProperty("rdX", "a:80", "rdX", py_name="rdX"),
        DgsProperty("rkR", "a:80", "rkR", py_name="rkR"),
        DgsProperty("rkX", "a:80", "rkX", py_name="rkX"),
        DgsProperty("rdZ", "a:80", "rdZ", py_name="rdZ"),
        DgsProperty("rZmaxrev", "a:80", "rZmaxrev", py_name="rZmaxrev"),
        DgsProperty("rphi2", "a:80", "rphi2", py_name="rphi2"),
        DgsProperty("rgamma", "a:80", "rgamma", py_name="rgamma"),
        DgsProperty("rgamma2", "a:80", "rgamma2", py_name="rgamma2"),
        DgsProperty("rnonhomogang", "a:80", "rnonhomogang", py_name="rnonhomogang"),
        DgsProperty("rR1z", "a:80", "rR1z", py_name="rR1z"),
        DgsProperty("rR2z", "a:80", "rR2z", py_name="rR2z"),
        DgsProperty("rR3z", "a:80", "rR3z", py_name="rR3z"),
        DgsProperty("rR4z", "a:80", "rR4z", py_name="rR4z"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iusage", "i", "iusage", py_name="iusage"),
        DgsProperty("iphases", "i", "iphases", py_name="iphases"),
        DgsProperty("izone", "i", "izone", py_name="izone"),
        DgsProperty("ichatp", "i", "ichatp", py_name="ichatp"),
        DgsProperty("iextdir", "i", "iextdir", py_name="iextdir"),
        DgsProperty("idirpos", "i", "idirpos", py_name="idirpos"),
        DgsProperty("isiemrx", "i", "isiemrx", py_name="isiemrx"),
        DgsProperty("iRmax", "i", "iRmax", py_name="iRmax"),
        DgsProperty("iXmin", "i", "iXmin", py_name="iXmin"),
        DgsProperty("iRmin", "i", "iRmin", py_name="iRmin"),
        DgsProperty("iRtilt", "i", "iRtilt", py_name="iRtilt"),
        DgsProperty("iZmaxrev", "i", "iZmaxrev", py_name="iZmaxrev"),
        DgsProperty("hsalgconf", "i", "hsalgconf", py_name="hsalgconf"),
        DgsProperty("iz1loadcomp", "i", "iz1loadcomp", py_name="iz1loadcomp"),
        DgsProperty("iR1", "i", "iR1", py_name="iR1"),
        DgsProperty("iR2", "i", "iR2", py_name="iR2"),
        DgsProperty("iR3", "i", "iR3", py_name="iR3"),
        DgsProperty("iR4", "i", "iR4", py_name="iR4"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("prefblock", "p", "prefblock", py_name="prefblock"),
    ]

    def __init__(self) -> None:
        """Initialize the polygonal distance protection type fields.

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
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.rXmax: str = ""
        self.rX1PP: str = ""
        self.rX1RvPP: str = ""
        self.rX1PE: str = ""
        self.rX1RvPE: str = ""
        self.rZmax: str = ""
        self.rXmin: str = ""
        self.rkxmin: str = ""
        self.rRmax: str = ""
        self.rR1PP: str = ""
        self.rR1PE: str = ""
        self.rX0RvPE: str = ""
        self.rREmax: str = ""
        self.rRFPP: str = ""
        self.rRFRvPP: str = ""
        self.rRFPE: str = ""
        self.rRFRvPE: str = ""
        self.rkrmax: str = ""
        self.rRmin: str = ""
        self.rkrmin: str = ""
        self.rphi: str = ""
        self.ralpha: str = ""
        self.rbeta: str = ""
        self.rkrzmaxrev: str = ""
        self.rX0PE: str = ""
        self.rR0PE: str = ""
        self.rRtilt: str = ""
        self.rkrtilt: str = ""
        self.rk0: str = ""
        self.rphik0: str = ""
        self.rdR: str = ""
        self.rdX: str = ""
        self.rkR: str = ""
        self.rkX: str = ""
        self.rdZ: str = ""
        self.rZmaxrev: str = ""
        self.rphi2: str = ""
        self.rgamma: str = ""
        self.rgamma2: str = ""
        self.rnonhomogang: str = ""
        self.rR1z: str = ""
        self.rR2z: str = ""
        self.rR3z: str = ""
        self.rR4z: str = ""
        self.iSchemeStatus: int = 0
        self.iusage: int = 0
        self.iphases: int = 0
        self.izone: int = 0
        self.ichatp: int = 0
        self.iextdir: int = 0
        self.idirpos: int = 0
        self.isiemrx: int = 0
        self.iRmax: int = 0
        self.iXmin: int = 0
        self.iRmin: int = 0
        self.iRtilt: int = 0
        self.iZmaxrev: int = 0
        self.hsalgconf: int = 0
        self.iz1loadcomp: int = 0
        self.iR1: int = 0
        self.iR2: int = 0
        self.iR3: int = 0
        self.iR4: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0
        self.prefblock: str | None = None
