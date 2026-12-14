# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class PltEigenvalues(DGSElement):
    """PowerFactory PltEigenvalues source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'yAxisMode', 'showStabilityBorders', 'stabilityBorderColour', 'stabilityBorderBrush', 'stabilityBorderWidth', 'filterMode', 'filterRangeX', 'filterRangeY', 'labelFontColor', 'labelFontID', 'numFormatMode', 'numFormatDigits', 'numFormatDecimals', 'numExponentCase', 'numFormatShowPlus', 'autoPositionCurveArea', 'drawBorder', 'fillBackground', 'borderColor', 'borderStyle', 'borderWidth', 'fillColor', 'filterRangeXMin', 'filterRangeXMax', 'filterRangeYMin_imag', 'filterRangeYMax_imag', 'filterRangeYMin_freq', 'filterRangeYMax_freq', 'curveAreaLeft', 'curveAreaBottom', 'curveAreaRight', 'curveAreaTop', 'gnrl_modif', 'dataTableLabel', 'filterSelectionIndices', 'root_id', 'colourPalette', 'dataTableVisible', 'dataTableColourStable', 'dataTableColourUnstable', 'dataTableMarkerSize', 'dataTableResultFile', 'raw_pfd_payload',)
    element_type = "PltEigenvalues"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('yAxisMode', 101), ('showStabilityBorders', 101), ('stabilityBorderColour', 101), ('stabilityBorderBrush', 101), ('stabilityBorderWidth', 101), ('filterMode', 101), ('filterRangeX', 101), ('filterRangeY', 101), ('labelFontColor', 101), ('labelFontID', 101), ('numFormatMode', 101), ('numFormatDigits', 101), ('numFormatDecimals', 101), ('numExponentCase', 101), ('numFormatShowPlus', 101), ('autoPositionCurveArea', 101), ('drawBorder', 101), ('fillBackground', 101), ('borderColor', 101), ('borderStyle', 101), ('borderWidth', 101), ('fillColor', 101), ('filterRangeXMin', 102), ('filterRangeXMax', 102), ('filterRangeYMin_imag', 102), ('filterRangeYMax_imag', 102), ('filterRangeYMin_freq', 102), ('filterRangeYMax_freq', 102), ('curveAreaLeft', 103), ('curveAreaBottom', 103), ('curveAreaRight', 103), ('curveAreaTop', 103), ('gnrl_modif', 104), ('dataTableVisible', 300), ('dataTableColourStable', 300), ('dataTableColourUnstable', 300), ('dataTableMarkerSize', 300), ('dataTableLabel', 302), ('filterSelectionIndices', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('colourPalette', 400), ('dataTableResultFile', 401), ('charact', 500)]
    numeric_names = ('dataTableVisible', 'dataTableColourStable', 'dataTableColourUnstable', 'dataTableMarkerSize')
    reference_names = ('dataTableResultFile',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("yAxisMode", "i", "yAxisMode", py_name="yAxisMode"),
        DgsProperty("showStabilityBorders", "i", "showStabilityBorders", py_name="showStabilityBorders"),
        DgsProperty("stabilityBorderColour", "i", "stabilityBorderColour", py_name="stabilityBorderColour"),
        DgsProperty("stabilityBorderBrush", "i", "stabilityBorderBrush", py_name="stabilityBorderBrush"),
        DgsProperty("stabilityBorderWidth", "i", "stabilityBorderWidth", py_name="stabilityBorderWidth"),
        DgsProperty("filterMode", "i", "filterMode", py_name="filterMode"),
        DgsProperty("filterRangeX", "i", "filterRangeX", py_name="filterRangeX"),
        DgsProperty("filterRangeY", "i", "filterRangeY", py_name="filterRangeY"),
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
        DgsProperty("filterRangeXMin", "r", "filterRangeXMin", py_name="filterRangeXMin"),
        DgsProperty("filterRangeXMax", "r", "filterRangeXMax", py_name="filterRangeXMax"),
        DgsProperty("filterRangeYMin_imag", "r", "filterRangeYMin_imag", py_name="filterRangeYMin_imag"),
        DgsProperty("filterRangeYMax_imag", "r", "filterRangeYMax_imag", py_name="filterRangeYMax_imag"),
        DgsProperty("filterRangeYMin_freq", "r", "filterRangeYMin_freq", py_name="filterRangeYMin_freq"),
        DgsProperty("filterRangeYMax_freq", "r", "filterRangeYMax_freq", py_name="filterRangeYMax_freq"),
        DgsProperty("curveAreaLeft", "r", "curveAreaLeft", py_name="curveAreaLeft"),
        DgsProperty("curveAreaBottom", "r", "curveAreaBottom", py_name="curveAreaBottom"),
        DgsProperty("curveAreaRight", "r", "curveAreaRight", py_name="curveAreaRight"),
        DgsProperty("curveAreaTop", "r", "curveAreaTop", py_name="curveAreaTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("dataTableLabel", "a:2048", "dataTableLabel", py_name="dataTableLabel"),
        DgsProperty("filterSelectionIndices", "a:2048", "filterSelectionIndices", py_name="filterSelectionIndices"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.yAxisMode: int = 0
        self.showStabilityBorders: int = 0
        self.stabilityBorderColour: int = 0
        self.stabilityBorderBrush: int = 0
        self.stabilityBorderWidth: int = 0
        self.filterMode: int = 0
        self.filterRangeX: int = 0
        self.filterRangeY: int = 0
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
        self.filterRangeXMin: float = 0.0
        self.filterRangeXMax: float = 0.0
        self.filterRangeYMin_imag: float = 0.0
        self.filterRangeYMax_imag: float = 0.0
        self.filterRangeYMin_freq: float = 0.0
        self.filterRangeYMax_freq: float = 0.0
        self.curveAreaLeft: float = 0.0
        self.curveAreaBottom: float = 0.0
        self.curveAreaRight: float = 0.0
        self.curveAreaTop: float = 0.0
        self.gnrl_modif: int = 0
        self.dataTableLabel: str = ""
        self.filterSelectionIndices: str = ""
        self.root_id: str | None = None
        self.colourPalette: str | None = None
        self.dataTableVisible: List[float | None] = list()
        self.dataTableColourStable: List[float | None] = list()
        self.dataTableColourUnstable: List[float | None] = list()
        self.dataTableMarkerSize: List[float | None] = list()
        self.dataTableResultFile: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.dataTableVisible, self.dataTableColourStable, self.dataTableColourUnstable, self.dataTableMarkerSize)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.dataTableResultFile,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> PltEigenvalues:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: PltEigenvalues = super().parse_line(line, header_map)
        obj.dataTableVisible = parse_dgs_bounded_float_vector(parts, header_map, "dataTableVisible", len(header_map))
        obj.dataTableColourStable = parse_dgs_bounded_float_vector(parts, header_map, "dataTableColourStable", len(header_map))
        obj.dataTableColourUnstable = parse_dgs_bounded_float_vector(parts, header_map, "dataTableColourUnstable", len(header_map))
        obj.dataTableMarkerSize = parse_dgs_bounded_float_vector(parts, header_map, "dataTableMarkerSize", len(header_map))
        obj.dataTableResultFile = parse_dgs_reference_vector(parts, header_map, "dataTableResultFile")
        raw_dataTableLabel: str | None = dgs_get(parts, header_map, "dataTableLabel")
        if raw_dataTableLabel is not None and raw_dataTableLabel != "*":
            obj.dataTableLabel = raw_dataTableLabel
        else:
            pass
        raw_filterSelectionIndices: str | None = dgs_get(parts, header_map, "filterSelectionIndices")
        if raw_filterSelectionIndices is not None and raw_filterSelectionIndices != "*":
            obj.filterSelectionIndices = raw_filterSelectionIndices
        else:
            pass
        return obj
