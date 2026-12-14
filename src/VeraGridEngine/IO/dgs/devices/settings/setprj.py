# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_text_array, split_dgs_line



class SetPrj(DGSElement):
    """PowerFactory project calculation and presentation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'clenexp', 'cspqexp', 'cspqexpgen', 'currency', 'ldfVoltExp', 'ldfAmpExp', 'ldfPowerExp', 'shcVoltExp', 'shcAmpExp', 'shcPowerExp', 'iSchemeStatus', 'ilenunit', 'iAutoSlack', 'refMachinePrio', 'onForNoneFBcon', 'iStatus', 'iFlowOrient', 'iCalcSymComp', 'lneLoadingCalc', 'branchLoadingCalc', 'iAutoOutOfServ', 'iTowEarthRed', 'resultFileType', 'maxReadBuffSize', 'autoDetectMaxThreadCount', 'maxThreadCount', 'iBBAlgo', 'iSuppliedElmsAlgo', 'useLegacyProtectionPlots', 'iIsolateWithEarth', 'iIsolateBrkOnly', 'iSwitchAmbiguous', 'applyAutomatically', 'iShowInactElts', 'geoCoordinateSystem', 'customEpsgCode', 'iBayInNewStat', 'iNewSubstatLayout', 'showDiaextdata', 'iopt_switch', 'iSwtTypGrThan', 'iSwtTypSmThan', 'outages', 'iPlannedOutOrder', 'fontSglLabNod', 'fontSglLabBra', 'fontSglResNod', 'fontSglResBra', 'fontSglTitle', 'fontBlkLabNod', 'fontBlkLabBra', 'fontBlkTitle', 'showJumpTo', 'maxJumpTo', 'prefShowSite', 'ldfVoltPrec', 'ldfAmpPrec', 'ldfPowerPrec', 'shcVoltPrec', 'shcAmpPrec', 'shcPowerPrec', 'perUnitPrec', 'percentPrec', 'degreePrec', 'energyPrec', 'currencyPrec', 'otherPrec', 'displayNameMode', 'showSubStatName', 'showSiteName', 'useNewPlotFramework', 'frnom', 'dunomelne', 'dunomeswt', 'dudevtrf', 'dudevother', 'geoBoundsWest', 'geoBoundsEast', 'geoBoundsSouth', 'geoBoundsNorth', 'thrWrnLength', 'Sbase', 'voltLevHv', 'voltLevMv', 'rmin', 'gmin', 'ymodmin', 'voltLevCB', 'gnrl_modif', 'iStartTime', 'iEndTime', 'diagramSearchAttribs', 'sSymbol', 'sBordSym', 'sDefSym', 'overviewDetails', 'drawingToolbarStateSchematic', 'drawingToolbarStateGeographic', 'drawingToolbarStateBlock', 'drawingToolbarStatePlot', 'drawingToolbarStateModelicaClocked', 'drawingToolbarStateModelicaHybrid', 'drawingToolbarStateModelica', 'fontsStr', 'extDataDir', 'root_id', 'odbcSettings', 'defaultPlotColourPalette', 'defaultPlotStyle', "sSubstTyp", "sSiteTypes", "raw_pfd_payload")
    element_type = "SetPrj"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("clenexp", "a:6", "clenexp", py_name="clenexp"),
        DgsProperty("cspqexp", "a:6", "cspqexp", py_name="cspqexp"),
        DgsProperty("cspqexpgen", "a:6", "cspqexpgen", py_name="cspqexpgen"),
        DgsProperty("currency", "a:6", "currency", py_name="currency"),
        DgsProperty("ldfVoltExp", "a:6", "ldfVoltExp", py_name="ldfVoltExp"),
        DgsProperty("ldfAmpExp", "a:6", "ldfAmpExp", py_name="ldfAmpExp"),
        DgsProperty("ldfPowerExp", "a:6", "ldfPowerExp", py_name="ldfPowerExp"),
        DgsProperty("shcVoltExp", "a:6", "shcVoltExp", py_name="shcVoltExp"),
        DgsProperty("shcAmpExp", "a:6", "shcAmpExp", py_name="shcAmpExp"),
        DgsProperty("shcPowerExp", "a:6", "shcPowerExp", py_name="shcPowerExp"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("ilenunit", "i", "ilenunit", py_name="ilenunit"),
        DgsProperty("iAutoSlack", "i", "iAutoSlack", py_name="iAutoSlack"),
        DgsProperty("refMachinePrio", "i", "refMachinePrio", py_name="refMachinePrio"),
        DgsProperty("onForNoneFBcon", "i", "onForNoneFBcon", py_name="onForNoneFBcon"),
        DgsProperty("iStatus", "i", "iStatus", py_name="iStatus"),
        DgsProperty("iFlowOrient", "i", "iFlowOrient", py_name="iFlowOrient"),
        DgsProperty("iCalcSymComp", "i", "iCalcSymComp", py_name="iCalcSymComp"),
        DgsProperty("lneLoadingCalc", "i", "lneLoadingCalc", py_name="lneLoadingCalc"),
        DgsProperty("branchLoadingCalc", "i", "branchLoadingCalc", py_name="branchLoadingCalc"),
        DgsProperty("iAutoOutOfServ", "i", "iAutoOutOfServ", py_name="iAutoOutOfServ"),
        DgsProperty("iTowEarthRed", "i", "iTowEarthRed", py_name="iTowEarthRed"),
        DgsProperty("resultFileType", "i", "resultFileType", py_name="resultFileType"),
        DgsProperty("maxReadBuffSize", "i", "maxReadBuffSize", py_name="maxReadBuffSize"),
        DgsProperty("autoDetectMaxThreadCount", "i", "autoDetectMaxThreadCount", py_name="autoDetectMaxThreadCount"),
        DgsProperty("maxThreadCount", "i", "maxThreadCount", py_name="maxThreadCount"),
        DgsProperty("iBBAlgo", "i", "iBBAlgo", py_name="iBBAlgo"),
        DgsProperty("iSuppliedElmsAlgo", "i", "iSuppliedElmsAlgo", py_name="iSuppliedElmsAlgo"),
        DgsProperty("useLegacyProtectionPlots", "i", "useLegacyProtectionPlots", py_name="useLegacyProtectionPlots"),
        DgsProperty("iIsolateWithEarth", "i", "iIsolateWithEarth", py_name="iIsolateWithEarth"),
        DgsProperty("iIsolateBrkOnly", "i", "iIsolateBrkOnly", py_name="iIsolateBrkOnly"),
        DgsProperty("iSwitchAmbiguous", "i", "iSwitchAmbiguous", py_name="iSwitchAmbiguous"),
        DgsProperty("applyAutomatically", "i", "applyAutomatically", py_name="applyAutomatically"),
        DgsProperty("iShowInactElts", "i", "iShowInactElts", py_name="iShowInactElts"),
        DgsProperty("geoCoordinateSystem", "i", "geoCoordinateSystem", py_name="geoCoordinateSystem"),
        DgsProperty("customEpsgCode", "i", "customEpsgCode", py_name="customEpsgCode"),
        DgsProperty("iBayInNewStat", "i", "iBayInNewStat", py_name="iBayInNewStat"),
        DgsProperty("iNewSubstatLayout", "i", "iNewSubstatLayout", py_name="iNewSubstatLayout"),
        DgsProperty("showDiaextdata", "i", "showDiaextdata", py_name="showDiaextdata"),
        DgsProperty("iopt_switch", "i", "iopt_switch", py_name="iopt_switch"),
        DgsProperty("iSwtTypGrThan", "i", "iSwtTypGrThan", py_name="iSwtTypGrThan"),
        DgsProperty("iSwtTypSmThan", "i", "iSwtTypSmThan", py_name="iSwtTypSmThan"),
        DgsProperty("outages", "i", "outages", py_name="outages"),
        DgsProperty("iPlannedOutOrder", "i", "iPlannedOutOrder", py_name="iPlannedOutOrder"),
        DgsProperty("fontSglLabNod", "i", "fontSglLabNod", py_name="fontSglLabNod"),
        DgsProperty("fontSglLabBra", "i", "fontSglLabBra", py_name="fontSglLabBra"),
        DgsProperty("fontSglResNod", "i", "fontSglResNod", py_name="fontSglResNod"),
        DgsProperty("fontSglResBra", "i", "fontSglResBra", py_name="fontSglResBra"),
        DgsProperty("fontSglTitle", "i", "fontSglTitle", py_name="fontSglTitle"),
        DgsProperty("fontBlkLabNod", "i", "fontBlkLabNod", py_name="fontBlkLabNod"),
        DgsProperty("fontBlkLabBra", "i", "fontBlkLabBra", py_name="fontBlkLabBra"),
        DgsProperty("fontBlkTitle", "i", "fontBlkTitle", py_name="fontBlkTitle"),
        DgsProperty("showJumpTo", "i", "showJumpTo", py_name="showJumpTo"),
        DgsProperty("maxJumpTo", "i", "maxJumpTo", py_name="maxJumpTo"),
        DgsProperty("prefShowSite", "i", "prefShowSite", py_name="prefShowSite"),
        DgsProperty("ldfVoltPrec", "i", "ldfVoltPrec", py_name="ldfVoltPrec"),
        DgsProperty("ldfAmpPrec", "i", "ldfAmpPrec", py_name="ldfAmpPrec"),
        DgsProperty("ldfPowerPrec", "i", "ldfPowerPrec", py_name="ldfPowerPrec"),
        DgsProperty("shcVoltPrec", "i", "shcVoltPrec", py_name="shcVoltPrec"),
        DgsProperty("shcAmpPrec", "i", "shcAmpPrec", py_name="shcAmpPrec"),
        DgsProperty("shcPowerPrec", "i", "shcPowerPrec", py_name="shcPowerPrec"),
        DgsProperty("perUnitPrec", "i", "perUnitPrec", py_name="perUnitPrec"),
        DgsProperty("percentPrec", "i", "percentPrec", py_name="percentPrec"),
        DgsProperty("degreePrec", "i", "degreePrec", py_name="degreePrec"),
        DgsProperty("energyPrec", "i", "energyPrec", py_name="energyPrec"),
        DgsProperty("currencyPrec", "i", "currencyPrec", py_name="currencyPrec"),
        DgsProperty("otherPrec", "i", "otherPrec", py_name="otherPrec"),
        DgsProperty("displayNameMode", "i", "displayNameMode", py_name="displayNameMode"),
        DgsProperty("showSubStatName", "i", "showSubStatName", py_name="showSubStatName"),
        DgsProperty("showSiteName", "i", "showSiteName", py_name="showSiteName"),
        DgsProperty("useNewPlotFramework", "i", "useNewPlotFramework", py_name="useNewPlotFramework", optional=True),
        DgsProperty("frnom", "r", "frnom", py_name="frnom"),
        DgsProperty("dunomelne", "r", "dunomelne", py_name="dunomelne"),
        DgsProperty("dunomeswt", "r", "dunomeswt", py_name="dunomeswt"),
        DgsProperty("dudevtrf", "r", "dudevtrf", py_name="dudevtrf"),
        DgsProperty("dudevother", "r", "dudevother", py_name="dudevother"),
        DgsProperty("geoBoundsWest", "r", "geoBoundsWest", py_name="geoBoundsWest"),
        DgsProperty("geoBoundsEast", "r", "geoBoundsEast", py_name="geoBoundsEast"),
        DgsProperty("geoBoundsSouth", "r", "geoBoundsSouth", py_name="geoBoundsSouth"),
        DgsProperty("geoBoundsNorth", "r", "geoBoundsNorth", py_name="geoBoundsNorth"),
        DgsProperty("thrWrnLength", "r", "thrWrnLength", py_name="thrWrnLength"),
        DgsProperty("Sbase", "r", "Sbase", py_name="Sbase"),
        DgsProperty("voltLevHv", "r", "voltLevHv", py_name="voltLevHv"),
        DgsProperty("voltLevMv", "r", "voltLevMv", py_name="voltLevMv"),
        DgsProperty("rmin", "r", "rmin", py_name="rmin"),
        DgsProperty("gmin", "r", "gmin", py_name="gmin"),
        DgsProperty("ymodmin", "r", "ymodmin", py_name="ymodmin"),
        DgsProperty("voltLevCB", "r", "voltLevCB", py_name="voltLevCB"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("iStartTime", "i", "iStartTime", py_name="iStartTime"),
        DgsProperty("iEndTime", "i", "iEndTime", py_name="iEndTime"),
        DgsProperty("diagramSearchAttribs", "a:2048", "diagramSearchAttribs", py_name="diagramSearchAttribs"),
        DgsProperty("sSymbol", "a:2048", "sSymbol", py_name="sSymbol"),
        DgsProperty("sBordSym", "a:2048", "sBordSym", py_name="sBordSym"),
        DgsProperty("sDefSym", "a:2048", "sDefSym", py_name="sDefSym"),
        DgsProperty("overviewDetails", "a:2048", "overviewDetails", py_name="overviewDetails"),
        DgsProperty("drawingToolbarStateSchematic", "a:2048", "drawingToolbarStateSchematic", py_name="drawingToolbarStateSchematic"),
        DgsProperty("drawingToolbarStateGeographic", "a:2048", "drawingToolbarStateGeographic", py_name="drawingToolbarStateGeographic"),
        DgsProperty("drawingToolbarStateBlock", "a:2048", "drawingToolbarStateBlock", py_name="drawingToolbarStateBlock"),
        DgsProperty("drawingToolbarStatePlot", "a:2048", "drawingToolbarStatePlot", py_name="drawingToolbarStatePlot"),
        DgsProperty("drawingToolbarStateModelicaClocked", "a:2048", "drawingToolbarStateModelicaClocked", py_name="drawingToolbarStateModelicaClocked", optional=True),
        DgsProperty("drawingToolbarStateModelicaHybrid", "a:2048", "drawingToolbarStateModelicaHybrid", py_name="drawingToolbarStateModelicaHybrid", optional=True),
        DgsProperty("drawingToolbarStateModelica", "a:2048", "drawingToolbarStateModelica", py_name="drawingToolbarStateModelica", optional=True),
        DgsProperty("fontsStr", "a:2048", "fontsStr", py_name="fontsStr"),
        DgsProperty("extDataDir", "a:2048", "extDataDir", py_name="extDataDir"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("odbcSettings", "p", "odbcSettings", py_name="odbcSettings"),
        DgsProperty("defaultPlotColourPalette", "p", "defaultPlotColourPalette", py_name="defaultPlotColourPalette"),
        DgsProperty("defaultPlotStyle", "p", "defaultPlotStyle", py_name="defaultPlotStyle"),
    ]

    def __init__(self) -> None:
        """Initialize project settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.clenexp: str = ""
        self.cspqexp: str = ""
        self.cspqexpgen: str = ""
        self.currency: str = ""
        self.ldfVoltExp: str = ""
        self.ldfAmpExp: str = ""
        self.ldfPowerExp: str = ""
        self.shcVoltExp: str = ""
        self.shcAmpExp: str = ""
        self.shcPowerExp: str = ""
        self.iSchemeStatus: int = 0
        self.ilenunit: int = 0
        self.iAutoSlack: int = 0
        self.refMachinePrio: int = 0
        self.onForNoneFBcon: int = 0
        self.iStatus: int = 0
        self.iFlowOrient: int = 0
        self.iCalcSymComp: int = 0
        self.lneLoadingCalc: int = 0
        self.branchLoadingCalc: int = 0
        self.iAutoOutOfServ: int = 0
        self.iTowEarthRed: int = 0
        self.resultFileType: int = 0
        self.maxReadBuffSize: int = 0
        self.autoDetectMaxThreadCount: int = 0
        self.maxThreadCount: int = 0
        self.iBBAlgo: int = 0
        self.iSuppliedElmsAlgo: int = 0
        self.useLegacyProtectionPlots: int = 0
        self.iIsolateWithEarth: int = 0
        self.iIsolateBrkOnly: int = 0
        self.iSwitchAmbiguous: int = 0
        self.applyAutomatically: int = 0
        self.iShowInactElts: int = 0
        self.geoCoordinateSystem: int = 0
        self.customEpsgCode: int = 0
        self.iBayInNewStat: int = 0
        self.iNewSubstatLayout: int = 0
        self.showDiaextdata: int = 0
        self.iopt_switch: int = 0
        self.iSwtTypGrThan: int = 0
        self.iSwtTypSmThan: int = 0
        self.outages: int = 0
        self.iPlannedOutOrder: int = 0
        self.fontSglLabNod: int = 0
        self.fontSglLabBra: int = 0
        self.fontSglResNod: int = 0
        self.fontSglResBra: int = 0
        self.fontSglTitle: int = 0
        self.fontBlkLabNod: int = 0
        self.fontBlkLabBra: int = 0
        self.fontBlkTitle: int = 0
        self.showJumpTo: int = 0
        self.maxJumpTo: int = 0
        self.prefShowSite: int = 0
        self.ldfVoltPrec: int = 0
        self.ldfAmpPrec: int = 0
        self.ldfPowerPrec: int = 0
        self.shcVoltPrec: int = 0
        self.shcAmpPrec: int = 0
        self.shcPowerPrec: int = 0
        self.perUnitPrec: int = 0
        self.percentPrec: int = 0
        self.degreePrec: int = 0
        self.energyPrec: int = 0
        self.currencyPrec: int = 0
        self.otherPrec: int = 0
        self.displayNameMode: int = 0
        self.showSubStatName: int = 0
        self.showSiteName: int = 0
        self.useNewPlotFramework: int | None = None
        self.frnom: float = 0.0
        self.dunomelne: float = 0.0
        self.dunomeswt: float = 0.0
        self.dudevtrf: float = 0.0
        self.dudevother: float = 0.0
        self.geoBoundsWest: float = 0.0
        self.geoBoundsEast: float = 0.0
        self.geoBoundsSouth: float = 0.0
        self.geoBoundsNorth: float = 0.0
        self.thrWrnLength: float = 0.0
        self.Sbase: float = 0.0
        self.voltLevHv: float = 0.0
        self.voltLevMv: float = 0.0
        self.rmin: float = 0.0
        self.gmin: float = 0.0
        self.ymodmin: float = 0.0
        self.voltLevCB: float = 0.0
        self.gnrl_modif: int = 0
        self.iStartTime: int = 0
        self.iEndTime: int = 0
        self.diagramSearchAttribs: str = ""
        self.sSymbol: str = ""
        self.sBordSym: str = ""
        self.sDefSym: str = ""
        self.overviewDetails: str = ""
        self.drawingToolbarStateSchematic: str = ""
        self.drawingToolbarStateGeographic: str = ""
        self.drawingToolbarStateBlock: str = ""
        self.drawingToolbarStatePlot: str = ""
        self.drawingToolbarStateModelicaClocked: str | None = None
        self.drawingToolbarStateModelicaHybrid: str | None = None
        self.drawingToolbarStateModelica: str | None = None
        self.fontsStr: str = ""
        self.extDataDir: str = ""
        self.root_id: str | None = None
        self.odbcSettings: str | None = None
        self.defaultPlotColourPalette: str | None = None
        self.defaultPlotStyle: str | None = None
        self.sSubstTyp: List[str] = list()
        self.sSiteTypes: List[str] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetPrj:
        """Read source text and string arrays without trimming whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed project settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetPrj = super().parse_line(line, header_map)
        obj.sSubstTyp = parse_dgs_text_array(parts, header_map, "sSubstTyp")
        obj.sSiteTypes = parse_dgs_text_array(parts, header_map, "sSiteTypes")
        raw_diagramSearchAttribs: str | None = dgs_get(parts, header_map, "diagramSearchAttribs")
        if raw_diagramSearchAttribs is not None and raw_diagramSearchAttribs != "*":
            obj.diagramSearchAttribs = raw_diagramSearchAttribs
        else:
            pass
        raw_sSymbol: str | None = dgs_get(parts, header_map, "sSymbol")
        if raw_sSymbol is not None and raw_sSymbol != "*":
            obj.sSymbol = raw_sSymbol
        else:
            pass
        raw_sBordSym: str | None = dgs_get(parts, header_map, "sBordSym")
        if raw_sBordSym is not None and raw_sBordSym != "*":
            obj.sBordSym = raw_sBordSym
        else:
            pass
        raw_sDefSym: str | None = dgs_get(parts, header_map, "sDefSym")
        if raw_sDefSym is not None and raw_sDefSym != "*":
            obj.sDefSym = raw_sDefSym
        else:
            pass
        raw_overviewDetails: str | None = dgs_get(parts, header_map, "overviewDetails")
        if raw_overviewDetails is not None and raw_overviewDetails != "*":
            obj.overviewDetails = raw_overviewDetails
        else:
            pass
        raw_drawingToolbarStateSchematic: str | None = dgs_get(parts, header_map, "drawingToolbarStateSchematic")
        if raw_drawingToolbarStateSchematic is not None and raw_drawingToolbarStateSchematic != "*":
            obj.drawingToolbarStateSchematic = raw_drawingToolbarStateSchematic
        else:
            pass
        raw_drawingToolbarStateGeographic: str | None = dgs_get(parts, header_map, "drawingToolbarStateGeographic")
        if raw_drawingToolbarStateGeographic is not None and raw_drawingToolbarStateGeographic != "*":
            obj.drawingToolbarStateGeographic = raw_drawingToolbarStateGeographic
        else:
            pass
        raw_drawingToolbarStateBlock: str | None = dgs_get(parts, header_map, "drawingToolbarStateBlock")
        if raw_drawingToolbarStateBlock is not None and raw_drawingToolbarStateBlock != "*":
            obj.drawingToolbarStateBlock = raw_drawingToolbarStateBlock
        else:
            pass
        raw_drawingToolbarStatePlot: str | None = dgs_get(parts, header_map, "drawingToolbarStatePlot")
        if raw_drawingToolbarStatePlot is not None and raw_drawingToolbarStatePlot != "*":
            obj.drawingToolbarStatePlot = raw_drawingToolbarStatePlot
        else:
            pass
        raw_drawingToolbarStateModelicaClocked: str | None = dgs_get(parts, header_map, "drawingToolbarStateModelicaClocked")
        if raw_drawingToolbarStateModelicaClocked is not None and raw_drawingToolbarStateModelicaClocked not in ("", "*"):
            obj.drawingToolbarStateModelicaClocked = raw_drawingToolbarStateModelicaClocked
        else:
            pass
        raw_drawingToolbarStateModelica: str | None = dgs_get(parts, header_map, "drawingToolbarStateModelica")
        if raw_drawingToolbarStateModelica is not None and raw_drawingToolbarStateModelica not in ("", "*"):
            obj.drawingToolbarStateModelica = raw_drawingToolbarStateModelica
        else:
            pass
        raw_drawingToolbarStateModelicaHybrid: str | None = dgs_get(parts, header_map, "drawingToolbarStateModelicaHybrid")
        if raw_drawingToolbarStateModelicaHybrid is not None and raw_drawingToolbarStateModelicaHybrid not in ("", "*"):
            obj.drawingToolbarStateModelicaHybrid = raw_drawingToolbarStateModelicaHybrid
        else:
            pass
        raw_fontsStr: str | None = dgs_get(parts, header_map, "fontsStr")
        if raw_fontsStr is not None and raw_fontsStr != "*":
            obj.fontsStr = raw_fontsStr
        else:
            pass
        raw_extDataDir: str | None = dgs_get(parts, header_map, "extDataDir")
        if raw_extDataDir is not None and raw_extDataDir != "*":
            obj.extDataDir = raw_extDataDir
        else:
            pass
        return obj
