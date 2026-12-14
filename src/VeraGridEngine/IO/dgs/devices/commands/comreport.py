# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_reference_vector, split_dgs_line



class ComReport(DGSElement):
    """PowerFactory report generation settings and selections."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'mergedName', 'reportTitle', 'titleInfoPrj', 'exportFolder', 'reportAuthor', 'exportFormat', 'iSchemeStatus', 'defaultsInit', 'compMode', 'enableVltFlt', 'enableVltMin', 'enableVltMax', 'enableGrpFlt', 'grpFltMode', 'enableSelFlt', 'inclContSel', 'inclContRec', 'enableCustFlt', 'custFltMode', 'specifyStyle', 'pgeOrient', 'exportDocuments', 'openExported', 'optImgQuality', 'smoothUpscale', 'pdfCompliance', 'optEmbedFonts', 'expPageSheet', 'expPageBreaks', 'order', 'vltFltMin', 'vltFltMax', 'gnrl_modif', 'vecCategories', 'paramsId', 'paramsValue', 'dependencyIds', 'root_id', 'fmTemplate', 'hfTemplate', 'selFltPtr', 'styleGeneral', 'styleToc', 'pgeFormat', 'vecReports', 'fltGroupings', 'custFilters', 'paramsReport', 'dependencyObj', "raw_pfd_payload")
    element_type = "ComReport"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("mergedName", "a:80", "mergedName", py_name="mergedName"),
        DgsProperty("reportTitle", "a:80", "reportTitle", py_name="reportTitle"),
        DgsProperty("titleInfoPrj", "a:80", "titleInfoPrj", py_name="titleInfoPrj"),
        DgsProperty("exportFolder", "a:2048", "exportFolder", py_name="exportFolder"),
        DgsProperty("reportAuthor", "a:2048", "reportAuthor", py_name="reportAuthor"),
        DgsProperty("exportFormat", "a:2048", "exportFormat", py_name="exportFormat"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("defaultsInit", "i", "defaultsInit", py_name="defaultsInit"),
        DgsProperty("compMode", "i", "compMode", py_name="compMode"),
        DgsProperty("enableVltFlt", "i", "enableVltFlt", py_name="enableVltFlt"),
        DgsProperty("enableVltMin", "i", "enableVltMin", py_name="enableVltMin"),
        DgsProperty("enableVltMax", "i", "enableVltMax", py_name="enableVltMax"),
        DgsProperty("enableGrpFlt", "i", "enableGrpFlt", py_name="enableGrpFlt"),
        DgsProperty("grpFltMode", "i", "grpFltMode", py_name="grpFltMode"),
        DgsProperty("enableSelFlt", "i", "enableSelFlt", py_name="enableSelFlt"),
        DgsProperty("inclContSel", "i", "inclContSel", py_name="inclContSel"),
        DgsProperty("inclContRec", "i", "inclContRec", py_name="inclContRec"),
        DgsProperty("enableCustFlt", "i", "enableCustFlt", py_name="enableCustFlt"),
        DgsProperty("custFltMode", "i", "custFltMode", py_name="custFltMode"),
        DgsProperty("specifyStyle", "i", "specifyStyle", py_name="specifyStyle"),
        DgsProperty("pgeOrient", "i", "pgeOrient", py_name="pgeOrient"),
        DgsProperty("exportDocuments", "i", "exportDocuments", py_name="exportDocuments"),
        DgsProperty("openExported", "i", "openExported", py_name="openExported"),
        DgsProperty("optImgQuality", "i", "optImgQuality", py_name="optImgQuality"),
        DgsProperty("smoothUpscale", "i", "smoothUpscale", py_name="smoothUpscale"),
        DgsProperty("pdfCompliance", "i", "pdfCompliance", py_name="pdfCompliance"),
        DgsProperty("optEmbedFonts", "i", "optEmbedFonts", py_name="optEmbedFonts"),
        DgsProperty("expPageSheet", "i", "expPageSheet", py_name="expPageSheet"),
        DgsProperty("expPageBreaks", "i", "expPageBreaks", py_name="expPageBreaks"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("vltFltMin", "r", "vltFltMin", py_name="vltFltMin"),
        DgsProperty("vltFltMax", "r", "vltFltMax", py_name="vltFltMax"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("vecCategories", "a:2048", "vecCategories", py_name="vecCategories"),
        DgsProperty("paramsId", "a:2048", "paramsId", py_name="paramsId"),
        DgsProperty("paramsValue", "a:2048", "paramsValue", py_name="paramsValue"),
        DgsProperty("dependencyIds", "a:2048", "dependencyIds", py_name="dependencyIds"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("fmTemplate", "p", "fmTemplate", py_name="fmTemplate"),
        DgsProperty("hfTemplate", "p", "hfTemplate", py_name="hfTemplate"),
        DgsProperty("selFltPtr", "p", "selFltPtr", py_name="selFltPtr"),
        DgsProperty("styleGeneral", "p", "styleGeneral", py_name="styleGeneral"),
        DgsProperty("styleToc", "p", "styleToc", py_name="styleToc"),
        DgsProperty("pgeFormat", "p", "pgeFormat", py_name="pgeFormat"),
    ]

    def __init__(self) -> None:
        """Initialize report settings.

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
        self.mergedName: str = ""
        self.reportTitle: str = ""
        self.titleInfoPrj: str = ""
        self.exportFolder: str = ""
        self.reportAuthor: str = ""
        self.exportFormat: str = ""
        self.iSchemeStatus: int = 0
        self.defaultsInit: int = 0
        self.compMode: int = 0
        self.enableVltFlt: int = 0
        self.enableVltMin: int = 0
        self.enableVltMax: int = 0
        self.enableGrpFlt: int = 0
        self.grpFltMode: int = 0
        self.enableSelFlt: int = 0
        self.inclContSel: int = 0
        self.inclContRec: int = 0
        self.enableCustFlt: int = 0
        self.custFltMode: int = 0
        self.specifyStyle: int = 0
        self.pgeOrient: int = 0
        self.exportDocuments: int = 0
        self.openExported: int = 0
        self.optImgQuality: int = 0
        self.smoothUpscale: int = 0
        self.pdfCompliance: int = 0
        self.optEmbedFonts: int = 0
        self.expPageSheet: int = 0
        self.expPageBreaks: int = 0
        self.order: float = 0.0
        self.vltFltMin: float = 0.0
        self.vltFltMax: float = 0.0
        self.gnrl_modif: int = 0
        self.vecCategories: str = ""
        self.paramsId: str = ""
        self.paramsValue: str = ""
        self.dependencyIds: str = ""
        self.root_id: str | None = None
        self.fmTemplate: str | None = None
        self.hfTemplate: str | None = None
        self.selFltPtr: str | None = None
        self.styleGeneral: str | None = None
        self.styleToc: str | None = None
        self.pgeFormat: str | None = None
        self.vecReports: List[str | None] = list()
        self.fltGroupings: List[str | None] = list()
        self.custFilters: List[str | None] = list()
        self.paramsReport: List[str | None] = list()
        self.dependencyObj: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComReport:
        """Read report parameter text and ordered references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed report command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComReport = super().parse_line(line, header_map)
        raw_vecCategories: str | None = dgs_get(parts, header_map, "vecCategories")
        if raw_vecCategories is not None and raw_vecCategories != "*":
            obj.vecCategories = raw_vecCategories
        else:
            pass
        raw_paramsId: str | None = dgs_get(parts, header_map, "paramsId")
        if raw_paramsId is not None and raw_paramsId != "*":
            obj.paramsId = raw_paramsId
        else:
            pass
        raw_paramsValue: str | None = dgs_get(parts, header_map, "paramsValue")
        if raw_paramsValue is not None and raw_paramsValue != "*":
            obj.paramsValue = raw_paramsValue
        else:
            pass
        raw_dependencyIds: str | None = dgs_get(parts, header_map, "dependencyIds")
        if raw_dependencyIds is not None and raw_dependencyIds != "*":
            obj.dependencyIds = raw_dependencyIds
        else:
            pass
        obj.vecReports = parse_dgs_reference_vector(parts, header_map, "vecReports")
        obj.fltGroupings = parse_dgs_reference_vector(parts, header_map, "fltGroupings")
        obj.custFilters = parse_dgs_reference_vector(parts, header_map, "custFilters")
        obj.paramsReport = parse_dgs_reference_vector(parts, header_map, "paramsReport")
        obj.dependencyObj = parse_dgs_reference_vector(parts, header_map, "dependencyObj")
        return obj
