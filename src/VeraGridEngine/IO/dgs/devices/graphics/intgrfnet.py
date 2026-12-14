# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class IntGrfnet(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "snap_on",
        "grid_on",
        "ortho_on",
        "pDataFolder",
        "iType",
        "rScalFac",
        "rXFak",
        "rYFak",
        "rRTopXc",
        "rRTopYc",
        "rLBotXc",
        "rLBotYc",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "appr_modby",
        "PrjList",
        "iSchemeStatus",
        "appr_status",
        "iFrzPerm",
        "iShowNavi",
        "showSearchField",
        "iCabDash",
        "iOHLDash",
        "iSwitch",
        "iNoSwitch",
        "iArrow",
        "iUTrSet",
        "iShowBC",
        "iShowIndLS",
        "iStump",
        "iShowLineTB",
        "iShowCoupTBs",
        "iFrmNamNod",
        "iFrmNamBra",
        "iFrmResNod",
        "iFrmResBra",
        "iTrans",
        "iSmallRes",
        "frTrOut",
        "iPhasTec",
        "iShowIndLW",
        "iScalFac",
        "iFrmSwt",
        "iBeachB",
        "iSetBGr",
        "iKRatio",
        "iCrSwts",
        "usePrjFonts",
        "allowFontsIndivTBs",
        "iTrNam",
        "iTooltip",
        "maxTooltipObjs",
        "iSimplf",
        "iMBBSwt",
        "iBraZoomLim",
        "iLEOZoomLim",
        "iTBZoomLim",
        "iLayZoomLim",
        "iShowLL",
        "iPrefBraC",
        "iShowScl",
        "iSclBackLim",
        "iMeasureLength",
        "fontNodLabel",
        "fontNodRes",
        "fontBraLabel",
        "fontBraRes",
        "fontTitle",
        "rLBotX",
        "rLBotY",
        "rRTopX",
        "rRTopY",
        "rZoomLBX",
        "rZoomLBY",
        "rZoomRTX",
        "rZoomRTY",
        "rGridFak",
        "rTransX",
        "rTransY",
        "rScaleX",
        "rScaleY",
        "rVoltLev",
        "rDefOffBr",
        "rOffSemOrt",
        "rNodWid",
        "rMBBConWid",
        "rBGLBotX",
        "rBGLBotY",
        "rBGRTopX",
        "rBGRTopY",
        "rSiteSzFac",
        "rSubSzFac",
        "rTermSzFac",
        "rBraSzFac",
        "rTxtSzFac",
        "rLlodSzFac",
        "rLEOSzFac",
        "lineWidth",
        "rBraDistFac",
        "rWSpace",
        "rSiteSzFacSGL",
        "rSubSzFacSGL",
        "rTermSzFacSGL",
        "rBraSzFacSGL",
        "rLEOSzFacSGL",
        "rULBotX",
        "rULBotY",
        "rURTopX",
        "rURTopY",
        "rGridX",
        "rGridY",
        "gnrl_modif",
        "appr_modif",
        "iLevel",
        "symbolComponentMask",
        "defaultViewArea",
        "pColScheme",
        "root_id",
        "sDefSym",
        "sDefSiteSym",
        "sAttr",
        "sSubstTyp",
        "sSymbol",
    )
    element_type = 'IntGrfnet'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker', py_name='OP'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),
        DgsProperty('snap_on', 'i', 'DGS field snap_on (i)', py_name='snap_on'),
        DgsProperty('grid_on', 'i', 'DGS field grid_on (i)', py_name='grid_on'),
        DgsProperty('ortho_on', 'i', 'DGS field ortho_on (i)', py_name='ortho_on'),
        DgsProperty('pDataFolder', 'p', 'DGS field pDataFolder (p)', py_name='pDataFolder'),
        DgsProperty('iType', 'i', 'PowerFactory diagram type', py_name='iType'),
        DgsProperty('rScalFac', 'r', 'Diagram scale factor', py_name='rScalFac'),
        DgsProperty('rXFak', 'r', 'Diagram X factor', py_name='rXFak'),
        DgsProperty('rYFak', 'r', 'Diagram Y factor', py_name='rYFak'),
        DgsProperty('rRTopXc', 'r', 'Content right/top X bound', py_name='rRTopXc'),
        DgsProperty('rRTopYc', 'r', 'Content right/top Y bound', py_name='rRTopYc'),
        DgsProperty('rLBotXc', 'r', 'Content left/bottom X bound', py_name='rLBotXc'),
        DgsProperty('rLBotYc', 'r', 'Content left/bottom Y bound', py_name='rLBotYc'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntGrfnet field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntGrfnet field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntGrfnet field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntGrfnet field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored IntGrfnet field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("PrjList", "a:60", "Stored IntGrfnet field PrjList", py_name="PrjList", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntGrfnet field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored IntGrfnet field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iFrzPerm", "i", "Stored IntGrfnet field iFrzPerm", py_name="iFrzPerm", optional=True),
        DgsExactOptionalProperty("iShowNavi", "i", "Stored IntGrfnet field iShowNavi", py_name="iShowNavi", optional=True),
        DgsExactOptionalProperty("showSearchField", "i", "Stored IntGrfnet field showSearchField", py_name="showSearchField", optional=True),
        DgsExactOptionalProperty("iCabDash", "i", "Stored IntGrfnet field iCabDash", py_name="iCabDash", optional=True),
        DgsExactOptionalProperty("iOHLDash", "i", "Stored IntGrfnet field iOHLDash", py_name="iOHLDash", optional=True),
        DgsExactOptionalProperty("iSwitch", "i", "Stored IntGrfnet field iSwitch", py_name="iSwitch", optional=True),
        DgsExactOptionalProperty("iNoSwitch", "i", "Stored IntGrfnet field iNoSwitch", py_name="iNoSwitch", optional=True),
        DgsExactOptionalProperty("iArrow", "i", "Stored IntGrfnet field iArrow", py_name="iArrow", optional=True),
        DgsExactOptionalProperty("iUTrSet", "i", "Stored IntGrfnet field iUTrSet", py_name="iUTrSet", optional=True),
        DgsExactOptionalProperty("iShowBC", "i", "Stored IntGrfnet field iShowBC", py_name="iShowBC", optional=True),
        DgsExactOptionalProperty("iShowIndLS", "i", "Stored IntGrfnet field iShowIndLS", py_name="iShowIndLS", optional=True),
        DgsExactOptionalProperty("iStump", "i", "Stored IntGrfnet field iStump", py_name="iStump", optional=True),
        DgsExactOptionalProperty("iShowLineTB", "i", "Stored IntGrfnet field iShowLineTB", py_name="iShowLineTB", optional=True),
        DgsExactOptionalProperty("iShowCoupTBs", "i", "Stored IntGrfnet field iShowCoupTBs", py_name="iShowCoupTBs", optional=True),
        DgsExactOptionalProperty("iFrmNamNod", "i", "Stored IntGrfnet field iFrmNamNod", py_name="iFrmNamNod", optional=True),
        DgsExactOptionalProperty("iFrmNamBra", "i", "Stored IntGrfnet field iFrmNamBra", py_name="iFrmNamBra", optional=True),
        DgsExactOptionalProperty("iFrmResNod", "i", "Stored IntGrfnet field iFrmResNod", py_name="iFrmResNod", optional=True),
        DgsExactOptionalProperty("iFrmResBra", "i", "Stored IntGrfnet field iFrmResBra", py_name="iFrmResBra", optional=True),
        DgsExactOptionalProperty("iTrans", "i", "Stored IntGrfnet field iTrans", py_name="iTrans", optional=True),
        DgsExactOptionalProperty("iSmallRes", "i", "Stored IntGrfnet field iSmallRes", py_name="iSmallRes", optional=True),
        DgsExactOptionalProperty("frTrOut", "i", "Stored IntGrfnet field frTrOut", py_name="frTrOut", optional=True),
        DgsExactOptionalProperty("iPhasTec", "i", "Stored IntGrfnet field iPhasTec", py_name="iPhasTec", optional=True),
        DgsExactOptionalProperty("iShowIndLW", "i", "Stored IntGrfnet field iShowIndLW", py_name="iShowIndLW", optional=True),
        DgsExactOptionalProperty("iScalFac", "i", "Stored IntGrfnet field iScalFac", py_name="iScalFac", optional=True),
        DgsExactOptionalProperty("iFrmSwt", "i", "Stored IntGrfnet field iFrmSwt", py_name="iFrmSwt", optional=True),
        DgsExactOptionalProperty("iBeachB", "i", "Stored IntGrfnet field iBeachB", py_name="iBeachB", optional=True),
        DgsExactOptionalProperty("iSetBGr", "i", "Stored IntGrfnet field iSetBGr", py_name="iSetBGr", optional=True),
        DgsExactOptionalProperty("iKRatio", "i", "Stored IntGrfnet field iKRatio", py_name="iKRatio", optional=True),
        DgsExactOptionalProperty("iCrSwts", "i", "Stored IntGrfnet field iCrSwts", py_name="iCrSwts", optional=True),
        DgsExactOptionalProperty("usePrjFonts", "i", "Stored IntGrfnet field usePrjFonts", py_name="usePrjFonts", optional=True),
        DgsExactOptionalProperty("allowFontsIndivTBs", "i", "Stored IntGrfnet field allowFontsIndivTBs", py_name="allowFontsIndivTBs", optional=True),
        DgsExactOptionalProperty("iTrNam", "i", "Stored IntGrfnet field iTrNam", py_name="iTrNam", optional=True),
        DgsExactOptionalProperty("iTooltip", "i", "Stored IntGrfnet field iTooltip", py_name="iTooltip", optional=True),
        DgsExactOptionalProperty("maxTooltipObjs", "i", "Stored IntGrfnet field maxTooltipObjs", py_name="maxTooltipObjs", optional=True),
        DgsExactOptionalProperty("iSimplf", "i", "Stored IntGrfnet field iSimplf", py_name="iSimplf", optional=True),
        DgsExactOptionalProperty("iMBBSwt", "i", "Stored IntGrfnet field iMBBSwt", py_name="iMBBSwt", optional=True),
        DgsExactOptionalProperty("iBraZoomLim", "i", "Stored IntGrfnet field iBraZoomLim", py_name="iBraZoomLim", optional=True),
        DgsExactOptionalProperty("iLEOZoomLim", "i", "Stored IntGrfnet field iLEOZoomLim", py_name="iLEOZoomLim", optional=True),
        DgsExactOptionalProperty("iTBZoomLim", "i", "Stored IntGrfnet field iTBZoomLim", py_name="iTBZoomLim", optional=True),
        DgsExactOptionalProperty("iLayZoomLim", "i", "Stored IntGrfnet field iLayZoomLim", py_name="iLayZoomLim", optional=True),
        DgsExactOptionalProperty("iShowLL", "i", "Stored IntGrfnet field iShowLL", py_name="iShowLL", optional=True),
        DgsExactOptionalProperty("iPrefBraC", "i", "Stored IntGrfnet field iPrefBraC", py_name="iPrefBraC", optional=True),
        DgsExactOptionalProperty("iShowScl", "i", "Stored IntGrfnet field iShowScl", py_name="iShowScl", optional=True),
        DgsExactOptionalProperty("iSclBackLim", "i", "Stored IntGrfnet field iSclBackLim", py_name="iSclBackLim", optional=True),
        DgsExactOptionalProperty("iMeasureLength", "i", "Stored IntGrfnet field iMeasureLength", py_name="iMeasureLength", optional=True),
        DgsExactOptionalProperty("fontNodLabel", "i", "Stored IntGrfnet field fontNodLabel", py_name="fontNodLabel", optional=True),
        DgsExactOptionalProperty("fontNodRes", "i", "Stored IntGrfnet field fontNodRes", py_name="fontNodRes", optional=True),
        DgsExactOptionalProperty("fontBraLabel", "i", "Stored IntGrfnet field fontBraLabel", py_name="fontBraLabel", optional=True),
        DgsExactOptionalProperty("fontBraRes", "i", "Stored IntGrfnet field fontBraRes", py_name="fontBraRes", optional=True),
        DgsExactOptionalProperty("fontTitle", "i", "Stored IntGrfnet field fontTitle", py_name="fontTitle", optional=True),
        DgsExactOptionalProperty("rLBotX", "r", "Stored IntGrfnet field rLBotX", py_name="rLBotX", optional=True),
        DgsExactOptionalProperty("rLBotY", "r", "Stored IntGrfnet field rLBotY", py_name="rLBotY", optional=True),
        DgsExactOptionalProperty("rRTopX", "r", "Stored IntGrfnet field rRTopX", py_name="rRTopX", optional=True),
        DgsExactOptionalProperty("rRTopY", "r", "Stored IntGrfnet field rRTopY", py_name="rRTopY", optional=True),
        DgsExactOptionalProperty("rZoomLBX", "r", "Stored IntGrfnet field rZoomLBX", py_name="rZoomLBX", optional=True),
        DgsExactOptionalProperty("rZoomLBY", "r", "Stored IntGrfnet field rZoomLBY", py_name="rZoomLBY", optional=True),
        DgsExactOptionalProperty("rZoomRTX", "r", "Stored IntGrfnet field rZoomRTX", py_name="rZoomRTX", optional=True),
        DgsExactOptionalProperty("rZoomRTY", "r", "Stored IntGrfnet field rZoomRTY", py_name="rZoomRTY", optional=True),
        DgsExactOptionalProperty("rGridFak", "r", "Stored IntGrfnet field rGridFak", py_name="rGridFak", optional=True),
        DgsExactOptionalProperty("rTransX", "r", "Stored IntGrfnet field rTransX", py_name="rTransX", optional=True),
        DgsExactOptionalProperty("rTransY", "r", "Stored IntGrfnet field rTransY", py_name="rTransY", optional=True),
        DgsExactOptionalProperty("rScaleX", "r", "Stored IntGrfnet field rScaleX", py_name="rScaleX", optional=True),
        DgsExactOptionalProperty("rScaleY", "r", "Stored IntGrfnet field rScaleY", py_name="rScaleY", optional=True),
        DgsExactOptionalProperty("rVoltLev", "r", "Stored IntGrfnet field rVoltLev", py_name="rVoltLev", optional=True),
        DgsExactOptionalProperty("rDefOffBr", "r", "Stored IntGrfnet field rDefOffBr", py_name="rDefOffBr", optional=True),
        DgsExactOptionalProperty("rOffSemOrt", "r", "Stored IntGrfnet field rOffSemOrt", py_name="rOffSemOrt", optional=True),
        DgsExactOptionalProperty("rNodWid", "r", "Stored IntGrfnet field rNodWid", py_name="rNodWid", optional=True),
        DgsExactOptionalProperty("rMBBConWid", "r", "Stored IntGrfnet field rMBBConWid", py_name="rMBBConWid", optional=True),
        DgsExactOptionalProperty("rBGLBotX", "r", "Stored IntGrfnet field rBGLBotX", py_name="rBGLBotX", optional=True),
        DgsExactOptionalProperty("rBGLBotY", "r", "Stored IntGrfnet field rBGLBotY", py_name="rBGLBotY", optional=True),
        DgsExactOptionalProperty("rBGRTopX", "r", "Stored IntGrfnet field rBGRTopX", py_name="rBGRTopX", optional=True),
        DgsExactOptionalProperty("rBGRTopY", "r", "Stored IntGrfnet field rBGRTopY", py_name="rBGRTopY", optional=True),
        DgsExactOptionalProperty("rSiteSzFac", "r", "Stored IntGrfnet field rSiteSzFac", py_name="rSiteSzFac", optional=True),
        DgsExactOptionalProperty("rSubSzFac", "r", "Stored IntGrfnet field rSubSzFac", py_name="rSubSzFac", optional=True),
        DgsExactOptionalProperty("rTermSzFac", "r", "Stored IntGrfnet field rTermSzFac", py_name="rTermSzFac", optional=True),
        DgsExactOptionalProperty("rBraSzFac", "r", "Stored IntGrfnet field rBraSzFac", py_name="rBraSzFac", optional=True),
        DgsExactOptionalProperty("rTxtSzFac", "r", "Stored IntGrfnet field rTxtSzFac", py_name="rTxtSzFac", optional=True),
        DgsExactOptionalProperty("rLlodSzFac", "r", "Stored IntGrfnet field rLlodSzFac", py_name="rLlodSzFac", optional=True),
        DgsExactOptionalProperty("rLEOSzFac", "r", "Stored IntGrfnet field rLEOSzFac", py_name="rLEOSzFac", optional=True),
        DgsExactOptionalProperty("lineWidth", "r", "Stored IntGrfnet field lineWidth", py_name="lineWidth", optional=True),
        DgsExactOptionalProperty("rBraDistFac", "r", "Stored IntGrfnet field rBraDistFac", py_name="rBraDistFac", optional=True),
        DgsExactOptionalProperty("rWSpace", "r", "Stored IntGrfnet field rWSpace", py_name="rWSpace", optional=True),
        DgsExactOptionalProperty("rSiteSzFacSGL", "r", "Stored IntGrfnet field rSiteSzFacSGL", py_name="rSiteSzFacSGL", optional=True),
        DgsExactOptionalProperty("rSubSzFacSGL", "r", "Stored IntGrfnet field rSubSzFacSGL", py_name="rSubSzFacSGL", optional=True),
        DgsExactOptionalProperty("rTermSzFacSGL", "r", "Stored IntGrfnet field rTermSzFacSGL", py_name="rTermSzFacSGL", optional=True),
        DgsExactOptionalProperty("rBraSzFacSGL", "r", "Stored IntGrfnet field rBraSzFacSGL", py_name="rBraSzFacSGL", optional=True),
        DgsExactOptionalProperty("rLEOSzFacSGL", "r", "Stored IntGrfnet field rLEOSzFacSGL", py_name="rLEOSzFacSGL", optional=True),
        DgsExactOptionalProperty("rULBotX", "r", "Stored IntGrfnet field rULBotX", py_name="rULBotX", optional=True),
        DgsExactOptionalProperty("rULBotY", "r", "Stored IntGrfnet field rULBotY", py_name="rULBotY", optional=True),
        DgsExactOptionalProperty("rURTopX", "r", "Stored IntGrfnet field rURTopX", py_name="rURTopX", optional=True),
        DgsExactOptionalProperty("rURTopY", "r", "Stored IntGrfnet field rURTopY", py_name="rURTopY", optional=True),
        DgsExactOptionalProperty("rGridX", "r", "Stored IntGrfnet field rGridX", py_name="rGridX", optional=True),
        DgsExactOptionalProperty("rGridY", "r", "Stored IntGrfnet field rGridY", py_name="rGridY", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntGrfnet field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored IntGrfnet field appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("iLevel", "i", "Stored IntGrfnet field iLevel", py_name="iLevel", optional=True),
        DgsExactOptionalProperty("symbolComponentMask", "i", "Stored IntGrfnet field symbolComponentMask", py_name="symbolComponentMask", optional=True),
        DgsProperty("defaultViewArea", "p", "Stored IntGrfnet reference defaultViewArea", py_name="defaultViewArea", optional=True),
        DgsProperty("pColScheme", "p", "Stored IntGrfnet reference pColScheme", py_name="pColScheme", optional=True),
        DgsProperty("root_id", "p", "Stored IntGrfnet reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("sDefSym", "a:2048", "Stored default symbol", py_name="sDefSym", optional=True),
        DgsExactOptionalProperty("sDefSiteSym", "a:2048", "Stored default site symbol", py_name="sDefSiteSym", optional=True),
        DgsExactOptionalProperty("sAttr", "a:2048", "Stored graphic attributes", py_name="sAttr", optional=True),
        DgsExactOptionalProperty("sSubstTyp", "a:2048", "Stored substation types", py_name="sSubstTyp", optional=True),
        DgsExactOptionalProperty("sSymbol", "a:2048", "Stored substation symbols", py_name="sSymbol", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.snap_on: int = 0
        self.grid_on: int = 0
        self.ortho_on: int = 0
        self.pDataFolder: str = ""
        self.iType: int = -1
        self.rScalFac: float = 1.0
        self.rXFak: float = 1.0
        self.rYFak: float = 1.0
        self.rRTopXc: float = 0.0
        self.rRTopYc: float = 0.0
        self.rLBotXc: float = 0.0
        self.rLBotYc: float = 0.0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.appr_modby: str | None = None
        self.PrjList: str | None = None
        self.iSchemeStatus: int | None = None
        self.appr_status: int | None = None
        self.iFrzPerm: int | None = None
        self.iShowNavi: int | None = None
        self.showSearchField: int | None = None
        self.iCabDash: int | None = None
        self.iOHLDash: int | None = None
        self.iSwitch: int | None = None
        self.iNoSwitch: int | None = None
        self.iArrow: int | None = None
        self.iUTrSet: int | None = None
        self.iShowBC: int | None = None
        self.iShowIndLS: int | None = None
        self.iStump: int | None = None
        self.iShowLineTB: int | None = None
        self.iShowCoupTBs: int | None = None
        self.iFrmNamNod: int | None = None
        self.iFrmNamBra: int | None = None
        self.iFrmResNod: int | None = None
        self.iFrmResBra: int | None = None
        self.iTrans: int | None = None
        self.iSmallRes: int | None = None
        self.frTrOut: int | None = None
        self.iPhasTec: int | None = None
        self.iShowIndLW: int | None = None
        self.iScalFac: int | None = None
        self.iFrmSwt: int | None = None
        self.iBeachB: int | None = None
        self.iSetBGr: int | None = None
        self.iKRatio: int | None = None
        self.iCrSwts: int | None = None
        self.usePrjFonts: int | None = None
        self.allowFontsIndivTBs: int | None = None
        self.iTrNam: int | None = None
        self.iTooltip: int | None = None
        self.maxTooltipObjs: int | None = None
        self.iSimplf: int | None = None
        self.iMBBSwt: int | None = None
        self.iBraZoomLim: int | None = None
        self.iLEOZoomLim: int | None = None
        self.iTBZoomLim: int | None = None
        self.iLayZoomLim: int | None = None
        self.iShowLL: int | None = None
        self.iPrefBraC: int | None = None
        self.iShowScl: int | None = None
        self.iSclBackLim: int | None = None
        self.iMeasureLength: int | None = None
        self.fontNodLabel: int | None = None
        self.fontNodRes: int | None = None
        self.fontBraLabel: int | None = None
        self.fontBraRes: int | None = None
        self.fontTitle: int | None = None
        self.rLBotX: float | None = None
        self.rLBotY: float | None = None
        self.rRTopX: float | None = None
        self.rRTopY: float | None = None
        self.rZoomLBX: float | None = None
        self.rZoomLBY: float | None = None
        self.rZoomRTX: float | None = None
        self.rZoomRTY: float | None = None
        self.rGridFak: float | None = None
        self.rTransX: float | None = None
        self.rTransY: float | None = None
        self.rScaleX: float | None = None
        self.rScaleY: float | None = None
        self.rVoltLev: float | None = None
        self.rDefOffBr: float | None = None
        self.rOffSemOrt: float | None = None
        self.rNodWid: float | None = None
        self.rMBBConWid: float | None = None
        self.rBGLBotX: float | None = None
        self.rBGLBotY: float | None = None
        self.rBGRTopX: float | None = None
        self.rBGRTopY: float | None = None
        self.rSiteSzFac: float | None = None
        self.rSubSzFac: float | None = None
        self.rTermSzFac: float | None = None
        self.rBraSzFac: float | None = None
        self.rTxtSzFac: float | None = None
        self.rLlodSzFac: float | None = None
        self.rLEOSzFac: float | None = None
        self.lineWidth: float | None = None
        self.rBraDistFac: float | None = None
        self.rWSpace: float | None = None
        self.rSiteSzFacSGL: float | None = None
        self.rSubSzFacSGL: float | None = None
        self.rTermSzFacSGL: float | None = None
        self.rBraSzFacSGL: float | None = None
        self.rLEOSzFacSGL: float | None = None
        self.rULBotX: float | None = None
        self.rULBotY: float | None = None
        self.rURTopX: float | None = None
        self.rURTopY: float | None = None
        self.rGridX: float | None = None
        self.rGridY: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.iLevel: int | None = None
        self.symbolComponentMask: int | None = None
        self.defaultViewArea: str | None = None
        self.pColScheme: str | None = None
        self.root_id: str | None = None
        self.sDefSym: str | None = None
        self.sDefSiteSym: str | None = None
        self.sAttr: str | None = None
        self.sSubstTyp: str | None = None
        self.sSymbol: str | None = None
