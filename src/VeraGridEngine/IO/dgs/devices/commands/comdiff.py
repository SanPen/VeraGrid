# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_float_vector, split_dgs_line



class ComDiff(DGSElement):
    """PowerFactory comparison command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iopt_mode', 'iSchemeStatus', 'ibase', 'icomp', 'imode', 'order', 'gnrl_modif', 'sname', 'root_id', "deltaval", "deltacol", "raw_pfd_payload")
    element_type = "ComDiff"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iopt_mode", "a:10", "iopt_mode", py_name="iopt_mode"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("ibase", "i", "ibase", py_name="ibase"),
        DgsProperty("icomp", "i", "icomp", py_name="icomp"),
        DgsProperty("imode", "i", "imode", py_name="imode"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("sname", "a:2048", "sname", py_name="sname"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize comparison settings.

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
        self.iopt_mode: str = ""
        self.iSchemeStatus: int = 0
        self.ibase: int = 0
        self.icomp: int = 0
        self.imode: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.sname: str = ""
        self.root_id: str | None = None
        self.deltaval: List[float | None] = list()
        self.deltacol: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComDiff:
        """Read the comparison vectors and preserve stored text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed comparison settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComDiff = super().parse_line(line, header_map)
        obj.deltaval = parse_dgs_float_vector(parts, header_map, "deltaval")
        obj.deltacol = parse_dgs_float_vector(parts, header_map, "deltacol")
        raw_sname: str | None = dgs_get(parts, header_map, "sname")
        if raw_sname is not None and raw_sname != "*":
            obj.sname = raw_sname
        else:
            pass
        return obj
