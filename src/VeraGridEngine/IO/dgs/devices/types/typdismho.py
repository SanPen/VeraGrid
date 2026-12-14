# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypDismho(DGSElement):
    """Mho distance protection type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "aunit",
        "achatp",
        "sfiec",
        "sfansi",
        "rZm",
        "rXm",
        "rRm",
        "rZres",
        "rphi",
        "ralpha",
        "rZoff",
        "rkoff",
        "roffang",
        "rxpos",
        "rxneg",
        "rarcalpha",
        "rarck",
        "rkZ",
        "rdZ",
        "rsqwvthresh",
        "iSchemeStatus",
        "iusage",
        "iphases",
        "izone",
        "impInput",
        "iZoff",
        "iReachRes",
        "imethod",
        "iarcconf",
        "iarctyp",
        "idirpos",
        "isupplalpha",
        "sqwvthreshun",
        "Ts",
        "Tr",
        "Kr",
        "gnrl_modif",
        "prefblock",
    )
    element_type = "TypDismho"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aunit", "a:5", "aunit", py_name="aunit"),
        DgsProperty("achatp", "a:5", "achatp", py_name="achatp"),
        DgsProperty("sfiec", "a:20", "sfiec", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "sfansi", py_name="sfansi"),
        DgsProperty("rZm", "a:80", "rZm", py_name="rZm"),
        DgsProperty("rXm", "a:80", "rXm", py_name="rXm"),
        DgsProperty("rRm", "a:80", "rRm", py_name="rRm"),
        DgsProperty("rZres", "a:80", "rZres", py_name="rZres"),
        DgsProperty("rphi", "a:80", "rphi", py_name="rphi"),
        DgsProperty("ralpha", "a:80", "ralpha", py_name="ralpha"),
        DgsProperty("rZoff", "a:80", "rZoff", py_name="rZoff"),
        DgsProperty("rkoff", "a:80", "rkoff", py_name="rkoff"),
        DgsProperty("roffang", "a:80", "roffang", py_name="roffang"),
        DgsProperty("rxpos", "a:80", "rxpos", py_name="rxpos"),
        DgsProperty("rxneg", "a:80", "rxneg", py_name="rxneg"),
        DgsProperty("rarcalpha", "a:80", "rarcalpha", py_name="rarcalpha"),
        DgsProperty("rarck", "a:80", "rarck", py_name="rarck"),
        DgsProperty("rkZ", "a:80", "rkZ", py_name="rkZ"),
        DgsProperty("rdZ", "a:80", "rdZ", py_name="rdZ"),
        DgsProperty("rsqwvthresh", "a:80", "rsqwvthresh", py_name="rsqwvthresh"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iusage", "i", "iusage", py_name="iusage"),
        DgsProperty("iphases", "i", "iphases", py_name="iphases"),
        DgsProperty("izone", "i", "izone", py_name="izone"),
        DgsProperty("impInput", "i", "impInput", py_name="impInput"),
        DgsProperty("iZoff", "i", "iZoff", py_name="iZoff"),
        DgsProperty("iReachRes", "i", "iReachRes", py_name="iReachRes"),
        DgsProperty("imethod", "i", "imethod", py_name="imethod"),
        DgsProperty("iarcconf", "i", "iarcconf", py_name="iarcconf"),
        DgsProperty("iarctyp", "i", "iarctyp", py_name="iarctyp"),
        DgsProperty("idirpos", "i", "idirpos", py_name="idirpos"),
        DgsProperty("isupplalpha", "i", "isupplalpha", py_name="isupplalpha"),
        DgsProperty("sqwvthreshun", "i", "sqwvthreshun", py_name="sqwvthreshun"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("prefblock", "p", "prefblock", py_name="prefblock"),
    ]

    def __init__(self) -> None:
        """Initialize the mho distance protection type fields.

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
        self.achatp: str = ""
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.rZm: str = ""
        self.rXm: str = ""
        self.rRm: str = ""
        self.rZres: str = ""
        self.rphi: str = ""
        self.ralpha: str = ""
        self.rZoff: str = ""
        self.rkoff: str = ""
        self.roffang: str = ""
        self.rxpos: str = ""
        self.rxneg: str = ""
        self.rarcalpha: str = ""
        self.rarck: str = ""
        self.rkZ: str = ""
        self.rdZ: str = ""
        self.rsqwvthresh: str = ""
        self.iSchemeStatus: int = 0
        self.iusage: int = 0
        self.iphases: int = 0
        self.izone: int = 0
        self.impInput: int = 0
        self.iZoff: int = 0
        self.iReachRes: int = 0
        self.imethod: int = 0
        self.iarcconf: int = 0
        self.iarctyp: int = 0
        self.idirpos: int = 0
        self.isupplalpha: int = 0
        self.sqwvthreshun: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0
        self.prefblock: str | None = None
