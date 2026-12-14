# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class PltAxis(DGSElement):
    """PowerFactory plot axis settings."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "axisDimension",
        "axisIndex",
        "axisMode",
        "axisTimeUnit",
        "axisDateFormat",
        "axisTimeOfDayFormat",
        "axisFrequencyUnit",
        "scaleType",
        "scaleRelativeMargin",
        "limitMinimumToOrigin",
        "centreOrigin",
        "scaleToIntExponents",
        "scaleOnDataChange",
        "scaleDuringLivePlot",
        "scaleConsiderConstants",
        "scaleConsiderCharacteristics",
        "scaleConsiderCalculated",
        "vectorCoords",
        "majorTickExtent",
        "majorGridlineStyle",
        "majorGridlineWidth",
        "majorGridlineColor",
        "minorTickExtent",
        "minorGridlineStyle",
        "minorGridlineWidth",
        "minorGridlineColor",
        "axisLineStyle",
        "axisLineWidth",
        "axisLineColor",
        "tickPositionFrame",
        "keepTicksCongruent",
        "useAutoTickSettings",
        "majorTickTimeStep",
        "majorTickTimeUnit",
        "minorTickTimeStep",
        "minorTickTimeUnit",
        "majorTickCount",
        "minorTickCount",
        "fontID",
        "labelColor",
        "showUnit",
        "numFormatMode",
        "numFormatDigits",
        "numFormatDecimals",
        "numExponentCase",
        "numFormatShowPlus",
        "rangeMin",
        "rangeMax",
        "rangeExponentMin",
        "rangeExponentMax",
        "tickReferenceValue",
        "majorTickStep",
        "minorTickStep",
        "labelOffset",
        "discreteTextAngle",
        "gnrl_modif",
    )
    element_type = "PltAxis"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("axisDimension", "i", "axisDimension", py_name="axisDimension"),
        DgsProperty("axisIndex", "i", "axisIndex", py_name="axisIndex"),
        DgsProperty("axisMode", "i", "axisMode", py_name="axisMode"),
        DgsProperty("axisTimeUnit", "i", "axisTimeUnit", py_name="axisTimeUnit"),
        DgsProperty("axisDateFormat", "i", "axisDateFormat", py_name="axisDateFormat"),
        DgsProperty("axisTimeOfDayFormat", "i", "axisTimeOfDayFormat", py_name="axisTimeOfDayFormat"),
        DgsProperty("axisFrequencyUnit", "i", "axisFrequencyUnit", py_name="axisFrequencyUnit"),
        DgsProperty("scaleType", "i", "scaleType", py_name="scaleType"),
        DgsProperty("scaleRelativeMargin", "i", "scaleRelativeMargin", py_name="scaleRelativeMargin"),
        DgsProperty("limitMinimumToOrigin", "i", "limitMinimumToOrigin", py_name="limitMinimumToOrigin"),
        DgsProperty("centreOrigin", "i", "centreOrigin", py_name="centreOrigin"),
        DgsProperty("scaleToIntExponents", "i", "scaleToIntExponents", py_name="scaleToIntExponents"),
        DgsProperty("scaleOnDataChange", "i", "scaleOnDataChange", py_name="scaleOnDataChange"),
        DgsProperty("scaleDuringLivePlot", "i", "scaleDuringLivePlot", py_name="scaleDuringLivePlot"),
        DgsProperty("scaleConsiderConstants", "i", "scaleConsiderConstants", py_name="scaleConsiderConstants"),
        DgsProperty("scaleConsiderCharacteristics", "i", "scaleConsiderCharacteristics", py_name="scaleConsiderCharacteristics"),
        DgsProperty("scaleConsiderCalculated", "i", "scaleConsiderCalculated", py_name="scaleConsiderCalculated"),
        DgsProperty("vectorCoords", "i", "vectorCoords", py_name="vectorCoords"),
        DgsProperty("majorTickExtent", "i", "majorTickExtent", py_name="majorTickExtent"),
        DgsProperty("majorGridlineStyle", "i", "majorGridlineStyle", py_name="majorGridlineStyle"),
        DgsProperty("majorGridlineWidth", "i", "majorGridlineWidth", py_name="majorGridlineWidth"),
        DgsProperty("majorGridlineColor", "i", "majorGridlineColor", py_name="majorGridlineColor"),
        DgsProperty("minorTickExtent", "i", "minorTickExtent", py_name="minorTickExtent"),
        DgsProperty("minorGridlineStyle", "i", "minorGridlineStyle", py_name="minorGridlineStyle"),
        DgsProperty("minorGridlineWidth", "i", "minorGridlineWidth", py_name="minorGridlineWidth"),
        DgsProperty("minorGridlineColor", "i", "minorGridlineColor", py_name="minorGridlineColor"),
        DgsProperty("axisLineStyle", "i", "axisLineStyle", py_name="axisLineStyle"),
        DgsProperty("axisLineWidth", "i", "axisLineWidth", py_name="axisLineWidth"),
        DgsProperty("axisLineColor", "i", "axisLineColor", py_name="axisLineColor"),
        DgsProperty("tickPositionFrame", "i", "tickPositionFrame", py_name="tickPositionFrame"),
        DgsProperty("keepTicksCongruent", "i", "keepTicksCongruent", py_name="keepTicksCongruent"),
        DgsProperty("useAutoTickSettings", "i", "useAutoTickSettings", py_name="useAutoTickSettings"),
        DgsProperty("majorTickTimeStep", "i", "majorTickTimeStep", py_name="majorTickTimeStep"),
        DgsProperty("majorTickTimeUnit", "i", "majorTickTimeUnit", py_name="majorTickTimeUnit"),
        DgsProperty("minorTickTimeStep", "i", "minorTickTimeStep", py_name="minorTickTimeStep"),
        DgsProperty("minorTickTimeUnit", "i", "minorTickTimeUnit", py_name="minorTickTimeUnit"),
        DgsProperty("majorTickCount", "i", "majorTickCount", py_name="majorTickCount"),
        DgsProperty("minorTickCount", "i", "minorTickCount", py_name="minorTickCount"),
        DgsProperty("fontID", "i", "fontID", py_name="fontID"),
        DgsProperty("labelColor", "i", "labelColor", py_name="labelColor"),
        DgsProperty("showUnit", "i", "showUnit", py_name="showUnit"),
        DgsProperty("numFormatMode", "i", "numFormatMode", py_name="numFormatMode"),
        DgsProperty("numFormatDigits", "i", "numFormatDigits", py_name="numFormatDigits"),
        DgsProperty("numFormatDecimals", "i", "numFormatDecimals", py_name="numFormatDecimals"),
        DgsProperty("numExponentCase", "i", "numExponentCase", py_name="numExponentCase"),
        DgsProperty("numFormatShowPlus", "i", "numFormatShowPlus", py_name="numFormatShowPlus"),
        DgsProperty("rangeMin", "r", "rangeMin", py_name="rangeMin"),
        DgsProperty("rangeMax", "r", "rangeMax", py_name="rangeMax"),
        DgsProperty("rangeExponentMin", "r", "rangeExponentMin", py_name="rangeExponentMin"),
        DgsProperty("rangeExponentMax", "r", "rangeExponentMax", py_name="rangeExponentMax"),
        DgsProperty("tickReferenceValue", "r", "tickReferenceValue", py_name="tickReferenceValue"),
        DgsProperty("majorTickStep", "r", "majorTickStep", py_name="majorTickStep"),
        DgsProperty("minorTickStep", "r", "minorTickStep", py_name="minorTickStep"),
        DgsProperty("labelOffset", "r", "labelOffset", py_name="labelOffset"),
        DgsProperty("discreteTextAngle", "r", "discreteTextAngle", py_name="discreteTextAngle"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize powerfactory plot axis settings.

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
        self.axisDimension: int = 0
        self.axisIndex: int = 0
        self.axisMode: int = 0
        self.axisTimeUnit: int = 0
        self.axisDateFormat: int = 0
        self.axisTimeOfDayFormat: int = 0
        self.axisFrequencyUnit: int = 0
        self.scaleType: int = 0
        self.scaleRelativeMargin: int = 0
        self.limitMinimumToOrigin: int = 0
        self.centreOrigin: int = 0
        self.scaleToIntExponents: int = 0
        self.scaleOnDataChange: int = 0
        self.scaleDuringLivePlot: int = 0
        self.scaleConsiderConstants: int = 0
        self.scaleConsiderCharacteristics: int = 0
        self.scaleConsiderCalculated: int = 0
        self.vectorCoords: int = 0
        self.majorTickExtent: int = 0
        self.majorGridlineStyle: int = 0
        self.majorGridlineWidth: int = 0
        self.majorGridlineColor: int = 0
        self.minorTickExtent: int = 0
        self.minorGridlineStyle: int = 0
        self.minorGridlineWidth: int = 0
        self.minorGridlineColor: int = 0
        self.axisLineStyle: int = 0
        self.axisLineWidth: int = 0
        self.axisLineColor: int = 0
        self.tickPositionFrame: int = 0
        self.keepTicksCongruent: int = 0
        self.useAutoTickSettings: int = 0
        self.majorTickTimeStep: int = 0
        self.majorTickTimeUnit: int = 0
        self.minorTickTimeStep: int = 0
        self.minorTickTimeUnit: int = 0
        self.majorTickCount: int = 0
        self.minorTickCount: int = 0
        self.fontID: int = 0
        self.labelColor: int = 0
        self.showUnit: int = 0
        self.numFormatMode: int = 0
        self.numFormatDigits: int = 0
        self.numFormatDecimals: int = 0
        self.numExponentCase: int = 0
        self.numFormatShowPlus: int = 0
        self.rangeMin: float = 0.0
        self.rangeMax: float = 0.0
        self.rangeExponentMin: float = 0.0
        self.rangeExponentMax: float = 0.0
        self.tickReferenceValue: float = 0.0
        self.majorTickStep: float = 0.0
        self.minorTickStep: float = 0.0
        self.labelOffset: float = 0.0
        self.discreteTextAngle: float = 0.0
        self.gnrl_modif: int = 0
