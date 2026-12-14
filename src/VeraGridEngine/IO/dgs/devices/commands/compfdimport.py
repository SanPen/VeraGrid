# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_text_array, split_dgs_line



class ComPfdimport(DGSElement):
    """PowerFactory ComPfdimport file command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'g_creator', 'g_version', 'iSchemeStatus', 'g_noprjs', 'g_noobjs', 'activatePrj', 'order', 'gnrl_modif', 'g_created', 'g_contents', 'g_path', 'g_selectedFiles', 'codepage', 'g_refs', 'g_licinfo', 'g_file', 'root_id', 'g_target', "cbFileImports", "fileNames", "raw_pfd_payload")
    element_type = "ComPfdimport"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("g_creator", "a:80", "g_creator", py_name="g_creator"),
        DgsProperty("g_version", "a:80", "g_version", py_name="g_version"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("g_noprjs", "i", "g_noprjs", py_name="g_noprjs"),
        DgsProperty("g_noobjs", "i", "g_noobjs", py_name="g_noobjs"),
        DgsProperty("activatePrj", "i", "activatePrj", py_name="activatePrj"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("g_created", "i", "g_created", py_name="g_created"),
        DgsProperty("g_contents", "a:2048", "g_contents", py_name="g_contents"),
        DgsProperty("g_path", "a:2048", "g_path", py_name="g_path"),
        DgsProperty("g_selectedFiles", "a:2048", "g_selectedFiles", py_name="g_selectedFiles", optional=True),
        DgsProperty("codepage", "a:2048", "codepage", py_name="codepage"),
        DgsProperty("g_refs", "a:2048", "g_refs", py_name="g_refs"),
        DgsProperty("g_licinfo", "a:2048", "g_licinfo", py_name="g_licinfo"),
        DgsProperty("g_file", "a:2048", "g_file", py_name="g_file"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("g_target", "p", "g_target", py_name="g_target"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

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
        self.g_creator: str = ""
        self.g_version: str = ""
        self.iSchemeStatus: int = 0
        self.g_noprjs: int = 0
        self.g_noobjs: int = 0
        self.activatePrj: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.g_created: int = 0
        self.g_contents: str = ""
        self.g_path: str = ""
        self.g_selectedFiles: str | None = None
        self.codepage: str = ""
        self.g_refs: str = ""
        self.g_licinfo: str = ""
        self.g_file: str = ""
        self.root_id: str | None = None
        self.g_target: str | None = None
        self.cbFileImports: List[float | None] | None = list()
        self.fileNames: List[str] | None = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComPfdimport:
        """Read file paths and stored text without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed file command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComPfdimport = super().parse_line(line, header_map)
        raw_g_contents: str | None = dgs_get(parts, header_map, "g_contents")
        if raw_g_contents is not None and raw_g_contents != "*":
            obj.g_contents = raw_g_contents
        else:
            pass
        raw_g_path: str | None = dgs_get(parts, header_map, "g_path")
        if raw_g_path is not None and raw_g_path != "*":
            obj.g_path = raw_g_path
        else:
            pass
        raw_g_selectedFiles: str | None = dgs_get(parts, header_map, "g_selectedFiles")
        if raw_g_selectedFiles is not None and raw_g_selectedFiles not in ("", "*"):
            obj.g_selectedFiles = raw_g_selectedFiles
        else:
            pass
        raw_codepage: str | None = dgs_get(parts, header_map, "codepage")
        if raw_codepage is not None and raw_codepage != "*":
            obj.codepage = raw_codepage
        else:
            pass
        raw_g_refs: str | None = dgs_get(parts, header_map, "g_refs")
        if raw_g_refs is not None and raw_g_refs != "*":
            obj.g_refs = raw_g_refs
        else:
            pass
        raw_g_licinfo: str | None = dgs_get(parts, header_map, "g_licinfo")
        if raw_g_licinfo is not None and raw_g_licinfo != "*":
            obj.g_licinfo = raw_g_licinfo
        else:
            pass
        raw_g_file: str | None = dgs_get(parts, header_map, "g_file")
        if raw_g_file is not None and raw_g_file != "*":
            obj.g_file = raw_g_file
        else:
            pass
        raw_import_count: str | None = dgs_get(parts, header_map, "cbFileImports:SIZEROW")
        if raw_import_count == "*" or (raw_import_count in (None, "") and infer_dgs_vector_size(header_map, "cbFileImports") == 0):
            obj.cbFileImports = None
        else:
            obj.cbFileImports = parse_dgs_float_vector(parts, header_map, "cbFileImports")
        raw_file_count: str | None = dgs_get(parts, header_map, "fileNames:SIZEROW")
        if raw_file_count == "*" or (raw_file_count in (None, "") and infer_dgs_vector_size(header_map, "fileNames") == 0):
            obj.fileNames = None
        else:
            obj.fileNames = parse_dgs_text_array(parts, header_map, "fileNames")
        return obj
