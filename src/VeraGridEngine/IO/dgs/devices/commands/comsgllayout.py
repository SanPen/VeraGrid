# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComSgllayout(DGSElement):
    """PowerFactory ComSgllayout command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'obj', 'classNames', 'iSchemeStatus', 'pageAction', 'iAction', 'iGenType', 'insertionMode', 'interchangeTyp', 'interchangeNodePos', 'interchangeTyp2', 'nodeDispersion', 'reduceCompositeNodes', 'considerLineLength', 'adjustDiagramSize', 'feederLayoutStyle', 'feederLayoutDirection', 'feederNodeSeparation', 'feederRankSeparation', 'feederReduceCompositeNodes', 'feederMinimizeSwitches', 'feederTransferGraphicSettings', 'feederConsiderBackbones', 'neighborhoodSize', 'onlyNeighborsInCurrentGrid', 'interPQ', 'iInsBrasFrame', 'orthoType', 'feederOrthoType', 'reduceCompositeBranches', 'i1BrasToComps', 'iInsProtsFrame', 'iShowRelays', 'iShowCtVts', 'iInsGroupsFrame', 'iShowBays', 'iBaysInSections', 'iShowSites', 'insElmGroupsFrame', 'iShowAreas', 'iShowZones', 'iShowOps', 'iShowOwners', 'iShowFeeders', 'iShowMeteos', 'iShowBounds', 'iShowTowers', 'iShowCabsys', 'iShowPaths', 'order', 'gnrl_modif', 'others', 'root_id', 'neighborStartElems', 'interchangeStartNodes', 'pGrids', 'pShowCompElt', 'pFeeders', 'mkGraphicPers', 'useCustomTargLayNods', 'targLayerNods', 'useCustomTargLayEdge', 'targLayerEdge', 'useCustomTargLayProt', 'targLayerProt', 'useCustomTargLayBays', 'targLayerBays', 'useCustomTargLayMisc', 'targLayerMisc', 'adjustNodeDensityStrength', "raw_pfd_payload")
    element_type = "ComSgllayout"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('obj', 200), ('classNames', 200), ('iSchemeStatus', 101), ('pageAction', 101), ('iAction', 101), ('iGenType', 101), ('insertionMode', 101), ('interchangeTyp', 101), ('interchangeNodePos', 101), ('interchangeTyp2', 101), ('nodeDispersion', 101), ('reduceCompositeNodes', 101), ('considerLineLength', 101), ('adjustDiagramSize', 101), ('feederLayoutStyle', 101), ('feederLayoutDirection', 101), ('feederNodeSeparation', 101), ('feederRankSeparation', 101), ('feederReduceCompositeNodes', 101), ('feederMinimizeSwitches', 101), ('feederTransferGraphicSettings', 101), ('feederConsiderBackbones', 101), ('neighborhoodSize', 101), ('onlyNeighborsInCurrentGrid', 101), ('interPQ', 101), ('iInsBrasFrame', 101), ('orthoType', 101), ('feederOrthoType', 101), ('reduceCompositeBranches', 101), ('i1BrasToComps', 101), ('iInsProtsFrame', 101), ('iShowRelays', 101), ('iShowCtVts', 101), ('iInsGroupsFrame', 101), ('iShowBays', 101), ('iBaysInSections', 101), ('iShowSites', 101), ('insElmGroupsFrame', 101), ('iShowAreas', 101), ('iShowZones', 101), ('iShowOps', 101), ('iShowOwners', 101), ('iShowFeeders', 101), ('iShowMeteos', 101), ('iShowBounds', 101), ('iShowTowers', 101), ('iShowCabsys', 101), ('iShowPaths', 101), ('order', 102), ('gnrl_modif', 104), ('others', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('neighborStartElems', 400), ('interchangeStartNodes', 400), ('pGrids', 400), ('pShowCompElt', 400), ('pFeeders', 400), ('charact', 500)]
    pfd_new_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('obj', 200), ('classNames', 200), ('iSchemeStatus', 101), ('pageAction', 101), ('iAction', 101), ('iGenType', 101), ('mkGraphicPers', 101), ('insertionMode', 101), ('interchangeTyp', 101), ('interchangeNodePos', 101), ('interchangeTyp2', 101), ('useCustomTargLayNods', 101), ('targLayerNods', 101), ('useCustomTargLayEdge', 101), ('targLayerEdge', 101), ('useCustomTargLayProt', 101), ('targLayerProt', 101), ('useCustomTargLayBays', 101), ('targLayerBays', 101), ('useCustomTargLayMisc', 101), ('targLayerMisc', 101), ('nodeDispersion', 101), ('reduceCompositeNodes', 101), ('considerLineLength', 101), ('adjustDiagramSize', 101), ('feederLayoutStyle', 101), ('feederLayoutDirection', 101), ('feederNodeSeparation', 101), ('feederRankSeparation', 101), ('feederReduceCompositeNodes', 101), ('feederMinimizeSwitches', 101), ('feederTransferGraphicSettings', 101), ('feederConsiderBackbones', 101), ('neighborhoodSize', 101), ('onlyNeighborsInCurrentGrid', 101), ('interPQ', 101), ('iInsBrasFrame', 101), ('orthoType', 101), ('feederOrthoType', 101), ('reduceCompositeBranches', 101), ('i1BrasToComps', 101), ('iInsProtsFrame', 101), ('iShowRelays', 101), ('iShowCtVts', 101), ('iInsGroupsFrame', 101), ('iShowBays', 101), ('iBaysInSections', 101), ('iShowSites', 101), ('insElmGroupsFrame', 101), ('iShowAreas', 101), ('iShowZones', 101), ('iShowOps', 101), ('iShowOwners', 101), ('iShowFeeders', 101), ('iShowMeteos', 101), ('iShowBounds', 101), ('iShowTowers', 101), ('iShowCabsys', 101), ('iShowPaths', 101), ('order', 102), ('adjustNodeDensityStrength', 103), ('gnrl_modif', 104), ('others', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('neighborStartElems', 400), ('interchangeStartNodes', 400), ('pGrids', 400), ('pShowCompElt', 400), ('pFeeders', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("mkGraphicPers", "i", "mkGraphicPers", py_name="mkGraphicPers", optional=True),
        DgsProperty("useCustomTargLayNods", "i", "useCustomTargLayNods", py_name="useCustomTargLayNods", optional=True),
        DgsProperty("targLayerNods", "i", "targLayerNods", py_name="targLayerNods", optional=True),
        DgsProperty("useCustomTargLayEdge", "i", "useCustomTargLayEdge", py_name="useCustomTargLayEdge", optional=True),
        DgsProperty("targLayerEdge", "i", "targLayerEdge", py_name="targLayerEdge", optional=True),
        DgsProperty("useCustomTargLayProt", "i", "useCustomTargLayProt", py_name="useCustomTargLayProt", optional=True),
        DgsProperty("targLayerProt", "i", "targLayerProt", py_name="targLayerProt", optional=True),
        DgsProperty("useCustomTargLayBays", "i", "useCustomTargLayBays", py_name="useCustomTargLayBays", optional=True),
        DgsProperty("targLayerBays", "i", "targLayerBays", py_name="targLayerBays", optional=True),
        DgsProperty("useCustomTargLayMisc", "i", "useCustomTargLayMisc", py_name="useCustomTargLayMisc", optional=True),
        DgsProperty("targLayerMisc", "i", "targLayerMisc", py_name="targLayerMisc", optional=True),
        DgsProperty("adjustNodeDensityStrength", "r", "adjustNodeDensityStrength", py_name="adjustNodeDensityStrength", optional=True),
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("obj", "a:512", "obj", py_name="obj"),
        DgsProperty("classNames", "a:2048", "classNames", py_name="classNames"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("pageAction", "i", "pageAction", py_name="pageAction"),
        DgsProperty("iAction", "i", "iAction", py_name="iAction"),
        DgsProperty("iGenType", "i", "iGenType", py_name="iGenType"),
        DgsProperty("insertionMode", "i", "insertionMode", py_name="insertionMode"),
        DgsProperty("interchangeTyp", "i", "interchangeTyp", py_name="interchangeTyp"),
        DgsProperty("interchangeNodePos", "i", "interchangeNodePos", py_name="interchangeNodePos"),
        DgsProperty("interchangeTyp2", "i", "interchangeTyp2", py_name="interchangeTyp2"),
        DgsProperty("nodeDispersion", "i", "nodeDispersion", py_name="nodeDispersion"),
        DgsProperty("reduceCompositeNodes", "i", "reduceCompositeNodes", py_name="reduceCompositeNodes"),
        DgsProperty("considerLineLength", "i", "considerLineLength", py_name="considerLineLength"),
        DgsProperty("adjustDiagramSize", "i", "adjustDiagramSize", py_name="adjustDiagramSize"),
        DgsProperty("feederLayoutStyle", "i", "feederLayoutStyle", py_name="feederLayoutStyle"),
        DgsProperty("feederLayoutDirection", "i", "feederLayoutDirection", py_name="feederLayoutDirection"),
        DgsProperty("feederNodeSeparation", "i", "feederNodeSeparation", py_name="feederNodeSeparation"),
        DgsProperty("feederRankSeparation", "i", "feederRankSeparation", py_name="feederRankSeparation"),
        DgsProperty("feederReduceCompositeNodes", "i", "feederReduceCompositeNodes", py_name="feederReduceCompositeNodes"),
        DgsProperty("feederMinimizeSwitches", "i", "feederMinimizeSwitches", py_name="feederMinimizeSwitches"),
        DgsProperty("feederTransferGraphicSettings", "i", "feederTransferGraphicSettings", py_name="feederTransferGraphicSettings"),
        DgsProperty("feederConsiderBackbones", "i", "feederConsiderBackbones", py_name="feederConsiderBackbones"),
        DgsProperty("neighborhoodSize", "i", "neighborhoodSize", py_name="neighborhoodSize"),
        DgsProperty("onlyNeighborsInCurrentGrid", "i", "onlyNeighborsInCurrentGrid", py_name="onlyNeighborsInCurrentGrid"),
        DgsProperty("interPQ", "i", "interPQ", py_name="interPQ"),
        DgsProperty("iInsBrasFrame", "i", "iInsBrasFrame", py_name="iInsBrasFrame"),
        DgsProperty("orthoType", "i", "orthoType", py_name="orthoType"),
        DgsProperty("feederOrthoType", "i", "feederOrthoType", py_name="feederOrthoType"),
        DgsProperty("reduceCompositeBranches", "i", "reduceCompositeBranches", py_name="reduceCompositeBranches"),
        DgsProperty("i1BrasToComps", "i", "i1BrasToComps", py_name="i1BrasToComps"),
        DgsProperty("iInsProtsFrame", "i", "iInsProtsFrame", py_name="iInsProtsFrame"),
        DgsProperty("iShowRelays", "i", "iShowRelays", py_name="iShowRelays"),
        DgsProperty("iShowCtVts", "i", "iShowCtVts", py_name="iShowCtVts"),
        DgsProperty("iInsGroupsFrame", "i", "iInsGroupsFrame", py_name="iInsGroupsFrame"),
        DgsProperty("iShowBays", "i", "iShowBays", py_name="iShowBays"),
        DgsProperty("iBaysInSections", "i", "iBaysInSections", py_name="iBaysInSections"),
        DgsProperty("iShowSites", "i", "iShowSites", py_name="iShowSites"),
        DgsProperty("insElmGroupsFrame", "i", "insElmGroupsFrame", py_name="insElmGroupsFrame"),
        DgsProperty("iShowAreas", "i", "iShowAreas", py_name="iShowAreas"),
        DgsProperty("iShowZones", "i", "iShowZones", py_name="iShowZones"),
        DgsProperty("iShowOps", "i", "iShowOps", py_name="iShowOps"),
        DgsProperty("iShowOwners", "i", "iShowOwners", py_name="iShowOwners"),
        DgsProperty("iShowFeeders", "i", "iShowFeeders", py_name="iShowFeeders"),
        DgsProperty("iShowMeteos", "i", "iShowMeteos", py_name="iShowMeteos"),
        DgsProperty("iShowBounds", "i", "iShowBounds", py_name="iShowBounds"),
        DgsProperty("iShowTowers", "i", "iShowTowers", py_name="iShowTowers"),
        DgsProperty("iShowCabsys", "i", "iShowCabsys", py_name="iShowCabsys"),
        DgsProperty("iShowPaths", "i", "iShowPaths", py_name="iShowPaths"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("others", "a:2048", "others", py_name="others"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("neighborStartElems", "p", "neighborStartElems", py_name="neighborStartElems"),
        DgsProperty("interchangeStartNodes", "p", "interchangeStartNodes", py_name="interchangeStartNodes"),
        DgsProperty("pGrids", "p", "pGrids", py_name="pGrids"),
        DgsProperty("pShowCompElt", "p", "pShowCompElt", py_name="pShowCompElt"),
        DgsProperty("pFeeders", "p", "pFeeders", py_name="pFeeders"),
    ]

    def __init__(self) -> None:
        """Initialize source command settings.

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
        self.obj: str = ""
        self.classNames: str = ""
        self.iSchemeStatus: int = 0
        self.pageAction: int = 0
        self.iAction: int = 0
        self.iGenType: int = 0
        self.insertionMode: int = 0
        self.interchangeTyp: int = 0
        self.interchangeNodePos: int = 0
        self.interchangeTyp2: int = 0
        self.nodeDispersion: int = 0
        self.reduceCompositeNodes: int = 0
        self.considerLineLength: int = 0
        self.adjustDiagramSize: int = 0
        self.feederLayoutStyle: int = 0
        self.feederLayoutDirection: int = 0
        self.feederNodeSeparation: int = 0
        self.feederRankSeparation: int = 0
        self.feederReduceCompositeNodes: int = 0
        self.feederMinimizeSwitches: int = 0
        self.feederTransferGraphicSettings: int = 0
        self.feederConsiderBackbones: int = 0
        self.neighborhoodSize: int = 0
        self.onlyNeighborsInCurrentGrid: int = 0
        self.interPQ: int = 0
        self.iInsBrasFrame: int = 0
        self.orthoType: int = 0
        self.feederOrthoType: int = 0
        self.reduceCompositeBranches: int = 0
        self.i1BrasToComps: int = 0
        self.iInsProtsFrame: int = 0
        self.iShowRelays: int = 0
        self.iShowCtVts: int = 0
        self.iInsGroupsFrame: int = 0
        self.iShowBays: int = 0
        self.iBaysInSections: int = 0
        self.iShowSites: int = 0
        self.insElmGroupsFrame: int = 0
        self.iShowAreas: int = 0
        self.iShowZones: int = 0
        self.iShowOps: int = 0
        self.iShowOwners: int = 0
        self.iShowFeeders: int = 0
        self.iShowMeteos: int = 0
        self.iShowBounds: int = 0
        self.iShowTowers: int = 0
        self.iShowCabsys: int = 0
        self.iShowPaths: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.others: str = ""
        self.root_id: str | None = None
        self.neighborStartElems: str | None = None
        self.interchangeStartNodes: str | None = None
        self.pGrids: str | None = None
        self.pShowCompElt: str | None = None
        self.pFeeders: str | None = None
        self.mkGraphicPers: int | None = None
        self.useCustomTargLayNods: int | None = None
        self.targLayerNods: int | None = None
        self.useCustomTargLayEdge: int | None = None
        self.targLayerEdge: int | None = None
        self.useCustomTargLayProt: int | None = None
        self.targLayerProt: int | None = None
        self.useCustomTargLayBays: int | None = None
        self.targLayerBays: int | None = None
        self.useCustomTargLayMisc: int | None = None
        self.targLayerMisc: int | None = None
        self.adjustNodeDensityStrength: float | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComSgllayout:
        """Read command text without trimming it.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComSgllayout = super().parse_line(line, header_map)
        raw_others: str | None = dgs_get(parts, header_map, "others")
        if raw_others is not None and raw_others != "*":
            obj.others = raw_others
        else:
            pass
        return obj
