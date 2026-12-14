# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, infer_dgs_vector_size, parse_dgs_float_vector, parse_dgs_size, split_dgs_line



class IntGrflayer(DGSElement):
    """PowerFactory diagram layer and its visual settings."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "actionTargetSymbolDesc",
        "iSchemeStatus",
        "layerId",
        "layerType",
        "systemLayer",
        "cSystemLayer",
        "cElementLayer",
        "cImageLayer",
        "cGeoLayer",
        "cFilterLayer",
        "iVis",
        "isNetworkTargetLayer",
        "layerColour",
        "defineMinZoom",
        "defineMinGeographicScale",
        "minZoomSchematic",
        "minGeographicScale",
        "defineMaxZoom",
        "defineMaxGeographicScale",
        "maxZoomSchematic",
        "maxGeographicScale",
        "allowInteraction",
        "actFiltLay",
        "showResultLegend",
        "showColorLegend",
        "mapProvider",
        "mapLayer",
        "localMapScaleLimit",
        "localMapEpsgCode",
        "iSetImageRect",
        "keepImageRatio",
        "isTargetLayer",
        "iInvariant",
        "actionTargetObjectType",
        "processImages",
        "imageOpacity",
        "imageSaturation",
        "imageBrightness",
        "drawPlotBackground",
        "plotBackgroundColor",
        "loadGenPQS",
        "loadGenForSubstats",
        "loadGenForTrafStats",
        "loadGenShowLoads",
        "loadGenLoadColor",
        "loadGenLoadType",
        "loadGenShowGens",
        "loadGenGenColor",
        "loadGenOpacity",
        "showHostingCap",
        "hostingCapColor",
        "bayShow",
        "bayLineStyle",
        "bayBrushStyle",
        "bayColor",
        "bayOpacity",
        "siteShow",
        "siteLineStyle",
        "siteBrushStyle",
        "siteColor",
        "siteOpacity",
        "interArrowsShow",
        "interPQ",
        "interColorP",
        "interColorQ",
        "decimalsPQ",
        "interNodesShow",
        "interNodesLineStyle",
        "interBrushStyle",
        "rOrder",
        "imageBottomLeftX",
        "imageBottomLeftY",
        "imageTopRightX",
        "imageTopRightY",
        "loadGenCircleScale",
        "hostCapCircleScale",
        "bayLineWidth",
        "siteLineWidth",
        "interSizeFactor",
        "interNodesLineWidth",
        "plotBackgroundOpacity",
        "gnrl_modif",
        "multiMapLayerConfStr",
        "annotationElementsStr",
        "localMapCatalogFile",
        "backgroundImageFile",
        "filterPtr",
        "mapProviderUrl",
        "pIntGrfnet",
        "loadGenPrioColsR",
        "loadGenPrioScalsR",
        "root_id",
    )
    element_type = "IntGrflayer"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("actionTargetSymbolDesc", "a:120", "actionTargetSymbolDesc", py_name="actionTargetSymbolDesc"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("layerId", "i", "layerId", py_name="layerId"),
        DgsProperty("layerType", "i", "layerType", py_name="layerType"),
        DgsProperty("systemLayer", "i", "systemLayer", py_name="systemLayer"),
        DgsProperty("cSystemLayer", "i", "cSystemLayer", py_name="cSystemLayer"),
        DgsProperty("cElementLayer", "i", "cElementLayer", py_name="cElementLayer"),
        DgsProperty("cImageLayer", "i", "cImageLayer", py_name="cImageLayer"),
        DgsProperty("cGeoLayer", "i", "cGeoLayer", py_name="cGeoLayer"),
        DgsProperty("cFilterLayer", "i", "cFilterLayer", py_name="cFilterLayer"),
        DgsProperty("iVis", "i", "iVis", py_name="iVis"),
        DgsProperty("isNetworkTargetLayer", "i", "isNetworkTargetLayer", py_name="isNetworkTargetLayer"),
        DgsProperty("layerColour", "i", "layerColour", py_name="layerColour"),
        DgsProperty("defineMinZoom", "i", "defineMinZoom", py_name="defineMinZoom"),
        DgsProperty("defineMinGeographicScale", "i", "defineMinGeographicScale", py_name="defineMinGeographicScale"),
        DgsProperty("minZoomSchematic", "i", "minZoomSchematic", py_name="minZoomSchematic"),
        DgsProperty("minGeographicScale", "i", "minGeographicScale", py_name="minGeographicScale"),
        DgsProperty("defineMaxZoom", "i", "defineMaxZoom", py_name="defineMaxZoom"),
        DgsProperty("defineMaxGeographicScale", "i", "defineMaxGeographicScale", py_name="defineMaxGeographicScale"),
        DgsProperty("maxZoomSchematic", "i", "maxZoomSchematic", py_name="maxZoomSchematic"),
        DgsProperty("maxGeographicScale", "i", "maxGeographicScale", py_name="maxGeographicScale"),
        DgsProperty("allowInteraction", "i", "allowInteraction", py_name="allowInteraction"),
        DgsProperty("actFiltLay", "i", "actFiltLay", py_name="actFiltLay"),
        DgsProperty("showResultLegend", "i", "showResultLegend", py_name="showResultLegend"),
        DgsProperty("showColorLegend", "i", "showColorLegend", py_name="showColorLegend"),
        DgsProperty("mapProvider", "i", "mapProvider", py_name="mapProvider"),
        DgsProperty("mapLayer", "i", "mapLayer", py_name="mapLayer"),
        DgsProperty("localMapScaleLimit", "i", "localMapScaleLimit", py_name="localMapScaleLimit"),
        DgsProperty("localMapEpsgCode", "i", "localMapEpsgCode", py_name="localMapEpsgCode"),
        DgsProperty("iSetImageRect", "i", "iSetImageRect", py_name="iSetImageRect"),
        DgsProperty("keepImageRatio", "i", "keepImageRatio", py_name="keepImageRatio"),
        DgsProperty("isTargetLayer", "i", "isTargetLayer", py_name="isTargetLayer"),
        DgsProperty("iInvariant", "i", "iInvariant", py_name="iInvariant"),
        DgsProperty("actionTargetObjectType", "i", "actionTargetObjectType", py_name="actionTargetObjectType"),
        DgsProperty("processImages", "i", "processImages", py_name="processImages"),
        DgsProperty("imageOpacity", "i", "imageOpacity", py_name="imageOpacity"),
        DgsProperty("imageSaturation", "i", "imageSaturation", py_name="imageSaturation"),
        DgsProperty("imageBrightness", "i", "imageBrightness", py_name="imageBrightness"),
        DgsProperty("drawPlotBackground", "i", "drawPlotBackground", py_name="drawPlotBackground"),
        DgsProperty("plotBackgroundColor", "i", "plotBackgroundColor", py_name="plotBackgroundColor"),
        DgsProperty("loadGenPQS", "i", "loadGenPQS", py_name="loadGenPQS"),
        DgsProperty("loadGenForSubstats", "i", "loadGenForSubstats", py_name="loadGenForSubstats"),
        DgsProperty("loadGenForTrafStats", "i", "loadGenForTrafStats", py_name="loadGenForTrafStats"),
        DgsProperty("loadGenShowLoads", "i", "loadGenShowLoads", py_name="loadGenShowLoads"),
        DgsProperty("loadGenLoadColor", "i", "loadGenLoadColor", py_name="loadGenLoadColor"),
        DgsProperty("loadGenLoadType", "i", "loadGenLoadType", py_name="loadGenLoadType"),
        DgsProperty("loadGenShowGens", "i", "loadGenShowGens", py_name="loadGenShowGens"),
        DgsProperty("loadGenGenColor", "i", "loadGenGenColor", py_name="loadGenGenColor"),
        DgsProperty("loadGenOpacity", "i", "loadGenOpacity", py_name="loadGenOpacity"),
        DgsProperty("showHostingCap", "i", "showHostingCap", py_name="showHostingCap"),
        DgsProperty("hostingCapColor", "i", "hostingCapColor", py_name="hostingCapColor"),
        DgsProperty("bayShow", "i", "bayShow", py_name="bayShow"),
        DgsProperty("bayLineStyle", "i", "bayLineStyle", py_name="bayLineStyle"),
        DgsProperty("bayBrushStyle", "i", "bayBrushStyle", py_name="bayBrushStyle"),
        DgsProperty("bayColor", "i", "bayColor", py_name="bayColor"),
        DgsProperty("bayOpacity", "i", "bayOpacity", py_name="bayOpacity"),
        DgsProperty("siteShow", "i", "siteShow", py_name="siteShow"),
        DgsProperty("siteLineStyle", "i", "siteLineStyle", py_name="siteLineStyle"),
        DgsProperty("siteBrushStyle", "i", "siteBrushStyle", py_name="siteBrushStyle"),
        DgsProperty("siteColor", "i", "siteColor", py_name="siteColor"),
        DgsProperty("siteOpacity", "i", "siteOpacity", py_name="siteOpacity"),
        DgsProperty("interArrowsShow", "i", "interArrowsShow", py_name="interArrowsShow"),
        DgsProperty("interPQ", "i", "interPQ", py_name="interPQ"),
        DgsProperty("interColorP", "i", "interColorP", py_name="interColorP"),
        DgsProperty("interColorQ", "i", "interColorQ", py_name="interColorQ"),
        DgsProperty("decimalsPQ", "i", "decimalsPQ", py_name="decimalsPQ"),
        DgsProperty("interNodesShow", "i", "interNodesShow", py_name="interNodesShow"),
        DgsProperty("interNodesLineStyle", "i", "interNodesLineStyle", py_name="interNodesLineStyle"),
        DgsProperty("interBrushStyle", "i", "interBrushStyle", py_name="interBrushStyle"),
        DgsProperty("rOrder", "r", "rOrder", py_name="rOrder"),
        DgsProperty("imageBottomLeftX", "r", "imageBottomLeftX", py_name="imageBottomLeftX"),
        DgsProperty("imageBottomLeftY", "r", "imageBottomLeftY", py_name="imageBottomLeftY"),
        DgsProperty("imageTopRightX", "r", "imageTopRightX", py_name="imageTopRightX"),
        DgsProperty("imageTopRightY", "r", "imageTopRightY", py_name="imageTopRightY"),
        DgsProperty("loadGenCircleScale", "r", "loadGenCircleScale", py_name="loadGenCircleScale"),
        DgsProperty("hostCapCircleScale", "r", "hostCapCircleScale", py_name="hostCapCircleScale"),
        DgsProperty("bayLineWidth", "r", "bayLineWidth", py_name="bayLineWidth"),
        DgsProperty("siteLineWidth", "r", "siteLineWidth", py_name="siteLineWidth"),
        DgsProperty("interSizeFactor", "r", "interSizeFactor", py_name="interSizeFactor"),
        DgsProperty("interNodesLineWidth", "r", "interNodesLineWidth", py_name="interNodesLineWidth"),
        DgsProperty("plotBackgroundOpacity", "r", "plotBackgroundOpacity", py_name="plotBackgroundOpacity"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("multiMapLayerConfStr", "a", "multiMapLayerConfStr", py_name="multiMapLayerConfStr"),
        DgsProperty("annotationElementsStr", "a", "annotationElementsStr", py_name="annotationElementsStr"),
        DgsProperty("localMapCatalogFile", "a", "localMapCatalogFile", py_name="localMapCatalogFile"),
        DgsProperty("backgroundImageFile", "a", "backgroundImageFile", py_name="backgroundImageFile"),
        DgsProperty("filterPtr", "p", "filterPtr", py_name="filterPtr"),
        DgsProperty("mapProviderUrl", "p", "mapProviderUrl", py_name="mapProviderUrl"),
        DgsProperty("pIntGrfnet", "p", "pIntGrfnet", py_name="pIntGrfnet"),
        DgsProperty("root_id", "p", "Stored IntGrflayer reference root_id", py_name="root_id", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize the diagram-layer fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.actionTargetSymbolDesc: str = ""
        self.iSchemeStatus: int = 0
        self.layerId: int = 0
        self.layerType: int = 0
        self.systemLayer: int = 0
        self.cSystemLayer: int = 0
        self.cElementLayer: int = 0
        self.cImageLayer: int = 0
        self.cGeoLayer: int = 0
        self.cFilterLayer: int = 0
        self.iVis: int = 0
        self.isNetworkTargetLayer: int = 0
        self.layerColour: int = 0
        self.defineMinZoom: int = 0
        self.defineMinGeographicScale: int = 0
        self.minZoomSchematic: int = 0
        self.minGeographicScale: int = 0
        self.defineMaxZoom: int = 0
        self.defineMaxGeographicScale: int = 0
        self.maxZoomSchematic: int = 0
        self.maxGeographicScale: int = 0
        self.allowInteraction: int = 0
        self.actFiltLay: int = 0
        self.showResultLegend: int = 0
        self.showColorLegend: int = 0
        self.mapProvider: int = 0
        self.mapLayer: int = 0
        self.localMapScaleLimit: int = 0
        self.localMapEpsgCode: int = 0
        self.iSetImageRect: int = 0
        self.keepImageRatio: int = 0
        self.isTargetLayer: int = 0
        self.iInvariant: int = 0
        self.actionTargetObjectType: int = 0
        self.processImages: int = 0
        self.imageOpacity: int = 0
        self.imageSaturation: int = 0
        self.imageBrightness: int = 0
        self.drawPlotBackground: int = 0
        self.plotBackgroundColor: int = 0
        self.loadGenPQS: int = 0
        self.loadGenForSubstats: int = 0
        self.loadGenForTrafStats: int = 0
        self.loadGenShowLoads: int = 0
        self.loadGenLoadColor: int = 0
        self.loadGenLoadType: int = 0
        self.loadGenShowGens: int = 0
        self.loadGenGenColor: int = 0
        self.loadGenOpacity: int = 0
        self.showHostingCap: int = 0
        self.hostingCapColor: int = 0
        self.bayShow: int = 0
        self.bayLineStyle: int = 0
        self.bayBrushStyle: int = 0
        self.bayColor: int = 0
        self.bayOpacity: int = 0
        self.siteShow: int = 0
        self.siteLineStyle: int = 0
        self.siteBrushStyle: int = 0
        self.siteColor: int = 0
        self.siteOpacity: int = 0
        self.interArrowsShow: int = 0
        self.interPQ: int = 0
        self.interColorP: int = 0
        self.interColorQ: int = 0
        self.decimalsPQ: int = 0
        self.interNodesShow: int = 0
        self.interNodesLineStyle: int = 0
        self.interBrushStyle: int = 0
        self.rOrder: float = 0.0
        self.imageBottomLeftX: float = 0.0
        self.imageBottomLeftY: float = 0.0
        self.imageTopRightX: float = 0.0
        self.imageTopRightY: float = 0.0
        self.loadGenCircleScale: float = 0.0
        self.hostCapCircleScale: float = 0.0
        self.bayLineWidth: float = 0.0
        self.siteLineWidth: float = 0.0
        self.interSizeFactor: float = 0.0
        self.interNodesLineWidth: float = 0.0
        self.plotBackgroundOpacity: float = 0.0
        self.gnrl_modif: int = 0
        self.multiMapLayerConfStr: str = ""
        self.annotationElementsStr: str = ""
        self.localMapCatalogFile: str = ""
        self.backgroundImageFile: str = ""
        self.filterPtr: str | None = None
        self.mapProviderUrl: str | None = None
        self.pIntGrfnet: str | None = None
        self.loadGenPrioColsR: List[float | None] = list()
        self.loadGenPrioScalsR: List[float | None] = list()
        self.root_id: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntGrflayer:
        """Read layer text and numeric vectors without losing whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed diagram layer.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntGrflayer = super().parse_line(line, header_map)
        multiMapLayerConfStr: str | None = dgs_get(parts, header_map, "multiMapLayerConfStr")
        if multiMapLayerConfStr is not None:
            obj.multiMapLayerConfStr = multiMapLayerConfStr
        else:
            pass
        annotationElementsStr: str | None = dgs_get(parts, header_map, "annotationElementsStr")
        if annotationElementsStr is not None:
            obj.annotationElementsStr = annotationElementsStr
        else:
            pass
        localMapCatalogFile: str | None = dgs_get(parts, header_map, "localMapCatalogFile")
        if localMapCatalogFile is not None:
            obj.localMapCatalogFile = localMapCatalogFile
        else:
            pass
        backgroundImageFile: str | None = dgs_get(parts, header_map, "backgroundImageFile")
        if backgroundImageFile is not None:
            obj.backgroundImageFile = backgroundImageFile
        else:
            pass
        for name in ("loadGenPrioColsR", "loadGenPrioScalsR"):
            raw_size: str | None = dgs_get(parts, header_map, f"{name}:SIZEROW")
            if raw_size is None or raw_size.strip() in {"", "*"}:
                size: int = infer_dgs_vector_size(header_map, name)
            else:
                size = parse_dgs_size(raw_size)
            if size <= len(header_map) and infer_dgs_vector_size(header_map, name) <= len(header_map):
                if name == "loadGenPrioColsR":
                    obj.loadGenPrioColsR = parse_dgs_float_vector(parts, header_map, name)
                else:
                    obj.loadGenPrioScalsR = parse_dgs_float_vector(parts, header_map, name)
            else:
                pass
        return obj
