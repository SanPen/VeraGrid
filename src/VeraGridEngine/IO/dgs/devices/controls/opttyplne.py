# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgsoption import DgsOption
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class OptTyplne(DgsOption):
    """PowerFactory OptTyplne option settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'ioxl_', 'iobc_', 'iotg_', 'ibc0_', 'iSchemeStatus', 'gnrl_modif', 'typemetadata_version', 'typemetadata_key', 'typemetadata_changeLog', 'root_id', "raw_pfd_payload")
    element_type = "OptTyplne"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('ioxl_', 200), ('iobc_', 200), ('iotg_', 200), ('ibc0_', 200), ('iSchemeStatus', 101), ('gnrl_modif', 104), ('typemetadata_version', 302), ('typemetadata_key', 302), ('typemetadata_changeLog', 302), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("ioxl_", "a:6", "ioxl_", py_name="ioxl_"),
        DgsProperty("iobc_", "a:6", "iobc_", py_name="iobc_"),
        DgsProperty("iotg_", "a:6", "iotg_", py_name="iotg_"),
        DgsProperty("ibc0_", "a:6", "ibc0_", py_name="ibc0_"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typemetadata_version", "a:2048", "typemetadata_version", py_name="typemetadata_version"),
        DgsProperty("typemetadata_key", "a:2048", "typemetadata_key", py_name="typemetadata_key"),
        DgsProperty("typemetadata_changeLog", "a:2048", "typemetadata_changeLog", py_name="typemetadata_changeLog"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize source options.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.ioxl_: str = ""
        self.iobc_: str = ""
        self.iotg_: str = ""
        self.ibc0_: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.typemetadata_version: str = ""
        self.typemetadata_key: str = ""
        self.typemetadata_changeLog: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> OptTyplne:
        """Read metadata without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source options.
        """
        parts: List[str] = split_dgs_line(line)
        obj: OptTyplne = super().parse_line(line, header_map)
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
        return obj
