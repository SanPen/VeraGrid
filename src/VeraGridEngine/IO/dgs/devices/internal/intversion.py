# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class IntVersion(DGSElement):
    """PowerFactory IntVersion source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'creator', 'iSchemeStatus', 'notify', 'approval', 'gnrl_modif', 'creation', 'dbid', 'desc', 'root_id', 'raw_pfd_payload',)
    element_type = "IntVersion"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('creator', 200), ('iSchemeStatus', 101), ('notify', 101), ('approval', 101), ('gnrl_modif', 104), ('creation', 104), ('dbid', 104), ('desc', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('charact', 500), ('contents', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("creator", "a:80", "creator", py_name="creator"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("notify", "i", "notify", py_name="notify"),
        DgsProperty("approval", "i", "approval", py_name="approval"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("creation", "i", "creation", py_name="creation"),
        DgsProperty("dbid", "i", "dbid", py_name="dbid"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.creator: str = ""
        self.iSchemeStatus: int = 0
        self.notify: int = 0
        self.approval: int = 0
        self.gnrl_modif: int = 0
        self.creation: int = 0
        self.dbid: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntVersion:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntVersion = super().parse_line(line, header_map)
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc != "*":
            obj.desc = raw_desc
        else:
            pass
        return obj
