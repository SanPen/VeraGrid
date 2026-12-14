# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_size, split_dgs_line



class SetLevelvis(DGSElement):
    """PowerFactory diagram visibility settings."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "aLevList",
        "aSymList",
        "iSchemeStatus",
        "showFuses",
        "iArrow",
        "showLdfAnimation",
        "iRmtSubCol",
        "iLayoutTieOpt",
        "iTieOptCol",
        "iTieOptFill",
        "iLayoutNorm",
        "iNormOpenCol",
        "iNormOpenFill",
        "iStandbyCol",
        "iStandbyFill",
        "iRecloseCol",
        "iRecloseFill",
        "iForWhat",
        "iBackgroundType",
        "iSetBGr",
        "iKRatio",
        "iMapProvider",
        "iMapType",
        "iBackgroundSaturation",
        "iBackgroundBrightness",
        "iSclBackLim",
        "localMapEpsgCode",
        "iPQS",
        "iShwCircSub",
        "iShwCircTrf",
        "iLods",
        "iLodCol",
        "iLodTot",
        "iGens",
        "iGenCol",
        "rTieOptSzFac",
        "rTieOptWd",
        "rNormOpenSzFac",
        "rNormOpenWd",
        "rStandbySzFac",
        "rStandbyWd",
        "rRecloseSzFac",
        "rRecloseWd",
        "rBGLBotX",
        "rBGLBotY",
        "rBGRTopX",
        "rBGRTopY",
        "rCircScal",
        "gnrl_modif",
        "sBackFilNam",
        "rPrioCols",
        "rPrioScals",
    )
    element_type = "SetLevelvis"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("aLevList", "a:80", "aLevList", py_name="aLevList"),
        DgsProperty("aSymList", "a:120", "aSymList", py_name="aSymList"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("showFuses", "i", "showFuses", py_name="showFuses"),
        DgsProperty("iArrow", "i", "iArrow", py_name="iArrow"),
        DgsProperty("showLdfAnimation", "i", "showLdfAnimation", py_name="showLdfAnimation"),
        DgsProperty("iRmtSubCol", "i", "iRmtSubCol", py_name="iRmtSubCol"),
        DgsProperty("iLayoutTieOpt", "i", "iLayoutTieOpt", py_name="iLayoutTieOpt"),
        DgsProperty("iTieOptCol", "i", "iTieOptCol", py_name="iTieOptCol"),
        DgsProperty("iTieOptFill", "i", "iTieOptFill", py_name="iTieOptFill"),
        DgsProperty("iLayoutNorm", "i", "iLayoutNorm", py_name="iLayoutNorm"),
        DgsProperty("iNormOpenCol", "i", "iNormOpenCol", py_name="iNormOpenCol"),
        DgsProperty("iNormOpenFill", "i", "iNormOpenFill", py_name="iNormOpenFill"),
        DgsProperty("iStandbyCol", "i", "iStandbyCol", py_name="iStandbyCol"),
        DgsProperty("iStandbyFill", "i", "iStandbyFill", py_name="iStandbyFill"),
        DgsProperty("iRecloseCol", "i", "iRecloseCol", py_name="iRecloseCol"),
        DgsProperty("iRecloseFill", "i", "iRecloseFill", py_name="iRecloseFill"),
        DgsProperty("iForWhat", "i", "iForWhat", py_name="iForWhat"),
        DgsProperty("iBackgroundType", "i", "iBackgroundType", py_name="iBackgroundType"),
        DgsProperty("iSetBGr", "i", "iSetBGr", py_name="iSetBGr"),
        DgsProperty("iKRatio", "i", "iKRatio", py_name="iKRatio"),
        DgsProperty("iMapProvider", "i", "iMapProvider", py_name="iMapProvider"),
        DgsProperty("iMapType", "i", "iMapType", py_name="iMapType"),
        DgsProperty("iBackgroundSaturation", "i", "iBackgroundSaturation", py_name="iBackgroundSaturation"),
        DgsProperty("iBackgroundBrightness", "i", "iBackgroundBrightness", py_name="iBackgroundBrightness"),
        DgsProperty("iSclBackLim", "i", "iSclBackLim", py_name="iSclBackLim"),
        DgsProperty("localMapEpsgCode", "i", "localMapEpsgCode", py_name="localMapEpsgCode"),
        DgsProperty("iPQS", "i", "iPQS", py_name="iPQS"),
        DgsProperty("iShwCircSub", "i", "iShwCircSub", py_name="iShwCircSub"),
        DgsProperty("iShwCircTrf", "i", "iShwCircTrf", py_name="iShwCircTrf"),
        DgsProperty("iLods", "i", "iLods", py_name="iLods"),
        DgsProperty("iLodCol", "i", "iLodCol", py_name="iLodCol"),
        DgsProperty("iLodTot", "i", "iLodTot", py_name="iLodTot"),
        DgsProperty("iGens", "i", "iGens", py_name="iGens"),
        DgsProperty("iGenCol", "i", "iGenCol", py_name="iGenCol"),
        DgsProperty("rTieOptSzFac", "r", "rTieOptSzFac", py_name="rTieOptSzFac"),
        DgsProperty("rTieOptWd", "r", "rTieOptWd", py_name="rTieOptWd"),
        DgsProperty("rNormOpenSzFac", "r", "rNormOpenSzFac", py_name="rNormOpenSzFac"),
        DgsProperty("rNormOpenWd", "r", "rNormOpenWd", py_name="rNormOpenWd"),
        DgsProperty("rStandbySzFac", "r", "rStandbySzFac", py_name="rStandbySzFac"),
        DgsProperty("rStandbyWd", "r", "rStandbyWd", py_name="rStandbyWd"),
        DgsProperty("rRecloseSzFac", "r", "rRecloseSzFac", py_name="rRecloseSzFac"),
        DgsProperty("rRecloseWd", "r", "rRecloseWd", py_name="rRecloseWd"),
        DgsProperty("rBGLBotX", "r", "rBGLBotX", py_name="rBGLBotX"),
        DgsProperty("rBGLBotY", "r", "rBGLBotY", py_name="rBGLBotY"),
        DgsProperty("rBGRTopX", "r", "rBGRTopX", py_name="rBGRTopX"),
        DgsProperty("rBGRTopY", "r", "rBGRTopY", py_name="rBGRTopY"),
        DgsProperty("rCircScal", "r", "rCircScal", py_name="rCircScal"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("sBackFilNam", "a", "Background image path", py_name="sBackFilNam"),
    ]

    def __init__(self) -> None:
        """Initialize visibility settings and priority vectors.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.aLevList: str = ""
        self.aSymList: str = ""
        self.iSchemeStatus: int = 0
        self.showFuses: int = 0
        self.iArrow: int = 0
        self.showLdfAnimation: int = 0
        self.iRmtSubCol: int = 0
        self.iLayoutTieOpt: int = 0
        self.iTieOptCol: int = 0
        self.iTieOptFill: int = 0
        self.iLayoutNorm: int = 0
        self.iNormOpenCol: int = 0
        self.iNormOpenFill: int = 0
        self.iStandbyCol: int = 0
        self.iStandbyFill: int = 0
        self.iRecloseCol: int = 0
        self.iRecloseFill: int = 0
        self.iForWhat: int = 0
        self.iBackgroundType: int = 0
        self.iSetBGr: int = 0
        self.iKRatio: int = 0
        self.iMapProvider: int = 0
        self.iMapType: int = 0
        self.iBackgroundSaturation: int = 0
        self.iBackgroundBrightness: int = 0
        self.iSclBackLim: int = 0
        self.localMapEpsgCode: int = 0
        self.iPQS: int = 0
        self.iShwCircSub: int = 0
        self.iShwCircTrf: int = 0
        self.iLods: int = 0
        self.iLodCol: int = 0
        self.iLodTot: int = 0
        self.iGens: int = 0
        self.iGenCol: int = 0
        self.rTieOptSzFac: float = 0.0
        self.rTieOptWd: float = 0.0
        self.rNormOpenSzFac: float = 0.0
        self.rNormOpenWd: float = 0.0
        self.rStandbySzFac: float = 0.0
        self.rStandbyWd: float = 0.0
        self.rRecloseSzFac: float = 0.0
        self.rRecloseWd: float = 0.0
        self.rBGLBotX: float = 0.0
        self.rBGLBotY: float = 0.0
        self.rBGRTopX: float = 0.0
        self.rBGRTopY: float = 0.0
        self.rCircScal: float = 0.0
        self.gnrl_modif: int = 0
        self.sBackFilNam: str = ""
        self.rPrioCols: List[float | None] = list()
        self.rPrioScals: List[float | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetLevelvis:
        """Read background path and priority vectors.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed visibility settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetLevelvis = super().parse_line(line, header_map)
        path: str | None = dgs_get(parts, header_map, "sBackFilNam")
        if path is not None:
            obj.sBackFilNam = path
        else:
            pass
        for name in ("rPrioCols", "rPrioScals"):
            raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
            if raw_size is None or raw_size.strip() in {"", "*"}:
                size: int = infer_dgs_vector_size(header_map, name)
            else:
                size = parse_dgs_size(raw_size)
            if size <= len(header_map) and infer_dgs_vector_size(header_map, name) <= len(header_map):
                if name == "rPrioCols":
                    obj.rPrioCols = parse_dgs_float_vector(parts, header_map, name)
                else:
                    obj.rPrioScals = parse_dgs_float_vector(parts, header_map, name)
            else:
                pass
        return obj
