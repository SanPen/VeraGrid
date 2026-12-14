# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_reference_vector, split_dgs_line



class IntCase(DGSElement):
    """PowerFactory study case and its solver settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'owner', 'cvoltexp', 'campexp', 'cpowexp', 'cvexpshc', 'caexpshc', 'cpexpshc', 'iSchemeStatus', 'idefault', 'iRedBrkMode', 'iPostProcess', 'iLinSolve', 'iUseBlockJac', 'iNumAnaLdf', 'useStableBlockFac', 'iUseBlockOpt', 'iNumAnaOpfSe', 'numAnaOpfSeJac', 'useStableBlockFacOpt', 'iUseBlockSim', 'numDiffMethSim', 'useStableBlockFacSim', 'directLinearSolver', 'iEquiSystem', 'iMaxNumIterIS', 'iRunParalIS', 'iErrTolAuto', 'iPreCondMeth', 'iPreCondAlg', 'iDropThresh', 'iLevOfFill', 'isIterSolver4DcLdf', 'chkThreshJac', 'defThreshJac', 'absThreshJac', 'relThreshJac', 'chkThreshOpt', 'defThreshOpt', 'absThreshOpt', 'relThreshOpt', 'numDeltaHesse', 'chkThreshSim', 'defThreshSim', 'absThreshSim', 'relThreshSim', 'deltaDiffMethSim', 'dErrTolAutoInit', 'dErrTol', 'gnrl_modif', 'desc', 'root_id', 'DPL_sel', 'pRecSstage', "toolbars", "toolboxgroups", "toolboxes", "raw_pfd_payload")
    element_type = "IntCase"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("owner", "a:80", "owner", py_name="owner"),
        DgsProperty("cvoltexp", "a:6", "cvoltexp", py_name="cvoltexp"),
        DgsProperty("campexp", "a:6", "campexp", py_name="campexp"),
        DgsProperty("cpowexp", "a:6", "cpowexp", py_name="cpowexp"),
        DgsProperty("cvexpshc", "a:6", "cvexpshc", py_name="cvexpshc"),
        DgsProperty("caexpshc", "a:6", "caexpshc", py_name="caexpshc"),
        DgsProperty("cpexpshc", "a:6", "cpexpshc", py_name="cpexpshc"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("idefault", "i", "idefault", py_name="idefault"),
        DgsProperty("iRedBrkMode", "i", "iRedBrkMode", py_name="iRedBrkMode"),
        DgsProperty("iPostProcess", "i", "iPostProcess", py_name="iPostProcess"),
        DgsProperty("iLinSolve", "i", "iLinSolve", py_name="iLinSolve"),
        DgsProperty("iUseBlockJac", "i", "iUseBlockJac", py_name="iUseBlockJac"),
        DgsProperty("iNumAnaLdf", "i", "iNumAnaLdf", py_name="iNumAnaLdf"),
        DgsProperty("useStableBlockFac", "i", "useStableBlockFac", py_name="useStableBlockFac"),
        DgsProperty("iUseBlockOpt", "i", "iUseBlockOpt", py_name="iUseBlockOpt"),
        DgsProperty("iNumAnaOpfSe", "i", "iNumAnaOpfSe", py_name="iNumAnaOpfSe"),
        DgsProperty("numAnaOpfSeJac", "i", "numAnaOpfSeJac", py_name="numAnaOpfSeJac"),
        DgsProperty("useStableBlockFacOpt", "i", "useStableBlockFacOpt", py_name="useStableBlockFacOpt"),
        DgsProperty("iUseBlockSim", "i", "iUseBlockSim", py_name="iUseBlockSim"),
        DgsProperty("numDiffMethSim", "i", "numDiffMethSim", py_name="numDiffMethSim"),
        DgsProperty("useStableBlockFacSim", "i", "useStableBlockFacSim", py_name="useStableBlockFacSim"),
        DgsProperty("directLinearSolver", "i", "directLinearSolver", py_name="directLinearSolver"),
        DgsProperty("iEquiSystem", "i", "iEquiSystem", py_name="iEquiSystem"),
        DgsProperty("iMaxNumIterIS", "i", "iMaxNumIterIS", py_name="iMaxNumIterIS"),
        DgsProperty("iRunParalIS", "i", "iRunParalIS", py_name="iRunParalIS"),
        DgsProperty("iErrTolAuto", "i", "iErrTolAuto", py_name="iErrTolAuto"),
        DgsProperty("iPreCondMeth", "i", "iPreCondMeth", py_name="iPreCondMeth"),
        DgsProperty("iPreCondAlg", "i", "iPreCondAlg", py_name="iPreCondAlg"),
        DgsProperty("iDropThresh", "i", "iDropThresh", py_name="iDropThresh"),
        DgsProperty("iLevOfFill", "i", "iLevOfFill", py_name="iLevOfFill"),
        DgsProperty("isIterSolver4DcLdf", "i", "isIterSolver4DcLdf", py_name="isIterSolver4DcLdf"),
        DgsProperty("chkThreshJac", "r", "chkThreshJac", py_name="chkThreshJac"),
        DgsProperty("defThreshJac", "r", "defThreshJac", py_name="defThreshJac"),
        DgsProperty("absThreshJac", "r", "absThreshJac", py_name="absThreshJac"),
        DgsProperty("relThreshJac", "r", "relThreshJac", py_name="relThreshJac"),
        DgsProperty("chkThreshOpt", "r", "chkThreshOpt", py_name="chkThreshOpt"),
        DgsProperty("defThreshOpt", "r", "defThreshOpt", py_name="defThreshOpt"),
        DgsProperty("absThreshOpt", "r", "absThreshOpt", py_name="absThreshOpt"),
        DgsProperty("relThreshOpt", "r", "relThreshOpt", py_name="relThreshOpt"),
        DgsProperty("numDeltaHesse", "r", "numDeltaHesse", py_name="numDeltaHesse"),
        DgsProperty("chkThreshSim", "r", "chkThreshSim", py_name="chkThreshSim"),
        DgsProperty("defThreshSim", "r", "defThreshSim", py_name="defThreshSim"),
        DgsProperty("absThreshSim", "r", "absThreshSim", py_name="absThreshSim"),
        DgsProperty("relThreshSim", "r", "relThreshSim", py_name="relThreshSim"),
        DgsProperty("deltaDiffMethSim", "r", "deltaDiffMethSim", py_name="deltaDiffMethSim"),
        DgsProperty("dErrTolAutoInit", "r", "dErrTolAutoInit", py_name="dErrTolAutoInit"),
        DgsProperty("dErrTol", "r", "dErrTol", py_name="dErrTol"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("desc", "a:2048", "desc", py_name="desc"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("DPL_sel", "p", "DPL_sel", py_name="DPL_sel"),
        DgsProperty("pRecSstage", "p", "pRecSstage", py_name="pRecSstage"),
    ]

    def __init__(self) -> None:
        """Initialize study-case settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.owner: str = ""
        self.cvoltexp: str = ""
        self.campexp: str = ""
        self.cpowexp: str = ""
        self.cvexpshc: str = ""
        self.caexpshc: str = ""
        self.cpexpshc: str = ""
        self.iSchemeStatus: int = 0
        self.idefault: int = 0
        self.iRedBrkMode: int = 0
        self.iPostProcess: int = 0
        self.iLinSolve: int = 0
        self.iUseBlockJac: int = 0
        self.iNumAnaLdf: int = 0
        self.useStableBlockFac: int = 0
        self.iUseBlockOpt: int = 0
        self.iNumAnaOpfSe: int = 0
        self.numAnaOpfSeJac: int = 0
        self.useStableBlockFacOpt: int = 0
        self.iUseBlockSim: int = 0
        self.numDiffMethSim: int = 0
        self.useStableBlockFacSim: int = 0
        self.directLinearSolver: int = 0
        self.iEquiSystem: int = 0
        self.iMaxNumIterIS: int = 0
        self.iRunParalIS: int = 0
        self.iErrTolAuto: int = 0
        self.iPreCondMeth: int = 0
        self.iPreCondAlg: int = 0
        self.iDropThresh: int = 0
        self.iLevOfFill: int = 0
        self.isIterSolver4DcLdf: int = 0
        self.chkThreshJac: float = 0.0
        self.defThreshJac: float = 0.0
        self.absThreshJac: float = 0.0
        self.relThreshJac: float = 0.0
        self.chkThreshOpt: float = 0.0
        self.defThreshOpt: float = 0.0
        self.absThreshOpt: float = 0.0
        self.relThreshOpt: float = 0.0
        self.numDeltaHesse: float = 0.0
        self.chkThreshSim: float = 0.0
        self.defThreshSim: float = 0.0
        self.absThreshSim: float = 0.0
        self.relThreshSim: float = 0.0
        self.deltaDiffMethSim: float = 0.0
        self.dErrTolAutoInit: float = 0.0
        self.dErrTol: float = 0.0
        self.gnrl_modif: int = 0
        self.desc: str = ""
        self.root_id: str | None = None
        self.DPL_sel: str | None = None
        self.pRecSstage: str | None = None
        self.toolbars: List[str | None] = list()
        self.toolboxgroups: List[str | None] = list()
        self.toolboxes: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> IntCase:
        """Read the ordered study-case references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed study case.
        """
        parts: List[str] = split_dgs_line(line)
        obj: IntCase = super().parse_line(line, header_map)
        obj.toolbars = parse_dgs_reference_vector(parts, header_map, "toolbars")
        obj.toolboxgroups = parse_dgs_reference_vector(parts, header_map, "toolboxgroups")
        obj.toolboxes = parse_dgs_reference_vector(parts, header_map, "toolboxes")
        return obj
