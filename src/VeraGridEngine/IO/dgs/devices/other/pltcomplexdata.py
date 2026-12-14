# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class PltComplexdata(DGSElement):
    """PowerFactory PltComplexdata source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'dataSourceType', 'iopt_dataSourceVariables', 'iopt_dataSourceResultFile', 'useIndividualResults', 'vectorLabels', 'drawArrowHeads', 'enableVectorTrafo', 'showAllPhases', 'enableUnitAutoScaling', 'labelFontColor', 'labelFontID', 'numFormatMode', 'numFormatDigits', 'numFormatDecimals', 'numExponentCase', 'numFormatShowPlus', 'autoPositionCurveArea', 'drawBorder', 'fillBackground', 'borderColor', 'borderStyle', 'borderWidth', 'fillColor', 'timePoint', 'curveAreaLeft', 'curveAreaBottom', 'curveAreaRight', 'curveAreaTop', 'gnrl_modif', 'complexVariable', 'transformationVariable', 'dataTableLabel', 'unitScalingTableUnit', 'root_id', 'commonResultFile', 'timePointCursor', 'colourPalette', 'dataTableVisible', 'dataTableTrafoOperator', 'dataTableColour', 'dataTableLineStyle', 'dataTableLineWidth', 'unitScalingTableScale', 'dataTableResultFile', 'dataTableElement', 'raw_pfd_payload',)
    element_type = "PltComplexdata"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('dataSourceType', 101), ('iopt_dataSourceVariables', 101), ('iopt_dataSourceResultFile', 101), ('useIndividualResults', 101), ('vectorLabels', 101), ('drawArrowHeads', 101), ('enableVectorTrafo', 101), ('showAllPhases', 101), ('enableUnitAutoScaling', 101), ('labelFontColor', 101), ('labelFontID', 101), ('numFormatMode', 101), ('numFormatDigits', 101), ('numFormatDecimals', 101), ('numExponentCase', 101), ('numFormatShowPlus', 101), ('autoPositionCurveArea', 101), ('drawBorder', 101), ('fillBackground', 101), ('borderColor', 101), ('borderStyle', 101), ('borderWidth', 101), ('fillColor', 101), ('timePoint', 103), ('curveAreaLeft', 103), ('curveAreaBottom', 103), ('curveAreaRight', 103), ('curveAreaTop', 103), ('gnrl_modif', 104), ('dataTableVisible', 300), ('dataTableTrafoOperator', 300), ('dataTableColour', 300), ('dataTableLineStyle', 300), ('dataTableLineWidth', 300), ('unitScalingTableScale', 300), ('complexVariable', 302), ('transformationVariable', 302), ('dataTableLabel', 302), ('unitScalingTableUnit', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('commonResultFile', 400), ('timePointCursor', 400), ('colourPalette', 400), ('dataTableResultFile', 401), ('dataTableElement', 401), ('charact', 500)]
    numeric_names = ('dataTableVisible', 'dataTableTrafoOperator', 'dataTableColour', 'dataTableLineStyle', 'dataTableLineWidth', 'unitScalingTableScale')
    reference_names = ('dataTableResultFile', 'dataTableElement')
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("dataSourceType", "i", "dataSourceType", py_name="dataSourceType"),
        DgsProperty("iopt_dataSourceVariables", "i", "iopt_dataSourceVariables", py_name="iopt_dataSourceVariables"),
        DgsProperty("iopt_dataSourceResultFile", "i", "iopt_dataSourceResultFile", py_name="iopt_dataSourceResultFile"),
        DgsProperty("useIndividualResults", "i", "useIndividualResults", py_name="useIndividualResults"),
        DgsProperty("vectorLabels", "i", "vectorLabels", py_name="vectorLabels"),
        DgsProperty("drawArrowHeads", "i", "drawArrowHeads", py_name="drawArrowHeads"),
        DgsProperty("enableVectorTrafo", "i", "enableVectorTrafo", py_name="enableVectorTrafo"),
        DgsProperty("showAllPhases", "i", "showAllPhases", py_name="showAllPhases"),
        DgsProperty("enableUnitAutoScaling", "i", "enableUnitAutoScaling", py_name="enableUnitAutoScaling"),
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
        DgsProperty("timePoint", "r", "timePoint", py_name="timePoint"),
        DgsProperty("curveAreaLeft", "r", "curveAreaLeft", py_name="curveAreaLeft"),
        DgsProperty("curveAreaBottom", "r", "curveAreaBottom", py_name="curveAreaBottom"),
        DgsProperty("curveAreaRight", "r", "curveAreaRight", py_name="curveAreaRight"),
        DgsProperty("curveAreaTop", "r", "curveAreaTop", py_name="curveAreaTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("complexVariable", "a:2048", "complexVariable", py_name="complexVariable"),
        DgsProperty("transformationVariable", "a:2048", "transformationVariable", py_name="transformationVariable"),
        DgsProperty("dataTableLabel", "a:2048", "dataTableLabel", py_name="dataTableLabel"),
        DgsProperty("unitScalingTableUnit", "a:2048", "unitScalingTableUnit", py_name="unitScalingTableUnit"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("commonResultFile", "p", "commonResultFile", py_name="commonResultFile"),
        DgsProperty("timePointCursor", "p", "timePointCursor", py_name="timePointCursor"),
        DgsProperty("colourPalette", "p", "colourPalette", py_name="colourPalette"),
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
        self.iSchemeStatus: int = 0
        self.dataSourceType: int = 0
        self.iopt_dataSourceVariables: int = 0
        self.iopt_dataSourceResultFile: int = 0
        self.useIndividualResults: int = 0
        self.vectorLabels: int = 0
        self.drawArrowHeads: int = 0
        self.enableVectorTrafo: int = 0
        self.showAllPhases: int = 0
        self.enableUnitAutoScaling: int = 0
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
        self.timePoint: float = 0.0
        self.curveAreaLeft: float = 0.0
        self.curveAreaBottom: float = 0.0
        self.curveAreaRight: float = 0.0
        self.curveAreaTop: float = 0.0
        self.gnrl_modif: int = 0
        self.complexVariable: str = ""
        self.transformationVariable: str = ""
        self.dataTableLabel: str = ""
        self.unitScalingTableUnit: str = ""
        self.root_id: str | None = None
        self.commonResultFile: str | None = None
        self.timePointCursor: str | None = None
        self.colourPalette: str | None = None
        self.dataTableVisible: List[float | None] = list()
        self.dataTableTrafoOperator: List[float | None] = list()
        self.dataTableColour: List[float | None] = list()
        self.dataTableLineStyle: List[float | None] = list()
        self.dataTableLineWidth: List[float | None] = list()
        self.unitScalingTableScale: List[float | None] = list()
        self.dataTableResultFile: List[str | None] = list()
        self.dataTableElement: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.dataTableVisible, self.dataTableTrafoOperator, self.dataTableColour, self.dataTableLineStyle, self.dataTableLineWidth, self.unitScalingTableScale)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.dataTableResultFile, self.dataTableElement)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> PltComplexdata:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: PltComplexdata = super().parse_line(line, header_map)
        obj.dataTableVisible = parse_dgs_bounded_float_vector(parts, header_map, "dataTableVisible", len(header_map))
        obj.dataTableTrafoOperator = parse_dgs_bounded_float_vector(parts, header_map, "dataTableTrafoOperator", len(header_map))
        obj.dataTableColour = parse_dgs_bounded_float_vector(parts, header_map, "dataTableColour", len(header_map))
        obj.dataTableLineStyle = parse_dgs_bounded_float_vector(parts, header_map, "dataTableLineStyle", len(header_map))
        obj.dataTableLineWidth = parse_dgs_bounded_float_vector(parts, header_map, "dataTableLineWidth", len(header_map))
        obj.unitScalingTableScale = parse_dgs_bounded_float_vector(parts, header_map, "unitScalingTableScale", len(header_map))
        obj.dataTableResultFile = parse_dgs_reference_vector(parts, header_map, "dataTableResultFile")
        obj.dataTableElement = parse_dgs_reference_vector(parts, header_map, "dataTableElement")
        raw_complexVariable: str | None = dgs_get(parts, header_map, "complexVariable")
        if raw_complexVariable is not None and raw_complexVariable != "*":
            obj.complexVariable = raw_complexVariable
        else:
            pass
        raw_transformationVariable: str | None = dgs_get(parts, header_map, "transformationVariable")
        if raw_transformationVariable is not None and raw_transformationVariable != "*":
            obj.transformationVariable = raw_transformationVariable
        else:
            pass
        raw_dataTableLabel: str | None = dgs_get(parts, header_map, "dataTableLabel")
        if raw_dataTableLabel is not None and raw_dataTableLabel != "*":
            obj.dataTableLabel = raw_dataTableLabel
        else:
            pass
        raw_unitScalingTableUnit: str | None = dgs_get(parts, header_map, "unitScalingTableUnit")
        if raw_unitScalingTableUnit is not None and raw_unitScalingTableUnit != "*":
            obj.unitScalingTableUnit = raw_unitScalingTableUnit
        else:
            pass
        return obj
