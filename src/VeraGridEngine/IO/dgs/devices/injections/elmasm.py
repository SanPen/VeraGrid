# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, parse_dgs_real_matrix, parse_dgs_reference_vector, parse_dgs_size, split_dgs_line



class ElmAsm(DGSElement):
    pfd_vector_names = ("cpower", "ccost", "vecBreakpointsP", "vecPowerRedispatchUp", "vecCostRedispatchUp",
                        "vecPowerRedispatchDown", "vecCostRedispatchDown", "vecStartUpTimes", "vecStartUpCosts",
                        "vecDiscreteCtrlPvals", "cpower_Q", "ccost_Q", "vecBreakpointsQ", "chr_p", "chr_slip")
    pfd_extra_vector_names = ()
    pfd_extra_matrix_names = ("mdTradd",)
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "pfd_vectors",
        "pfd_matrices",
        "pfd_matrix_columns",
        "raw_pfd_payload",
        "desc",
        "cimRdfId",
        "pCharYrMW",
        "pCharYrWS",
        "typ_id",
        "ngnum",
        "i_mot",
        "outserv",
        "pgini",
        "qgini",
        "chr_name",
        "idfig",
        "bustp",
        "cCategory",
        "pmode",
        "c_pmod",
        "Jme",
        "gratio",
        "mdmex",
        "iAstabint",
        "iconfed",
        "iopt_slip",
        "iUseStart",
        "slipset",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "mode_inp",
        "aCategory",
        "aSubCategory",
        "iSchemeStatus",
        "monof",
        "i_rem",
        "i_pset",
        "i_qset",
        "constr",
        "appr_status",
        "ignd",
        "iintgnd",
        "iStartMethod",
        "iTrigg",
        "iWindGen",
        "iv_mode",
        "outServPzero",
        "ictpg",
        "ictqg",
        "iOPFCPmin",
        "iOPFCPmax",
        "iOPFCQmin",
        "iOPFCQmax",
        "isRPR",
        "QtargetBase",
        "iInterPol",
        "polyDegree",
        "isVRE",
        "isCtrlP",
        "isCtrlQ",
        "isLimPmax",
        "isLimPmin",
        "isLimQmax",
        "isLimQmin",
        "isMustRunUC",
        "isCtrlFixedToLdfVal",
        "is4SpinReserve",
        "allowConsumMode",
        "isConsCostOp",
        "discMethCostOp",
        "numBreakpointsCostOp",
        "isConsCostsRedispatch",
        "isConsStartUpCost",
        "isConsShutDownCost",
        "isConstrRamp",
        "isConstrUpDown",
        "isDiscreteCtrlP",
        "isPcurrAllowed",
        "consCostsRedispatchQ",
        "refValueQ",
        "refValueLdfQ",
        "refValueV",
        "ctrlUsageP",
        "ctrlUsageQ",
        "isConsCostOp_Q",
        "iInterPol_Q",
        "polyDegree_Q",
        "discMethCostOp_Q",
        "priority",
        "fixed",
        "dispatch",
        "isCtrlPplacement",
        "icurref",
        "iHmcType",
        "searchBlockTrf",
        "iShcModel",
        "shcDeadband",
        "drawInrush",
        "drawStall",
        "iNoShcContr",
        "mode_pgi",
        "stowind",
        "iopt_windm",
        "pmini",
        "xmtini",
        "mdmlp",
        "tstart",
        "Xe",
        "Re",
        "Tyd",
        "speedyd",
        "xrea",
        "ratedStr",
        "Tbypass",
        "speedbyp",
        "autotap",
        "Tstaroff",
        "speedsoff",
        "usetp",
        "usp_max",
        "usp_min",
        "ddroop",
        "Kpf",
        "q_min",
        "q_max",
        "Pmin_uc",
        "Pmax_uc",
        "pmaxratf",
        "smoothfac",
        "smoothfac_Q",
        "dsecres",
        "Iks",
        "Kfactor",
        "imax",
        "uDeadband",
        "windspeed",
        "availFactor",
        "GPSlat",
        "GPSlon",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "scaleQmin",
        "scaleQmax",
        "QtargetRPR",
        "genShiftKey",
        "PminInv",
        "PmaxInv",
        "costCurtailment",
        "penaltyCosts",
        "fixedCosts",
        "consumCosts",
        "costRedispatchUp",
        "costRedispatchDown",
        "costRedispatchQ",
        "cost_up",
        "costColdStart",
        "coldStartTime",
        "costShutDown",
        "limRampUp",
        "limRampDown",
        "limRampStartUp",
        "limRampShutDown",
        "minUpTime",
        "minDownTime",
        "targetQ",
        "targetV",
        "fixedCostsSetpChangeQ",
        "zeroFixedCostsSetpChangeQ",
        "costRedispatchV",
        "curativeLimP",
        "curativeLimQ",
        "curativeCosts",
        "penaltyCosts_Q",
        "iWDmax",
        "kWD",
        "rxWD",
        "IkWDmax",
        "IkWDmin",
        "r2iec",
        "x2iec",
        "r0iec",
        "x0iec",
        "lambda_",
        "beta",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "bus1",
        "bus1n",
        "p_cub",
        "doc_id",
        "pOwner",
        "pOperator",
        "pQlimType",
        "pQPcurve",
        "pStorage",
        "efficiencyCurveGen",
        "efficiencyCurveConsum",
        "pOpCostCurve",
        "pBMU",
        "phmc",
        "pFlicker",
        "pGRStoch",
        "pPowerCrv",
        "pMeteostat",
    )
    element_type = 'ElmAsm'
    properties_list = [
        DgsProperty('c_pmod', 'p', 'Assigned composite model', py_name='c_pmod', optional=True),
        DgsProperty('FID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsExactOptionalProperty("desc", "a:2048", "Stored description", py_name="desc", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored CIM identifier", py_name="cimRdfId", optional=True),
        DgsProperty('OP', 'a:1', 'Operation', py_name='OP'),
        DgsProperty('loc_name', 'a', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypAsmo', py_name='typ_id'),
        DgsProperty('ngnum', 'i', 'Number of Parallel Machines', py_name='ngnum'),
        DgsProperty('i_mot', 'i', 'Operating Mode: Generator:Motor', py_name='i_mot'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('pgini', 'r', 'Active Power Setpoint in MW', py_name='pgini'),
        DgsProperty('qgini', 'r', 'Reactive Power Setpoint in MVAr', py_name='qgini'),
        DgsProperty('chr_name', 'a', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('idfig', 'i', 'Machine type', py_name='idfig'),
        DgsProperty('bustp', 'a:4', 'Bus type: AS:PQ', py_name='bustp'),
        DgsProperty('cCategory', 'a', 'Plant Category', py_name='cCategory'),
        DgsProperty('pmode', 'i', 'Electrical power:Mechanical power:Mechanical torque', py_name='pmode'),
        DgsProperty('Jme', 'r', 'Mechanical load inertia in kgm2', py_name='Jme', optional=True),
        DgsProperty('gratio', 'r', 'Mechanical load gear ratio', py_name='gratio', optional=True),
        DgsProperty('mdmex', 'r', 'Driven load torque speed exponent', py_name='mdmex', optional=True),
        DgsProperty('iAstabint', 'i', 'Native induction model selector', py_name='iAstabint', optional=True),
        DgsProperty('iconfed', 'i', 'Native induction model selector', py_name='iconfed', optional=True),
        DgsProperty('iopt_slip', 'i', 'Native induction model selector', py_name='iopt_slip', optional=True),
        DgsProperty('slipset', 'r', 'Fixed operating slip magnitude in percent', py_name='slipset', optional=True),
        DgsProperty('iUseStart', 'i', 'Use native motor-starting method', py_name='iUseStart', optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmAsm field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmAsm field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmAsm field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmAsm field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmAsm field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmAsm field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("mode_inp", "a:6", "Stored ElmAsm field mode_inp", py_name="mode_inp", optional=True),
        DgsExactOptionalProperty("aCategory", "a:40", "Stored ElmAsm field aCategory", py_name="aCategory", optional=True),
        DgsExactOptionalProperty("aSubCategory", "a:40", "Stored ElmAsm field aSubCategory", py_name="aSubCategory", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmAsm field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("monof", "i", "Stored ElmAsm field monof", py_name="monof", optional=True),
        DgsExactOptionalProperty("i_rem", "i", "Stored ElmAsm field i_rem", py_name="i_rem", optional=True),
        DgsExactOptionalProperty("i_pset", "i", "Stored ElmAsm field i_pset", py_name="i_pset", optional=True),
        DgsExactOptionalProperty("i_qset", "i", "Stored ElmAsm field i_qset", py_name="i_qset", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmAsm field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmAsm field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("ignd", "i", "Stored ElmAsm field ignd", py_name="ignd", optional=True),
        DgsExactOptionalProperty("iintgnd", "i", "Stored ElmAsm field iintgnd", py_name="iintgnd", optional=True),
        DgsExactOptionalProperty("iStartMethod", "i", "Stored ElmAsm field iStartMethod", py_name="iStartMethod", optional=True),
        DgsExactOptionalProperty("iTrigg", "i", "Stored ElmAsm field iTrigg", py_name="iTrigg", optional=True),
        DgsExactOptionalProperty("iWindGen", "i", "Stored ElmAsm field iWindGen", py_name="iWindGen", optional=True),
        DgsExactOptionalProperty("iv_mode", "i", "Stored ElmAsm field iv_mode", py_name="iv_mode", optional=True),
        DgsExactOptionalProperty("outServPzero", "i", "Stored ElmAsm field outServPzero", py_name="outServPzero", optional=True),
        DgsExactOptionalProperty("ictpg", "i", "Stored ElmAsm field ictpg", py_name="ictpg", optional=True),
        DgsExactOptionalProperty("ictqg", "i", "Stored ElmAsm field ictqg", py_name="ictqg", optional=True),
        DgsExactOptionalProperty("iOPFCPmin", "i", "Stored ElmAsm field iOPFCPmin", py_name="iOPFCPmin", optional=True),
        DgsExactOptionalProperty("iOPFCPmax", "i", "Stored ElmAsm field iOPFCPmax", py_name="iOPFCPmax", optional=True),
        DgsExactOptionalProperty("iOPFCQmin", "i", "Stored ElmAsm field iOPFCQmin", py_name="iOPFCQmin", optional=True),
        DgsExactOptionalProperty("iOPFCQmax", "i", "Stored ElmAsm field iOPFCQmax", py_name="iOPFCQmax", optional=True),
        DgsExactOptionalProperty("isRPR", "i", "Stored ElmAsm field isRPR", py_name="isRPR", optional=True),
        DgsExactOptionalProperty("QtargetBase", "i", "Stored ElmAsm field QtargetBase", py_name="QtargetBase", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored ElmAsm field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("polyDegree", "i", "Stored ElmAsm field polyDegree", py_name="polyDegree", optional=True),
        DgsExactOptionalProperty("isVRE", "i", "Stored ElmAsm field isVRE", py_name="isVRE", optional=True),
        DgsExactOptionalProperty("isCtrlP", "i", "Stored ElmAsm field isCtrlP", py_name="isCtrlP", optional=True),
        DgsExactOptionalProperty("isCtrlQ", "i", "Stored ElmAsm field isCtrlQ", py_name="isCtrlQ", optional=True),
        DgsExactOptionalProperty("isLimPmax", "i", "Stored ElmAsm field isLimPmax", py_name="isLimPmax", optional=True),
        DgsExactOptionalProperty("isLimPmin", "i", "Stored ElmAsm field isLimPmin", py_name="isLimPmin", optional=True),
        DgsExactOptionalProperty("isLimQmax", "i", "Stored ElmAsm field isLimQmax", py_name="isLimQmax", optional=True),
        DgsExactOptionalProperty("isLimQmin", "i", "Stored ElmAsm field isLimQmin", py_name="isLimQmin", optional=True),
        DgsExactOptionalProperty("isMustRunUC", "i", "Stored ElmAsm field isMustRunUC", py_name="isMustRunUC", optional=True),
        DgsExactOptionalProperty("isCtrlFixedToLdfVal", "i", "Stored ElmAsm field isCtrlFixedToLdfVal", py_name="isCtrlFixedToLdfVal", optional=True),
        DgsExactOptionalProperty("is4SpinReserve", "i", "Stored ElmAsm field is4SpinReserve", py_name="is4SpinReserve", optional=True),
        DgsExactOptionalProperty("allowConsumMode", "i", "Stored ElmAsm field allowConsumMode", py_name="allowConsumMode", optional=True),
        DgsExactOptionalProperty("isConsCostOp", "i", "Stored ElmAsm field isConsCostOp", py_name="isConsCostOp", optional=True),
        DgsExactOptionalProperty("discMethCostOp", "i", "Stored ElmAsm field discMethCostOp", py_name="discMethCostOp", optional=True),
        DgsExactOptionalProperty("numBreakpointsCostOp", "i", "Stored ElmAsm field numBreakpointsCostOp", py_name="numBreakpointsCostOp", optional=True),
        DgsExactOptionalProperty("isConsCostsRedispatch", "i", "Stored ElmAsm field isConsCostsRedispatch", py_name="isConsCostsRedispatch", optional=True),
        DgsExactOptionalProperty("isConsStartUpCost", "i", "Stored ElmAsm field isConsStartUpCost", py_name="isConsStartUpCost", optional=True),
        DgsExactOptionalProperty("isConsShutDownCost", "i", "Stored ElmAsm field isConsShutDownCost", py_name="isConsShutDownCost", optional=True),
        DgsExactOptionalProperty("isConstrRamp", "i", "Stored ElmAsm field isConstrRamp", py_name="isConstrRamp", optional=True),
        DgsExactOptionalProperty("isConstrUpDown", "i", "Stored ElmAsm field isConstrUpDown", py_name="isConstrUpDown", optional=True),
        DgsExactOptionalProperty("isDiscreteCtrlP", "i", "Stored ElmAsm field isDiscreteCtrlP", py_name="isDiscreteCtrlP", optional=True),
        DgsExactOptionalProperty("isPcurrAllowed", "i", "Stored ElmAsm field isPcurrAllowed", py_name="isPcurrAllowed", optional=True),
        DgsExactOptionalProperty("consCostsRedispatchQ", "i", "Stored ElmAsm field consCostsRedispatchQ", py_name="consCostsRedispatchQ", optional=True),
        DgsExactOptionalProperty("refValueQ", "i", "Stored ElmAsm field refValueQ", py_name="refValueQ", optional=True),
        DgsExactOptionalProperty("refValueLdfQ", "i", "Stored ElmAsm field refValueLdfQ", py_name="refValueLdfQ", optional=True),
        DgsExactOptionalProperty("refValueV", "i", "Stored ElmAsm field refValueV", py_name="refValueV", optional=True),
        DgsExactOptionalProperty("ctrlUsageP", "i", "Stored ElmAsm field ctrlUsageP", py_name="ctrlUsageP", optional=True),
        DgsExactOptionalProperty("ctrlUsageQ", "i", "Stored ElmAsm field ctrlUsageQ", py_name="ctrlUsageQ", optional=True),
        DgsExactOptionalProperty("isConsCostOp_Q", "i", "Stored ElmAsm field isConsCostOp_Q", py_name="isConsCostOp_Q", optional=True),
        DgsExactOptionalProperty("iInterPol_Q", "i", "Stored ElmAsm field iInterPol_Q", py_name="iInterPol_Q", optional=True),
        DgsExactOptionalProperty("polyDegree_Q", "i", "Stored ElmAsm field polyDegree_Q", py_name="polyDegree_Q", optional=True),
        DgsExactOptionalProperty("discMethCostOp_Q", "i", "Stored ElmAsm field discMethCostOp_Q", py_name="discMethCostOp_Q", optional=True),
        DgsExactOptionalProperty("priority", "i", "Stored ElmAsm field priority", py_name="priority", optional=True),
        DgsExactOptionalProperty("fixed", "i", "Stored ElmAsm field fixed", py_name="fixed", optional=True),
        DgsExactOptionalProperty("dispatch", "i", "Stored ElmAsm field dispatch", py_name="dispatch", optional=True),
        DgsExactOptionalProperty("isCtrlPplacement", "i", "Stored ElmAsm field isCtrlPplacement", py_name="isCtrlPplacement", optional=True),
        DgsExactOptionalProperty("icurref", "i", "Stored ElmAsm field icurref", py_name="icurref", optional=True),
        DgsExactOptionalProperty("iHmcType", "i", "Stored ElmAsm field iHmcType", py_name="iHmcType", optional=True),
        DgsExactOptionalProperty("searchBlockTrf", "i", "Stored ElmAsm field searchBlockTrf", py_name="searchBlockTrf", optional=True),
        DgsExactOptionalProperty("iShcModel", "i", "Stored ElmAsm field iShcModel", py_name="iShcModel", optional=True),
        DgsExactOptionalProperty("shcDeadband", "i", "Stored ElmAsm field shcDeadband", py_name="shcDeadband", optional=True),
        DgsExactOptionalProperty("drawInrush", "i", "Stored ElmAsm field drawInrush", py_name="drawInrush", optional=True),
        DgsExactOptionalProperty("drawStall", "i", "Stored ElmAsm field drawStall", py_name="drawStall", optional=True),
        DgsExactOptionalProperty("iNoShcContr", "i", "Stored ElmAsm field iNoShcContr", py_name="iNoShcContr", optional=True),
        DgsExactOptionalProperty("mode_pgi", "i", "Stored ElmAsm field mode_pgi", py_name="mode_pgi", optional=True),
        DgsExactOptionalProperty("stowind", "i", "Stored ElmAsm field stowind", py_name="stowind", optional=True),
        DgsExactOptionalProperty("iopt_windm", "i", "Stored ElmAsm field iopt_windm", py_name="iopt_windm", optional=True),
        DgsExactOptionalProperty("pmini", "r", "Stored ElmAsm field pmini", py_name="pmini", optional=True),
        DgsExactOptionalProperty("xmtini", "r", "Stored ElmAsm field xmtini", py_name="xmtini", optional=True),
        DgsExactOptionalProperty("mdmlp", "r", "Stored ElmAsm field mdmlp", py_name="mdmlp", optional=True),
        DgsExactOptionalProperty("tstart", "r", "Stored ElmAsm field tstart", py_name="tstart", optional=True),
        DgsExactOptionalProperty("Xe", "r", "Stored ElmAsm field Xe", py_name="Xe", optional=True),
        DgsExactOptionalProperty("Re", "r", "Stored ElmAsm field Re", py_name="Re", optional=True),
        DgsExactOptionalProperty("Tyd", "r", "Stored ElmAsm field Tyd", py_name="Tyd", optional=True),
        DgsExactOptionalProperty("speedyd", "r", "Stored ElmAsm field speedyd", py_name="speedyd", optional=True),
        DgsExactOptionalProperty("xrea", "r", "Stored ElmAsm field xrea", py_name="xrea", optional=True),
        DgsExactOptionalProperty("ratedStr", "r", "Stored ElmAsm field ratedStr", py_name="ratedStr", optional=True),
        DgsExactOptionalProperty("Tbypass", "r", "Stored ElmAsm field Tbypass", py_name="Tbypass", optional=True),
        DgsExactOptionalProperty("speedbyp", "r", "Stored ElmAsm field speedbyp", py_name="speedbyp", optional=True),
        DgsExactOptionalProperty("autotap", "r", "Stored ElmAsm field autotap", py_name="autotap", optional=True),
        DgsExactOptionalProperty("Tstaroff", "r", "Stored ElmAsm field Tstaroff", py_name="Tstaroff", optional=True),
        DgsExactOptionalProperty("speedsoff", "r", "Stored ElmAsm field speedsoff", py_name="speedsoff", optional=True),
        DgsExactOptionalProperty("usetp", "r", "Stored ElmAsm field usetp", py_name="usetp", optional=True),
        DgsExactOptionalProperty("usp_max", "r", "Stored ElmAsm field usp_max", py_name="usp_max", optional=True),
        DgsExactOptionalProperty("usp_min", "r", "Stored ElmAsm field usp_min", py_name="usp_min", optional=True),
        DgsExactOptionalProperty("ddroop", "r", "Stored ElmAsm field ddroop", py_name="ddroop", optional=True),
        DgsExactOptionalProperty("Kpf", "r", "Stored ElmAsm field Kpf", py_name="Kpf", optional=True),
        DgsExactOptionalProperty("q_min", "r", "Stored ElmAsm field q_min", py_name="q_min", optional=True),
        DgsExactOptionalProperty("q_max", "r", "Stored ElmAsm field q_max", py_name="q_max", optional=True),
        DgsExactOptionalProperty("Pmin_uc", "r", "Stored ElmAsm field Pmin_uc", py_name="Pmin_uc", optional=True),
        DgsExactOptionalProperty("Pmax_uc", "r", "Stored ElmAsm field Pmax_uc", py_name="Pmax_uc", optional=True),
        DgsExactOptionalProperty("pmaxratf", "r", "Stored ElmAsm field pmaxratf", py_name="pmaxratf", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored ElmAsm field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("smoothfac_Q", "r", "Stored ElmAsm field smoothfac_Q", py_name="smoothfac_Q", optional=True),
        DgsExactOptionalProperty("dsecres", "r", "Stored ElmAsm field dsecres", py_name="dsecres", optional=True),
        DgsExactOptionalProperty("Iks", "r", "Stored ElmAsm field Iks", py_name="Iks", optional=True),
        DgsExactOptionalProperty("Kfactor", "r", "Stored ElmAsm field Kfactor", py_name="Kfactor", optional=True),
        DgsExactOptionalProperty("imax", "r", "Stored ElmAsm field imax", py_name="imax", optional=True),
        DgsExactOptionalProperty("uDeadband", "r", "Stored ElmAsm field uDeadband", py_name="uDeadband", optional=True),
        DgsExactOptionalProperty("windspeed", "r", "Stored ElmAsm field windspeed", py_name="windspeed", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored ElmAsm field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmAsm field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmAsm field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmAsm field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmAsm field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmAsm field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmAsm field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmAsm field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("scaleQmin", "r", "Stored ElmAsm field scaleQmin", py_name="scaleQmin", optional=True),
        DgsExactOptionalProperty("scaleQmax", "r", "Stored ElmAsm field scaleQmax", py_name="scaleQmax", optional=True),
        DgsExactOptionalProperty("QtargetRPR", "r", "Stored ElmAsm field QtargetRPR", py_name="QtargetRPR", optional=True),
        DgsExactOptionalProperty("genShiftKey", "r", "Stored ElmAsm field genShiftKey", py_name="genShiftKey", optional=True),
        DgsExactOptionalProperty("PminInv", "r", "Stored ElmAsm field PminInv", py_name="PminInv", optional=True),
        DgsExactOptionalProperty("PmaxInv", "r", "Stored ElmAsm field PmaxInv", py_name="PmaxInv", optional=True),
        DgsExactOptionalProperty("costCurtailment", "r", "Stored ElmAsm field costCurtailment", py_name="costCurtailment", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmAsm field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("fixedCosts", "r", "Stored ElmAsm field fixedCosts", py_name="fixedCosts", optional=True),
        DgsExactOptionalProperty("consumCosts", "r", "Stored ElmAsm field consumCosts", py_name="consumCosts", optional=True),
        DgsExactOptionalProperty("costRedispatchUp", "r", "Stored ElmAsm field costRedispatchUp", py_name="costRedispatchUp", optional=True),
        DgsExactOptionalProperty("costRedispatchDown", "r", "Stored ElmAsm field costRedispatchDown", py_name="costRedispatchDown", optional=True),
        DgsExactOptionalProperty("costRedispatchQ", "r", "Stored ElmAsm field costRedispatchQ", py_name="costRedispatchQ", optional=True),
        DgsExactOptionalProperty("cost_up", "r", "Stored ElmAsm field cost_up", py_name="cost_up", optional=True),
        DgsExactOptionalProperty("costColdStart", "r", "Stored ElmAsm field costColdStart", py_name="costColdStart", optional=True),
        DgsExactOptionalProperty("coldStartTime", "r", "Stored ElmAsm field coldStartTime", py_name="coldStartTime", optional=True),
        DgsExactOptionalProperty("costShutDown", "r", "Stored ElmAsm field costShutDown", py_name="costShutDown", optional=True),
        DgsExactOptionalProperty("limRampUp", "r", "Stored ElmAsm field limRampUp", py_name="limRampUp", optional=True),
        DgsExactOptionalProperty("limRampDown", "r", "Stored ElmAsm field limRampDown", py_name="limRampDown", optional=True),
        DgsExactOptionalProperty("limRampStartUp", "r", "Stored ElmAsm field limRampStartUp", py_name="limRampStartUp", optional=True),
        DgsExactOptionalProperty("limRampShutDown", "r", "Stored ElmAsm field limRampShutDown", py_name="limRampShutDown", optional=True),
        DgsExactOptionalProperty("minUpTime", "r", "Stored ElmAsm field minUpTime", py_name="minUpTime", optional=True),
        DgsExactOptionalProperty("minDownTime", "r", "Stored ElmAsm field minDownTime", py_name="minDownTime", optional=True),
        DgsExactOptionalProperty("targetQ", "r", "Stored ElmAsm field targetQ", py_name="targetQ", optional=True),
        DgsExactOptionalProperty("targetV", "r", "Stored ElmAsm field targetV", py_name="targetV", optional=True),
        DgsExactOptionalProperty("fixedCostsSetpChangeQ", "r", "Stored ElmAsm field fixedCostsSetpChangeQ", py_name="fixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("zeroFixedCostsSetpChangeQ", "r", "Stored ElmAsm field zeroFixedCostsSetpChangeQ", py_name="zeroFixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("costRedispatchV", "r", "Stored ElmAsm field costRedispatchV", py_name="costRedispatchV", optional=True),
        DgsExactOptionalProperty("curativeLimP", "r", "Stored ElmAsm field curativeLimP", py_name="curativeLimP", optional=True),
        DgsExactOptionalProperty("curativeLimQ", "r", "Stored ElmAsm field curativeLimQ", py_name="curativeLimQ", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmAsm field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("penaltyCosts_Q", "r", "Stored ElmAsm field penaltyCosts_Q", py_name="penaltyCosts_Q", optional=True),
        DgsExactOptionalProperty("iWDmax", "r", "Stored ElmAsm field iWDmax", py_name="iWDmax", optional=True),
        DgsExactOptionalProperty("kWD", "r", "Stored ElmAsm field kWD", py_name="kWD", optional=True),
        DgsExactOptionalProperty("rxWD", "r", "Stored ElmAsm field rxWD", py_name="rxWD", optional=True),
        DgsExactOptionalProperty("IkWDmax", "r", "Stored ElmAsm field IkWDmax", py_name="IkWDmax", optional=True),
        DgsExactOptionalProperty("IkWDmin", "r", "Stored ElmAsm field IkWDmin", py_name="IkWDmin", optional=True),
        DgsExactOptionalProperty("r2iec", "r", "Stored ElmAsm field r2iec", py_name="r2iec", optional=True),
        DgsExactOptionalProperty("x2iec", "r", "Stored ElmAsm field x2iec", py_name="x2iec", optional=True),
        DgsExactOptionalProperty("r0iec", "r", "Stored ElmAsm field r0iec", py_name="r0iec", optional=True),
        DgsExactOptionalProperty("x0iec", "r", "Stored ElmAsm field x0iec", py_name="x0iec", optional=True),
        DgsExactOptionalProperty("lambda", "r", "Stored ElmAsm field lambda", py_name="lambda_", optional=True),
        DgsExactOptionalProperty("beta", "r", "Stored ElmAsm field beta", py_name="beta", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmAsm field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmAsm field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmAsm reference root_id", py_name="root_id", optional=True),
        DgsProperty("bus1", "p", "Stored ElmAsm reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus1n", "p", "Stored ElmAsm reference bus1n", py_name="bus1n", optional=True),
        DgsProperty("p_cub", "p", "Stored ElmAsm reference p_cub", py_name="p_cub", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmAsm reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmAsm reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmAsm reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pQlimType", "p", "Stored ElmAsm reference pQlimType", py_name="pQlimType", optional=True),
        DgsProperty("pQPcurve", "p", "Stored ElmAsm reference pQPcurve", py_name="pQPcurve", optional=True),
        DgsProperty("pStorage", "p", "Stored ElmAsm reference pStorage", py_name="pStorage", optional=True),
        DgsProperty("efficiencyCurveGen", "p", "Stored ElmAsm reference efficiencyCurveGen", py_name="efficiencyCurveGen", optional=True),
        DgsProperty("efficiencyCurveConsum", "p", "Stored ElmAsm reference efficiencyCurveConsum", py_name="efficiencyCurveConsum", optional=True),
        DgsProperty("pOpCostCurve", "p", "Stored ElmAsm reference pOpCostCurve", py_name="pOpCostCurve", optional=True),
        DgsProperty("pBMU", "p", "Stored ElmAsm reference pBMU", py_name="pBMU", optional=True),
        DgsProperty("phmc", "p", "Stored ElmAsm reference phmc", py_name="phmc", optional=True),
        DgsProperty("pFlicker", "p", "Stored ElmAsm reference pFlicker", py_name="pFlicker", optional=True),
        DgsProperty("pGRStoch", "p", "Stored ElmAsm reference pGRStoch", py_name="pGRStoch", optional=True),
        DgsProperty("pPowerCrv", "p", "Stored ElmAsm reference pPowerCrv", py_name="pPowerCrv", optional=True),
        DgsProperty("pMeteostat", "p", "Stored ElmAsm reference pMeteostat", py_name="pMeteostat", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ''
        self.OP: str = ''
        self.loc_name: str = ''
        self.fold_id: str = ''
        self.typ_id: str = ''
        self.ngnum: int = 0
        self.i_mot: int = 0
        self.outserv: int = 0
        self.pgini: float = 0.0
        self.qgini: float = 0.0
        self.chr_name: str = ''
        self.idfig: int = 0
        self.bustp: str = ''
        self.cCategory: str = ''
        self.pmode: int = 0
        self.c_pmod: str | None = None
        self.Jme: float | None = None
        self.gratio: float | None = None
        self.mdmex: float | None = None
        self.iAstabint: int | None = None
        self.iconfed: int | None = None
        self.iopt_slip: int | None = None
        self.iUseStart: int | None = None
        self.slipset: float | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.mode_inp: str | None = None
        self.aCategory: str | None = None
        self.aSubCategory: str | None = None
        self.iSchemeStatus: int | None = None
        self.monof: int | None = None
        self.i_rem: int | None = None
        self.i_pset: int | None = None
        self.i_qset: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.ignd: int | None = None
        self.iintgnd: int | None = None
        self.iStartMethod: int | None = None
        self.iTrigg: int | None = None
        self.iWindGen: int | None = None
        self.iv_mode: int | None = None
        self.outServPzero: int | None = None
        self.ictpg: int | None = None
        self.ictqg: int | None = None
        self.iOPFCPmin: int | None = None
        self.iOPFCPmax: int | None = None
        self.iOPFCQmin: int | None = None
        self.iOPFCQmax: int | None = None
        self.isRPR: int | None = None
        self.QtargetBase: int | None = None
        self.iInterPol: int | None = None
        self.polyDegree: int | None = None
        self.isVRE: int | None = None
        self.isCtrlP: int | None = None
        self.isCtrlQ: int | None = None
        self.isLimPmax: int | None = None
        self.isLimPmin: int | None = None
        self.isLimQmax: int | None = None
        self.isLimQmin: int | None = None
        self.isMustRunUC: int | None = None
        self.isCtrlFixedToLdfVal: int | None = None
        self.is4SpinReserve: int | None = None
        self.allowConsumMode: int | None = None
        self.isConsCostOp: int | None = None
        self.discMethCostOp: int | None = None
        self.numBreakpointsCostOp: int | None = None
        self.isConsCostsRedispatch: int | None = None
        self.isConsStartUpCost: int | None = None
        self.isConsShutDownCost: int | None = None
        self.isConstrRamp: int | None = None
        self.isConstrUpDown: int | None = None
        self.isDiscreteCtrlP: int | None = None
        self.isPcurrAllowed: int | None = None
        self.consCostsRedispatchQ: int | None = None
        self.refValueQ: int | None = None
        self.refValueLdfQ: int | None = None
        self.refValueV: int | None = None
        self.ctrlUsageP: int | None = None
        self.ctrlUsageQ: int | None = None
        self.isConsCostOp_Q: int | None = None
        self.iInterPol_Q: int | None = None
        self.polyDegree_Q: int | None = None
        self.discMethCostOp_Q: int | None = None
        self.priority: int | None = None
        self.fixed: int | None = None
        self.dispatch: int | None = None
        self.isCtrlPplacement: int | None = None
        self.icurref: int | None = None
        self.iHmcType: int | None = None
        self.searchBlockTrf: int | None = None
        self.iShcModel: int | None = None
        self.shcDeadband: int | None = None
        self.drawInrush: int | None = None
        self.drawStall: int | None = None
        self.iNoShcContr: int | None = None
        self.mode_pgi: int | None = None
        self.stowind: int | None = None
        self.iopt_windm: int | None = None
        self.pmini: float | None = None
        self.xmtini: float | None = None
        self.mdmlp: float | None = None
        self.tstart: float | None = None
        self.Xe: float | None = None
        self.Re: float | None = None
        self.Tyd: float | None = None
        self.speedyd: float | None = None
        self.xrea: float | None = None
        self.ratedStr: float | None = None
        self.Tbypass: float | None = None
        self.speedbyp: float | None = None
        self.autotap: float | None = None
        self.Tstaroff: float | None = None
        self.speedsoff: float | None = None
        self.usetp: float | None = None
        self.usp_max: float | None = None
        self.usp_min: float | None = None
        self.ddroop: float | None = None
        self.Kpf: float | None = None
        self.q_min: float | None = None
        self.q_max: float | None = None
        self.Pmin_uc: float | None = None
        self.Pmax_uc: float | None = None
        self.pmaxratf: float | None = None
        self.smoothfac: float | None = None
        self.smoothfac_Q: float | None = None
        self.dsecres: float | None = None
        self.Iks: float | None = None
        self.Kfactor: float | None = None
        self.imax: float | None = None
        self.uDeadband: float | None = None
        self.windspeed: float | None = None
        self.availFactor: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.scaleQmin: float | None = None
        self.scaleQmax: float | None = None
        self.QtargetRPR: float | None = None
        self.genShiftKey: float | None = None
        self.PminInv: float | None = None
        self.PmaxInv: float | None = None
        self.costCurtailment: float | None = None
        self.penaltyCosts: float | None = None
        self.fixedCosts: float | None = None
        self.consumCosts: float | None = None
        self.costRedispatchUp: float | None = None
        self.costRedispatchDown: float | None = None
        self.costRedispatchQ: float | None = None
        self.cost_up: float | None = None
        self.costColdStart: float | None = None
        self.coldStartTime: float | None = None
        self.costShutDown: float | None = None
        self.limRampUp: float | None = None
        self.limRampDown: float | None = None
        self.limRampStartUp: float | None = None
        self.limRampShutDown: float | None = None
        self.minUpTime: float | None = None
        self.minDownTime: float | None = None
        self.targetQ: float | None = None
        self.targetV: float | None = None
        self.fixedCostsSetpChangeQ: float | None = None
        self.zeroFixedCostsSetpChangeQ: float | None = None
        self.costRedispatchV: float | None = None
        self.curativeLimP: float | None = None
        self.curativeLimQ: float | None = None
        self.curativeCosts: float | None = None
        self.penaltyCosts_Q: float | None = None
        self.iWDmax: float | None = None
        self.kWD: float | None = None
        self.rxWD: float | None = None
        self.IkWDmax: float | None = None
        self.IkWDmin: float | None = None
        self.r2iec: float | None = None
        self.x2iec: float | None = None
        self.r0iec: float | None = None
        self.x0iec: float | None = None
        self.lambda_: float | None = None
        self.beta: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.bus1n: str | None = None
        self.p_cub: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pQlimType: str | None = None
        self.pQPcurve: str | None = None
        self.pStorage: str | None = None
        self.efficiencyCurveGen: str | None = None
        self.efficiencyCurveConsum: str | None = None
        self.pOpCostCurve: str | None = None
        self.pBMU: str | None = None
        self.phmc: str | None = None
        self.pFlicker: str | None = None
        self.pGRStoch: str | None = None
        self.pPowerCrv: str | None = None
        self.pMeteostat: str | None = None
        self.pfd_vectors: dict[str, list[float | None]] = dict()
        self.pfd_matrices: dict[str, list[list[float | None]]] = dict()
        self.pfd_matrix_columns: dict[str, int] = dict()
        self.pCharYrMW: list[str | None] = list()
        self.pCharYrWS: list[str | None] = list()
        self.raw_pfd_payload: bytes | None = None
        self.desc: str | None = None
        self.cimRdfId: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmAsm":
        """Read an induction machine and its variable-length data.

        :param line: DGS data row.
        :param header_map: Column positions.
        :return: Parsed induction machine.
        """
        obj: ElmAsm = super().parse_line(line, header_map)
        parts: list[str] = split_dgs_line(line)
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        if "mdTradd:SIZEROW" in header_map:
            obj.pfd_matrices["mdTradd"] = parse_dgs_real_matrix(parts, header_map, "mdTradd")
            columns: int = parse_dgs_size(dgs_get(parts, header_map, "mdTradd:SIZECOL"))
            rows: int = parse_dgs_size(dgs_get(parts, header_map, "mdTradd:SIZEROW"))
            if rows <= len(header_map) and columns <= len(header_map) and rows * columns <= len(header_map):
                obj.pfd_matrix_columns["mdTradd"] = columns
            else:
                pass
        else:
            pass
        obj.pCharYrMW = parse_dgs_reference_vector(parts, header_map, "pCharYrMW")
        obj.pCharYrWS = parse_dgs_reference_vector(parts, header_map, "pCharYrWS")
        return obj
