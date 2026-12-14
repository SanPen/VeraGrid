# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, parse_dgs_string_vector, parse_dgs_text_array, split_dgs_line



class ComDpl(DGSElement):
    """PowerFactory DPL command, source text and parameter definitions."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "addoptions",
        "shortDesc",
        "version",
        "company",
        "author",
        "iSchemeStatus",
        "isRemoteScriptSet",
        "tempRemoteExec",
        "licenceExt",
        "order",
        "gnrl_modif",
        "modifytime",
        "digBuiltIn",
        "script_id",
        "sel_id",
        "obj",
        "typemetadata_version",
        "typemetadata_key",
        "typemetadata_changeLog",
        "xDesc",
        "xScript",
        "xNotes",
        "obj_name",
        "obj_desc",
        "IntType",
        "IntName",
        "IntExpr",
        "IntUnit",
        "IntDesc",
        "IntResType",
        "IntResName",
        "IntResExpr",
        "IntResDynModPar",
        "IntResUnit",
        "IntResDesc",
        "obj_id",
        "encScript",
        "encScriptExt",
        "dataExtBlob",
        "raw_pfd_payload",
    )
    element_type = "ComDpl"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("shortDesc", "a:120", "shortDesc", py_name="shortDesc"),
        DgsProperty("version", "a:70", "version", py_name="version"),
        DgsProperty("company", "a:70", "company", py_name="company"),
        DgsProperty("author", "a:70", "author", py_name="author"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("isRemoteScriptSet", "i", "isRemoteScriptSet", py_name="isRemoteScriptSet"),
        DgsProperty("tempRemoteExec", "i", "tempRemoteExec", py_name="tempRemoteExec"),
        DgsProperty("licenceExt", "i", "licenceExt", py_name="licenceExt"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("modifytime", "i", "modifytime", py_name="modifytime"),
        DgsProperty("digBuiltIn", "i", "digBuiltIn", py_name="digBuiltIn"),
        DgsProperty("script_id", "p", "script_id", py_name="script_id"),
        DgsProperty("sel_id", "p", "sel_id", py_name="sel_id"),
        DgsProperty("obj", "p", "obj", py_name="obj"),
    ]

    def __init__(self) -> None:
        """Initialize the script, parameter arrays and references.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.addoptions: str = ""
        self.shortDesc: str = ""
        self.version: str = ""
        self.company: str = ""
        self.author: str = ""
        self.iSchemeStatus: int = 0
        self.isRemoteScriptSet: int = 0
        self.tempRemoteExec: int = 0
        self.licenceExt: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.modifytime: int = 0
        self.digBuiltIn: int = 0
        self.script_id: str | None = None
        self.sel_id: str | None = None
        self.obj: str | None = None
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.xDesc: str = ""
        self.xScript: str = ""
        self.xNotes: str = ""
        self.obj_name: List[str] = list()
        self.obj_desc: List[str] = list()
        self.IntType: List[str] = list()
        self.IntName: List[str] = list()
        self.IntExpr: List[str] = list()
        self.IntUnit: List[str] = list()
        self.IntDesc: List[str] = list()
        self.IntResType: List[str] = list()
        self.IntResName: List[str] = list()
        self.IntResExpr: List[str] = list()
        self.IntResDynModPar: List[str] = list()
        self.IntResUnit: List[str] = list()
        self.IntResDesc: List[str] = list()
        self.obj_id: List[str | None] = list()
        self.encScript: bytes = bytes()
        self.encScriptExt: bytes = bytes()
        self.dataExtBlob: bytes = bytes()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComDpl:
        """Read script lines, parameter arrays and object references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed DPL command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComDpl = super().parse_line(line, header_map)
        obj.typemetadata_version = parse_dgs_string_vector(parts, header_map, "typemetadata_version") or ""
        obj.typemetadata_key = parse_dgs_string_vector(parts, header_map, "typemetadata_key") or ""
        obj.typemetadata_changeLog = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog") or ""
        obj.xDesc = parse_dgs_string_vector(parts, header_map, "xDesc") or ""
        obj.xScript = parse_dgs_string_vector(parts, header_map, "xScript") or ""
        obj.xNotes = parse_dgs_string_vector(parts, header_map, "xNotes") or ""
        obj.obj_name = parse_dgs_text_array(parts, header_map, "obj_name")
        obj.obj_desc = parse_dgs_text_array(parts, header_map, "obj_desc")
        obj.IntType = parse_dgs_text_array(parts, header_map, "IntType")
        obj.IntName = parse_dgs_text_array(parts, header_map, "IntName")
        obj.IntExpr = parse_dgs_text_array(parts, header_map, "IntExpr")
        obj.IntUnit = parse_dgs_text_array(parts, header_map, "IntUnit")
        obj.IntDesc = parse_dgs_text_array(parts, header_map, "IntDesc")
        obj.IntResType = parse_dgs_text_array(parts, header_map, "IntResType")
        obj.IntResName = parse_dgs_text_array(parts, header_map, "IntResName")
        obj.IntResExpr = parse_dgs_text_array(parts, header_map, "IntResExpr")
        obj.IntResDynModPar = parse_dgs_text_array(parts, header_map, "IntResDynModPar")
        obj.IntResUnit = parse_dgs_text_array(parts, header_map, "IntResUnit")
        obj.IntResDesc = parse_dgs_text_array(parts, header_map, "IntResDesc")
        obj.obj_id = parse_dgs_reference_vector(parts, header_map, "obj_id")
        return obj
