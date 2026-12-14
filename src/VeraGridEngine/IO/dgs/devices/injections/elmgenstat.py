# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_bounded_float_vector, parse_dgs_reference_vector, split_dgs_line



class ElmGenstat(DGSElement):
    pfd_vector_names = ('cpower', 'ccost', 'vecBreakpointsP', 'vecPowerRedispatchUp', 'vecCostRedispatchUp', 'vecPowerRedispatchDown', 'vecCostRedispatchDown', 'vecStartUpTimes', 'vecStartUpCosts', 'vecDiscreteCtrlPvals', 'cpower_Q', 'ccost_Q', 'vecBreakpointsQ')
    __slots__ = (
        "uonthr",
        "Tondelay",
        "uk",
        "Pcu",
        "umin",
        "Tdelay",
        "iDelay",
        "iSimModel",
        "ID",
        "loc_name",
        "fold_id",
        "bus1",
        "outserv",
        "sgn",
        "cosn",
        "ngnum",
        "pgini",
        "load_flow_p_mw", "load_flow_q_mvar",
        "qgini",
        "av_mode",
        "mode_inp",
        "iv_mode",
        "ip_mode",
        "mode_pgi",
        "phiini",
        "aCategory",
        "aSubCategory",
        "nphase",
        "ip_ctrl",
        "iAstabint",
        "cCategory",
        "c_pmod",
        "pQlimType",
        "pQPcurve",
        "pQVcurve",
        "pStorage",
        "scale0",
        "scaleQmin",
        "scaleQmax",
        "ddroop",
        "usp_max",
        "usp_min",
        "usetp",
        "cQ_min",
        "cQ_max",
        "q_min",
        "q_max",
        "phtech",
        "nneutral",
        "r0",
        "x0",
        "r2",
        "x2",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "psutype",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "ctrlStruct",
        "iLV",
        "indivPower",
        "lvpfrecap",
        "iCoincFrom",
        "iNoShcContr",
        "iconfed",
        "searchBlockTrf",
        "iShcModel",
        "shcDeadband",
        "iearthed",
        "pinput",
        "qinput",
        "ictrltp",
        "icurref",
        "islandOper",
        "iUseZsr",
        "iUseNegSeqAngle",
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
        "iestp",
        "iestq",
        "constr",
        "appr_status",
        "iopt_tdr",
        "priority",
        "fixed",
        "dispatch",
        "outServPzero",
        "isCtrlPplacement",
        "stowind",
        "iopt_windm",
        "Skss",
        "Sks",
        "rtox",
        "Kfactor",
        "imax",
        "uDeadband",
        "r2shc",
        "x2shc",
        "tdss",
        "tds",
        "Sk",
        "r1hmc",
        "x1hmc",
        "r2hmc",
        "x2hmc",
        "r0hmc",
        "x0hmc",
        "r1hthev",
        "x1hthev",
        "P1hrm",
        "Q1hrm",
        "u1hrm",
        "Kd",
        "Kq",
        "Td",
        "Tq",
        "R0toR1",
        "X0toX1",
        "Kp_pllu",
        "Ki_pllu",
        "T1_pllu",
        "Kp_plli",
        "Ki_plli",
        "T1_plli",
        "windspeed",
        "smoothfac",
        "smoothfac_Q",
        "dsecres",
        "pmaxratf",
        "Pmax_uc",
        "Pmin_uc",
        "Kpf",
        "ddroopue",
        "Qfu_min",
        "Qfu_max",
        "udeadbup",
        "udeadblow",
        "pf_under",
        "pf_over",
        "p_under",
        "p_over",
        "availFactor",
        "GPSlat",
        "GPSlon",
        "Ikss3PF",
        "Ikss2PF",
        "Ikss1PF",
        "iWDmax",
        "kWD",
        "rxWD",
        "IkPFmax",
        "IkPFmin",
        "IkWDmax",
        "IkWDmin",
        "r2iec",
        "x2iec",
        "r0iec",
        "x0iec",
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
        "installCost",
        "maintenCost",
        "originalValue",
        "scrapValue",
        "lifeSpan",
        "lambda_",
        "beta",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "bus1n",
        "pCoincDef",
        "phmcv",
        "phmc",
        "fcharr1",
        "fcharx1",
        "fcharr2",
        "fcharx2",
        "fcharr0",
        "fcharx0",
        "pFlicker",
        "efficiencyCurveGen",
        "efficiencyCurveConsum",
        "pOpCostCurve",
        "doc_id",
        "pOwner",
        "pOperator",
        "pSubModel",
        "pBMU",
        "pGRStoch",
        "pPowerCrv",
        "pMeteostat",
        "root_id",
        "cimRdfId",
        "desc",
        "sOpComment",
        "pCharYrMW",
        "pCharYrWS",
        "pfd_vectors",
    )
    element_type = 'ElmGenstat'
    properties_list = [
        DgsProperty('uonthr', 'r', 'Minimum voltage switch-on threshold', py_name='uonthr', optional=True),
        DgsProperty('Tondelay', 'r', 'Minimum voltage switch-on delay in seconds', py_name='Tondelay', optional=True),
        DgsProperty('uk', 'r', 'Series reactor short-circuit impedance in percent', py_name='uk', optional=True),
        DgsProperty('Pcu', 'r', 'Series reactor copper losses in kW', py_name='Pcu', optional=True),
        DgsProperty('umin', 'r', 'Minimum operating voltage switch-off threshold', py_name='umin', optional=True),
        DgsProperty('Tdelay', 'r', 'Internal dq-reference delay time constant in seconds', py_name='Tdelay', optional=True),
        DgsProperty('iDelay', 'i', 'Enable internal dq-reference angle delay', py_name='iDelay', optional=True),
        DgsProperty('iSimModel', 'i', 'Native RMS model selector', py_name='iSimModel', optional=True),
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('bus1', 'p', 'Connected Terminal Cubicle', py_name='bus1'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('sgn', 'r', 'Rated Apparent Power in MVA', py_name='sgn'),
        DgsProperty('cosn', 'r', 'Rated Power Factor', py_name='cosn'),
        DgsProperty('ngnum', 'i', 'Number of Parallel Units', py_name='ngnum'),
        DgsProperty('m:P:bus1', 'r', 'Native solved total active power (MW)', py_name='load_flow_p_mw', optional=True),
        DgsProperty('m:Q:bus1', 'r', 'Native solved total reactive power (Mvar)', py_name='load_flow_q_mvar', optional=True),
        DgsProperty('pgini', 'r', 'Active Power Setpoint in MW', py_name='pgini'),
        DgsProperty('qgini', 'r', 'Reactive Power Setpoint in MVAr', py_name='qgini'),
        DgsProperty('av_mode', 'a', 'Active Power Control Mode', py_name='av_mode'),
        DgsProperty('mode_inp', 'a:6', 'Dispatch: Input mode', py_name='mode_inp'),
        DgsProperty('iv_mode', 'i', 'Voltage control mode code', py_name='iv_mode', optional=True),
        DgsProperty('ip_mode', 'i', 'Active power control mode code', py_name='ip_mode', optional=True),
        DgsProperty('mode_pgi', 'i', 'Active power input selector', py_name='mode_pgi', optional=True),
        DgsProperty('phiini', 'r', 'Initial power factor angle', py_name='phiini', optional=True),
        DgsProperty('aCategory', 'a:40', 'Source category code', py_name='aCategory', optional=True),
        DgsProperty('aSubCategory', 'a:40', 'Source subcategory code', py_name='aSubCategory', optional=True),
        DgsProperty('nphase', 'i', 'Number of phases', py_name='nphase', optional=True),
        DgsProperty('ip_ctrl', 'i', 'Reference Machine Flag', py_name='ip_ctrl'),
        DgsProperty('iAstabint', 'i', 'A-stable integration algorithm', py_name='iAstabint', optional=True),
        DgsProperty('cCategory', 'a:40', 'plant types', py_name='cCategory'),
        DgsProperty('c_pmod', 'a:40', 'plant model', py_name='c_pmod'),
        DgsProperty('pQlimType', 'p', 'Capability curve in IntQlim', py_name='pQlimType'),
        DgsProperty('pQPcurve', 'p', 'Reactive power versus active power curve', py_name='pQPcurve', optional=True),
        DgsProperty('pQVcurve', 'p', 'Reactive power versus voltage curve', py_name='pQVcurve', optional=True),
        DgsProperty('pStorage', 'p', 'Storage object', py_name='pStorage', optional=True),
        DgsProperty('scale0', 'r', 'DGS field scale0 (r)', py_name='scale0'),
        DgsProperty('scaleQmin', 'r', 'Scaling of the lower reactive limit in percent', py_name='scaleQmin',
                    optional=True),
        DgsProperty('scaleQmax', 'r', 'Scaling of the upper reactive limit in percent', py_name='scaleQmax',
                    optional=True),
        DgsProperty('ddroop', 'r', 'Voltage droop value [%]', py_name='ddroop'),
        DgsProperty('usp_max', 'r', 'Maximum voltage setpoint [pu]', py_name='usp_max'),
        DgsProperty('usp_min', 'r', 'Minimum voltage setpoint [pu]', py_name='usp_min'),
        DgsProperty('usetp', 'r', 'Specified voltage setpoint [pu]', py_name='usetp'),
        DgsProperty('cQ_min', 'r', 'Minimum reactive power to inject/absorb [MVAr]', py_name='cQ_min'),
        DgsProperty('cQ_max', 'r', 'Maximum reactive power to inject/absorb [MVAr]', py_name='cQ_max'),
        DgsProperty('q_min', 'r', 'Declared lower reactive power limit', py_name='q_min', optional=True),
        DgsProperty('q_max', 'r', 'Declared upper reactive power limit', py_name='q_max', optional=True),
        DgsProperty('phtech', 'i', 'Generator phase technology', py_name='phtech', optional=True),
        DgsProperty('nneutral', 'i', 'Neutral conductor connection', py_name='nneutral', optional=True),
        DgsProperty('r0', 'r', 'Zero-sequence resistance on machine base [pu]', py_name='r0', optional=True),
        DgsProperty('x0', 'r', 'Zero-sequence reactance on machine base [pu]', py_name='x0', optional=True),
        DgsProperty('r2', 'r', 'Load-flow negative-sequence resistance on machine base [pu]', py_name='r2', optional=True),
        DgsProperty('x2', 'r', 'Load-flow negative-sequence reactance on machine base [pu]', py_name='x2', optional=True),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored static generator field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored static generator field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored static generator field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored static generator field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("psutype", "a:8", "Stored static generator field psutype", py_name="psutype", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored static generator field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored static generator field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored static generator field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored static generator field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("ctrlStruct", "i", "Stored static generator field ctrlStruct", py_name="ctrlStruct", optional=True),
        DgsExactOptionalProperty("iLV", "i", "Stored static generator field iLV", py_name="iLV", optional=True),
        DgsExactOptionalProperty("indivPower", "i", "Stored static generator field indivPower", py_name="indivPower", optional=True),
        DgsExactOptionalProperty("lvpfrecap", "i", "Stored static generator field lvpfrecap", py_name="lvpfrecap", optional=True),
        DgsExactOptionalProperty("iCoincFrom", "i", "Stored static generator field iCoincFrom", py_name="iCoincFrom", optional=True),
        DgsExactOptionalProperty("iNoShcContr", "i", "Stored static generator field iNoShcContr", py_name="iNoShcContr", optional=True),
        DgsExactOptionalProperty("iconfed", "i", "Stored static generator field iconfed", py_name="iconfed", optional=True),
        DgsExactOptionalProperty("searchBlockTrf", "i", "Stored static generator field searchBlockTrf", py_name="searchBlockTrf", optional=True),
        DgsExactOptionalProperty("iShcModel", "i", "Stored static generator field iShcModel", py_name="iShcModel", optional=True),
        DgsExactOptionalProperty("shcDeadband", "i", "Stored static generator field shcDeadband", py_name="shcDeadband", optional=True),
        DgsExactOptionalProperty("iearthed", "i", "Stored static generator field iearthed", py_name="iearthed", optional=True),
        DgsExactOptionalProperty("pinput", "i", "Stored static generator field pinput", py_name="pinput", optional=True),
        DgsExactOptionalProperty("qinput", "i", "Stored static generator field qinput", py_name="qinput", optional=True),
        DgsExactOptionalProperty("ictrltp", "i", "Stored static generator field ictrltp", py_name="ictrltp", optional=True),
        DgsExactOptionalProperty("icurref", "i", "Stored static generator field icurref", py_name="icurref", optional=True),
        DgsExactOptionalProperty("islandOper", "i", "Stored static generator field islandOper", py_name="islandOper", optional=True),
        DgsExactOptionalProperty("iUseZsr", "i", "Stored static generator field iUseZsr", py_name="iUseZsr", optional=True),
        DgsExactOptionalProperty("iUseNegSeqAngle", "i", "Stored static generator field iUseNegSeqAngle", py_name="iUseNegSeqAngle", optional=True),
        DgsExactOptionalProperty("ictpg", "i", "Stored static generator field ictpg", py_name="ictpg", optional=True),
        DgsExactOptionalProperty("ictqg", "i", "Stored static generator field ictqg", py_name="ictqg", optional=True),
        DgsExactOptionalProperty("iOPFCPmin", "i", "Stored static generator field iOPFCPmin", py_name="iOPFCPmin", optional=True),
        DgsExactOptionalProperty("iOPFCPmax", "i", "Stored static generator field iOPFCPmax", py_name="iOPFCPmax", optional=True),
        DgsExactOptionalProperty("iOPFCQmin", "i", "Stored static generator field iOPFCQmin", py_name="iOPFCQmin", optional=True),
        DgsExactOptionalProperty("iOPFCQmax", "i", "Stored static generator field iOPFCQmax", py_name="iOPFCQmax", optional=True),
        DgsExactOptionalProperty("isRPR", "i", "Stored static generator field isRPR", py_name="isRPR", optional=True),
        DgsExactOptionalProperty("QtargetBase", "i", "Stored static generator field QtargetBase", py_name="QtargetBase", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored static generator field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("polyDegree", "i", "Stored static generator field polyDegree", py_name="polyDegree", optional=True),
        DgsExactOptionalProperty("isVRE", "i", "Stored static generator field isVRE", py_name="isVRE", optional=True),
        DgsExactOptionalProperty("isCtrlP", "i", "Stored static generator field isCtrlP", py_name="isCtrlP", optional=True),
        DgsExactOptionalProperty("isCtrlQ", "i", "Stored static generator field isCtrlQ", py_name="isCtrlQ", optional=True),
        DgsExactOptionalProperty("isLimPmax", "i", "Stored static generator field isLimPmax", py_name="isLimPmax", optional=True),
        DgsExactOptionalProperty("isLimPmin", "i", "Stored static generator field isLimPmin", py_name="isLimPmin", optional=True),
        DgsExactOptionalProperty("isLimQmax", "i", "Stored static generator field isLimQmax", py_name="isLimQmax", optional=True),
        DgsExactOptionalProperty("isLimQmin", "i", "Stored static generator field isLimQmin", py_name="isLimQmin", optional=True),
        DgsExactOptionalProperty("isMustRunUC", "i", "Stored static generator field isMustRunUC", py_name="isMustRunUC", optional=True),
        DgsExactOptionalProperty("isCtrlFixedToLdfVal", "i", "Stored static generator field isCtrlFixedToLdfVal", py_name="isCtrlFixedToLdfVal", optional=True),
        DgsExactOptionalProperty("is4SpinReserve", "i", "Stored static generator field is4SpinReserve", py_name="is4SpinReserve", optional=True),
        DgsExactOptionalProperty("allowConsumMode", "i", "Stored static generator field allowConsumMode", py_name="allowConsumMode", optional=True),
        DgsExactOptionalProperty("isConsCostOp", "i", "Stored static generator field isConsCostOp", py_name="isConsCostOp", optional=True),
        DgsExactOptionalProperty("discMethCostOp", "i", "Stored static generator field discMethCostOp", py_name="discMethCostOp", optional=True),
        DgsExactOptionalProperty("numBreakpointsCostOp", "i", "Stored static generator field numBreakpointsCostOp", py_name="numBreakpointsCostOp", optional=True),
        DgsExactOptionalProperty("isConsCostsRedispatch", "i", "Stored static generator field isConsCostsRedispatch", py_name="isConsCostsRedispatch", optional=True),
        DgsExactOptionalProperty("isConsStartUpCost", "i", "Stored static generator field isConsStartUpCost", py_name="isConsStartUpCost", optional=True),
        DgsExactOptionalProperty("isConsShutDownCost", "i", "Stored static generator field isConsShutDownCost", py_name="isConsShutDownCost", optional=True),
        DgsExactOptionalProperty("isConstrRamp", "i", "Stored static generator field isConstrRamp", py_name="isConstrRamp", optional=True),
        DgsExactOptionalProperty("isConstrUpDown", "i", "Stored static generator field isConstrUpDown", py_name="isConstrUpDown", optional=True),
        DgsExactOptionalProperty("isDiscreteCtrlP", "i", "Stored static generator field isDiscreteCtrlP", py_name="isDiscreteCtrlP", optional=True),
        DgsExactOptionalProperty("isPcurrAllowed", "i", "Stored static generator field isPcurrAllowed", py_name="isPcurrAllowed", optional=True),
        DgsExactOptionalProperty("consCostsRedispatchQ", "i", "Stored static generator field consCostsRedispatchQ", py_name="consCostsRedispatchQ", optional=True),
        DgsExactOptionalProperty("refValueQ", "i", "Stored static generator field refValueQ", py_name="refValueQ", optional=True),
        DgsExactOptionalProperty("refValueLdfQ", "i", "Stored static generator field refValueLdfQ", py_name="refValueLdfQ", optional=True),
        DgsExactOptionalProperty("refValueV", "i", "Stored static generator field refValueV", py_name="refValueV", optional=True),
        DgsExactOptionalProperty("ctrlUsageP", "i", "Stored static generator field ctrlUsageP", py_name="ctrlUsageP", optional=True),
        DgsExactOptionalProperty("ctrlUsageQ", "i", "Stored static generator field ctrlUsageQ", py_name="ctrlUsageQ", optional=True),
        DgsExactOptionalProperty("isConsCostOp_Q", "i", "Stored static generator field isConsCostOp_Q", py_name="isConsCostOp_Q", optional=True),
        DgsExactOptionalProperty("iInterPol_Q", "i", "Stored static generator field iInterPol_Q", py_name="iInterPol_Q", optional=True),
        DgsExactOptionalProperty("polyDegree_Q", "i", "Stored static generator field polyDegree_Q", py_name="polyDegree_Q", optional=True),
        DgsExactOptionalProperty("discMethCostOp_Q", "i", "Stored static generator field discMethCostOp_Q", py_name="discMethCostOp_Q", optional=True),
        DgsExactOptionalProperty("iestp", "i", "Stored static generator field iestp", py_name="iestp", optional=True),
        DgsExactOptionalProperty("iestq", "i", "Stored static generator field iestq", py_name="iestq", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored static generator field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored static generator field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iopt_tdr", "i", "Stored static generator field iopt_tdr", py_name="iopt_tdr", optional=True),
        DgsExactOptionalProperty("priority", "i", "Stored static generator field priority", py_name="priority", optional=True),
        DgsExactOptionalProperty("fixed", "i", "Stored static generator field fixed", py_name="fixed", optional=True),
        DgsExactOptionalProperty("dispatch", "i", "Stored static generator field dispatch", py_name="dispatch", optional=True),
        DgsExactOptionalProperty("outServPzero", "i", "Stored static generator field outServPzero", py_name="outServPzero", optional=True),
        DgsExactOptionalProperty("isCtrlPplacement", "i", "Stored static generator field isCtrlPplacement", py_name="isCtrlPplacement", optional=True),
        DgsExactOptionalProperty("stowind", "i", "Stored static generator field stowind", py_name="stowind", optional=True),
        DgsExactOptionalProperty("iopt_windm", "i", "Stored static generator field iopt_windm", py_name="iopt_windm", optional=True),
        DgsExactOptionalProperty("Skss", "r", "Stored static generator field Skss", py_name="Skss", optional=True),
        DgsExactOptionalProperty("Sks", "r", "Stored static generator field Sks", py_name="Sks", optional=True),
        DgsExactOptionalProperty("rtox", "r", "Stored static generator field rtox", py_name="rtox", optional=True),
        DgsExactOptionalProperty("Kfactor", "r", "Stored static generator field Kfactor", py_name="Kfactor", optional=True),
        DgsExactOptionalProperty("imax", "r", "Stored static generator field imax", py_name="imax", optional=True),
        DgsExactOptionalProperty("uDeadband", "r", "Stored static generator field uDeadband", py_name="uDeadband", optional=True),
        DgsExactOptionalProperty("r2shc", "r", "Stored static generator field r2shc", py_name="r2shc", optional=True),
        DgsExactOptionalProperty("x2shc", "r", "Stored static generator field x2shc", py_name="x2shc", optional=True),
        DgsExactOptionalProperty("tdss", "r", "Stored static generator field tdss", py_name="tdss", optional=True),
        DgsExactOptionalProperty("tds", "r", "Stored static generator field tds", py_name="tds", optional=True),
        DgsExactOptionalProperty("Sk", "r", "Stored static generator field Sk", py_name="Sk", optional=True),
        DgsExactOptionalProperty("r1hmc", "r", "Stored static generator field r1hmc", py_name="r1hmc", optional=True),
        DgsExactOptionalProperty("x1hmc", "r", "Stored static generator field x1hmc", py_name="x1hmc", optional=True),
        DgsExactOptionalProperty("r2hmc", "r", "Stored static generator field r2hmc", py_name="r2hmc", optional=True),
        DgsExactOptionalProperty("x2hmc", "r", "Stored static generator field x2hmc", py_name="x2hmc", optional=True),
        DgsExactOptionalProperty("r0hmc", "r", "Stored static generator field r0hmc", py_name="r0hmc", optional=True),
        DgsExactOptionalProperty("x0hmc", "r", "Stored static generator field x0hmc", py_name="x0hmc", optional=True),
        DgsExactOptionalProperty("r1hthev", "r", "Stored static generator field r1hthev", py_name="r1hthev", optional=True),
        DgsExactOptionalProperty("x1hthev", "r", "Stored static generator field x1hthev", py_name="x1hthev", optional=True),
        DgsExactOptionalProperty("P1hrm", "r", "Stored static generator field P1hrm", py_name="P1hrm", optional=True),
        DgsExactOptionalProperty("Q1hrm", "r", "Stored static generator field Q1hrm", py_name="Q1hrm", optional=True),
        DgsExactOptionalProperty("u1hrm", "r", "Stored static generator field u1hrm", py_name="u1hrm", optional=True),
        DgsExactOptionalProperty("Kd", "r", "Stored static generator field Kd", py_name="Kd", optional=True),
        DgsExactOptionalProperty("Kq", "r", "Stored static generator field Kq", py_name="Kq", optional=True),
        DgsExactOptionalProperty("Td", "r", "Stored static generator field Td", py_name="Td", optional=True),
        DgsExactOptionalProperty("Tq", "r", "Stored static generator field Tq", py_name="Tq", optional=True),
        DgsExactOptionalProperty("R0toR1", "r", "Stored static generator field R0toR1", py_name="R0toR1", optional=True),
        DgsExactOptionalProperty("X0toX1", "r", "Stored static generator field X0toX1", py_name="X0toX1", optional=True),
        DgsExactOptionalProperty("Kp_pllu", "r", "Stored static generator field Kp_pllu", py_name="Kp_pllu", optional=True),
        DgsExactOptionalProperty("Ki_pllu", "r", "Stored static generator field Ki_pllu", py_name="Ki_pllu", optional=True),
        DgsExactOptionalProperty("T1_pllu", "r", "Stored static generator field T1_pllu", py_name="T1_pllu", optional=True),
        DgsExactOptionalProperty("Kp_plli", "r", "Stored static generator field Kp_plli", py_name="Kp_plli", optional=True),
        DgsExactOptionalProperty("Ki_plli", "r", "Stored static generator field Ki_plli", py_name="Ki_plli", optional=True),
        DgsExactOptionalProperty("T1_plli", "r", "Stored static generator field T1_plli", py_name="T1_plli", optional=True),
        DgsExactOptionalProperty("windspeed", "r", "Stored static generator field windspeed", py_name="windspeed", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored static generator field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("smoothfac_Q", "r", "Stored static generator field smoothfac_Q", py_name="smoothfac_Q", optional=True),
        DgsExactOptionalProperty("dsecres", "r", "Stored static generator field dsecres", py_name="dsecres", optional=True),
        DgsExactOptionalProperty("pmaxratf", "r", "Stored static generator field pmaxratf", py_name="pmaxratf", optional=True),
        DgsExactOptionalProperty("Pmax_uc", "r", "Stored static generator field Pmax_uc", py_name="Pmax_uc", optional=True),
        DgsExactOptionalProperty("Pmin_uc", "r", "Stored static generator field Pmin_uc", py_name="Pmin_uc", optional=True),
        DgsExactOptionalProperty("Kpf", "r", "Stored static generator field Kpf", py_name="Kpf", optional=True),
        DgsExactOptionalProperty("ddroopue", "r", "Stored static generator field ddroopue", py_name="ddroopue", optional=True),
        DgsExactOptionalProperty("Qfu_min", "r", "Stored static generator field Qfu_min", py_name="Qfu_min", optional=True),
        DgsExactOptionalProperty("Qfu_max", "r", "Stored static generator field Qfu_max", py_name="Qfu_max", optional=True),
        DgsExactOptionalProperty("udeadbup", "r", "Stored static generator field udeadbup", py_name="udeadbup", optional=True),
        DgsExactOptionalProperty("udeadblow", "r", "Stored static generator field udeadblow", py_name="udeadblow", optional=True),
        DgsExactOptionalProperty("pf_under", "r", "Stored static generator field pf_under", py_name="pf_under", optional=True),
        DgsExactOptionalProperty("pf_over", "r", "Stored static generator field pf_over", py_name="pf_over", optional=True),
        DgsExactOptionalProperty("p_under", "r", "Stored static generator field p_under", py_name="p_under", optional=True),
        DgsExactOptionalProperty("p_over", "r", "Stored static generator field p_over", py_name="p_over", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored static generator field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored static generator field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored static generator field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("Ikss3PF", "r", "Stored static generator field Ikss3PF", py_name="Ikss3PF", optional=True),
        DgsExactOptionalProperty("Ikss2PF", "r", "Stored static generator field Ikss2PF", py_name="Ikss2PF", optional=True),
        DgsExactOptionalProperty("Ikss1PF", "r", "Stored static generator field Ikss1PF", py_name="Ikss1PF", optional=True),
        DgsExactOptionalProperty("iWDmax", "r", "Stored static generator field iWDmax", py_name="iWDmax", optional=True),
        DgsExactOptionalProperty("kWD", "r", "Stored static generator field kWD", py_name="kWD", optional=True),
        DgsExactOptionalProperty("rxWD", "r", "Stored static generator field rxWD", py_name="rxWD", optional=True),
        DgsExactOptionalProperty("IkPFmax", "r", "Stored static generator field IkPFmax", py_name="IkPFmax", optional=True),
        DgsExactOptionalProperty("IkPFmin", "r", "Stored static generator field IkPFmin", py_name="IkPFmin", optional=True),
        DgsExactOptionalProperty("IkWDmax", "r", "Stored static generator field IkWDmax", py_name="IkWDmax", optional=True),
        DgsExactOptionalProperty("IkWDmin", "r", "Stored static generator field IkWDmin", py_name="IkWDmin", optional=True),
        DgsExactOptionalProperty("r2iec", "r", "Stored static generator field r2iec", py_name="r2iec", optional=True),
        DgsExactOptionalProperty("x2iec", "r", "Stored static generator field x2iec", py_name="x2iec", optional=True),
        DgsExactOptionalProperty("r0iec", "r", "Stored static generator field r0iec", py_name="r0iec", optional=True),
        DgsExactOptionalProperty("x0iec", "r", "Stored static generator field x0iec", py_name="x0iec", optional=True),
        DgsExactOptionalProperty("QtargetRPR", "r", "Stored static generator field QtargetRPR", py_name="QtargetRPR", optional=True),
        DgsExactOptionalProperty("genShiftKey", "r", "Stored static generator field genShiftKey", py_name="genShiftKey", optional=True),
        DgsExactOptionalProperty("PminInv", "r", "Stored static generator field PminInv", py_name="PminInv", optional=True),
        DgsExactOptionalProperty("PmaxInv", "r", "Stored static generator field PmaxInv", py_name="PmaxInv", optional=True),
        DgsExactOptionalProperty("costCurtailment", "r", "Stored static generator field costCurtailment", py_name="costCurtailment", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored static generator field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("fixedCosts", "r", "Stored static generator field fixedCosts", py_name="fixedCosts", optional=True),
        DgsExactOptionalProperty("consumCosts", "r", "Stored static generator field consumCosts", py_name="consumCosts", optional=True),
        DgsExactOptionalProperty("costRedispatchUp", "r", "Stored static generator field costRedispatchUp", py_name="costRedispatchUp", optional=True),
        DgsExactOptionalProperty("costRedispatchDown", "r", "Stored static generator field costRedispatchDown", py_name="costRedispatchDown", optional=True),
        DgsExactOptionalProperty("costRedispatchQ", "r", "Stored static generator field costRedispatchQ", py_name="costRedispatchQ", optional=True),
        DgsExactOptionalProperty("cost_up", "r", "Stored static generator field cost_up", py_name="cost_up", optional=True),
        DgsExactOptionalProperty("costColdStart", "r", "Stored static generator field costColdStart", py_name="costColdStart", optional=True),
        DgsExactOptionalProperty("coldStartTime", "r", "Stored static generator field coldStartTime", py_name="coldStartTime", optional=True),
        DgsExactOptionalProperty("costShutDown", "r", "Stored static generator field costShutDown", py_name="costShutDown", optional=True),
        DgsExactOptionalProperty("limRampUp", "r", "Stored static generator field limRampUp", py_name="limRampUp", optional=True),
        DgsExactOptionalProperty("limRampDown", "r", "Stored static generator field limRampDown", py_name="limRampDown", optional=True),
        DgsExactOptionalProperty("limRampStartUp", "r", "Stored static generator field limRampStartUp", py_name="limRampStartUp", optional=True),
        DgsExactOptionalProperty("limRampShutDown", "r", "Stored static generator field limRampShutDown", py_name="limRampShutDown", optional=True),
        DgsExactOptionalProperty("minUpTime", "r", "Stored static generator field minUpTime", py_name="minUpTime", optional=True),
        DgsExactOptionalProperty("minDownTime", "r", "Stored static generator field minDownTime", py_name="minDownTime", optional=True),
        DgsExactOptionalProperty("targetQ", "r", "Stored static generator field targetQ", py_name="targetQ", optional=True),
        DgsExactOptionalProperty("targetV", "r", "Stored static generator field targetV", py_name="targetV", optional=True),
        DgsExactOptionalProperty("fixedCostsSetpChangeQ", "r", "Stored static generator field fixedCostsSetpChangeQ", py_name="fixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("zeroFixedCostsSetpChangeQ", "r", "Stored static generator field zeroFixedCostsSetpChangeQ", py_name="zeroFixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("costRedispatchV", "r", "Stored static generator field costRedispatchV", py_name="costRedispatchV", optional=True),
        DgsExactOptionalProperty("curativeLimP", "r", "Stored static generator field curativeLimP", py_name="curativeLimP", optional=True),
        DgsExactOptionalProperty("curativeLimQ", "r", "Stored static generator field curativeLimQ", py_name="curativeLimQ", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored static generator field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("penaltyCosts_Q", "r", "Stored static generator field penaltyCosts_Q", py_name="penaltyCosts_Q", optional=True),
        DgsExactOptionalProperty("installCost", "r", "Stored static generator field installCost", py_name="installCost", optional=True),
        DgsExactOptionalProperty("maintenCost", "r", "Stored static generator field maintenCost", py_name="maintenCost", optional=True),
        DgsExactOptionalProperty("originalValue", "r", "Stored static generator field originalValue", py_name="originalValue", optional=True),
        DgsExactOptionalProperty("scrapValue", "r", "Stored static generator field scrapValue", py_name="scrapValue", optional=True),
        DgsExactOptionalProperty("lifeSpan", "r", "Stored static generator field lifeSpan", py_name="lifeSpan", optional=True),
        DgsExactOptionalProperty("lambda", "r", "Stored static generator field lambda", py_name="lambda_", optional=True),
        DgsExactOptionalProperty("beta", "r", "Stored static generator field beta", py_name="beta", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored static generator field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored static generator field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored static generator field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored static generator field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored static generator field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored static generator field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored static generator field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("bus1n", "p", "Stored ElmGenstat reference bus1n", py_name="bus1n", optional=True),
        DgsProperty("pCoincDef", "p", "Stored ElmGenstat reference pCoincDef", py_name="pCoincDef", optional=True),
        DgsProperty("phmcv", "p", "Stored ElmGenstat reference phmcv", py_name="phmcv", optional=True),
        DgsProperty("phmc", "p", "Stored ElmGenstat reference phmc", py_name="phmc", optional=True),
        DgsProperty("fcharr1", "p", "Stored ElmGenstat reference fcharr1", py_name="fcharr1", optional=True),
        DgsProperty("fcharx1", "p", "Stored ElmGenstat reference fcharx1", py_name="fcharx1", optional=True),
        DgsProperty("fcharr2", "p", "Stored ElmGenstat reference fcharr2", py_name="fcharr2", optional=True),
        DgsProperty("fcharx2", "p", "Stored ElmGenstat reference fcharx2", py_name="fcharx2", optional=True),
        DgsProperty("fcharr0", "p", "Stored ElmGenstat reference fcharr0", py_name="fcharr0", optional=True),
        DgsProperty("fcharx0", "p", "Stored ElmGenstat reference fcharx0", py_name="fcharx0", optional=True),
        DgsProperty("pFlicker", "p", "Stored ElmGenstat reference pFlicker", py_name="pFlicker", optional=True),
        DgsProperty("efficiencyCurveGen", "p", "Stored ElmGenstat reference efficiencyCurveGen", py_name="efficiencyCurveGen", optional=True),
        DgsProperty("efficiencyCurveConsum", "p", "Stored ElmGenstat reference efficiencyCurveConsum", py_name="efficiencyCurveConsum", optional=True),
        DgsProperty("pOpCostCurve", "p", "Stored ElmGenstat reference pOpCostCurve", py_name="pOpCostCurve", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmGenstat reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmGenstat reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmGenstat reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pSubModel", "p", "Stored ElmGenstat reference pSubModel", py_name="pSubModel", optional=True),
        DgsProperty("pBMU", "p", "Stored ElmGenstat reference pBMU", py_name="pBMU", optional=True),
        DgsProperty("pGRStoch", "p", "Stored ElmGenstat reference pGRStoch", py_name="pGRStoch", optional=True),
        DgsProperty("pPowerCrv", "p", "Stored ElmGenstat reference pPowerCrv", py_name="pPowerCrv", optional=True),
        DgsProperty("pMeteostat", "p", "Stored ElmGenstat reference pMeteostat", py_name="pMeteostat", optional=True),
        DgsProperty("root_id", "p", "Stored ElmGenstat reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmGenstat cimRdfId", py_name="cimRdfId", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmGenstat desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sOpComment", "a:2048", "Stored ElmGenstat sOpComment", py_name="sOpComment", optional=True),
    ]

    def __init__(self) -> None:
        self.uonthr: float | None = None
        self.Tondelay: float | None = None
        self.uk: float | None = None
        self.Pcu: float | None = None
        self.umin: float | None = None
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.bus1: str = ""
        self.outserv: int = 0
        self.sgn: float = 0.0
        self.cosn: float = 0.0
        self.ngnum: int = 0
        self.pgini: float = 0.0
        self.load_flow_p_mw: float | None = None
        self.load_flow_q_mvar: float | None = None
        self.qgini: float = 0.0
        self.av_mode: str = ""
        self.mode_inp: str = ""
        self.iv_mode: int | None = None
        self.ip_mode: int | None = None
        self.mode_pgi: int | None = None
        self.phiini: float | None = None
        self.aCategory: str | None = None
        self.aSubCategory: str | None = None
        self.nphase: int | None = None
        self.ip_ctrl: int = 0
        self.iAstabint: int | None = None
        self.cCategory: str = ""
        self.c_pmod: str = ""
        self.pQlimType: str | None = None
        self.pQPcurve: str | None = None
        self.pQVcurve: str | None = None
        self.pStorage: str | None = None
        self.scale0: float = 1.0
        self.scaleQmin: float | None = None
        self.scaleQmax: float | None = None
        self.iSimModel: int = 0
        self.iDelay: int = 0
        self.Tdelay: float = 0.0
        self.ddroop: float = 0.0
        self.usp_max: float = 0.0
        self.usp_min: float = 0.0
        self.usetp: float = 0.0
        self.cQ_min: float = 0.0
        self.cQ_max: float = 0.0
        self.q_min: float | None = None
        self.q_max: float | None = None
        self.phtech: int | None = None
        self.nneutral: int | None = None
        self.r0: float | None = None
        self.x0: float | None = None
        self.r2: float | None = None
        self.x2: float | None = None
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.psutype: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.ctrlStruct: int | None = None
        self.iLV: int | None = None
        self.indivPower: int | None = None
        self.lvpfrecap: int | None = None
        self.iCoincFrom: int | None = None
        self.iNoShcContr: int | None = None
        self.iconfed: int | None = None
        self.searchBlockTrf: int | None = None
        self.iShcModel: int | None = None
        self.shcDeadband: int | None = None
        self.iearthed: int | None = None
        self.pinput: int | None = None
        self.qinput: int | None = None
        self.ictrltp: int | None = None
        self.icurref: int | None = None
        self.islandOper: int | None = None
        self.iUseZsr: int | None = None
        self.iUseNegSeqAngle: int | None = None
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
        self.iestp: int | None = None
        self.iestq: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iopt_tdr: int | None = None
        self.priority: int | None = None
        self.fixed: int | None = None
        self.dispatch: int | None = None
        self.outServPzero: int | None = None
        self.isCtrlPplacement: int | None = None
        self.stowind: int | None = None
        self.iopt_windm: int | None = None
        self.Skss: float | None = None
        self.Sks: float | None = None
        self.rtox: float | None = None
        self.Kfactor: float | None = None
        self.imax: float | None = None
        self.uDeadband: float | None = None
        self.r2shc: float | None = None
        self.x2shc: float | None = None
        self.tdss: float | None = None
        self.tds: float | None = None
        self.Sk: float | None = None
        self.r1hmc: float | None = None
        self.x1hmc: float | None = None
        self.r2hmc: float | None = None
        self.x2hmc: float | None = None
        self.r0hmc: float | None = None
        self.x0hmc: float | None = None
        self.r1hthev: float | None = None
        self.x1hthev: float | None = None
        self.P1hrm: float | None = None
        self.Q1hrm: float | None = None
        self.u1hrm: float | None = None
        self.Kd: float | None = None
        self.Kq: float | None = None
        self.Td: float | None = None
        self.Tq: float | None = None
        self.R0toR1: float | None = None
        self.X0toX1: float | None = None
        self.Kp_pllu: float | None = None
        self.Ki_pllu: float | None = None
        self.T1_pllu: float | None = None
        self.Kp_plli: float | None = None
        self.Ki_plli: float | None = None
        self.T1_plli: float | None = None
        self.windspeed: float | None = None
        self.smoothfac: float | None = None
        self.smoothfac_Q: float | None = None
        self.dsecres: float | None = None
        self.pmaxratf: float | None = None
        self.Pmax_uc: float | None = None
        self.Pmin_uc: float | None = None
        self.Kpf: float | None = None
        self.ddroopue: float | None = None
        self.Qfu_min: float | None = None
        self.Qfu_max: float | None = None
        self.udeadbup: float | None = None
        self.udeadblow: float | None = None
        self.pf_under: float | None = None
        self.pf_over: float | None = None
        self.p_under: float | None = None
        self.p_over: float | None = None
        self.availFactor: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.Ikss3PF: float | None = None
        self.Ikss2PF: float | None = None
        self.Ikss1PF: float | None = None
        self.iWDmax: float | None = None
        self.kWD: float | None = None
        self.rxWD: float | None = None
        self.IkPFmax: float | None = None
        self.IkPFmin: float | None = None
        self.IkWDmax: float | None = None
        self.IkWDmin: float | None = None
        self.r2iec: float | None = None
        self.x2iec: float | None = None
        self.r0iec: float | None = None
        self.x0iec: float | None = None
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
        self.installCost: float | None = None
        self.maintenCost: float | None = None
        self.originalValue: float | None = None
        self.scrapValue: float | None = None
        self.lifeSpan: float | None = None
        self.lambda_: float | None = None
        self.beta: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.bus1n: str | None = None
        self.pCoincDef: str | None = None
        self.phmcv: str | None = None
        self.phmc: str | None = None
        self.fcharr1: str | None = None
        self.fcharx1: str | None = None
        self.fcharr2: str | None = None
        self.fcharx2: str | None = None
        self.fcharr0: str | None = None
        self.fcharx0: str | None = None
        self.pFlicker: str | None = None
        self.efficiencyCurveGen: str | None = None
        self.efficiencyCurveConsum: str | None = None
        self.pOpCostCurve: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pSubModel: str | None = None
        self.pBMU: str | None = None
        self.pGRStoch: str | None = None
        self.pPowerCrv: str | None = None
        self.pMeteostat: str | None = None
        self.root_id: str | None = None
        self.cimRdfId: str | None = None
        self.desc: str | None = None
        self.sOpComment: str | None = None
        self.pCharYrMW: list[str | None] = list()
        self.pCharYrWS: list[str | None] = list()
        self.pfd_vectors: dict[str, list[float]] = dict()


    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmGenstat":
        """Read generator curves and annual characteristic references.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed static generator.
        """
        obj: ElmGenstat = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        obj.pCharYrMW = parse_dgs_reference_vector(parts, header_map, "pCharYrMW")
        obj.pCharYrWS = parse_dgs_reference_vector(parts, header_map, "pCharYrWS")
        return obj
