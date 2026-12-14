# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComVstab(DGSElement):
    """PowerFactory ComVstab analysis settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_method', 'isContSens', 'isLinearCont', 'calcPtdf', 'calcHvdc', 'calcLodf', 'calcTapChg', 'iopt_mod', 'factors4bus', 'factors4trf', 'factors4conv', 'iExport', 'obj_bus', 'i_nr', 'set_mode', 'usrtrside', 'considerAllGskGens', 'frmElmFilt4Res', 'isResultFile', 'calcRegionSens', 'calcBoundSens', 'calcShiftKeySens', 'useFictitiousGrid', 'considerThresh', 'frmLimitsBrc', 'frmLimitsBus', 'calcDiaElms', 'calcModal', 'trfSensMeth', 'tapDirection', 'dbgOn', 'ignoreReds', 'optRep', 'shwAllSensVars', 'taplimtrfs', 'order', 'dpflim', 'dvolim', 'danlim', 'dvolimi', 'danlimi', 'dpflimi', 'dtplim', 'lodflim', 'gnrl_modif', 'filename', 'root_id', 'pComSimoutage', 'p_bus', 'p_tr', 'p_hvdc', 'setfilter', 'pResult', 'pFictitiousGrid', "raw_pfd_payload")
    element_type = "ComVstab"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_method", "i", "iopt_method", py_name="iopt_method"),
        DgsProperty("isContSens", "i", "isContSens", py_name="isContSens"),
        DgsProperty("isLinearCont", "i", "isLinearCont", py_name="isLinearCont"),
        DgsProperty("calcPtdf", "i", "calcPtdf", py_name="calcPtdf"),
        DgsProperty("calcHvdc", "i", "calcHvdc", py_name="calcHvdc"),
        DgsProperty("calcLodf", "i", "calcLodf", py_name="calcLodf"),
        DgsProperty("calcTapChg", "i", "calcTapChg", py_name="calcTapChg"),
        DgsProperty("iopt_mod", "i", "iopt_mod", py_name="iopt_mod"),
        DgsProperty("factors4bus", "i", "factors4bus", py_name="factors4bus"),
        DgsProperty("factors4trf", "i", "factors4trf", py_name="factors4trf"),
        DgsProperty("factors4conv", "i", "factors4conv", py_name="factors4conv"),
        DgsProperty("iExport", "i", "iExport", py_name="iExport"),
        DgsProperty("obj_bus", "i", "obj_bus", py_name="obj_bus"),
        DgsProperty("i_nr", "i", "i_nr", py_name="i_nr"),
        DgsProperty("set_mode", "i", "set_mode", py_name="set_mode"),
        DgsProperty("usrtrside", "i", "usrtrside", py_name="usrtrside"),
        DgsProperty("considerAllGskGens", "i", "considerAllGskGens", py_name="considerAllGskGens"),
        DgsProperty("frmElmFilt4Res", "i", "frmElmFilt4Res", py_name="frmElmFilt4Res"),
        DgsProperty("isResultFile", "i", "isResultFile", py_name="isResultFile"),
        DgsProperty("calcRegionSens", "i", "calcRegionSens", py_name="calcRegionSens"),
        DgsProperty("calcBoundSens", "i", "calcBoundSens", py_name="calcBoundSens"),
        DgsProperty("calcShiftKeySens", "i", "calcShiftKeySens", py_name="calcShiftKeySens"),
        DgsProperty("useFictitiousGrid", "i", "useFictitiousGrid", py_name="useFictitiousGrid"),
        DgsProperty("considerThresh", "i", "considerThresh", py_name="considerThresh"),
        DgsProperty("frmLimitsBrc", "i", "frmLimitsBrc", py_name="frmLimitsBrc"),
        DgsProperty("frmLimitsBus", "i", "frmLimitsBus", py_name="frmLimitsBus"),
        DgsProperty("calcDiaElms", "i", "calcDiaElms", py_name="calcDiaElms"),
        DgsProperty("calcModal", "i", "calcModal", py_name="calcModal"),
        DgsProperty("trfSensMeth", "i", "trfSensMeth", py_name="trfSensMeth"),
        DgsProperty("tapDirection", "i", "tapDirection", py_name="tapDirection"),
        DgsProperty("dbgOn", "i", "dbgOn", py_name="dbgOn"),
        DgsProperty("ignoreReds", "i", "ignoreReds", py_name="ignoreReds"),
        DgsProperty("optRep", "i", "optRep", py_name="optRep"),
        DgsProperty("shwAllSensVars", "i", "shwAllSensVars", py_name="shwAllSensVars"),
        DgsProperty("taplimtrfs", "i", "taplimtrfs", py_name="taplimtrfs"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("dpflim", "r", "dpflim", py_name="dpflim"),
        DgsProperty("dvolim", "r", "dvolim", py_name="dvolim"),
        DgsProperty("danlim", "r", "danlim", py_name="danlim"),
        DgsProperty("dvolimi", "r", "dvolimi", py_name="dvolimi"),
        DgsProperty("danlimi", "r", "danlimi", py_name="danlimi"),
        DgsProperty("dpflimi", "r", "dpflimi", py_name="dpflimi"),
        DgsProperty("dtplim", "r", "dtplim", py_name="dtplim"),
        DgsProperty("lodflim", "r", "lodflim", py_name="lodflim"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("filename", "a:2048", "filename", py_name="filename"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pComSimoutage", "p", "pComSimoutage", py_name="pComSimoutage"),
        DgsProperty("p_bus", "p", "p_bus", py_name="p_bus"),
        DgsProperty("p_tr", "p", "p_tr", py_name="p_tr"),
        DgsProperty("p_hvdc", "p", "p_hvdc", py_name="p_hvdc"),
        DgsProperty("setfilter", "p", "setfilter", py_name="setfilter"),
        DgsProperty("pResult", "p", "pResult", py_name="pResult"),
        DgsProperty("pFictitiousGrid", "p", "pFictitiousGrid", py_name="pFictitiousGrid"),
    ]

    def __init__(self) -> None:
        """Initialize analysis settings.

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
        self.iSchemeStatus: int = 0
        self.iopt_method: int = 0
        self.isContSens: int = 0
        self.isLinearCont: int = 0
        self.calcPtdf: int = 0
        self.calcHvdc: int = 0
        self.calcLodf: int = 0
        self.calcTapChg: int = 0
        self.iopt_mod: int = 0
        self.factors4bus: int = 0
        self.factors4trf: int = 0
        self.factors4conv: int = 0
        self.iExport: int = 0
        self.obj_bus: int = 0
        self.i_nr: int = 0
        self.set_mode: int = 0
        self.usrtrside: int = 0
        self.considerAllGskGens: int = 0
        self.frmElmFilt4Res: int = 0
        self.isResultFile: int = 0
        self.calcRegionSens: int = 0
        self.calcBoundSens: int = 0
        self.calcShiftKeySens: int = 0
        self.useFictitiousGrid: int = 0
        self.considerThresh: int = 0
        self.frmLimitsBrc: int = 0
        self.frmLimitsBus: int = 0
        self.calcDiaElms: int = 0
        self.calcModal: int = 0
        self.trfSensMeth: int = 0
        self.tapDirection: int = 0
        self.dbgOn: int = 0
        self.ignoreReds: int = 0
        self.optRep: int = 0
        self.shwAllSensVars: int = 0
        self.taplimtrfs: int = 0
        self.order: float = 0.0
        self.dpflim: float = 0.0
        self.dvolim: float = 0.0
        self.danlim: float = 0.0
        self.dvolimi: float = 0.0
        self.danlimi: float = 0.0
        self.dpflimi: float = 0.0
        self.dtplim: float = 0.0
        self.lodflim: float = 0.0
        self.gnrl_modif: int = 0
        self.filename: str = ""
        self.root_id: str | None = None
        self.pComSimoutage: str | None = None
        self.p_bus: str | None = None
        self.p_tr: str | None = None
        self.p_hvdc: str | None = None
        self.setfilter: str | None = None
        self.pResult: str | None = None
        self.pFictitiousGrid: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComVstab:
        """Read the stored analysis text and vectors.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed analysis command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComVstab = super().parse_line(line, header_map)
        raw_filename: str | None = dgs_get(parts, header_map, "filename")
        if raw_filename is not None and raw_filename != "*":
            obj.filename = raw_filename
        else:
            pass
        return obj
