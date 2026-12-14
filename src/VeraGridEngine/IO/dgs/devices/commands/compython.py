# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, parse_dgs_string_vector, parse_dgs_text_array, split_dgs_line



class ComPython(DGSElement):
    """PowerFactory Python command and its interface definitions."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'shortDesc', 'version', 'company', 'author', 'iSchemeStatus', 'isRemoteScriptSet', 'tempRemoteExec', 'scriptSourceChoice', 'interfaceVersion', 'order', 'gnrl_modif', 'modifytime', 'digBuiltIn', 'fold_id', 'root_id', 'script_id', 'filePath', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'xScript', 'xDesc', 'xNotes', 'IntType', 'IntName', 'IntExpr', 'IntUnit', 'IntDesc', 'obj_name', 'obj_desc', 'IntResType', 'IntResName', 'IntResExpr', 'IntResUnit', 'IntResDesc', 'obj_id', 'dataExtBlob', 'raw_pfd_payload')
    element_type = "ComPython"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("shortDesc", "a:120", "shortDesc", py_name="shortDesc"),
        DgsProperty("version", "a:20", "version", py_name="version"),
        DgsProperty("company", "a:60", "company", py_name="company"),
        DgsProperty("author", "a:60", "author", py_name="author"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("isRemoteScriptSet", "i", "isRemoteScriptSet", py_name="isRemoteScriptSet"),
        DgsProperty("tempRemoteExec", "i", "tempRemoteExec", py_name="tempRemoteExec"),
        DgsProperty("scriptSourceChoice", "i", "scriptSourceChoice", py_name="scriptSourceChoice"),
        DgsProperty("interfaceVersion", "i", "interfaceVersion", py_name="interfaceVersion"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("modifytime", "i", "modifytime", py_name="modifytime"),
        DgsProperty("digBuiltIn", "i", "digBuiltIn", py_name="digBuiltIn"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("script_id", "p", "script_id", py_name="script_id"),
        DgsProperty("filePath", "a", "filePath", py_name="filePath"),
    ]

    def __init__(self) -> None:
        """Initialize Python command fields.

        :return: None.
        """
        self.ID: str = ""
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
        self.scriptSourceChoice: int = 0
        self.interfaceVersion: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.modifytime: int = 0
        self.digBuiltIn: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.script_id: str | None = None
        self.filePath: str = ""
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.xScript: str = ""
        self.xDesc: str = ""
        self.xNotes: str = ""
        self.IntType: List[str] = list()
        self.IntName: List[str] = list()
        self.IntExpr: List[str] = list()
        self.IntUnit: List[str] = list()
        self.IntDesc: List[str] = list()
        self.obj_name: List[str] = list()
        self.obj_desc: List[str] = list()
        self.IntResType: List[str] = list()
        self.IntResName: List[str] = list()
        self.IntResExpr: List[str] = list()
        self.IntResUnit: List[str] = list()
        self.IntResDesc: List[str] = list()
        self.obj_id: List[str | None] = list()
        self.dataExtBlob: bytes = bytes()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComPython:
        """Parse script text, interface arrays and references.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed Python command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComPython = super().parse_line(line, header_map)
        typemetadata_version_text: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_version")
        if typemetadata_version_text is not None:
            obj.typemetadata_version = typemetadata_version_text
        else:
            pass
        typemetadata_key_text: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_key")
        if typemetadata_key_text is not None:
            obj.typemetadata_key = typemetadata_key_text
        else:
            pass
        typemetadata_changeLog_text: str | None = parse_dgs_string_vector(parts, header_map, "typemetadata_changeLog")
        if typemetadata_changeLog_text is not None:
            obj.typemetadata_changeLog = typemetadata_changeLog_text
        else:
            pass
        xScript_text: str | None = parse_dgs_string_vector(parts, header_map, "xScript")
        if xScript_text is not None:
            obj.xScript = xScript_text
        else:
            pass
        xDesc_text: str | None = parse_dgs_string_vector(parts, header_map, "xDesc")
        if xDesc_text is not None:
            obj.xDesc = xDesc_text
        else:
            pass
        xNotes_text: str | None = parse_dgs_string_vector(parts, header_map, "xNotes")
        if xNotes_text is not None:
            obj.xNotes = xNotes_text
        else:
            pass
        obj.IntType = parse_dgs_text_array(parts, header_map, "IntType")
        obj.IntName = parse_dgs_text_array(parts, header_map, "IntName")
        obj.IntExpr = parse_dgs_text_array(parts, header_map, "IntExpr")
        obj.IntUnit = parse_dgs_text_array(parts, header_map, "IntUnit")
        obj.IntDesc = parse_dgs_text_array(parts, header_map, "IntDesc")
        obj.obj_name = parse_dgs_text_array(parts, header_map, "obj_name")
        obj.obj_desc = parse_dgs_text_array(parts, header_map, "obj_desc")
        obj.IntResType = parse_dgs_text_array(parts, header_map, "IntResType")
        obj.IntResName = parse_dgs_text_array(parts, header_map, "IntResName")
        obj.IntResExpr = parse_dgs_text_array(parts, header_map, "IntResExpr")
        obj.IntResUnit = parse_dgs_text_array(parts, header_map, "IntResUnit")
        obj.IntResDesc = parse_dgs_text_array(parts, header_map, "IntResDesc")
        obj.obj_id = parse_dgs_reference_vector(parts, header_map, "obj_id")
        return obj
