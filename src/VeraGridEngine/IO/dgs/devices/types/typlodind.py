# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class TypLodind(DGSElement):
    """PowerFactory TypLodind source data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'cnm', 'manuf', 'appr_modby', 'iSchemeStatus', 'i_pure', 'i_csrc', 'appr_status', 'pgrd', 'scr', 's0', 'rd', 'xd', 'tm0', 'rsd', 'Tj', 'kpf', 'kqf', 'tm1', 'shape', 'scale', 'ushed', 'ureclose', 'preclose', 'kpu0', 'kpu1', 'kpu', 'kqu0', 'kqu1', 'kqu', 'aP', 'bP', 'aQ', 'bQ', 'udmax', 'udmin', 'gnrl_modif', 'appr_modif', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'desc', 'root_id', 'fcharrs', 'fcharls', 'fcharrd', 'fcharld', 'doc_id', "raw_pfd_payload")
    element_type = "TypLodind"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("cnm", "a:6", "cnm", py_name="cnm"),
        DgsProperty("manuf", "a:40", "manuf", py_name="manuf"),
        DgsProperty("appr_modby", "a:80", "appr_modby", py_name="appr_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("i_pure", "i", "i_pure", py_name="i_pure"),
        DgsProperty("i_csrc", "i", "i_csrc", py_name="i_csrc"),
        DgsProperty("appr_status", "i", "appr_status", py_name="appr_status"),
        DgsProperty("pgrd", "r", "pgrd", py_name="pgrd"),
        DgsProperty("scr", "r", "scr", py_name="scr"),
        DgsProperty("s0", "r", "s0", py_name="s0"),
        DgsProperty("rd", "r", "rd", py_name="rd"),
        DgsProperty("xd", "r", "xd", py_name="xd"),
        DgsProperty("tm0", "r", "tm0", py_name="tm0"),
        DgsProperty("rsd", "r", "rsd", py_name="rsd"),
        DgsProperty("Tj", "r", "Tj", py_name="Tj"),
        DgsProperty("kpf", "r", "kpf", py_name="kpf"),
        DgsProperty("kqf", "r", "kqf", py_name="kqf"),
        DgsProperty("tm1", "r", "tm1", py_name="tm1"),
        DgsProperty("shape", "r", "shape", py_name="shape"),
        DgsProperty("scale", "r", "scale", py_name="scale"),
        DgsProperty("ushed", "r", "ushed", py_name="ushed"),
        DgsProperty("ureclose", "r", "ureclose", py_name="ureclose"),
        DgsProperty("preclose", "r", "preclose", py_name="preclose"),
        DgsProperty("kpu0", "r", "kpu0", py_name="kpu0"),
        DgsProperty("kpu1", "r", "kpu1", py_name="kpu1"),
        DgsProperty("kpu", "r", "kpu", py_name="kpu"),
        DgsProperty("kqu0", "r", "kqu0", py_name="kqu0"),
        DgsProperty("kqu1", "r", "kqu1", py_name="kqu1"),
        DgsProperty("kqu", "r", "kqu", py_name="kqu"),
        DgsProperty("aP", "r", "aP", py_name="aP"),
        DgsProperty("bP", "r", "bP", py_name="bP"),
        DgsProperty("aQ", "r", "aQ", py_name="aQ"),
        DgsProperty("bQ", "r", "bQ", py_name="bQ"),
        DgsProperty("udmax", "r", "udmax", py_name="udmax"),
        DgsProperty("udmin", "r", "udmin", py_name="udmin"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("appr_modif", "i", "appr_modif", py_name="appr_modif"),
        DgsProperty("typemetadata_version", "a:2048", "typemetadata_version", py_name="typemetadata_version"),
        DgsProperty("typemetadata_key", "a:2048", "typemetadata_key", py_name="typemetadata_key"),
        DgsProperty("typemetadata_changeLog", "a:2048", "typemetadata_changeLog", py_name="typemetadata_changeLog"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("fcharrs", "p", "fcharrs", py_name="fcharrs"),
        DgsProperty("fcharls", "p", "fcharls", py_name="fcharls"),
        DgsProperty("fcharrd", "p", "fcharrd", py_name="fcharrd"),
        DgsProperty("fcharld", "p", "fcharld", py_name="fcharld"),
        DgsProperty("doc_id", "p", "doc_id", py_name="doc_id"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.cnm: str = ""
        self.manuf: str = ""
        self.appr_modby: str = ""
        self.iSchemeStatus: int = 0
        self.i_pure: int = 0
        self.i_csrc: int = 0
        self.appr_status: int = 0
        self.pgrd: float = 0.0
        self.scr: float = 0.0
        self.s0: float = 0.0
        self.rd: float = 0.0
        self.xd: float = 0.0
        self.tm0: float = 0.0
        self.rsd: float = 0.0
        self.Tj: float = 0.0
        self.kpf: float = 0.0
        self.kqf: float = 0.0
        self.tm1: float = 0.0
        self.shape: float = 0.0
        self.scale: float = 0.0
        self.ushed: float = 0.0
        self.ureclose: float = 0.0
        self.preclose: float = 0.0
        self.kpu0: float = 0.0
        self.kpu1: float = 0.0
        self.kpu: float = 0.0
        self.kqu0: float = 0.0
        self.kqu1: float = 0.0
        self.kqu: float = 0.0
        self.aP: float = 0.0
        self.bP: float = 0.0
        self.aQ: float = 0.0
        self.bQ: float = 0.0
        self.udmax: float = 0.0
        self.udmin: float = 0.0
        self.gnrl_modif: int = 0
        self.appr_modif: int = 0
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.desc: str = ""
        self.root_id: str | None = None
        self.fcharrs: str | None = None
        self.fcharls: str | None = None
        self.fcharrd: str | None = None
        self.fcharld: str | None = None
        self.doc_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> TypLodind:
        """Read source text without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: TypLodind = super().parse_line(line, header_map)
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
