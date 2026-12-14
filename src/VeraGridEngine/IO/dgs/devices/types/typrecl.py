# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_real_matrix, parse_dgs_size, parse_dgs_string_vector, split_dgs_line



class TypRecl(DGSElement):
    """PowerFactory recloser type and its logic settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'atype', 'rTCC1op', 'roplockout', 'rresettime', 'rrecltime1', 'rrecltime11ph', 'rrecltime2', 'rrecltime3', 'rrecltime4', 'rrecltime5', 'rclosingcomtime', 'rmaxseqcpsno', 'rSEFtriptolock', 'rfasttripdislock', 'rclactivationt', 'rcltripstolockout', 'rclrecloseinterval', 'iSchemeStatus', 'groundlogic', 'rresettimeunit', 'rrecltime1unit', 'rrecltime11phunit', 'rrecltime2unit', 'rrecltime3unit', 'rrecltime4unit', 'rrecltime5unit', 'rclosingcomtimeunit', 'rclactivationtunit', 'rclrecloseintervalunit', 'gnrl_modif', 'fold_id', 'root_id', 'prefblock', 'ilogicpos', 'blockid')
    element_type = "TypRecl"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("atype", "a:20", "atype", py_name="atype"),
        DgsProperty("rTCC1op", "a:15", "rTCC1op", py_name="rTCC1op"),
        DgsProperty("roplockout", "a:15", "roplockout", py_name="roplockout"),
        DgsProperty("rresettime", "a:15", "rresettime", py_name="rresettime"),
        DgsProperty("rrecltime1", "a:15", "rrecltime1", py_name="rrecltime1"),
        DgsProperty("rrecltime11ph", "a:15", "rrecltime11ph", py_name="rrecltime11ph"),
        DgsProperty("rrecltime2", "a:15", "rrecltime2", py_name="rrecltime2"),
        DgsProperty("rrecltime3", "a:15", "rrecltime3", py_name="rrecltime3"),
        DgsProperty("rrecltime4", "a:15", "rrecltime4", py_name="rrecltime4"),
        DgsProperty("rrecltime5", "a:15", "rrecltime5", py_name="rrecltime5"),
        DgsProperty("rclosingcomtime", "a:15", "rclosingcomtime", py_name="rclosingcomtime"),
        DgsProperty("rmaxseqcpsno", "a:15", "rmaxseqcpsno", py_name="rmaxseqcpsno"),
        DgsProperty("rSEFtriptolock", "a:15", "rSEFtriptolock", py_name="rSEFtriptolock"),
        DgsProperty("rfasttripdislock", "a:15", "rfasttripdislock", py_name="rfasttripdislock"),
        DgsProperty("rclactivationt", "a:15", "rclactivationt", py_name="rclactivationt"),
        DgsProperty("rcltripstolockout", "a:15", "rcltripstolockout", py_name="rcltripstolockout"),
        DgsProperty("rclrecloseinterval", "a:15", "rclrecloseinterval", py_name="rclrecloseinterval"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("groundlogic", "i", "groundlogic", py_name="groundlogic"),
        DgsProperty("rresettimeunit", "i", "rresettimeunit", py_name="rresettimeunit"),
        DgsProperty("rrecltime1unit", "i", "rrecltime1unit", py_name="rrecltime1unit"),
        DgsProperty("rrecltime11phunit", "i", "rrecltime11phunit", py_name="rrecltime11phunit"),
        DgsProperty("rrecltime2unit", "i", "rrecltime2unit", py_name="rrecltime2unit"),
        DgsProperty("rrecltime3unit", "i", "rrecltime3unit", py_name="rrecltime3unit"),
        DgsProperty("rrecltime4unit", "i", "rrecltime4unit", py_name="rrecltime4unit"),
        DgsProperty("rrecltime5unit", "i", "rrecltime5unit", py_name="rrecltime5unit"),
        DgsProperty("rclosingcomtimeunit", "i", "rclosingcomtimeunit", py_name="rclosingcomtimeunit"),
        DgsProperty("rclactivationtunit", "i", "rclactivationtunit", py_name="rclactivationtunit"),
        DgsProperty("rclrecloseintervalunit", "i", "rclrecloseintervalunit", py_name="rclrecloseintervalunit"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("prefblock", "p", "prefblock", py_name="prefblock"),
    ]

    def __init__(self) -> None:
        """Initialize the TypRecl settings.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.atype: str = ""
        self.rTCC1op: str = ""
        self.roplockout: str = ""
        self.rresettime: str = ""
        self.rrecltime1: str = ""
        self.rrecltime11ph: str = ""
        self.rrecltime2: str = ""
        self.rrecltime3: str = ""
        self.rrecltime4: str = ""
        self.rrecltime5: str = ""
        self.rclosingcomtime: str = ""
        self.rmaxseqcpsno: str = ""
        self.rSEFtriptolock: str = ""
        self.rfasttripdislock: str = ""
        self.rclactivationt: str = ""
        self.rcltripstolockout: str = ""
        self.rclrecloseinterval: str = ""
        self.iSchemeStatus: int = 0
        self.groundlogic: int = 0
        self.rresettimeunit: int = 0
        self.rrecltime1unit: int = 0
        self.rrecltime11phunit: int = 0
        self.rrecltime2unit: int = 0
        self.rrecltime3unit: int = 0
        self.rrecltime4unit: int = 0
        self.rrecltime5unit: int = 0
        self.rclosingcomtimeunit: int = 0
        self.rclactivationtunit: int = 0
        self.rclrecloseintervalunit: int = 0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.prefblock: str | None = None
        self.ilogicpos: List[List[float | None]] = list()
        self.blockid: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypRecl:
        """Parse the logic matrix and associated text.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed recloser.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypRecl = super().parse_line(line, header_map)
        rows: int = parse_dgs_size(dgs_get(parts, header_map, "ilogicpos:SIZEROW"))
        columns: int = parse_dgs_size(dgs_get(parts, header_map, "ilogicpos:SIZECOL"))
        if rows <= len(header_map) and columns <= len(header_map):
            obj.ilogicpos = parse_dgs_real_matrix(parts, header_map, "ilogicpos")
        else:
            pass
        blockid: str | None = parse_dgs_string_vector(parts, header_map, "blockid")
        if blockid is not None:
            obj.blockid = blockid
        else:
            pass
        return obj
