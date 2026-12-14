# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComModres(DGSElement):
    """PowerFactory ComModres command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_val', 'stateSel', 'index', 'order', 'gnrl_modif', 'selIndices', 'root_id', 'pRes_user', "raw_pfd_payload")
    element_type = "ComModres"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('iopt_val', 101), ('stateSel', 101), ('index', 101), ('order', 102), ('gnrl_modif', 104), ('selIndices', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('pRes_user', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_val", "i", "iopt_val", py_name="iopt_val"),
        DgsProperty("stateSel", "i", "stateSel", py_name="stateSel"),
        DgsProperty("index", "i", "index", py_name="index"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("selIndices", "a:2048", "selIndices", py_name="selIndices"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pRes_user", "p", "pRes_user", py_name="pRes_user"),
    ]

    def __init__(self) -> None:
        """Initialize source command settings.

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
        self.iSchemeStatus: int = 0
        self.iopt_val: int = 0
        self.stateSel: int = 0
        self.index: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.selIndices: str = ""
        self.root_id: str | None = None
        self.pRes_user: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComModres:
        """Read command text without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComModres = super().parse_line(line, header_map)
        raw_selIndices: str | None = dgs_get(parts, header_map, "selIndices")
        if raw_selIndices is not None and raw_selIndices != "*":
            obj.selIndices = raw_selIndices
        else:
            pass
        return obj
