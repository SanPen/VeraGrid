# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, parse_dgs_string_vector, parse_dgs_text_array, split_dgs_line



class PltDataseries(DGSElement):
    """PowerFactory PltDataseries plot configuration."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'resultTypeFilter', 'iSchemeStatus', 'autoSearchResultFile', 'useIndividualResults', 'enableCurveShapes', 'dataTransformationMode', 'curveStackingMode', 'drawDirectionArrows', 'showHarmonicFundFrequency', 'showTotalHarmonicDistortion', 'specifyTimeRange', 'specifyByDate', 'harmonicLimitsFillColor', 'harmonicLimitsFillStyle', 'normalisationUnit', 'labelFontColor', 'labelFontID', 'numFormatMode', 'numFormatDigits', 'numFormatDecimals', 'numExponentCase', 'numFormatShowPlus', 'autoPositionCurveArea', 'drawBorder', 'fillBackground', 'borderColor', 'borderStyle', 'borderWidth', 'fillColor', 'timeRangeMin', 'timeRangeMax', 'curveAreaLeft', 'curveAreaBottom', 'curveAreaRight', 'curveAreaTop', 'gnrl_modif', 'fold_id', 'root_id', 'userSelectedResultFile', 'discreteBarAxisPath', 'colourPalette', 'curveTableVisible', 'curveTableNormalise', 'curveTableNormValue', 'curveTableAxisIndexY', 'curveTableNormaliseX', 'curveTableNormValueX', 'curveTableAxisIndexX', 'curveTableColor', 'curveTableLineStyle', 'curveTableLineWidth', 'curveTableSampleMarker', 'curveTableShape', 'curveTableFillStyle', 'harmonicStandard', 'harmonicLimits', 'curveVariableStore', 'curveAngleStore', 'curveVariableStoreX', 'curveTableLabel', 'curveTableResultFile', 'curveTableElement', 'curveFunctionStore', 'curveTableElementX', 'discreteBarAxisElements')
    element_type = "PltDataseries"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("resultTypeFilter", "a:6", "resultTypeFilter", py_name="resultTypeFilter"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("autoSearchResultFile", "i", "autoSearchResultFile", py_name="autoSearchResultFile"),
        DgsProperty("useIndividualResults", "i", "useIndividualResults", py_name="useIndividualResults"),
        DgsProperty("enableCurveShapes", "i", "enableCurveShapes", py_name="enableCurveShapes"),
        DgsProperty("dataTransformationMode", "i", "dataTransformationMode", py_name="dataTransformationMode"),
        DgsProperty("curveStackingMode", "i", "curveStackingMode", py_name="curveStackingMode"),
        DgsProperty("drawDirectionArrows", "i", "drawDirectionArrows", py_name="drawDirectionArrows"),
        DgsProperty("showHarmonicFundFrequency", "i", "showHarmonicFundFrequency", py_name="showHarmonicFundFrequency"),
        DgsProperty("showTotalHarmonicDistortion", "i", "showTotalHarmonicDistortion", py_name="showTotalHarmonicDistortion"),
        DgsProperty("specifyTimeRange", "i", "specifyTimeRange", py_name="specifyTimeRange"),
        DgsProperty("specifyByDate", "i", "specifyByDate", py_name="specifyByDate"),
        DgsProperty("harmonicLimitsFillColor", "i", "harmonicLimitsFillColor", py_name="harmonicLimitsFillColor"),
        DgsProperty("harmonicLimitsFillStyle", "i", "harmonicLimitsFillStyle", py_name="harmonicLimitsFillStyle"),
        DgsProperty("normalisationUnit", "i", "normalisationUnit", py_name="normalisationUnit"),
        DgsProperty("labelFontColor", "i", "labelFontColor", py_name="labelFontColor"),
        DgsProperty("labelFontID", "i", "labelFontID", py_name="labelFontID"),
        DgsProperty("numFormatMode", "i", "numFormatMode", py_name="numFormatMode"),
        DgsProperty("numFormatDigits", "i", "numFormatDigits", py_name="numFormatDigits"),
        DgsProperty("numFormatDecimals", "i", "numFormatDecimals", py_name="numFormatDecimals"),
        DgsProperty("numExponentCase", "i", "numExponentCase", py_name="numExponentCase"),
        DgsProperty("numFormatShowPlus", "i", "numFormatShowPlus", py_name="numFormatShowPlus"),
        DgsProperty("autoPositionCurveArea", "i", "autoPositionCurveArea", py_name="autoPositionCurveArea"),
        DgsProperty("drawBorder", "i", "drawBorder", py_name="drawBorder"),
        DgsProperty("fillBackground", "i", "fillBackground", py_name="fillBackground"),
        DgsProperty("borderColor", "i", "borderColor", py_name="borderColor"),
        DgsProperty("borderStyle", "i", "borderStyle", py_name="borderStyle"),
        DgsProperty("borderWidth", "i", "borderWidth", py_name="borderWidth"),
        DgsProperty("fillColor", "i", "fillColor", py_name="fillColor"),
        DgsProperty("timeRangeMin", "r", "timeRangeMin", py_name="timeRangeMin"),
        DgsProperty("timeRangeMax", "r", "timeRangeMax", py_name="timeRangeMax"),
        DgsProperty("curveAreaLeft", "r", "curveAreaLeft", py_name="curveAreaLeft"),
        DgsProperty("curveAreaBottom", "r", "curveAreaBottom", py_name="curveAreaBottom"),
        DgsProperty("curveAreaRight", "r", "curveAreaRight", py_name="curveAreaRight"),
        DgsProperty("curveAreaTop", "r", "curveAreaTop", py_name="curveAreaTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("userSelectedResultFile", "p", "userSelectedResultFile", py_name="userSelectedResultFile"),
        DgsProperty("discreteBarAxisPath", "p", "discreteBarAxisPath", py_name="discreteBarAxisPath"),
        DgsProperty("colourPalette", "p", "colourPalette", py_name="colourPalette"),
    ]

    def __init__(self) -> None:
        """Initialize PltDataseries fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.resultTypeFilter: str = ""
        self.iSchemeStatus: int = 0
        self.autoSearchResultFile: int = 0
        self.useIndividualResults: int = 0
        self.enableCurveShapes: int = 0
        self.dataTransformationMode: int = 0
        self.curveStackingMode: int = 0
        self.drawDirectionArrows: int = 0
        self.showHarmonicFundFrequency: int = 0
        self.showTotalHarmonicDistortion: int = 0
        self.specifyTimeRange: int = 0
        self.specifyByDate: int = 0
        self.harmonicLimitsFillColor: int = 0
        self.harmonicLimitsFillStyle: int = 0
        self.normalisationUnit: int = 0
        self.labelFontColor: int = 0
        self.labelFontID: int = 0
        self.numFormatMode: int = 0
        self.numFormatDigits: int = 0
        self.numFormatDecimals: int = 0
        self.numExponentCase: int = 0
        self.numFormatShowPlus: int = 0
        self.autoPositionCurveArea: int = 0
        self.drawBorder: int = 0
        self.fillBackground: int = 0
        self.borderColor: int = 0
        self.borderStyle: int = 0
        self.borderWidth: int = 0
        self.fillColor: int = 0
        self.timeRangeMin: float = 0.0
        self.timeRangeMax: float = 0.0
        self.curveAreaLeft: float = 0.0
        self.curveAreaBottom: float = 0.0
        self.curveAreaRight: float = 0.0
        self.curveAreaTop: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.userSelectedResultFile: str | None = None
        self.discreteBarAxisPath: str | None = None
        self.colourPalette: str | None = None
        self.curveTableVisible: List[float | None] = list()
        self.curveTableNormalise: List[float | None] = list()
        self.curveTableNormValue: List[float | None] = list()
        self.curveTableAxisIndexY: List[float | None] = list()
        self.curveTableNormaliseX: List[float | None] = list()
        self.curveTableNormValueX: List[float | None] = list()
        self.curveTableAxisIndexX: List[float | None] = list()
        self.curveTableColor: List[float | None] = list()
        self.curveTableLineStyle: List[float | None] = list()
        self.curveTableLineWidth: List[float | None] = list()
        self.curveTableSampleMarker: List[float | None] = list()
        self.curveTableShape: List[float | None] = list()
        self.curveTableFillStyle: List[float | None] = list()
        self.harmonicStandard: str = ""
        self.harmonicLimits: str = ""
        self.curveVariableStore: List[str] = list()
        self.curveAngleStore: List[str] = list()
        self.curveVariableStoreX: List[str] = list()
        self.curveTableLabel: List[str] = list()
        self.curveTableResultFile: List[str | None] = list()
        self.curveTableElement: List[str | None] = list()
        self.curveFunctionStore: List[str | None] = list()
        self.curveTableElementX: List[str | None] = list()
        self.discreteBarAxisElements: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> PltDataseries:
        """Parse plot text and curve vectors.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed plot configuration.
        """
        parts: List[str] = split_dgs_line(line)
        obj: PltDataseries = super().parse_line(line, header_map)
        obj.curveTableVisible = parse_dgs_bounded_float_vector(parts, header_map, "curveTableVisible", len(header_map))
        obj.curveTableNormalise = parse_dgs_bounded_float_vector(parts, header_map, "curveTableNormalise", len(header_map))
        obj.curveTableNormValue = parse_dgs_bounded_float_vector(parts, header_map, "curveTableNormValue", len(header_map))
        obj.curveTableAxisIndexY = parse_dgs_bounded_float_vector(parts, header_map, "curveTableAxisIndexY", len(header_map))
        obj.curveTableNormaliseX = parse_dgs_bounded_float_vector(parts, header_map, "curveTableNormaliseX", len(header_map))
        obj.curveTableNormValueX = parse_dgs_bounded_float_vector(parts, header_map, "curveTableNormValueX", len(header_map))
        obj.curveTableAxisIndexX = parse_dgs_bounded_float_vector(parts, header_map, "curveTableAxisIndexX", len(header_map))
        obj.curveTableColor = parse_dgs_bounded_float_vector(parts, header_map, "curveTableColor", len(header_map))
        obj.curveTableLineStyle = parse_dgs_bounded_float_vector(parts, header_map, "curveTableLineStyle", len(header_map))
        obj.curveTableLineWidth = parse_dgs_bounded_float_vector(parts, header_map, "curveTableLineWidth", len(header_map))
        obj.curveTableSampleMarker = parse_dgs_bounded_float_vector(parts, header_map, "curveTableSampleMarker", len(header_map))
        obj.curveTableShape = parse_dgs_bounded_float_vector(parts, header_map, "curveTableShape", len(header_map))
        obj.curveTableFillStyle = parse_dgs_bounded_float_vector(parts, header_map, "curveTableFillStyle", len(header_map))
        harmonicStandard_text: str | None = parse_dgs_string_vector(parts, header_map, "harmonicStandard")
        if harmonicStandard_text is not None:
            obj.harmonicStandard = harmonicStandard_text
        else:
            pass
        harmonicLimits_text: str | None = parse_dgs_string_vector(parts, header_map, "harmonicLimits")
        if harmonicLimits_text is not None:
            obj.harmonicLimits = harmonicLimits_text
        else:
            pass
        obj.curveVariableStore = parse_dgs_text_array(parts, header_map, "curveVariableStore")
        obj.curveAngleStore = parse_dgs_text_array(parts, header_map, "curveAngleStore")
        obj.curveVariableStoreX = parse_dgs_text_array(parts, header_map, "curveVariableStoreX")
        obj.curveTableLabel = parse_dgs_text_array(parts, header_map, "curveTableLabel")
        obj.curveTableResultFile = parse_dgs_reference_vector(parts, header_map, "curveTableResultFile")
        obj.curveTableElement = parse_dgs_reference_vector(parts, header_map, "curveTableElement")
        obj.curveFunctionStore = parse_dgs_reference_vector(parts, header_map, "curveFunctionStore")
        obj.curveTableElementX = parse_dgs_reference_vector(parts, header_map, "curveTableElementX")
        obj.discreteBarAxisElements = parse_dgs_reference_vector(parts, header_map, "discreteBarAxisElements")
        return obj
