# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class ComOpf(DGSElement):
    """PowerFactory ComOpf analysis settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iopt_obj', 'mipSolver', 'resFile', 'iSchemeStatus', 'iopt_pd', 'iopt_pdDC', 'iopt_pdCntyDC', 'iopt_qd', 'objRPR', 'isWeightByCosts', 'isTapPenaltyCosts', 'isShuntPenaltyCosts', 'isHvdcPenaltyCostsP', 'isHvdcPenaltyCostsQ', 'weightRedisp', 'weightDispChange', 'weightTapChange', 'iopt_bus', 'iopt_genP', 'iopt_genQ', 'iopt_add', 'isConstrHvdcP', 'isConstrHvdcQ', 'iopt_add_DC', 'iopt_trf', 'iopt_sht', 'isCtrlHvdcP', 'isCtrlHvdcQ', 'iopt_trfDC', 'iopt_trfCntyDC', 'isForceSoftPLims', 'isForceSoftQLims', 'isForceSoftLoadingLims', 'isForceSoftVoltageLims', 'isForceSoftBoundaryLims', 'iopt_brnch', 'iopt_show', 'iopt_err', 'isShowMargCost', 'numMargCost', 'showFullLdfOutput', 'iopt_ACDC', 'iopt_objDC', 'iopt_objDCCont', 'iopt_cont', 'iopt_mxTap', 'maxNoTap', 'TapDev', 'iopt_loadshed', 'loadShed', 'minGenRedispatch', 'numOfIt', 'iResNonOpt', 'iResOpt', 'trfSensMeth', 'resultsIfCalcFails', 'iResCont', 'iopt_Round', 'iopt_maxB', 'iCalcLMP', 'frm_Top', 'iopt_Top', 'NumOfTop', 'MaxNumOfAddElms', 'iCheckRes', 'ioptPreSolve', 'isSolverTimeLimitEnabled', 'solverTimeLimitUnit', 'solverParameterConfig', 'solver', 'isComplSlackPenaltyAlgo', 'useInitPenaltyOutLoop', 'iopt_noinit', 'iInit', 'iResType', 'iitr', 'iitr_outer', 'iConvCrit', 'order', 'penaltySoftConstr', 'weight_fac', 'loadweight_fac', 'redispatchCosts', 'epsmist', 'LowerBd', 'solverTimeLimit', 'kpenalty', 'kpenalty_min', 'expmult', 'deltaObj', 'errOpt', 'errlf', 'allowedBusErrMv', 'allowedBusErrLv', 'erreq', 'gnrl_modif', 'solverParameterNames', 'solverParameterValues', 'root_id', 'setSelLoss', 'pCntcies', 'pResNonOpt', 'pResOpt', 'pBound', 'pTopElms', "raw_pfd_payload")
    element_type = "ComOpf"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iopt_obj", "a:12", "iopt_obj", py_name="iopt_obj"),
        DgsProperty("mipSolver", "a:80", "mipSolver", py_name="mipSolver"),
        DgsProperty("resFile", "a:2048", "resFile", py_name="resFile"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_pd", "i", "iopt_pd", py_name="iopt_pd"),
        DgsProperty("iopt_pdDC", "i", "iopt_pdDC", py_name="iopt_pdDC"),
        DgsProperty("iopt_pdCntyDC", "i", "iopt_pdCntyDC", py_name="iopt_pdCntyDC"),
        DgsProperty("iopt_qd", "i", "iopt_qd", py_name="iopt_qd"),
        DgsProperty("objRPR", "i", "objRPR", py_name="objRPR"),
        DgsProperty("isWeightByCosts", "i", "isWeightByCosts", py_name="isWeightByCosts"),
        DgsProperty("isTapPenaltyCosts", "i", "isTapPenaltyCosts", py_name="isTapPenaltyCosts"),
        DgsProperty("isShuntPenaltyCosts", "i", "isShuntPenaltyCosts", py_name="isShuntPenaltyCosts"),
        DgsProperty("isHvdcPenaltyCostsP", "i", "isHvdcPenaltyCostsP", py_name="isHvdcPenaltyCostsP"),
        DgsProperty("isHvdcPenaltyCostsQ", "i", "isHvdcPenaltyCostsQ", py_name="isHvdcPenaltyCostsQ"),
        DgsProperty("weightRedisp", "i", "weightRedisp", py_name="weightRedisp"),
        DgsProperty("weightDispChange", "i", "weightDispChange", py_name="weightDispChange"),
        DgsProperty("weightTapChange", "i", "weightTapChange", py_name="weightTapChange"),
        DgsProperty("iopt_bus", "i", "iopt_bus", py_name="iopt_bus"),
        DgsProperty("iopt_genP", "i", "iopt_genP", py_name="iopt_genP"),
        DgsProperty("iopt_genQ", "i", "iopt_genQ", py_name="iopt_genQ"),
        DgsProperty("iopt_add", "i", "iopt_add", py_name="iopt_add"),
        DgsProperty("isConstrHvdcP", "i", "isConstrHvdcP", py_name="isConstrHvdcP"),
        DgsProperty("isConstrHvdcQ", "i", "isConstrHvdcQ", py_name="isConstrHvdcQ"),
        DgsProperty("iopt_add_DC", "i", "iopt_add_DC", py_name="iopt_add_DC"),
        DgsProperty("iopt_trf", "i", "iopt_trf", py_name="iopt_trf"),
        DgsProperty("iopt_sht", "i", "iopt_sht", py_name="iopt_sht"),
        DgsProperty("isCtrlHvdcP", "i", "isCtrlHvdcP", py_name="isCtrlHvdcP"),
        DgsProperty("isCtrlHvdcQ", "i", "isCtrlHvdcQ", py_name="isCtrlHvdcQ"),
        DgsProperty("iopt_trfDC", "i", "iopt_trfDC", py_name="iopt_trfDC"),
        DgsProperty("iopt_trfCntyDC", "i", "iopt_trfCntyDC", py_name="iopt_trfCntyDC"),
        DgsProperty("isForceSoftPLims", "i", "isForceSoftPLims", py_name="isForceSoftPLims"),
        DgsProperty("isForceSoftQLims", "i", "isForceSoftQLims", py_name="isForceSoftQLims"),
        DgsProperty("isForceSoftLoadingLims", "i", "isForceSoftLoadingLims", py_name="isForceSoftLoadingLims"),
        DgsProperty("isForceSoftVoltageLims", "i", "isForceSoftVoltageLims", py_name="isForceSoftVoltageLims"),
        DgsProperty("isForceSoftBoundaryLims", "i", "isForceSoftBoundaryLims", py_name="isForceSoftBoundaryLims"),
        DgsProperty("iopt_brnch", "i", "iopt_brnch", py_name="iopt_brnch"),
        DgsProperty("iopt_show", "i", "iopt_show", py_name="iopt_show"),
        DgsProperty("iopt_err", "i", "iopt_err", py_name="iopt_err"),
        DgsProperty("isShowMargCost", "i", "isShowMargCost", py_name="isShowMargCost"),
        DgsProperty("numMargCost", "i", "numMargCost", py_name="numMargCost"),
        DgsProperty("showFullLdfOutput", "i", "showFullLdfOutput", py_name="showFullLdfOutput", optional=True),
        DgsProperty("iopt_ACDC", "i", "iopt_ACDC", py_name="iopt_ACDC"),
        DgsProperty("iopt_objDC", "i", "iopt_objDC", py_name="iopt_objDC"),
        DgsProperty("iopt_objDCCont", "i", "iopt_objDCCont", py_name="iopt_objDCCont"),
        DgsProperty("iopt_cont", "i", "iopt_cont", py_name="iopt_cont"),
        DgsProperty("iopt_mxTap", "i", "iopt_mxTap", py_name="iopt_mxTap"),
        DgsProperty("maxNoTap", "i", "maxNoTap", py_name="maxNoTap"),
        DgsProperty("TapDev", "i", "TapDev", py_name="TapDev"),
        DgsProperty("iopt_loadshed", "i", "iopt_loadshed", py_name="iopt_loadshed"),
        DgsProperty("loadShed", "i", "loadShed", py_name="loadShed"),
        DgsProperty("minGenRedispatch", "i", "minGenRedispatch", py_name="minGenRedispatch"),
        DgsProperty("numOfIt", "i", "numOfIt", py_name="numOfIt"),
        DgsProperty("iResNonOpt", "i", "iResNonOpt", py_name="iResNonOpt"),
        DgsProperty("iResOpt", "i", "iResOpt", py_name="iResOpt"),
        DgsProperty("trfSensMeth", "i", "trfSensMeth", py_name="trfSensMeth"),
        DgsProperty("resultsIfCalcFails", "i", "resultsIfCalcFails", py_name="resultsIfCalcFails"),
        DgsProperty("iResCont", "i", "iResCont", py_name="iResCont"),
        DgsProperty("iopt_Round", "i", "iopt_Round", py_name="iopt_Round"),
        DgsProperty("iopt_maxB", "i", "iopt_maxB", py_name="iopt_maxB"),
        DgsProperty("iCalcLMP", "i", "iCalcLMP", py_name="iCalcLMP"),
        DgsProperty("frm_Top", "i", "frm_Top", py_name="frm_Top"),
        DgsProperty("iopt_Top", "i", "iopt_Top", py_name="iopt_Top"),
        DgsProperty("NumOfTop", "i", "NumOfTop", py_name="NumOfTop"),
        DgsProperty("MaxNumOfAddElms", "i", "MaxNumOfAddElms", py_name="MaxNumOfAddElms"),
        DgsProperty("iCheckRes", "i", "iCheckRes", py_name="iCheckRes"),
        DgsProperty("ioptPreSolve", "i", "ioptPreSolve", py_name="ioptPreSolve"),
        DgsProperty("isSolverTimeLimitEnabled", "i", "isSolverTimeLimitEnabled", py_name="isSolverTimeLimitEnabled"),
        DgsProperty("solverTimeLimitUnit", "i", "solverTimeLimitUnit", py_name="solverTimeLimitUnit"),
        DgsProperty("solverParameterConfig", "i", "solverParameterConfig", py_name="solverParameterConfig"),
        DgsProperty("solver", "i", "solver", py_name="solver"),
        DgsProperty("isComplSlackPenaltyAlgo", "i", "isComplSlackPenaltyAlgo", py_name="isComplSlackPenaltyAlgo"),
        DgsProperty("useInitPenaltyOutLoop", "i", "useInitPenaltyOutLoop", py_name="useInitPenaltyOutLoop"),
        DgsProperty("iopt_noinit", "i", "iopt_noinit", py_name="iopt_noinit"),
        DgsProperty("iInit", "i", "iInit", py_name="iInit"),
        DgsProperty("iResType", "i", "iResType", py_name="iResType"),
        DgsProperty("iitr", "i", "iitr", py_name="iitr"),
        DgsProperty("iitr_outer", "i", "iitr_outer", py_name="iitr_outer"),
        DgsProperty("iConvCrit", "i", "iConvCrit", py_name="iConvCrit"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("penaltySoftConstr", "r", "penaltySoftConstr", py_name="penaltySoftConstr"),
        DgsProperty("weight_fac", "r", "weight_fac", py_name="weight_fac"),
        DgsProperty("loadweight_fac", "r", "loadweight_fac", py_name="loadweight_fac"),
        DgsProperty("redispatchCosts", "r", "redispatchCosts", py_name="redispatchCosts"),
        DgsProperty("epsmist", "r", "epsmist", py_name="epsmist"),
        DgsProperty("LowerBd", "r", "LowerBd", py_name="LowerBd"),
        DgsProperty("solverTimeLimit", "r", "solverTimeLimit", py_name="solverTimeLimit"),
        DgsProperty("kpenalty", "r", "kpenalty", py_name="kpenalty"),
        DgsProperty("kpenalty_min", "r", "kpenalty_min", py_name="kpenalty_min"),
        DgsProperty("expmult", "r", "expmult", py_name="expmult"),
        DgsProperty("deltaObj", "r", "deltaObj", py_name="deltaObj"),
        DgsProperty("errOpt", "r", "errOpt", py_name="errOpt"),
        DgsProperty("errlf", "r", "errlf", py_name="errlf"),
        DgsProperty("allowedBusErrMv", "r", "allowedBusErrMv", py_name="allowedBusErrMv"),
        DgsProperty("allowedBusErrLv", "r", "allowedBusErrLv", py_name="allowedBusErrLv"),
        DgsProperty("erreq", "r", "erreq", py_name="erreq"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("solverParameterNames", "a:2048", "solverParameterNames", py_name="solverParameterNames"),
        DgsProperty("solverParameterValues", "a:2048", "solverParameterValues", py_name="solverParameterValues"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("setSelLoss", "p", "setSelLoss", py_name="setSelLoss"),
        DgsProperty("pCntcies", "p", "pCntcies", py_name="pCntcies"),
        DgsProperty("pResNonOpt", "p", "pResNonOpt", py_name="pResNonOpt"),
        DgsProperty("pResOpt", "p", "pResOpt", py_name="pResOpt"),
        DgsProperty("pBound", "p", "pBound", py_name="pBound"),
        DgsProperty("pTopElms", "p", "pTopElms", py_name="pTopElms"),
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
        self.iopt_obj: str = ""
        self.mipSolver: str = ""
        self.resFile: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_pd: int = 0
        self.iopt_pdDC: int = 0
        self.iopt_pdCntyDC: int = 0
        self.iopt_qd: int = 0
        self.objRPR: int = 0
        self.isWeightByCosts: int = 0
        self.isTapPenaltyCosts: int = 0
        self.isShuntPenaltyCosts: int = 0
        self.isHvdcPenaltyCostsP: int = 0
        self.isHvdcPenaltyCostsQ: int = 0
        self.weightRedisp: int = 0
        self.weightDispChange: int = 0
        self.weightTapChange: int = 0
        self.iopt_bus: int = 0
        self.iopt_genP: int = 0
        self.iopt_genQ: int = 0
        self.iopt_add: int = 0
        self.isConstrHvdcP: int = 0
        self.isConstrHvdcQ: int = 0
        self.iopt_add_DC: int = 0
        self.iopt_trf: int = 0
        self.iopt_sht: int = 0
        self.isCtrlHvdcP: int = 0
        self.isCtrlHvdcQ: int = 0
        self.iopt_trfDC: int = 0
        self.iopt_trfCntyDC: int = 0
        self.isForceSoftPLims: int = 0
        self.isForceSoftQLims: int = 0
        self.isForceSoftLoadingLims: int = 0
        self.isForceSoftVoltageLims: int = 0
        self.isForceSoftBoundaryLims: int = 0
        self.iopt_brnch: int = 0
        self.iopt_show: int = 0
        self.iopt_err: int = 0
        self.isShowMargCost: int = 0
        self.numMargCost: int = 0
        self.showFullLdfOutput: int | None = None
        self.iopt_ACDC: int = 0
        self.iopt_objDC: int = 0
        self.iopt_objDCCont: int = 0
        self.iopt_cont: int = 0
        self.iopt_mxTap: int = 0
        self.maxNoTap: int = 0
        self.TapDev: int = 0
        self.iopt_loadshed: int = 0
        self.loadShed: int = 0
        self.minGenRedispatch: int = 0
        self.numOfIt: int = 0
        self.iResNonOpt: int = 0
        self.iResOpt: int = 0
        self.trfSensMeth: int = 0
        self.resultsIfCalcFails: int = 0
        self.iResCont: int = 0
        self.iopt_Round: int = 0
        self.iopt_maxB: int = 0
        self.iCalcLMP: int = 0
        self.frm_Top: int = 0
        self.iopt_Top: int = 0
        self.NumOfTop: int = 0
        self.MaxNumOfAddElms: int = 0
        self.iCheckRes: int = 0
        self.ioptPreSolve: int = 0
        self.isSolverTimeLimitEnabled: int = 0
        self.solverTimeLimitUnit: int = 0
        self.solverParameterConfig: int = 0
        self.solver: int = 0
        self.isComplSlackPenaltyAlgo: int = 0
        self.useInitPenaltyOutLoop: int = 0
        self.iopt_noinit: int = 0
        self.iInit: int = 0
        self.iResType: int = 0
        self.iitr: int = 0
        self.iitr_outer: int = 0
        self.iConvCrit: int = 0
        self.order: float = 0.0
        self.penaltySoftConstr: float = 0.0
        self.weight_fac: float = 0.0
        self.loadweight_fac: float = 0.0
        self.redispatchCosts: float = 0.0
        self.epsmist: float = 0.0
        self.LowerBd: float = 0.0
        self.solverTimeLimit: float = 0.0
        self.kpenalty: float = 0.0
        self.kpenalty_min: float = 0.0
        self.expmult: float = 0.0
        self.deltaObj: float = 0.0
        self.errOpt: float = 0.0
        self.errlf: float = 0.0
        self.allowedBusErrMv: float = 0.0
        self.allowedBusErrLv: float = 0.0
        self.erreq: float = 0.0
        self.gnrl_modif: int = 0
        self.solverParameterNames: str = ""
        self.solverParameterValues: str = ""
        self.root_id: str | None = None
        self.setSelLoss: str | None = None
        self.pCntcies: str | None = None
        self.pResNonOpt: str | None = None
        self.pResOpt: str | None = None
        self.pBound: str | None = None
        self.pTopElms: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComOpf:
        """Read the stored analysis text and vectors.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed analysis command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComOpf = super().parse_line(line, header_map)
        raw_solverParameterNames: str | None = dgs_get(parts, header_map, "solverParameterNames")
        if raw_solverParameterNames is not None and raw_solverParameterNames != "*":
            obj.solverParameterNames = raw_solverParameterNames
        else:
            pass
        raw_solverParameterValues: str | None = dgs_get(parts, header_map, "solverParameterValues")
        if raw_solverParameterValues is not None and raw_solverParameterValues != "*":
            obj.solverParameterValues = raw_solverParameterValues
        else:
            pass
        return obj
