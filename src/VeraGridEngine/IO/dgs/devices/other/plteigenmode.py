# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_reference_vector, split_dgs_line



class PltEigenmode(DGSElement):
    """PowerFactory PltEigenmode source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'contributionSignals', 'iSchemeStatus', 'referencePointMode', 'shownValues', 'filter', 'filter_none', 'filter_min', 'filter_states', 'stateColour', 'stateLineWidth', 'stateBrush', 'cluster', 'clusterLimit', 'showStateLegends', 'vectorStyle', 'autoScale', 'labelFontColor', 'labelFontID', 'numFormatMode', 'numFormatDigits', 'numFormatDecimals', 'numExponentCase', 'numFormatShowPlus', 'autoPositionCurveArea', 'drawBorder', 'fillBackground', 'borderColor', 'borderStyle', 'borderWidth', 'fillColor', 'referencePoint_real', 'referencePoint_imag', 'minContribution', 'maxRadius', 'stateLegend1OffsetX', 'stateLegend1OffsetY', 'stateLegend2OffsetX', 'stateLegend2OffsetY', 'stateLegend3OffsetX', 'stateLegend3OffsetY', 'stateLegend4OffsetX', 'stateLegend4OffsetY', 'curveAreaLeft', 'curveAreaBottom', 'curveAreaRight', 'curveAreaTop', 'gnrl_modif', 'pSelectedVariables', 'root_id', 'resultFile', 'linkedEigenvaluePlot', 'colourPalette', 'pSelectedGenerators', 'raw_pfd_payload',)
    element_type = "PltEigenmode"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('contributionSignals', 200), ('iSchemeStatus', 101), ('referencePointMode', 101), ('shownValues', 101), ('filter', 101), ('filter_none', 101), ('filter_min', 101), ('filter_states', 101), ('stateColour', 101), ('stateLineWidth', 101), ('stateBrush', 101), ('cluster', 101), ('clusterLimit', 101), ('showStateLegends', 101), ('vectorStyle', 101), ('autoScale', 101), ('labelFontColor', 101), ('labelFontID', 101), ('numFormatMode', 101), ('numFormatDigits', 101), ('numFormatDecimals', 101), ('numExponentCase', 101), ('numFormatShowPlus', 101), ('autoPositionCurveArea', 101), ('drawBorder', 101), ('fillBackground', 101), ('borderColor', 101), ('borderStyle', 101), ('borderWidth', 101), ('fillColor', 101), ('referencePoint_real', 103), ('referencePoint_imag', 103), ('minContribution', 103), ('maxRadius', 103), ('stateLegend1OffsetX', 103), ('stateLegend1OffsetY', 103), ('stateLegend2OffsetX', 103), ('stateLegend2OffsetY', 103), ('stateLegend3OffsetX', 103), ('stateLegend3OffsetY', 103), ('stateLegend4OffsetX', 103), ('stateLegend4OffsetY', 103), ('curveAreaLeft', 103), ('curveAreaBottom', 103), ('curveAreaRight', 103), ('curveAreaTop', 103), ('gnrl_modif', 104), ('pSelectedVariables', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('resultFile', 400), ('linkedEigenvaluePlot', 400), ('colourPalette', 400), ('pSelectedGenerators', 401), ('charact', 500)]
    numeric_names = ()
    reference_names = ('pSelectedGenerators',)
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("contributionSignals", "a:82", "contributionSignals", py_name="contributionSignals"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("referencePointMode", "i", "referencePointMode", py_name="referencePointMode"),
        DgsProperty("shownValues", "i", "shownValues", py_name="shownValues"),
        DgsProperty("filter", "i", "filter", py_name="filter"),
        DgsProperty("filter_none", "i", "filter_none", py_name="filter_none"),
        DgsProperty("filter_min", "i", "filter_min", py_name="filter_min"),
        DgsProperty("filter_states", "i", "filter_states", py_name="filter_states"),
        DgsProperty("stateColour", "i", "stateColour", py_name="stateColour"),
        DgsProperty("stateLineWidth", "i", "stateLineWidth", py_name="stateLineWidth"),
        DgsProperty("stateBrush", "i", "stateBrush", py_name="stateBrush"),
        DgsProperty("cluster", "i", "cluster", py_name="cluster"),
        DgsProperty("clusterLimit", "i", "clusterLimit", py_name="clusterLimit"),
        DgsProperty("showStateLegends", "i", "showStateLegends", py_name="showStateLegends"),
        DgsProperty("vectorStyle", "i", "vectorStyle", py_name="vectorStyle"),
        DgsProperty("autoScale", "i", "autoScale", py_name="autoScale"),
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
        DgsProperty("referencePoint_real", "r", "referencePoint_real", py_name="referencePoint_real"),
        DgsProperty("referencePoint_imag", "r", "referencePoint_imag", py_name="referencePoint_imag"),
        DgsProperty("minContribution", "r", "minContribution", py_name="minContribution"),
        DgsProperty("maxRadius", "r", "maxRadius", py_name="maxRadius"),
        DgsProperty("stateLegend1OffsetX", "r", "stateLegend1OffsetX", py_name="stateLegend1OffsetX"),
        DgsProperty("stateLegend1OffsetY", "r", "stateLegend1OffsetY", py_name="stateLegend1OffsetY"),
        DgsProperty("stateLegend2OffsetX", "r", "stateLegend2OffsetX", py_name="stateLegend2OffsetX"),
        DgsProperty("stateLegend2OffsetY", "r", "stateLegend2OffsetY", py_name="stateLegend2OffsetY"),
        DgsProperty("stateLegend3OffsetX", "r", "stateLegend3OffsetX", py_name="stateLegend3OffsetX"),
        DgsProperty("stateLegend3OffsetY", "r", "stateLegend3OffsetY", py_name="stateLegend3OffsetY"),
        DgsProperty("stateLegend4OffsetX", "r", "stateLegend4OffsetX", py_name="stateLegend4OffsetX"),
        DgsProperty("stateLegend4OffsetY", "r", "stateLegend4OffsetY", py_name="stateLegend4OffsetY"),
        DgsProperty("curveAreaLeft", "r", "curveAreaLeft", py_name="curveAreaLeft"),
        DgsProperty("curveAreaBottom", "r", "curveAreaBottom", py_name="curveAreaBottom"),
        DgsProperty("curveAreaRight", "r", "curveAreaRight", py_name="curveAreaRight"),
        DgsProperty("curveAreaTop", "r", "curveAreaTop", py_name="curveAreaTop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("pSelectedVariables", "a:2048", "pSelectedVariables", py_name="pSelectedVariables"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("resultFile", "p", "resultFile", py_name="resultFile"),
        DgsProperty("linkedEigenvaluePlot", "p", "linkedEigenvaluePlot", py_name="linkedEigenvaluePlot"),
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
        self.contributionSignals: str = ""
        self.iSchemeStatus: int = 0
        self.referencePointMode: int = 0
        self.shownValues: int = 0
        self.filter: int = 0
        self.filter_none: int = 0
        self.filter_min: int = 0
        self.filter_states: int = 0
        self.stateColour: int = 0
        self.stateLineWidth: int = 0
        self.stateBrush: int = 0
        self.cluster: int = 0
        self.clusterLimit: int = 0
        self.showStateLegends: int = 0
        self.vectorStyle: int = 0
        self.autoScale: int = 0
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
        self.referencePoint_real: float = 0.0
        self.referencePoint_imag: float = 0.0
        self.minContribution: float = 0.0
        self.maxRadius: float = 0.0
        self.stateLegend1OffsetX: float = 0.0
        self.stateLegend1OffsetY: float = 0.0
        self.stateLegend2OffsetX: float = 0.0
        self.stateLegend2OffsetY: float = 0.0
        self.stateLegend3OffsetX: float = 0.0
        self.stateLegend3OffsetY: float = 0.0
        self.stateLegend4OffsetX: float = 0.0
        self.stateLegend4OffsetY: float = 0.0
        self.curveAreaLeft: float = 0.0
        self.curveAreaBottom: float = 0.0
        self.curveAreaRight: float = 0.0
        self.curveAreaTop: float = 0.0
        self.gnrl_modif: int = 0
        self.pSelectedVariables: str = ""
        self.root_id: str | None = None
        self.resultFile: str | None = None
        self.linkedEigenvaluePlot: str | None = None
        self.colourPalette: str | None = None
        self.pSelectedGenerators: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.pSelectedGenerators,)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> PltEigenmode:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: PltEigenmode = super().parse_line(line, header_map)
        obj.pSelectedGenerators = parse_dgs_reference_vector(parts, header_map, "pSelectedGenerators")
        raw_pSelectedVariables: str | None = dgs_get(parts, header_map, "pSelectedVariables")
        if raw_pSelectedVariables is not None and raw_pSelectedVariables != "*":
            obj.pSelectedVariables = raw_pSelectedVariables
        else:
            pass
        return obj
