# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_bounded_float_vector, parse_dgs_float_vector, parse_dgs_reference_vector, parse_dgs_text_array, split_dgs_line



class ComPfdexport(DGSElement):
    """PowerFactory ComPfdexport export settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'g_targetbuild', 'iSchemeStatus', 'exportCurrentState', 'g_undo', 'exportModBy', 'exportExternalFiles', 'g_derivedFlat', 'format', 'g_formerbuild', 'order', 'gnrl_modif', 'codepage', 'g_file', 'root_id', "versionExport", "g_objects", "versionVersion", "cbExportPrjData", "cbAskForFiles", "cbFileExports", "fileNames", "raw_pfd_payload")
    element_type = "ComPfdexport"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("g_targetbuild", "a:80", "g_targetbuild", py_name="g_targetbuild"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("exportCurrentState", "i", "exportCurrentState", py_name="exportCurrentState"),
        DgsProperty("g_undo", "i", "g_undo", py_name="g_undo"),
        DgsProperty("exportModBy", "i", "exportModBy", py_name="exportModBy"),
        DgsProperty("exportExternalFiles", "i", "exportExternalFiles", py_name="exportExternalFiles"),
        DgsProperty("g_derivedFlat", "i", "g_derivedFlat", py_name="g_derivedFlat"),
        DgsProperty("format", "i", "format", py_name="format"),
        DgsProperty("g_formerbuild", "i", "g_formerbuild", py_name="g_formerbuild"),
        DgsProperty("cbExportPrjData", "i", "cbExportPrjData", py_name="cbExportPrjData", optional=True),
        DgsProperty("cbAskForFiles", "i", "cbAskForFiles", py_name="cbAskForFiles", optional=True),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("codepage", "a:2048", "codepage", py_name="codepage", optional=True),
        DgsProperty("g_file", "a:2048", "g_file", py_name="g_file"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize source export settings.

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
        self.g_targetbuild: str = ""
        self.iSchemeStatus: int = 0
        self.exportCurrentState: int = 0
        self.g_undo: int = 0
        self.exportModBy: int = 0
        self.exportExternalFiles: int = 0
        self.g_derivedFlat: int = 0
        self.format: int = 0
        self.g_formerbuild: int = 0
        self.cbExportPrjData: int | None = None
        self.cbAskForFiles: int | None = None
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.codepage: str | None = None
        self.g_file: str = ""
        self.root_id: str | None = None
        self.versionExport: List[float | None] = list()
        self.g_objects: List[str | None] = list()
        self.versionVersion: List[str | None] = list()
        self.cbFileExports: List[float | None] | None = None
        self.fileNames: List[str] | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComPfdexport:
        """Read stored paths and selections.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed export settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComPfdexport = super().parse_line(line, header_map)
        obj.versionExport = parse_dgs_bounded_float_vector(parts, header_map, "versionExport", len(header_map))
        obj.g_objects = parse_dgs_reference_vector(parts, header_map, "g_objects")
        obj.versionVersion = parse_dgs_reference_vector(parts, header_map, "versionVersion")
        raw_export_count: str | None = dgs_get(parts, header_map, "cbFileExports:SIZEROW")
        if raw_export_count == "*" or (raw_export_count in (None, "") and infer_dgs_vector_size(header_map, "cbFileExports") == 0):
            obj.cbFileExports = None
        else:
            obj.cbFileExports = parse_dgs_float_vector(parts, header_map, "cbFileExports")
        raw_file_count: str | None = dgs_get(parts, header_map, "fileNames:SIZEROW")
        if raw_file_count == "*" or (raw_file_count in (None, "") and infer_dgs_vector_size(header_map, "fileNames") == 0):
            obj.fileNames = None
        else:
            obj.fileNames = parse_dgs_text_array(parts, header_map, "fileNames")
        raw_codepage: str | None = dgs_get(parts, header_map, "codepage")
        if raw_codepage is not None and raw_codepage != "*":
            obj.codepage = raw_codepage
        else:
            pass
        raw_g_file: str | None = dgs_get(parts, header_map, "g_file")
        if raw_g_file is not None and raw_g_file != "*":
            obj.g_file = raw_g_file
        else:
            pass
        return obj
