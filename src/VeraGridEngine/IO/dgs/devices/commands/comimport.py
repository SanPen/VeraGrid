# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_text_array, split_dgs_line



class ComImport(DGSElement):
    """PowerFactory ComImport command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'targname', 'dbServer', 'dbDatabase', 'dbSchema', 'dbUser', 'dbDriverName', 'dbAddParam', 'datasetLabel', 'datapartLabel', 'iSchemeStatus', 'iopt_prj', 'dgsFormatIdx', 'iopt_noxsd', 'iopt_schema', 'useDataset', 'useDatapart', 'iopt_fkey', 'iopt_cpylib', 'iopt_switch', 'iopt_check', 'openGraphics', 'order', 'gnrl_modif', 'datapartLabels', 'fFile', 'root_id', 'targpath', 'prjTemplate', 'pAddPrj', 'pDatabase', 'predeflib', 'globTypeLib', "generalKey", "generalValue", "raw_pfd_payload")
    element_type = "ComImport"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("targname", "a:80", "targname", py_name="targname"),
        DgsProperty("dbServer", "a:512", "dbServer", py_name="dbServer"),
        DgsProperty("dbDatabase", "a:512", "dbDatabase", py_name="dbDatabase"),
        DgsProperty("dbSchema", "a:512", "dbSchema", py_name="dbSchema"),
        DgsProperty("dbUser", "a:512", "dbUser", py_name="dbUser"),
        DgsProperty("dbDriverName", "a:512", "dbDriverName", py_name="dbDriverName"),
        DgsProperty("dbAddParam", "a:512", "dbAddParam", py_name="dbAddParam"),
        DgsProperty("datasetLabel", "a:80", "datasetLabel", py_name="datasetLabel"),
        DgsProperty("datapartLabel", "a:80", "datapartLabel", py_name="datapartLabel"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_prj", "i", "iopt_prj", py_name="iopt_prj"),
        DgsProperty("dgsFormatIdx", "i", "dgsFormatIdx", py_name="dgsFormatIdx"),
        DgsProperty("iopt_noxsd", "i", "iopt_noxsd", py_name="iopt_noxsd"),
        DgsProperty("iopt_schema", "i", "iopt_schema", py_name="iopt_schema"),
        DgsProperty("useDataset", "i", "useDataset", py_name="useDataset"),
        DgsProperty("useDatapart", "i", "useDatapart", py_name="useDatapart"),
        DgsProperty("iopt_fkey", "i", "iopt_fkey", py_name="iopt_fkey"),
        DgsProperty("iopt_cpylib", "i", "iopt_cpylib", py_name="iopt_cpylib"),
        DgsProperty("iopt_switch", "i", "iopt_switch", py_name="iopt_switch"),
        DgsProperty("iopt_check", "i", "iopt_check", py_name="iopt_check"),
        DgsProperty("openGraphics", "i", "openGraphics", py_name="openGraphics"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("datapartLabels", "a:2048", "datapartLabels", py_name="datapartLabels"),
        DgsProperty("fFile", "a:2048", "fFile", py_name="fFile"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("targpath", "p", "targpath", py_name="targpath"),
        DgsProperty("prjTemplate", "p", "prjTemplate", py_name="prjTemplate"),
        DgsProperty("pAddPrj", "p", "pAddPrj", py_name="pAddPrj"),
        DgsProperty("pDatabase", "p", "pDatabase", py_name="pDatabase"),
        DgsProperty("predeflib", "p", "predeflib", py_name="predeflib"),
        DgsProperty("globTypeLib", "p", "globTypeLib", py_name="globTypeLib"),
    ]

    def __init__(self) -> None:
        """Initialize command fields.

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
        self.targname: str = ""
        self.dbServer: str = ""
        self.dbDatabase: str = ""
        self.dbSchema: str = ""
        self.dbUser: str = ""
        self.dbDriverName: str = ""
        self.dbAddParam: str = ""
        self.datasetLabel: str = ""
        self.datapartLabel: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_prj: int = 0
        self.dgsFormatIdx: int = 0
        self.iopt_noxsd: int = 0
        self.iopt_schema: int = 0
        self.useDataset: int = 0
        self.useDatapart: int = 0
        self.iopt_fkey: int = 0
        self.iopt_cpylib: int = 0
        self.iopt_switch: int = 0
        self.iopt_check: int = 0
        self.openGraphics: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.datapartLabels: str = ""
        self.fFile: str = ""
        self.root_id: str | None = None
        self.targpath: str | None = None
        self.prjTemplate: str | None = None
        self.pAddPrj: str | None = None
        self.pDatabase: str | None = None
        self.predeflib: str | None = None
        self.globTypeLib: str | None = None
        self.generalKey: List[str] = list()
        self.generalValue: List[str] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComImport:
        """Read the stored command text without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComImport = super().parse_line(line, header_map)
        raw_datapartLabels: str | None = dgs_get(parts, header_map, "datapartLabels")
        if raw_datapartLabels is not None and raw_datapartLabels != "*":
            obj.datapartLabels = raw_datapartLabels
        else:
            pass
        raw_fFile: str | None = dgs_get(parts, header_map, "fFile")
        if raw_fFile is not None and raw_fFile != "*":
            obj.fFile = raw_fFile
        else:
            pass
        obj.generalKey = parse_dgs_text_array(parts, header_map, "generalKey")
        obj.generalValue = parse_dgs_text_array(parts, header_map, "generalValue")
        return obj
