# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_real_matrix, parse_dgs_size, split_dgs_line



class RelRecl(DGSElement):
    """PowerFactory recloser element and its logic settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'reclnotactive', 'grtripblock', 'SEFtripblock', 'TCC1op', 'oplockout', 'seqaccessory', 'maxseqcpsno', 'groundtripprec', 'SEFtriptolock', 'fasttripdisabl', 'fasttripdislock', 'hctrip1enable', 'hctrip2enable', 'hctrip3enable', 'hctrip4enable', 'hctrip5enable', 'hcl1active', 'hcl2active', 'hcl3active', 'hcl4active', 'clenable', 'cltripstolockout', 'operationmode', 'starttimeframe', 'resettime', 'recltime1', 'recltime11ph', 'recltime2', 'recltime3', 'recltime4', 'recltime5', 'closingcomtime', 'clactivationt', 'clrecloseinterval', 'gnrl_modif', 'fold_id', 'root_id', 'typ_id', 'ilogic')
    element_type = "RelRecl"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("reclnotactive", "i", "reclnotactive", py_name="reclnotactive"),
        DgsProperty("grtripblock", "i", "grtripblock", py_name="grtripblock"),
        DgsProperty("SEFtripblock", "i", "SEFtripblock", py_name="SEFtripblock"),
        DgsProperty("TCC1op", "i", "TCC1op", py_name="TCC1op"),
        DgsProperty("oplockout", "i", "oplockout", py_name="oplockout"),
        DgsProperty("seqaccessory", "i", "seqaccessory", py_name="seqaccessory"),
        DgsProperty("maxseqcpsno", "i", "maxseqcpsno", py_name="maxseqcpsno"),
        DgsProperty("groundtripprec", "i", "groundtripprec", py_name="groundtripprec"),
        DgsProperty("SEFtriptolock", "i", "SEFtriptolock", py_name="SEFtriptolock"),
        DgsProperty("fasttripdisabl", "i", "fasttripdisabl", py_name="fasttripdisabl"),
        DgsProperty("fasttripdislock", "i", "fasttripdislock", py_name="fasttripdislock"),
        DgsProperty("hctrip1enable", "i", "hctrip1enable", py_name="hctrip1enable"),
        DgsProperty("hctrip2enable", "i", "hctrip2enable", py_name="hctrip2enable"),
        DgsProperty("hctrip3enable", "i", "hctrip3enable", py_name="hctrip3enable"),
        DgsProperty("hctrip4enable", "i", "hctrip4enable", py_name="hctrip4enable"),
        DgsProperty("hctrip5enable", "i", "hctrip5enable", py_name="hctrip5enable"),
        DgsProperty("hcl1active", "i", "hcl1active", py_name="hcl1active"),
        DgsProperty("hcl2active", "i", "hcl2active", py_name="hcl2active"),
        DgsProperty("hcl3active", "i", "hcl3active", py_name="hcl3active"),
        DgsProperty("hcl4active", "i", "hcl4active", py_name="hcl4active"),
        DgsProperty("clenable", "i", "clenable", py_name="clenable"),
        DgsProperty("cltripstolockout", "i", "cltripstolockout", py_name="cltripstolockout"),
        DgsProperty("operationmode", "i", "operationmode", py_name="operationmode"),
        DgsProperty("starttimeframe", "i", "starttimeframe", py_name="starttimeframe"),
        DgsProperty("resettime", "r", "resettime", py_name="resettime"),
        DgsProperty("recltime1", "r", "recltime1", py_name="recltime1"),
        DgsProperty("recltime11ph", "r", "recltime11ph", py_name="recltime11ph"),
        DgsProperty("recltime2", "r", "recltime2", py_name="recltime2"),
        DgsProperty("recltime3", "r", "recltime3", py_name="recltime3"),
        DgsProperty("recltime4", "r", "recltime4", py_name="recltime4"),
        DgsProperty("recltime5", "r", "recltime5", py_name="recltime5"),
        DgsProperty("closingcomtime", "r", "closingcomtime", py_name="closingcomtime"),
        DgsProperty("clactivationt", "r", "clactivationt", py_name="clactivationt"),
        DgsProperty("clrecloseinterval", "r", "clrecloseinterval", py_name="clrecloseinterval"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the RelRecl settings.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.reclnotactive: int = 0
        self.grtripblock: int = 0
        self.SEFtripblock: int = 0
        self.TCC1op: int = 0
        self.oplockout: int = 0
        self.seqaccessory: int = 0
        self.maxseqcpsno: int = 0
        self.groundtripprec: int = 0
        self.SEFtriptolock: int = 0
        self.fasttripdisabl: int = 0
        self.fasttripdislock: int = 0
        self.hctrip1enable: int = 0
        self.hctrip2enable: int = 0
        self.hctrip3enable: int = 0
        self.hctrip4enable: int = 0
        self.hctrip5enable: int = 0
        self.hcl1active: int = 0
        self.hcl2active: int = 0
        self.hcl3active: int = 0
        self.hcl4active: int = 0
        self.clenable: int = 0
        self.cltripstolockout: int = 0
        self.operationmode: int = 0
        self.starttimeframe: int = 0
        self.resettime: float = 0.0
        self.recltime1: float = 0.0
        self.recltime11ph: float = 0.0
        self.recltime2: float = 0.0
        self.recltime3: float = 0.0
        self.recltime4: float = 0.0
        self.recltime5: float = 0.0
        self.closingcomtime: float = 0.0
        self.clactivationt: float = 0.0
        self.clrecloseinterval: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.ilogic: List[List[float | None]] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> RelRecl:
        """Parse the logic matrix and associated text.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed recloser.
        """
        parts: List[str] = split_dgs_line(line)
        obj: RelRecl = super().parse_line(line, header_map)
        rows: int = parse_dgs_size(dgs_get(parts, header_map, "ilogic:SIZEROW"))
        columns: int = parse_dgs_size(dgs_get(parts, header_map, "ilogic:SIZECOL"))
        if rows <= len(header_map) and columns <= len(header_map):
            obj.ilogic = parse_dgs_real_matrix(parts, header_map, "ilogic")
        else:
            pass
        return obj
