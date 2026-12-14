# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_text_array, split_dgs_line



class ComExport(DGSElement):
    """PowerFactory DGS export settings and source references."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'encoding', 'dbServer', 'dbDatabase', 'dbSchema', 'dbUser', 'dbDriverName', 'dbAddParam', 'tablePrefix', 'tableSuffix', 'dgsVer', 'datasetLabel', 'datasetDesc', 'globTypeLabel', 'locTypeLabel', 'boundLabel', 'otherLabel', 'iSchemeStatus', 'compression', 'iopt_style', 'indentSize', 'iopt_noxsd', 'iopt_schema', 'iopt_res', 'iopt_op', 'iopt_per', 'iopt_ih', 'iopt_tablenm', 'iopt_base', 'iopt_exteral', 'iopt_grid', 'iopt_grp', 'iopt_cub', 'iopt_comment', 'dgsFormatIdx', 'useOpColumn', 'iopt_update', 'useDataset', 'useDatapart', 'order', 'gnrl_modif', 'fFile', 'root_id', 'pDatabase', 'pRes', 'pWhitelist', 'pBlacklist', 'pPer', 'pOp', 'pDpl', 'globTypeLib', "generalKey", "generalValue", "raw_pfd_payload")
    element_type = "ComExport"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("encoding", "a:40", "encoding", py_name="encoding"),
        DgsProperty("dbServer", "a:512", "dbServer", py_name="dbServer"),
        DgsProperty("dbDatabase", "a:512", "dbDatabase", py_name="dbDatabase"),
        DgsProperty("dbSchema", "a:512", "dbSchema", py_name="dbSchema"),
        DgsProperty("dbUser", "a:512", "dbUser", py_name="dbUser"),
        DgsProperty("dbDriverName", "a:512", "dbDriverName", py_name="dbDriverName"),
        DgsProperty("dbAddParam", "a:512", "dbAddParam", py_name="dbAddParam"),
        DgsProperty("tablePrefix", "a:512", "tablePrefix", py_name="tablePrefix"),
        DgsProperty("tableSuffix", "a:512", "tableSuffix", py_name="tableSuffix"),
        DgsProperty("dgsVer", "a:10", "dgsVer", py_name="dgsVer"),
        DgsProperty("datasetLabel", "a:80", "datasetLabel", py_name="datasetLabel"),
        DgsProperty("datasetDesc", "a:512", "datasetDesc", py_name="datasetDesc"),
        DgsProperty("globTypeLabel", "a:80", "globTypeLabel", py_name="globTypeLabel"),
        DgsProperty("locTypeLabel", "a:80", "locTypeLabel", py_name="locTypeLabel"),
        DgsProperty("boundLabel", "a:512", "boundLabel", py_name="boundLabel"),
        DgsProperty("otherLabel", "a:512", "otherLabel", py_name="otherLabel"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("compression", "i", "compression", py_name="compression"),
        DgsProperty("iopt_style", "i", "iopt_style", py_name="iopt_style"),
        DgsProperty("indentSize", "i", "indentSize", py_name="indentSize"),
        DgsProperty("iopt_noxsd", "i", "iopt_noxsd", py_name="iopt_noxsd"),
        DgsProperty("iopt_schema", "i", "iopt_schema", py_name="iopt_schema"),
        DgsProperty("iopt_res", "i", "iopt_res", py_name="iopt_res"),
        DgsProperty("iopt_op", "i", "iopt_op", py_name="iopt_op"),
        DgsProperty("iopt_per", "i", "iopt_per", py_name="iopt_per"),
        DgsProperty("iopt_ih", "i", "iopt_ih", py_name="iopt_ih"),
        DgsProperty("iopt_tablenm", "i", "iopt_tablenm", py_name="iopt_tablenm"),
        DgsProperty("iopt_base", "i", "iopt_base", py_name="iopt_base"),
        DgsProperty("iopt_exteral", "i", "iopt_exteral", py_name="iopt_exteral"),
        DgsProperty("iopt_grid", "i", "iopt_grid", py_name="iopt_grid"),
        DgsProperty("iopt_grp", "i", "iopt_grp", py_name="iopt_grp"),
        DgsProperty("iopt_cub", "i", "iopt_cub", py_name="iopt_cub"),
        DgsProperty("iopt_comment", "i", "iopt_comment", py_name="iopt_comment"),
        DgsProperty("dgsFormatIdx", "i", "dgsFormatIdx", py_name="dgsFormatIdx"),
        DgsProperty("useOpColumn", "i", "useOpColumn", py_name="useOpColumn"),
        DgsProperty("iopt_update", "i", "iopt_update", py_name="iopt_update"),
        DgsProperty("useDataset", "i", "useDataset", py_name="useDataset"),
        DgsProperty("useDatapart", "i", "useDatapart", py_name="useDatapart"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fFile", "a:2048", "fFile", py_name="fFile"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pDatabase", "p", "pDatabase", py_name="pDatabase"),
        DgsProperty("pRes", "p", "pRes", py_name="pRes"),
        DgsProperty("pWhitelist", "p", "pWhitelist", py_name="pWhitelist"),
        DgsProperty("pBlacklist", "p", "pBlacklist", py_name="pBlacklist"),
        DgsProperty("pPer", "p", "pPer", py_name="pPer"),
        DgsProperty("pOp", "p", "pOp", py_name="pOp"),
        DgsProperty("pDpl", "p", "pDpl", py_name="pDpl"),
        DgsProperty("globTypeLib", "p", "globTypeLib", py_name="globTypeLib"),
    ]

    def __init__(self) -> None:
        """Initialize export settings.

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
        self.encoding: str = ""
        self.dbServer: str = ""
        self.dbDatabase: str = ""
        self.dbSchema: str = ""
        self.dbUser: str = ""
        self.dbDriverName: str = ""
        self.dbAddParam: str = ""
        self.tablePrefix: str = ""
        self.tableSuffix: str = ""
        self.dgsVer: str = ""
        self.datasetLabel: str = ""
        self.datasetDesc: str = ""
        self.globTypeLabel: str = ""
        self.locTypeLabel: str = ""
        self.boundLabel: str = ""
        self.otherLabel: str = ""
        self.iSchemeStatus: int = 0
        self.compression: int = 0
        self.iopt_style: int = 0
        self.indentSize: int = 0
        self.iopt_noxsd: int = 0
        self.iopt_schema: int = 0
        self.iopt_res: int = 0
        self.iopt_op: int = 0
        self.iopt_per: int = 0
        self.iopt_ih: int = 0
        self.iopt_tablenm: int = 0
        self.iopt_base: int = 0
        self.iopt_exteral: int = 0
        self.iopt_grid: int = 0
        self.iopt_grp: int = 0
        self.iopt_cub: int = 0
        self.iopt_comment: int = 0
        self.dgsFormatIdx: int = 0
        self.useOpColumn: int = 0
        self.iopt_update: int = 0
        self.useDataset: int = 0
        self.useDatapart: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.fFile: str = ""
        self.root_id: str | None = None
        self.pDatabase: str | None = None
        self.pRes: str | None = None
        self.pWhitelist: str | None = None
        self.pBlacklist: str | None = None
        self.pPer: str | None = None
        self.pOp: str | None = None
        self.pDpl: str | None = None
        self.globTypeLib: str | None = None
        self.generalKey: List[str] = list()
        self.generalValue: List[str] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComExport:
        """Read the export path and general string arrays.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed export command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComExport = super().parse_line(line, header_map)
        raw_path: str | None = dgs_get(parts, header_map, "fFile")
        if raw_path is not None and raw_path != "*":
            obj.fFile = raw_path
        else:
            pass
        obj.generalKey = parse_dgs_text_array(parts, header_map, "generalKey")
        obj.generalValue = parse_dgs_text_array(parts, header_map, "generalValue")
        return obj
