# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComGrp(DGSElement):
    """PowerFactory ComGrp command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'sFKey', 'iopt_grf', 'obj', 'symbol', 'sFilt', 'iSchemeStatus', 'iColourType', 'iRot', 'iNamVis', 'iResVis', 'iNamFrm', 'iResFrm', 'iLayer', 'iNamW', 'iNamH', 'iNamR', 'iResW', 'iResH', 'iResR', 'iCalcRel', 'iGraphics', 'iLineTypD', 'iLineTypS', 'iNodeTyp', 'iRedTyp', 'iRedDep', 'param', 'order', 'rRedDist', 'rRedImped', 'rRedShLin', 'gnrl_modif', 'sAttr', 'size', 'pos', 'offset1_5', 'root_id', "raw_pfd_payload")
    element_type = "ComGrp"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('sFKey', 200), ('iopt_grf', 200), ('obj', 200), ('symbol', 200), ('sFilt', 200), ('iSchemeStatus', 101), ('iColourType', 101), ('iRot', 101), ('iNamVis', 101), ('iResVis', 101), ('iNamFrm', 101), ('iResFrm', 101), ('iLayer', 101), ('iNamW', 101), ('iNamH', 101), ('iNamR', 101), ('iResW', 101), ('iResH', 101), ('iResR', 101), ('iCalcRel', 101), ('iGraphics', 101), ('iLineTypD', 101), ('iLineTypS', 101), ('iNodeTyp', 101), ('iRedTyp', 101), ('iRedDep', 101), ('param', 101), ('order', 102), ('rRedDist', 102), ('rRedImped', 102), ('rRedShLin', 102), ('gnrl_modif', 104), ('sAttr', 302), ('size', 302), ('pos', 302), ('offset1_5', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("sFKey", "a:100", "sFKey", py_name="sFKey"),
        DgsProperty("iopt_grf", "a:8", "iopt_grf", py_name="iopt_grf"),
        DgsProperty("obj", "a:512", "obj", py_name="obj"),
        DgsProperty("symbol", "a:80", "symbol", py_name="symbol"),
        DgsProperty("sFilt", "a:512", "sFilt", py_name="sFilt"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iColourType", "i", "iColourType", py_name="iColourType"),
        DgsProperty("iRot", "i", "iRot", py_name="iRot"),
        DgsProperty("iNamVis", "i", "iNamVis", py_name="iNamVis"),
        DgsProperty("iResVis", "i", "iResVis", py_name="iResVis"),
        DgsProperty("iNamFrm", "i", "iNamFrm", py_name="iNamFrm"),
        DgsProperty("iResFrm", "i", "iResFrm", py_name="iResFrm"),
        DgsProperty("iLayer", "i", "iLayer", py_name="iLayer"),
        DgsProperty("iNamW", "i", "iNamW", py_name="iNamW"),
        DgsProperty("iNamH", "i", "iNamH", py_name="iNamH"),
        DgsProperty("iNamR", "i", "iNamR", py_name="iNamR"),
        DgsProperty("iResW", "i", "iResW", py_name="iResW"),
        DgsProperty("iResH", "i", "iResH", py_name="iResH"),
        DgsProperty("iResR", "i", "iResR", py_name="iResR"),
        DgsProperty("iCalcRel", "i", "iCalcRel", py_name="iCalcRel"),
        DgsProperty("iGraphics", "i", "iGraphics", py_name="iGraphics"),
        DgsProperty("iLineTypD", "i", "iLineTypD", py_name="iLineTypD"),
        DgsProperty("iLineTypS", "i", "iLineTypS", py_name="iLineTypS"),
        DgsProperty("iNodeTyp", "i", "iNodeTyp", py_name="iNodeTyp"),
        DgsProperty("iRedTyp", "i", "iRedTyp", py_name="iRedTyp"),
        DgsProperty("iRedDep", "i", "iRedDep", py_name="iRedDep"),
        DgsProperty("param", "i", "param", py_name="param"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("rRedDist", "r", "rRedDist", py_name="rRedDist"),
        DgsProperty("rRedImped", "r", "rRedImped", py_name="rRedImped"),
        DgsProperty("rRedShLin", "r", "rRedShLin", py_name="rRedShLin"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("sAttr", "a:2048", "sAttr", py_name="sAttr"),
        DgsProperty("size", "a:2048", "size", py_name="size"),
        DgsProperty("pos", "a:2048", "pos", py_name="pos"),
        DgsProperty("offset1_5", "a:2048", "offset1_5", py_name="offset1_5"),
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
        self.addoptions: str = ""
        self.sFKey: str = ""
        self.iopt_grf: str = ""
        self.obj: str = ""
        self.symbol: str = ""
        self.sFilt: str = ""
        self.iSchemeStatus: int = 0
        self.iColourType: int = 0
        self.iRot: int = 0
        self.iNamVis: int = 0
        self.iResVis: int = 0
        self.iNamFrm: int = 0
        self.iResFrm: int = 0
        self.iLayer: int = 0
        self.iNamW: int = 0
        self.iNamH: int = 0
        self.iNamR: int = 0
        self.iResW: int = 0
        self.iResH: int = 0
        self.iResR: int = 0
        self.iCalcRel: int = 0
        self.iGraphics: int = 0
        self.iLineTypD: int = 0
        self.iLineTypS: int = 0
        self.iNodeTyp: int = 0
        self.iRedTyp: int = 0
        self.iRedDep: int = 0
        self.param: int = 0
        self.order: float = 0.0
        self.rRedDist: float = 0.0
        self.rRedImped: float = 0.0
        self.rRedShLin: float = 0.0
        self.gnrl_modif: int = 0
        self.sAttr: str = ""
        self.size: str = ""
        self.pos: str = ""
        self.offset1_5: str = ""
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComGrp:
        """Read command text without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComGrp = super().parse_line(line, header_map)
        raw_sAttr: str | None = dgs_get(parts, header_map, "sAttr")
        if raw_sAttr is not None and raw_sAttr != "*":
            obj.sAttr = raw_sAttr
        else:
            pass
        raw_size: str | None = dgs_get(parts, header_map, "size")
        if raw_size is not None and raw_size != "*":
            obj.size = raw_size
        else:
            pass
        raw_pos: str | None = dgs_get(parts, header_map, "pos")
        if raw_pos is not None and raw_pos != "*":
            obj.pos = raw_pos
        else:
            pass
        raw_offset1_5: str | None = dgs_get(parts, header_map, "offset1_5")
        if raw_offset1_5 is not None and raw_offset1_5 != "*":
            obj.offset1_5 = raw_offset1_5
        else:
            pass
        return obj
