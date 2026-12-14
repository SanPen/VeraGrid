# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_string_vector, split_dgs_line



class SetTitm(DGSElement):
    """PowerFactory title block settings."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "nproj",
        "order",
        "anex",
        "sub1z",
        "sub2z",
        "sub3z",
        "cong1",
        "cong2",
        "rev",
        "subt1",
        "subt2",
        "subt3",
        "subt4",
        "file",
        "datg",
        "annex",
        "date_str",
        "date_ssys",
        "iSchemeStatus",
        "date_user",
        "date_long",
        "gnrl_modif",
        "FileName",
        "tit_bmp",
    )
    element_type = "SetTitm"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("nproj", "a:20", "nproj", py_name="nproj"),
        DgsProperty("order", "a:20", "order", py_name="order"),
        DgsProperty("anex", "a:20", "anex", py_name="anex"),
        DgsProperty("sub1z", "a:150", "sub1z", py_name="sub1z"),
        DgsProperty("sub2z", "a:150", "sub2z", py_name="sub2z"),
        DgsProperty("sub3z", "a:150", "sub3z", py_name="sub3z"),
        DgsProperty("cong1", "a:30", "cong1", py_name="cong1"),
        DgsProperty("cong2", "a:30", "cong2", py_name="cong2"),
        DgsProperty("rev", "a:30", "rev", py_name="rev"),
        DgsProperty("subt1", "a:150", "subt1", py_name="subt1"),
        DgsProperty("subt2", "a:74", "subt2", py_name="subt2"),
        DgsProperty("subt3", "a:74", "subt3", py_name="subt3"),
        DgsProperty("subt4", "a:74", "subt4", py_name="subt4"),
        DgsProperty("file", "a:16", "file", py_name="file"),
        DgsProperty("datg", "a:20", "datg", py_name="datg"),
        DgsProperty("annex", "a:20", "annex", py_name="annex"),
        DgsProperty("date_str", "a:50", "date_str", py_name="date_str"),
        DgsProperty("date_ssys", "a:50", "date_ssys", py_name="date_ssys"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("date_user", "i", "date_user", py_name="date_user"),
        DgsProperty("date_long", "i", "date_long", py_name="date_long"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("FileName", "a", "Title image file", py_name="FileName"),
    ]

    def __init__(self) -> None:
        """Initialize powerfactory title block settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.nproj: str = ""
        self.order: str = ""
        self.anex: str = ""
        self.sub1z: str = ""
        self.sub2z: str = ""
        self.sub3z: str = ""
        self.cong1: str = ""
        self.cong2: str = ""
        self.rev: str = ""
        self.subt1: str = ""
        self.subt2: str = ""
        self.subt3: str = ""
        self.subt4: str = ""
        self.file: str = ""
        self.datg: str = ""
        self.annex: str = ""
        self.date_str: str = ""
        self.date_ssys: str = ""
        self.iSchemeStatus: int = 0
        self.date_user: int = 0
        self.date_long: int = 0
        self.gnrl_modif: int = 0
        self.FileName: str = ""
        self.tit_bmp: str = ""

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetTitm:
        """Read title image data without stripping its text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed title settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetTitm = super().parse_line(line, header_map)
        title_bitmap: str | None = parse_dgs_string_vector(parts, header_map, "tit_bmp")
        image_path: str | None = dgs_get(parts, header_map, "FileName")
        if title_bitmap is not None:
            obj.tit_bmp = title_bitmap
        else:
            pass
        if image_path is not None:
            obj.FileName = image_path
        else:
            pass
        return obj
