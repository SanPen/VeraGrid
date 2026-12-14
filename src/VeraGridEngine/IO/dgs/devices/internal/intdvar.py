# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class IntDvar(DGSElement):
    """PowerFactory IntDvar source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'varname', 'iSchemeStatus', 'isize', 'isizeY', 'gnrl_modif', 'strval', 'root_id', 'obj_id', 'ptr_to', "raw_pfd_payload")
    element_type = "IntDvar"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("varname", "a:50", "varname", py_name="varname"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("isize", "i", "isize", py_name="isize"),
        DgsProperty("isizeY", "i", "isizeY", py_name="isizeY"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("strval", "a:2048", "strval", py_name="strval"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("obj_id", "p", "obj_id", py_name="obj_id"),
        DgsProperty("ptr_to", "p", "ptr_to", py_name="ptr_to"),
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
        self.varname: str = ""
        self.iSchemeStatus: int = 0
        self.isize: int = 0
        self.isizeY: int = 0
        self.gnrl_modif: int = 0
        self.strval: str = ""
        self.root_id: str | None = None
        self.obj_id: str | None = None
        self.ptr_to: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntDvar:
        """Read source text without removing whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntDvar = super().parse_line(line, header_map)
        raw_strval: str | None = dgs_get(parts, header_map, "strval")
        if raw_strval is not None and raw_strval != "*":
            obj.strval = raw_strval
        else:
            pass
        return obj
