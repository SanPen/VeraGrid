# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, parse_dgs_string_vector, split_dgs_line



class ElmRes(DGSElement):
    """PowerFactory result configuration and referenced result objects."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'usedfor', 'FileType', 'iSchemeStatus', 'TpTetris', 'calTp', 'calTpSub', 'calTpTop', 'upd', 'rew', 'keyType', 'cab_meth', 'host_meth', 'df_meth', 'powpark_meth', 'powpark_sub', 'dbCalculationRunId', 'trg_pre', 'trg_post', 'trg_pmax', 'keyDouble', 'keyDouble1', 'monitorStep', 'gnrl_modif', 'cnttime', 'fold_id', 'root_id', 'pResElm', 'pResElm2', 'dbOdbcSettings', 'f_name', 'f_pcl', 'desc', 'cases', 'header', 'pXObjs', 'pObjs', 'pObjects', 'pXObjects', 'pObjects_label', 'pXObjects_label')
    element_type = "ElmRes"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("usedfor", "a:6", "usedfor", py_name="usedfor"),
        DgsProperty("FileType", "a:6", "FileType", py_name="FileType"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("TpTetris", "i", "TpTetris", py_name="TpTetris"),
        DgsProperty("calTp", "i", "calTp", py_name="calTp"),
        DgsProperty("calTpSub", "i", "calTpSub", py_name="calTpSub"),
        DgsProperty("calTpTop", "i", "calTpTop", py_name="calTpTop"),
        DgsProperty("upd", "i", "upd", py_name="upd"),
        DgsProperty("rew", "i", "rew", py_name="rew"),
        DgsProperty("keyType", "i", "keyType", py_name="keyType"),
        DgsProperty("cab_meth", "i", "cab_meth", py_name="cab_meth"),
        DgsProperty("host_meth", "i", "host_meth", py_name="host_meth"),
        DgsProperty("df_meth", "i", "df_meth", py_name="df_meth"),
        DgsProperty("powpark_meth", "i", "powpark_meth", py_name="powpark_meth"),
        DgsProperty("powpark_sub", "i", "powpark_sub", py_name="powpark_sub"),
        DgsProperty("dbCalculationRunId", "i", "dbCalculationRunId", py_name="dbCalculationRunId"),
        DgsProperty("trg_pre", "r", "trg_pre", py_name="trg_pre"),
        DgsProperty("trg_post", "r", "trg_post", py_name="trg_post"),
        DgsProperty("trg_pmax", "r", "trg_pmax", py_name="trg_pmax"),
        DgsProperty("keyDouble", "r", "keyDouble", py_name="keyDouble"),
        DgsProperty("keyDouble1", "r", "keyDouble1", py_name="keyDouble1"),
        DgsProperty("monitorStep", "r", "monitorStep", py_name="monitorStep"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("cnttime", "i", "cnttime", py_name="cnttime"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pResElm", "p", "pResElm", py_name="pResElm"),
        DgsProperty("pResElm2", "p", "pResElm2", py_name="pResElm2"),
        DgsProperty("dbOdbcSettings", "p", "dbOdbcSettings", py_name="dbOdbcSettings"),
        DgsProperty("f_name", "a", "f_name", py_name="f_name"),
        DgsProperty("f_pcl", "a", "f_pcl", py_name="f_pcl"),
    ]

    def __init__(self) -> None:
        """Initialize result configuration fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.usedfor: str = ""
        self.FileType: str = ""
        self.iSchemeStatus: int = 0
        self.TpTetris: int = 0
        self.calTp: int = 0
        self.calTpSub: int = 0
        self.calTpTop: int = 0
        self.upd: int = 0
        self.rew: int = 0
        self.keyType: int = 0
        self.cab_meth: int = 0
        self.host_meth: int = 0
        self.df_meth: int = 0
        self.powpark_meth: int = 0
        self.powpark_sub: int = 0
        self.dbCalculationRunId: int = 0
        self.trg_pre: float = 0.0
        self.trg_post: float = 0.0
        self.trg_pmax: float = 0.0
        self.keyDouble: float = 0.0
        self.keyDouble1: float = 0.0
        self.monitorStep: float = 0.0
        self.gnrl_modif: int = 0
        self.cnttime: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.pResElm: str | None = None
        self.pResElm2: str | None = None
        self.dbOdbcSettings: str | None = None
        self.f_name: str = ""
        self.f_pcl: str = ""
        self.desc: str = ""
        self.cases: str = ""
        self.header: str = ""
        self.pObjects_label: str = ""
        self.pXObjects_label: str = ""
        self.pXObjs: List[str | None] = list()
        self.pObjs: List[str | None] = list()
        self.pObjects: List[str | None] = list()
        self.pXObjects: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ElmRes:
        """Parse result text and sparse object reference vectors.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed result configuration.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ElmRes = super().parse_line(line, header_map)
        desc: str | None = parse_dgs_string_vector(parts, header_map, "desc")
        if desc is not None:
            obj.desc = desc
        else:
            pass
        cases: str | None = parse_dgs_string_vector(parts, header_map, "cases")
        if cases is not None:
            obj.cases = cases
        else:
            pass
        header: str | None = parse_dgs_string_vector(parts, header_map, "header")
        if header is not None:
            obj.header = header
        else:
            pass
        obj.pXObjs = parse_dgs_reference_vector(parts, header_map, "pXObjs")
        obj.pObjs = parse_dgs_reference_vector(parts, header_map, "pObjs")
        obj.pObjects = parse_dgs_reference_vector(parts, header_map, "pObjects")
        obj.pXObjects = parse_dgs_reference_vector(parts, header_map, "pXObjects")
        return obj
