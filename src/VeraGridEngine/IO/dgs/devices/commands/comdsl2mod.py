# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComDsl2mod(DGSElement):
    """PowerFactory ComDsl2mod command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'f_name', 'iSchemeStatus', 'iopt_par', 'order', 'gnrl_modif', 'dllName', 'root_id', 'blkobj', "raw_pfd_payload")
    element_type = "ComDsl2mod"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("f_name", "a:2048", "f_name", py_name="f_name"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_par", "i", "iopt_par", py_name="iopt_par"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("dllName", "a:2048", "dllName", py_name="dllName"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("blkobj", "p", "blkobj", py_name="blkobj"),
    ]

    def __init__(self) -> None:
        """Initialize command settings.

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
        self.f_name: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_par: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.dllName: str = ""
        self.root_id: str | None = None
        self.blkobj: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComDsl2mod:
        """Read the stored library name without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed export command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComDsl2mod = super().parse_line(line, header_map)
        raw_name: str | None = dgs_get(parts, header_map, "dllName")
        if raw_name is not None and raw_name != "*":
            obj.dllName = raw_name
        else:
            pass
        return obj
