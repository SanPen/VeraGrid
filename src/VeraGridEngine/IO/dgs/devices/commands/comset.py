# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComSet(DGSElement):
    """PowerFactory ComSet command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'obj', 'iSchemeStatus', 'iopt_def', 'iopt_cls', 'iopt_fkey', 'iopt_grp', 'iopt_psse', 'iopt_ign', 'iopt_cub', 'iopt_opt', 'iopt_resize', 'iopt_prjfold', 'order', 'gnrl_modif', 'var', 'val', 'root_id', "raw_pfd_payload")
    element_type = "ComSet"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("obj", "a:512", "obj", py_name="obj"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_def", "i", "iopt_def", py_name="iopt_def"),
        DgsProperty("iopt_cls", "i", "iopt_cls", py_name="iopt_cls"),
        DgsProperty("iopt_fkey", "i", "iopt_fkey", py_name="iopt_fkey"),
        DgsProperty("iopt_grp", "i", "iopt_grp", py_name="iopt_grp"),
        DgsProperty("iopt_psse", "i", "iopt_psse", py_name="iopt_psse"),
        DgsProperty("iopt_ign", "i", "iopt_ign", py_name="iopt_ign"),
        DgsProperty("iopt_cub", "i", "iopt_cub", py_name="iopt_cub"),
        DgsProperty("iopt_opt", "i", "iopt_opt", py_name="iopt_opt"),
        DgsProperty("iopt_resize", "i", "iopt_resize", py_name="iopt_resize"),
        DgsProperty("iopt_prjfold", "i", "iopt_prjfold", py_name="iopt_prjfold"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("var", "a:2048", "var", py_name="var"),
        DgsProperty("val", "a:2048", "val", py_name="val"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.obj: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_def: int = 0
        self.iopt_cls: int = 0
        self.iopt_fkey: int = 0
        self.iopt_grp: int = 0
        self.iopt_psse: int = 0
        self.iopt_ign: int = 0
        self.iopt_cub: int = 0
        self.iopt_opt: int = 0
        self.iopt_resize: int = 0
        self.iopt_prjfold: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.var: str = ""
        self.val: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComSet:
        """Read the stored command text without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComSet = super().parse_line(line, header_map)
        raw_var: str | None = dgs_get(parts, header_map, "var")
        if raw_var is not None and raw_var != "*":
            obj.var = raw_var
        else:
            pass
        raw_val: str | None = dgs_get(parts, header_map, "val")
        if raw_val is not None and raw_val != "*":
            obj.val = raw_val
        else:
            pass
        return obj
