# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComWr(DGSElement):
    """PowerFactory ComWr file command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iopt_rd', 'targetVersion', 'iSchemeStatus', 'iopt_nonly', 'iopt_savas', 'iopt_md', 'exportSubregion', 'drawPageFrame', 'copyToClipboard', 'imageWidth', 'imageHeight', 'spinAdjustGeoMapLOD', 'order', 'regionLeft', 'regionRight', 'regionBottom', 'regionTop', 'gnrl_modif', 'f', 'root_id', 'pExpObj', "raw_pfd_payload")
    element_type = "ComWr"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iopt_rd", "a:10", "iopt_rd", py_name="iopt_rd"),
        DgsProperty("targetVersion", "a:80", "targetVersion", py_name="targetVersion"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_nonly", "i", "iopt_nonly", py_name="iopt_nonly"),
        DgsProperty("iopt_savas", "i", "iopt_savas", py_name="iopt_savas"),
        DgsProperty("iopt_md", "i", "iopt_md", py_name="iopt_md"),
        DgsProperty("exportSubregion", "i", "exportSubregion", py_name="exportSubregion"),
        DgsProperty("drawPageFrame", "i", "drawPageFrame", py_name="drawPageFrame"),
        DgsProperty("copyToClipboard", "i", "copyToClipboard", py_name="copyToClipboard", optional=True),
        DgsProperty("imageWidth", "i", "imageWidth", py_name="imageWidth"),
        DgsProperty("imageHeight", "i", "imageHeight", py_name="imageHeight"),
        DgsProperty("spinAdjustGeoMapLOD", "i", "spinAdjustGeoMapLOD", py_name="spinAdjustGeoMapLOD"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("regionLeft", "r", "regionLeft", py_name="regionLeft"),
        DgsProperty("regionRight", "r", "regionRight", py_name="regionRight"),
        DgsProperty("regionBottom", "r", "regionBottom", py_name="regionBottom"),
        DgsProperty("regionTop", "r", "regionTop", py_name="regionTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("f", "a:2048", "f", py_name="f"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pExpObj", "p", "pExpObj", py_name="pExpObj"),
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
        self.iopt_rd: str = ""
        self.targetVersion: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_nonly: int = 0
        self.iopt_savas: int = 0
        self.iopt_md: int = 0
        self.exportSubregion: int = 0
        self.drawPageFrame: int = 0
        self.copyToClipboard: int | None = None
        self.imageWidth: int = 0
        self.imageHeight: int = 0
        self.spinAdjustGeoMapLOD: int = 0
        self.order: float = 0.0
        self.regionLeft: float = 0.0
        self.regionRight: float = 0.0
        self.regionBottom: float = 0.0
        self.regionTop: float = 0.0
        self.gnrl_modif: int = 0
        self.f: str = ""
        self.root_id: str | None = None
        self.pExpObj: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComWr:
        """Read file paths and stored text without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed file command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComWr = super().parse_line(line, header_map)
        raw_f: str | None = dgs_get(parts, header_map, "f")
        if raw_f is not None and raw_f != "*":
            obj.f = raw_f
        else:
            pass
        return obj
