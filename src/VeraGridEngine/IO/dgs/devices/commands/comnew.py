# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComNew(DGSElement):
    """PowerFactory ComNew study settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'sName', 'obj', 'iopt_typ', 'iopt_frm', 'aDrwFrm', 'iSchemeStatus', 'iopt_bat', 'iActivate', 'iopt_blktyp', 'iopt_sgltyp', 'mdlType', 'order', 'gnrl_modif', 'sSymFile', 'root_id', 'pTarget', 'pTarPrj', 'pTarSgl', 'pTarBlk', 'pTarVis', 'pTarGrp', "raw_pfd_payload")
    element_type = "ComNew"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("sName", "a:80", "sName", py_name="sName"),
        DgsProperty("obj", "a:512", "obj", py_name="obj"),
        DgsProperty("iopt_typ", "a:10", "iopt_typ", py_name="iopt_typ"),
        DgsProperty("iopt_frm", "a:10", "iopt_frm", py_name="iopt_frm"),
        DgsProperty("aDrwFrm", "a:80", "aDrwFrm", py_name="aDrwFrm"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_bat", "i", "iopt_bat", py_name="iopt_bat"),
        DgsProperty("iActivate", "i", "iActivate", py_name="iActivate"),
        DgsProperty("iopt_blktyp", "i", "iopt_blktyp", py_name="iopt_blktyp"),
        DgsProperty("iopt_sgltyp", "i", "iopt_sgltyp", py_name="iopt_sgltyp"),
        DgsProperty("mdlType", "i", "mdlType", py_name="mdlType", optional=True),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("sSymFile", "a:2048", "sSymFile", py_name="sSymFile"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pTarget", "p", "pTarget", py_name="pTarget"),
        DgsProperty("pTarPrj", "p", "pTarPrj", py_name="pTarPrj"),
        DgsProperty("pTarSgl", "p", "pTarSgl", py_name="pTarSgl"),
        DgsProperty("pTarBlk", "p", "pTarBlk", py_name="pTarBlk"),
        DgsProperty("pTarVis", "p", "pTarVis", py_name="pTarVis"),
        DgsProperty("pTarGrp", "p", "pTarGrp", py_name="pTarGrp"),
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
        self.addoptions: str = ""
        self.sName: str = ""
        self.obj: str = ""
        self.iopt_typ: str = ""
        self.iopt_frm: str = ""
        self.aDrwFrm: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_bat: int = 0
        self.iActivate: int = 0
        self.iopt_blktyp: int = 0
        self.iopt_sgltyp: int = 0
        self.mdlType: int | None = None
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.sSymFile: str = ""
        self.root_id: str | None = None
        self.pTarget: str | None = None
        self.pTarPrj: str | None = None
        self.pTarSgl: str | None = None
        self.pTarBlk: str | None = None
        self.pTarVis: str | None = None
        self.pTarGrp: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComNew:
        """Read stored text without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComNew = super().parse_line(line, header_map)
        raw_sSymFile: str | None = dgs_get(parts, header_map, "sSymFile")
        if raw_sSymFile is not None and raw_sSymFile != "*":
            obj.sSymFile = raw_sSymFile
        else:
            pass
        return obj
