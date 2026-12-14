# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_float_vector, split_dgs_line



class TypAsm(DGSElement):
    """PowerFactory induction machine type."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'manuf', 'appr_modby', 'iSchemeStatus', 'nppol', 'istt', 'nkutp', 'nslty', 'i_x1stb', 'i_x2stb', 'i_rrttb', 'i_mode', 'i_trans', 'iansitp', 'appr_status', 'sgn', 'ugn', 'cosn', 'aiazn', 'tag', 'xm', 'rtox', 'xtor', 'xdss', 'rstr', 'rrtr', 'x1s', 'x2s', 'x1smn', 'x1smx', 'x2smn', 'x2smx', 'frequ', 'pgn', 'anend', 'aslkp', 'asstl', 'amazn', 'amkzn', 'amstl', 'coazn', 'effic', 'iinrush', 'Tinrush', 'Tcold', 'Thot', 'gnrl_modif', 'appr_modif', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'desc', 'root_id', 'fcharrstr', 'fcharlss', 'doc_id', "rrttb", "x1stb", "x2stb", "raw_pfd_payload")
    element_type = "TypAsm"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("manuf", "a:40", "manuf", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("nppol", "i", "nppol", py_name="nppol"),
        DgsProperty("istt", "i", "istt", py_name="istt"),
        DgsProperty("nkutp", "i", "nkutp", py_name="nkutp"),
        DgsProperty("nslty", "i", "nslty", py_name="nslty"),
        DgsProperty("i_x1stb", "i", "i_x1stb", py_name="i_x1stb"),
        DgsProperty("i_x2stb", "i", "i_x2stb", py_name="i_x2stb"),
        DgsProperty("i_rrttb", "i", "i_rrttb", py_name="i_rrttb"),
        DgsProperty("i_mode", "i", "i_mode", py_name="i_mode"),
        DgsProperty("i_trans", "i", "i_trans", py_name="i_trans"),
        DgsProperty("iansitp", "i", "iansitp", py_name="iansitp"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("sgn", "r", "sgn", py_name="sgn"),
        DgsProperty("ugn", "r", "ugn", py_name="ugn"),
        DgsProperty("cosn", "r", "cosn", py_name="cosn"),
        DgsProperty("aiazn", "r", "aiazn", py_name="aiazn"),
        DgsProperty("tag", "r", "tag", py_name="tag"),
        DgsProperty("xm", "r", "xm", py_name="xm"),
        DgsProperty("rtox", "r", "rtox", py_name="rtox"),
        DgsProperty("xtor", "r", "xtor", py_name="xtor"),
        DgsProperty("xdss", "r", "xdss", py_name="xdss"),
        DgsProperty("rstr", "r", "rstr", py_name="rstr"),
        DgsProperty("rrtr", "r", "rrtr", py_name="rrtr"),
        DgsProperty("x1s", "r", "x1s", py_name="x1s"),
        DgsProperty("x2s", "r", "x2s", py_name="x2s"),
        DgsProperty("x1smn", "r", "x1smn", py_name="x1smn"),
        DgsProperty("x1smx", "r", "x1smx", py_name="x1smx"),
        DgsProperty("x2smn", "r", "x2smn", py_name="x2smn"),
        DgsProperty("x2smx", "r", "x2smx", py_name="x2smx"),
        DgsProperty("frequ", "r", "frequ", py_name="frequ"),
        DgsProperty("pgn", "r", "pgn", py_name="pgn"),
        DgsProperty("anend", "r", "anend", py_name="anend"),
        DgsProperty("aslkp", "r", "aslkp", py_name="aslkp"),
        DgsProperty("asstl", "r", "asstl", py_name="asstl"),
        DgsProperty("amazn", "r", "amazn", py_name="amazn"),
        DgsProperty("amkzn", "r", "amkzn", py_name="amkzn"),
        DgsProperty("amstl", "r", "amstl", py_name="amstl"),
        DgsProperty("coazn", "r", "coazn", py_name="coazn"),
        DgsProperty("effic", "r", "effic", py_name="effic"),
        DgsProperty("iinrush", "r", "iinrush", py_name="iinrush"),
        DgsProperty("Tinrush", "r", "Tinrush", py_name="Tinrush"),
        DgsProperty("Tcold", "r", "Tcold", py_name="Tcold"),
        DgsProperty("Thot", "r", "Thot", py_name="Thot"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("typemetadata_version", "a:2048", "typemetadata_version", py_name="typemetadata_version"),
        DgsProperty("typemetadata_key", "a:2048", "typemetadata_key", py_name="typemetadata_key"),
        DgsProperty("typemetadata_changeLog", "a:2048", "typemetadata_changeLog", py_name="typemetadata_changeLog"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("fcharrstr", "p", "fcharrstr", py_name="fcharrstr"),
        DgsProperty("fcharlss", "p", "fcharlss", py_name="fcharlss"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize machine type settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.nppol: int = 0
        self.istt: int = 0
        self.nkutp: int = 0
        self.nslty: int = 0
        self.i_x1stb: int = 0
        self.i_x2stb: int = 0
        self.i_rrttb: int = 0
        self.i_mode: int = 0
        self.i_trans: int = 0
        self.iansitp: int = 0
        self.appr_status: int = 0
        self.sgn: float = 0.0
        self.ugn: float = 0.0
        self.cosn: float = 0.0
        self.aiazn: float = 0.0
        self.tag: float = 0.0
        self.xm: float = 0.0
        self.rtox: float = 0.0
        self.xtor: float = 0.0
        self.xdss: float = 0.0
        self.rstr: float = 0.0
        self.rrtr: float = 0.0
        self.x1s: float = 0.0
        self.x2s: float = 0.0
        self.x1smn: float = 0.0
        self.x1smx: float = 0.0
        self.x2smn: float = 0.0
        self.x2smx: float = 0.0
        self.frequ: float = 0.0
        self.pgn: float = 0.0
        self.anend: float = 0.0
        self.aslkp: float = 0.0
        self.asstl: float = 0.0
        self.amazn: float = 0.0
        self.amkzn: float = 0.0
        self.amstl: float = 0.0
        self.coazn: float = 0.0
        self.effic: float = 0.0
        self.iinrush: float = 0.0
        self.Tinrush: float = 0.0
        self.Tcold: float = 0.0
        self.Thot: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.fcharrstr: str | None = None
        self.fcharlss: str | None = None
        self.doc_id: str | None = None
        self.rrttb: List[float | None] = list()
        self.x1stb: List[float | None] = list()
        self.x2stb: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypAsm:
        """Read stored machine arrays and metadata.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed machine type.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypAsm = super().parse_line(line, header_map)
        obj.rrttb = parse_dgs_float_vector(parts, header_map, "rrttb")
        obj.x1stb = parse_dgs_float_vector(parts, header_map, "x1stb")
        obj.x2stb = parse_dgs_float_vector(parts, header_map, "x2stb")
        raw_typemetadata_version: str | None = dgs_get(parts, header_map, "typemetadata_version")
        if raw_typemetadata_version is not None and raw_typemetadata_version != "*":
            obj.typemetadata_version = raw_typemetadata_version
        else:
            pass
        raw_typemetadata_key: str | None = dgs_get(parts, header_map, "typemetadata_key")
        if raw_typemetadata_key is not None and raw_typemetadata_key != "*":
            obj.typemetadata_key = raw_typemetadata_key
        else:
            pass
        raw_typemetadata_changeLog: str | None = dgs_get(parts, header_map, "typemetadata_changeLog")
        if raw_typemetadata_changeLog is not None and raw_typemetadata_changeLog != "*":
            obj.typemetadata_changeLog = raw_typemetadata_changeLog
        else:
            pass
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj
