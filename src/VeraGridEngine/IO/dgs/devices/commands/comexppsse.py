# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComExppsse(DGSElement):
    """PowerFactory ComExppsse export settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'psseVer', 'iSchemeStatus', 'iopt_mot', 'isernumbus', 'iAreaIndexMode', 'isvstogen', 'ibranchconv', 'order', 'fBPower', 'fMinR', 'gnrl_modif', 'frawFile', 'fseqFile', 'fdynFile', 'root_id', "raw_pfd_payload")
    element_type = "ComExppsse"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("psseVer", "a:6", "psseVer", py_name="psseVer"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_mot", "i", "iopt_mot", py_name="iopt_mot"),
        DgsProperty("isernumbus", "i", "isernumbus", py_name="isernumbus"),
        DgsProperty("iAreaIndexMode", "i", "iAreaIndexMode", py_name="iAreaIndexMode"),
        DgsProperty("isvstogen", "i", "isvstogen", py_name="isvstogen"),
        DgsProperty("ibranchconv", "i", "ibranchconv", py_name="ibranchconv"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("fBPower", "r", "fBPower", py_name="fBPower"),
        DgsProperty("fMinR", "r", "fMinR", py_name="fMinR"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("frawFile", "a:2048", "frawFile", py_name="frawFile"),
        DgsProperty("fseqFile", "a:2048", "fseqFile", py_name="fseqFile"),
        DgsProperty("fdynFile", "a:2048", "fdynFile", py_name="fdynFile"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize source export settings.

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
        self.psseVer: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_mot: int = 0
        self.isernumbus: int = 0
        self.iAreaIndexMode: int = 0
        self.isvstogen: int = 0
        self.ibranchconv: int = 0
        self.order: float = 0.0
        self.fBPower: float = 0.0
        self.fMinR: float = 0.0
        self.gnrl_modif: int = 0
        self.frawFile: str = ""
        self.fseqFile: str = ""
        self.fdynFile: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComExppsse:
        """Read stored paths and selections.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed export settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComExppsse = super().parse_line(line, header_map)
        raw_frawFile: str | None = dgs_get(parts, header_map, "frawFile")
        if raw_frawFile is not None and raw_frawFile != "*":
            obj.frawFile = raw_frawFile
        else:
            pass
        raw_fseqFile: str | None = dgs_get(parts, header_map, "fseqFile")
        if raw_fseqFile is not None and raw_fseqFile != "*":
            obj.fseqFile = raw_fseqFile
        else:
            pass
        raw_fdynFile: str | None = dgs_get(parts, header_map, "fdynFile")
        if raw_fdynFile is not None and raw_fdynFile != "*":
            obj.fdynFile = raw_fdynFile
        else:
            pass
        return obj
