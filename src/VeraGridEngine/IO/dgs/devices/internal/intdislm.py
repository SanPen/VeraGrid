# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class IntDislm(DGSElement):
    """PowerFactory IntDislm command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'shortDesc', 'dispName', 'iSchemeStatus', 'gnrl_modif', 'xDesc', 'root_id', "raw_pfd_payload")
    element_type = "IntDislm"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('shortDesc', 200), ('dispName', 200), ('iSchemeStatus', 101), ('gnrl_modif', 104), ('xDesc', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('charact', 500), ('contents', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("shortDesc", "a:120", "shortDesc", py_name="shortDesc"),
        DgsProperty("dispName", "a:80", "dispName", py_name="dispName"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("xDesc", "a:2048", "xDesc", py_name="xDesc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.shortDesc: str = ""
        self.dispName: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.xDesc: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntDislm:
        """Read command text without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntDislm = super().parse_line(line, header_map)
        raw_xDesc: str | None = dgs_get(parts, header_map, "xDesc")
        if raw_xDesc is not None and raw_xDesc != "*":
            obj.xDesc = raw_xDesc
        else:
            pass
        return obj
