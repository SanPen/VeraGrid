# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, split_dgs_line



class TypChar(DGSElement):
    """Characteristic protection type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sfiec",
        "sfansi",
        "rIpset",
        "rTadder",
        "rminresptime",
        "rTshift",
        "atype",
        "iSchemeStatus",
        "itaddunit",
        "imrtunit",
        "puBaseV",
        "cpslayout",
        "iunit",
        "irecltarget",
        "idirpos",
        "iincTs",
        "iresetconf",
        "ienabled",
        "tmcunit",
        "imcunit",
        "iinclbreakt",
        "inegout",
        "Ts",
        "Kr",
        "Tr",
        "tshifter",
        "ishifter",
        "tmultiplier",
        "imultiplier",
        "gnrl_modif",
        "pref",
        "pcharac",
        "prcharac",
    )
    element_type = "TypChar"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sfiec", "a:20", "sfiec", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "sfansi", py_name="sfansi"),
        DgsProperty("rIpset", "a:80", "rIpset", py_name="rIpset"),
        DgsProperty("rTadder", "a:80", "rTadder", py_name="rTadder"),
        DgsProperty("rminresptime", "a:80", "rminresptime", py_name="rminresptime"),
        DgsProperty("rTshift", "a:80", "rTshift", py_name="rTshift"),
        DgsProperty("atype", "a:9", "atype", py_name="atype"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("itaddunit", "i", "itaddunit", py_name="itaddunit"),
        DgsProperty("imrtunit", "i", "imrtunit", py_name="imrtunit"),
        DgsProperty("puBaseV", "i", "puBaseV", py_name="puBaseV"),
        DgsProperty("cpslayout", "i", "cpslayout", py_name="cpslayout"),
        DgsProperty("iunit", "i", "iunit", py_name="iunit"),
        DgsProperty("irecltarget", "i", "irecltarget", py_name="irecltarget"),
        DgsProperty("idirpos", "i", "idirpos", py_name="idirpos"),
        DgsProperty("iincTs", "i", "iincTs", py_name="iincTs"),
        DgsProperty("iresetconf", "i", "iresetconf", py_name="iresetconf"),
        DgsProperty("ienabled", "i", "ienabled", py_name="ienabled"),
        DgsProperty("tmcunit", "i", "tmcunit", py_name="tmcunit"),
        DgsProperty("imcunit", "i", "imcunit", py_name="imcunit"),
        DgsProperty("iinclbreakt", "i", "iinclbreakt", py_name="iinclbreakt"),
        DgsProperty("inegout", "i", "inegout", py_name="inegout"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("tshifter", "r", "tshifter", py_name="tshifter"),
        DgsProperty("ishifter", "r", "ishifter", py_name="ishifter"),
        DgsProperty("tmultiplier", "r", "tmultiplier", py_name="tmultiplier"),
        DgsProperty("imultiplier", "r", "imultiplier", py_name="imultiplier"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("pref", "p", "pref", py_name="pref"),
    ]

    def __init__(self) -> None:
        """Initialize the characteristic protection type fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.rIpset: str = ""
        self.rTadder: str = ""
        self.rminresptime: str = ""
        self.rTshift: str = ""
        self.atype: str = ""
        self.iSchemeStatus: int = 0
        self.itaddunit: int = 0
        self.imrtunit: int = 0
        self.puBaseV: int = 0
        self.cpslayout: int = 0
        self.iunit: int = 0
        self.irecltarget: int = 0
        self.idirpos: int = 0
        self.iincTs: int = 0
        self.iresetconf: int = 0
        self.ienabled: int = 0
        self.tmcunit: int = 0
        self.imcunit: int = 0
        self.iinclbreakt: int = 0
        self.inegout: int = 0
        self.Ts: float = 0.0
        self.Kr: float = 0.0
        self.Tr: float = 0.0
        self.tshifter: float = 0.0
        self.ishifter: float = 0.0
        self.tmultiplier: float = 0.0
        self.imultiplier: float = 0.0
        self.gnrl_modif: int = 0
        self.pref: str | None = None
        self.pcharac: List[str | None] = list()
        self.prcharac: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypChar:
        """Read ordered characteristic references and retain empty slots.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed characteristic protection type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypChar = super().parse_line(line, header_map)
        obj.pcharac = parse_dgs_reference_vector(parts, header_map, "pcharac")
        obj.prcharac = parse_dgs_reference_vector(parts, header_map, "prcharac")
        return obj
