# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ChaScalar(DGSElement):
    """PowerFactory ChaScalar source data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'exponent', 'iSchemeStatus', 'usage', 'useExponent', 'f_lin', 'f_trans', 'gnrl_modif', 'desc', 'root_id', 'scale', "raw_pfd_payload")
    element_type = "ChaScalar"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("exponent", "a:6", "exponent", py_name="exponent"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("usage", "i", "usage", py_name="usage"),
        DgsProperty("useExponent", "i", "useExponent", py_name="useExponent"),
        DgsProperty("f_lin", "r", "f_lin", py_name="f_lin"),
        DgsProperty("f_trans", "r", "f_trans", py_name="f_trans"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("scale", "p", "scale", py_name="scale"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.exponent: str = ""
        self.iSchemeStatus: int = 0
        self.usage: int = 0
        self.useExponent: int = 0
        self.f_lin: float = 0.0
        self.f_trans: float = 0.0
        self.gnrl_modif: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.scale: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ChaScalar:
        """Read source text without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ChaScalar = super().parse_line(line, header_map)
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj
