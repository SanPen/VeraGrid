# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_size, split_dgs_line



class TypToc(DGSElement):
    """PowerFactory time-overcurrent protection type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "sfiec",
                 "sfansi", "rIpset", "rTadder", "rminresptime", "rTshift", "atype", "rTrelblock",
                 "iSchemeStatus", "itaddunit", "imrtunit", "cpslayout", "iunit", "irecltarget", "idirpos",
                 "iextstart", "iincTs", "iresetconf", "ienabled", "tmcunit", "imcunit", "iinclbreakt",
                 "inegout", "iblockmode", "Ts", "Kr", "Tr", "tshifter", "ishifter", "tmultiplier",
                 "imultiplier", "gnrl_modif", "pIref", "pcharac", "prcharac")
    element_type = "TypToc"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("sfiec", "a:20", "IEC designation", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "ANSI designation", py_name="sfansi"),
        DgsProperty("rIpset", "a:80", "Current setting expression", py_name="rIpset"),
        DgsProperty("rTadder", "a:80", "Time adder expression", py_name="rTadder"),
        DgsProperty("rminresptime", "a:80", "Minimum response time expression", py_name="rminresptime"),
        DgsProperty("rTshift", "a:80", "Time shift expression", py_name="rTshift"),
        DgsProperty("atype", "a:9", "Characteristic type", py_name="atype"),
        DgsProperty("rTrelblock", "a:80", "Blocking release expression", py_name="rTrelblock"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("itaddunit", "i", "Time adder unit", py_name="itaddunit"),
        DgsProperty("imrtunit", "i", "Minimum response time unit", py_name="imrtunit"),
        DgsProperty("cpslayout", "i", "Characteristic layout", py_name="cpslayout"),
        DgsProperty("iunit", "i", "Current unit option", py_name="iunit"),
        DgsProperty("irecltarget", "i", "Reclosing target", py_name="irecltarget"),
        DgsProperty("idirpos", "i", "Direction option", py_name="idirpos"),
        DgsProperty("iextstart", "i", "External starting option", py_name="iextstart"),
        DgsProperty("iincTs", "i", "Time inclusion option", py_name="iincTs"),
        DgsProperty("iresetconf", "i", "Reset configuration", py_name="iresetconf"),
        DgsProperty("ienabled", "i", "Enabled option", py_name="ienabled"),
        DgsProperty("tmcunit", "i", "Time multiplier unit", py_name="tmcunit"),
        DgsProperty("imcunit", "i", "Current multiplier unit", py_name="imcunit"),
        DgsProperty("iinclbreakt", "i", "Breaker time option", py_name="iinclbreakt"),
        DgsProperty("inegout", "i", "Negated output", py_name="inegout"),
        DgsProperty("iblockmode", "i", "Blocking mode", py_name="iblockmode"),
        DgsProperty("Ts", "r", "Time setting", py_name="Ts"),
        DgsProperty("Kr", "r", "Reset setting", py_name="Kr"),
        DgsProperty("Tr", "r", "Reset time", py_name="Tr"),
        DgsProperty("tshifter", "r", "Time shift", py_name="tshifter"),
        DgsProperty("ishifter", "r", "Current shift", py_name="ishifter"),
        DgsProperty("tmultiplier", "r", "Time multiplier", py_name="tmultiplier"),
        DgsProperty("imultiplier", "r", "Current multiplier", py_name="imultiplier"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("pIref", "p", "Current reference", py_name="pIref"),
    ]

    def __init__(self) -> None:
        """Initialize the time-overcurrent type fields and references.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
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
        self.rTrelblock: str = ""
        self.iSchemeStatus: int = 0
        self.itaddunit: int = 0
        self.imrtunit: int = 0
        self.cpslayout: int = 0
        self.iunit: int = 0
        self.irecltarget: int = 0
        self.idirpos: int = 0
        self.iextstart: int = 0
        self.iincTs: int = 0
        self.iresetconf: int = 0
        self.ienabled: int = 0
        self.tmcunit: int = 0
        self.imcunit: int = 0
        self.iinclbreakt: int = 0
        self.inegout: int = 0
        self.iblockmode: int = 0
        self.Ts: float = 0.0
        self.Kr: float = 0.0
        self.Tr: float = 0.0
        self.tshifter: float = 0.0
        self.ishifter: float = 0.0
        self.tmultiplier: float = 0.0
        self.imultiplier: float = 0.0
        self.gnrl_modif: int = 0
        self.pIref: str = ""
        self.pcharac: List[str | None] = list()
        self.prcharac: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypToc:
        """Read characteristic references while retaining empty slots.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed time-overcurrent type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypToc = super().parse_line(line, header_map)
        for name in ("pcharac", "prcharac"):
            raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
            if raw_size is None or raw_size.strip() in {"", "*"}:
                size: int = infer_dgs_vector_size(header_map, name)
            else:
                size = parse_dgs_size(raw_size)
            if size <= len(header_map) and infer_dgs_vector_size(header_map, name) <= len(header_map):
                for index in range(size):
                    raw_ref: str | None = dgs_get(parts, header_map, f"{name}:{index}")
                    value: str | None = raw_ref.strip() if raw_ref is not None and raw_ref.strip() not in {"", "*"} else None
                    if name == "pcharac":
                        obj.pcharac.append(value)
                    else:
                        obj.prcharac.append(value)
            else:
                pass
        return obj
