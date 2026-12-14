# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmXnet(DGSElement):
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "outserv",
        "snss",
        "rntxn",
        "z2tz1",
        "snssmin",
        "rntxnmin",
        "z2tz1min",
        "chr_name",
        "bustp",
        "pgini",
        "qgini",
        "phiini",
        "usetp",
        "cgnd",
        "iintgnd",
        "ikssmin",
        "r0tx0",
        "r0tx0min",
        "cmax",
        "xd",
        "xq",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "mode_inp",
        "iSchemeStatus",
        "constr",
        "appr_status",
        "cused",
        "cusedhrm",
        "ignd",
        "ip_ctrl",
        "iv_mode",
        "priority",
        "fixed",
        "dispatch",
        "iInterPol",
        "ictpg",
        "ictqg",
        "iOPFCPmin",
        "iOPFCPmax",
        "iOPFCQmin",
        "iOPFCQmax",
        "QtargetBase",
        "isRPR",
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
        "Pctrl",
        "i_prty",
        "uset_mode",
        "iHmcType",
        "chaInputOpt",
        "outServPzero",
        "iAstabint",
        "isCtrlPplacement",
        "xntrn",
        "cmin",
        "x0tx1",
        "C0",
        "Re",
        "Xe",
        "xntrnmin",
        "curpreld",
        "cospreld",
        "curpreldmin",
        "cospreldmin",
        "x0tx1min",
        "C0min",
        "MaxS",
        "ecost",
        "cmonth",
        "round",
        "q_min",
        "q_max",
        "smoothfac_Q",
        "Pmin_uc",
        "Kpf",
        "P1hrm",
        "Q1hrm",
        "u1hrm",
        "SkV",
        "psikV",
        "z2tz1kV",
        "x0tx1kV",
        "r0tx0kV",
        "C0kV",
        "cosn",
        "tds",
        "tqs",
        "tdss",
        "tqss",
        "xds",
        "xqs",
        "GPSlat",
        "GPSlon",
        "tag",
        "K",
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
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "scaleQmin",
        "scaleQmax",
        "cQ_min",
        "cQ_max",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "bus1",
        "bus1n",
        "doc_id",
        "pOwner",
        "pOperator",
        "p_uctrl",
        "pBMU",
        "pStorage",
        "efficiencyCurveGen",
        "efficiencyCurveConsum",
        "pOpCostCurve",
        "phmc",
        "fcharR1",
        "fcharL1",
        "fcharR0",
        "fcharL0",
        "fcharR2",
        "fcharL2",
        "fcharX1",
        "fcharX2",
        "fcharX0",
        "fcharC0",
        "pQlimType",
    )
    element_type = 'ElmXnet'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('snss', 'r', 'Maximum Short-Circuit Power in MVA', py_name='snss'),
        DgsProperty('rntxn', 'r', 'R/X Ratio for Maximum Short-Circuit Power', py_name='rntxn'),
        DgsProperty('z2tz1', 'r', 'Ratio Z2 / Z1', py_name='z2tz1'),
        DgsProperty('snssmin', 'r', 'Minimum Short-Circuit Power in MVA', py_name='snssmin'),
        DgsProperty('rntxnmin', 'r', 'R/X Ratio for Minimum Short-Circuit Power', py_name='rntxnmin'),
        DgsProperty('z2tz1min', 'r', 'Minimum Ratio Z2 / Z1', py_name='z2tz1min'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('bustp', 'a:2', 'Bus Type: SL:PV:PQ', py_name='bustp'),
        DgsProperty('pgini', 'r', 'Active Power Setpoint in MW', py_name='pgini'),
        DgsProperty('qgini', 'r', 'Reactive Power Setpoint in MVAr', py_name='qgini'),
        DgsProperty('phiini', 'r', 'Voltage Angle Setpoint in deg', py_name='phiini'),
        DgsProperty('usetp', 'r', 'Voltage Magnitude Setpoint in p.u.', py_name='usetp'),
        DgsProperty('cgnd', 'i', 'Neutral Grounded: Connected:Not connected', py_name='cgnd'),
        DgsProperty('iintgnd', 'i', 'Internal Grounding Impedance Enabled', py_name='iintgnd'),
        DgsProperty('ikssmin', 'r', 'Minimum Initial Symmetrical Short-Circuit Current in kA', py_name='ikssmin'),
        DgsProperty('r0tx0', 'r', 'Ratio R0 / X0', py_name='r0tx0'),
        DgsProperty('r0tx0min', 'r', 'Minimum Ratio R0 / X0', py_name='r0tx0min'),
        DgsProperty('cmax', 'r', 'Maximum voltage factor', py_name='cmax'),
        DgsProperty('xd', 'r', 'd synchronous reactance', py_name='xd'),
        DgsProperty('xq', 'r', 'q synchronous reactance', py_name='xq'),
        DgsExactOptionalProperty("for_name", "a:100", "Stored ElmXnet field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmXnet field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmXnet field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmXnet field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmXnet field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmXnet field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmXnet field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("mode_inp", "a:6", "Stored ElmXnet field mode_inp", py_name="mode_inp", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmXnet field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmXnet field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmXnet field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("cused", "i", "Stored ElmXnet field cused", py_name="cused", optional=True),
        DgsExactOptionalProperty("cusedhrm", "i", "Stored ElmXnet field cusedhrm", py_name="cusedhrm", optional=True),
        DgsExactOptionalProperty("ignd", "i", "Stored ElmXnet field ignd", py_name="ignd", optional=True),
        DgsExactOptionalProperty("ip_ctrl", "i", "Stored ElmXnet field ip_ctrl", py_name="ip_ctrl", optional=True),
        DgsExactOptionalProperty("iv_mode", "i", "Stored ElmXnet field iv_mode", py_name="iv_mode", optional=True),
        DgsExactOptionalProperty("priority", "i", "Stored ElmXnet field priority", py_name="priority", optional=True),
        DgsExactOptionalProperty("fixed", "i", "Stored ElmXnet field fixed", py_name="fixed", optional=True),
        DgsExactOptionalProperty("dispatch", "i", "Stored ElmXnet field dispatch", py_name="dispatch", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored ElmXnet field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("ictpg", "i", "Stored ElmXnet field ictpg", py_name="ictpg", optional=True),
        DgsExactOptionalProperty("ictqg", "i", "Stored ElmXnet field ictqg", py_name="ictqg", optional=True),
        DgsExactOptionalProperty("iOPFCPmin", "i", "Stored ElmXnet field iOPFCPmin", py_name="iOPFCPmin", optional=True),
        DgsExactOptionalProperty("iOPFCPmax", "i", "Stored ElmXnet field iOPFCPmax", py_name="iOPFCPmax", optional=True),
        DgsExactOptionalProperty("iOPFCQmin", "i", "Stored ElmXnet field iOPFCQmin", py_name="iOPFCQmin", optional=True),
        DgsExactOptionalProperty("iOPFCQmax", "i", "Stored ElmXnet field iOPFCQmax", py_name="iOPFCQmax", optional=True),
        DgsExactOptionalProperty("QtargetBase", "i", "Stored ElmXnet field QtargetBase", py_name="QtargetBase", optional=True),
        DgsExactOptionalProperty("isRPR", "i", "Stored ElmXnet field isRPR", py_name="isRPR", optional=True),
        DgsExactOptionalProperty("isVRE", "i", "Stored ElmXnet field isVRE", py_name="isVRE", optional=True),
        DgsExactOptionalProperty("isCtrlP", "i", "Stored ElmXnet field isCtrlP", py_name="isCtrlP", optional=True),
        DgsExactOptionalProperty("isCtrlQ", "i", "Stored ElmXnet field isCtrlQ", py_name="isCtrlQ", optional=True),
        DgsExactOptionalProperty("isLimPmax", "i", "Stored ElmXnet field isLimPmax", py_name="isLimPmax", optional=True),
        DgsExactOptionalProperty("isLimPmin", "i", "Stored ElmXnet field isLimPmin", py_name="isLimPmin", optional=True),
        DgsExactOptionalProperty("isLimQmax", "i", "Stored ElmXnet field isLimQmax", py_name="isLimQmax", optional=True),
        DgsExactOptionalProperty("isLimQmin", "i", "Stored ElmXnet field isLimQmin", py_name="isLimQmin", optional=True),
        DgsExactOptionalProperty("isMustRunUC", "i", "Stored ElmXnet field isMustRunUC", py_name="isMustRunUC", optional=True),
        DgsExactOptionalProperty("isCtrlFixedToLdfVal", "i", "Stored ElmXnet field isCtrlFixedToLdfVal", py_name="isCtrlFixedToLdfVal", optional=True),
        DgsExactOptionalProperty("is4SpinReserve", "i", "Stored ElmXnet field is4SpinReserve", py_name="is4SpinReserve", optional=True),
        DgsExactOptionalProperty("allowConsumMode", "i", "Stored ElmXnet field allowConsumMode", py_name="allowConsumMode", optional=True),
        DgsExactOptionalProperty("isConsCostOp", "i", "Stored ElmXnet field isConsCostOp", py_name="isConsCostOp", optional=True),
        DgsExactOptionalProperty("discMethCostOp", "i", "Stored ElmXnet field discMethCostOp", py_name="discMethCostOp", optional=True),
        DgsExactOptionalProperty("numBreakpointsCostOp", "i", "Stored ElmXnet field numBreakpointsCostOp", py_name="numBreakpointsCostOp", optional=True),
        DgsExactOptionalProperty("isConsCostsRedispatch", "i", "Stored ElmXnet field isConsCostsRedispatch", py_name="isConsCostsRedispatch", optional=True),
        DgsExactOptionalProperty("isConsStartUpCost", "i", "Stored ElmXnet field isConsStartUpCost", py_name="isConsStartUpCost", optional=True),
        DgsExactOptionalProperty("isConsShutDownCost", "i", "Stored ElmXnet field isConsShutDownCost", py_name="isConsShutDownCost", optional=True),
        DgsExactOptionalProperty("isConstrRamp", "i", "Stored ElmXnet field isConstrRamp", py_name="isConstrRamp", optional=True),
        DgsExactOptionalProperty("isConstrUpDown", "i", "Stored ElmXnet field isConstrUpDown", py_name="isConstrUpDown", optional=True),
        DgsExactOptionalProperty("isDiscreteCtrlP", "i", "Stored ElmXnet field isDiscreteCtrlP", py_name="isDiscreteCtrlP", optional=True),
        DgsExactOptionalProperty("isPcurrAllowed", "i", "Stored ElmXnet field isPcurrAllowed", py_name="isPcurrAllowed", optional=True),
        DgsExactOptionalProperty("consCostsRedispatchQ", "i", "Stored ElmXnet field consCostsRedispatchQ", py_name="consCostsRedispatchQ", optional=True),
        DgsExactOptionalProperty("refValueQ", "i", "Stored ElmXnet field refValueQ", py_name="refValueQ", optional=True),
        DgsExactOptionalProperty("refValueLdfQ", "i", "Stored ElmXnet field refValueLdfQ", py_name="refValueLdfQ", optional=True),
        DgsExactOptionalProperty("refValueV", "i", "Stored ElmXnet field refValueV", py_name="refValueV", optional=True),
        DgsExactOptionalProperty("ctrlUsageP", "i", "Stored ElmXnet field ctrlUsageP", py_name="ctrlUsageP", optional=True),
        DgsExactOptionalProperty("ctrlUsageQ", "i", "Stored ElmXnet field ctrlUsageQ", py_name="ctrlUsageQ", optional=True),
        DgsExactOptionalProperty("isConsCostOp_Q", "i", "Stored ElmXnet field isConsCostOp_Q", py_name="isConsCostOp_Q", optional=True),
        DgsExactOptionalProperty("iInterPol_Q", "i", "Stored ElmXnet field iInterPol_Q", py_name="iInterPol_Q", optional=True),
        DgsExactOptionalProperty("polyDegree_Q", "i", "Stored ElmXnet field polyDegree_Q", py_name="polyDegree_Q", optional=True),
        DgsExactOptionalProperty("discMethCostOp_Q", "i", "Stored ElmXnet field discMethCostOp_Q", py_name="discMethCostOp_Q", optional=True),
        DgsExactOptionalProperty("Pctrl", "i", "Stored ElmXnet field Pctrl", py_name="Pctrl", optional=True),
        DgsExactOptionalProperty("i_prty", "i", "Stored ElmXnet field i_prty", py_name="i_prty", optional=True),
        DgsExactOptionalProperty("uset_mode", "i", "Stored ElmXnet field uset_mode", py_name="uset_mode", optional=True),
        DgsExactOptionalProperty("iHmcType", "i", "Stored ElmXnet field iHmcType", py_name="iHmcType", optional=True),
        DgsExactOptionalProperty("chaInputOpt", "i", "Stored ElmXnet field chaInputOpt", py_name="chaInputOpt", optional=True),
        DgsExactOptionalProperty("outServPzero", "i", "Stored ElmXnet field outServPzero", py_name="outServPzero", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmXnet field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("isCtrlPplacement", "i", "Stored ElmXnet field isCtrlPplacement", py_name="isCtrlPplacement", optional=True),
        DgsExactOptionalProperty("xntrn", "r", "Stored ElmXnet field xntrn", py_name="xntrn", optional=True),
        DgsExactOptionalProperty("cmin", "r", "Stored ElmXnet field cmin", py_name="cmin", optional=True),
        DgsExactOptionalProperty("x0tx1", "r", "Stored ElmXnet field x0tx1", py_name="x0tx1", optional=True),
        DgsExactOptionalProperty("C0", "r", "Stored ElmXnet field C0", py_name="C0", optional=True),
        DgsExactOptionalProperty("Re", "r", "Stored ElmXnet field Re", py_name="Re", optional=True),
        DgsExactOptionalProperty("Xe", "r", "Stored ElmXnet field Xe", py_name="Xe", optional=True),
        DgsExactOptionalProperty("xntrnmin", "r", "Stored ElmXnet field xntrnmin", py_name="xntrnmin", optional=True),
        DgsExactOptionalProperty("curpreld", "r", "Stored ElmXnet field curpreld", py_name="curpreld", optional=True),
        DgsExactOptionalProperty("cospreld", "r", "Stored ElmXnet field cospreld", py_name="cospreld", optional=True),
        DgsExactOptionalProperty("curpreldmin", "r", "Stored ElmXnet field curpreldmin", py_name="curpreldmin", optional=True),
        DgsExactOptionalProperty("cospreldmin", "r", "Stored ElmXnet field cospreldmin", py_name="cospreldmin", optional=True),
        DgsExactOptionalProperty("x0tx1min", "r", "Stored ElmXnet field x0tx1min", py_name="x0tx1min", optional=True),
        DgsExactOptionalProperty("C0min", "r", "Stored ElmXnet field C0min", py_name="C0min", optional=True),
        DgsExactOptionalProperty("MaxS", "r", "Stored ElmXnet field MaxS", py_name="MaxS", optional=True),
        DgsExactOptionalProperty("ecost", "r", "Stored ElmXnet field ecost", py_name="ecost", optional=True),
        DgsExactOptionalProperty("cmonth", "r", "Stored ElmXnet field cmonth", py_name="cmonth", optional=True),
        DgsExactOptionalProperty("round", "r", "Stored ElmXnet field round", py_name="round", optional=True),
        DgsExactOptionalProperty("q_min", "r", "Stored ElmXnet field q_min", py_name="q_min", optional=True),
        DgsExactOptionalProperty("q_max", "r", "Stored ElmXnet field q_max", py_name="q_max", optional=True),
        DgsExactOptionalProperty("smoothfac_Q", "r", "Stored ElmXnet field smoothfac_Q", py_name="smoothfac_Q", optional=True),
        DgsExactOptionalProperty("Pmin_uc", "r", "Stored ElmXnet field Pmin_uc", py_name="Pmin_uc", optional=True),
        DgsExactOptionalProperty("Kpf", "r", "Stored ElmXnet field Kpf", py_name="Kpf", optional=True),
        DgsExactOptionalProperty("P1hrm", "r", "Stored ElmXnet field P1hrm", py_name="P1hrm", optional=True),
        DgsExactOptionalProperty("Q1hrm", "r", "Stored ElmXnet field Q1hrm", py_name="Q1hrm", optional=True),
        DgsExactOptionalProperty("u1hrm", "r", "Stored ElmXnet field u1hrm", py_name="u1hrm", optional=True),
        DgsExactOptionalProperty("SkV", "r", "Stored ElmXnet field SkV", py_name="SkV", optional=True),
        DgsExactOptionalProperty("psikV", "r", "Stored ElmXnet field psikV", py_name="psikV", optional=True),
        DgsExactOptionalProperty("z2tz1kV", "r", "Stored ElmXnet field z2tz1kV", py_name="z2tz1kV", optional=True),
        DgsExactOptionalProperty("x0tx1kV", "r", "Stored ElmXnet field x0tx1kV", py_name="x0tx1kV", optional=True),
        DgsExactOptionalProperty("r0tx0kV", "r", "Stored ElmXnet field r0tx0kV", py_name="r0tx0kV", optional=True),
        DgsExactOptionalProperty("C0kV", "r", "Stored ElmXnet field C0kV", py_name="C0kV", optional=True),
        DgsExactOptionalProperty("cosn", "r", "Stored ElmXnet field cosn", py_name="cosn", optional=True),
        DgsExactOptionalProperty("tds", "r", "Stored ElmXnet field tds", py_name="tds", optional=True),
        DgsExactOptionalProperty("tqs", "r", "Stored ElmXnet field tqs", py_name="tqs", optional=True),
        DgsExactOptionalProperty("tdss", "r", "Stored ElmXnet field tdss", py_name="tdss", optional=True),
        DgsExactOptionalProperty("tqss", "r", "Stored ElmXnet field tqss", py_name="tqss", optional=True),
        DgsExactOptionalProperty("xds", "r", "Stored ElmXnet field xds", py_name="xds", optional=True),
        DgsExactOptionalProperty("xqs", "r", "Stored ElmXnet field xqs", py_name="xqs", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmXnet field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmXnet field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("tag", "r", "Stored ElmXnet field tag", py_name="tag", optional=True),
        DgsExactOptionalProperty("K", "r", "Stored ElmXnet field K", py_name="K", optional=True),
        DgsExactOptionalProperty("QtargetRPR", "r", "Stored ElmXnet field QtargetRPR", py_name="QtargetRPR", optional=True),
        DgsExactOptionalProperty("genShiftKey", "r", "Stored ElmXnet field genShiftKey", py_name="genShiftKey", optional=True),
        DgsExactOptionalProperty("PminInv", "r", "Stored ElmXnet field PminInv", py_name="PminInv", optional=True),
        DgsExactOptionalProperty("PmaxInv", "r", "Stored ElmXnet field PmaxInv", py_name="PmaxInv", optional=True),
        DgsExactOptionalProperty("costCurtailment", "r", "Stored ElmXnet field costCurtailment", py_name="costCurtailment", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmXnet field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("fixedCosts", "r", "Stored ElmXnet field fixedCosts", py_name="fixedCosts", optional=True),
        DgsExactOptionalProperty("consumCosts", "r", "Stored ElmXnet field consumCosts", py_name="consumCosts", optional=True),
        DgsExactOptionalProperty("costRedispatchUp", "r", "Stored ElmXnet field costRedispatchUp", py_name="costRedispatchUp", optional=True),
        DgsExactOptionalProperty("costRedispatchDown", "r", "Stored ElmXnet field costRedispatchDown", py_name="costRedispatchDown", optional=True),
        DgsExactOptionalProperty("costRedispatchQ", "r", "Stored ElmXnet field costRedispatchQ", py_name="costRedispatchQ", optional=True),
        DgsExactOptionalProperty("cost_up", "r", "Stored ElmXnet field cost_up", py_name="cost_up", optional=True),
        DgsExactOptionalProperty("costColdStart", "r", "Stored ElmXnet field costColdStart", py_name="costColdStart", optional=True),
        DgsExactOptionalProperty("coldStartTime", "r", "Stored ElmXnet field coldStartTime", py_name="coldStartTime", optional=True),
        DgsExactOptionalProperty("costShutDown", "r", "Stored ElmXnet field costShutDown", py_name="costShutDown", optional=True),
        DgsExactOptionalProperty("limRampUp", "r", "Stored ElmXnet field limRampUp", py_name="limRampUp", optional=True),
        DgsExactOptionalProperty("limRampDown", "r", "Stored ElmXnet field limRampDown", py_name="limRampDown", optional=True),
        DgsExactOptionalProperty("limRampStartUp", "r", "Stored ElmXnet field limRampStartUp", py_name="limRampStartUp", optional=True),
        DgsExactOptionalProperty("limRampShutDown", "r", "Stored ElmXnet field limRampShutDown", py_name="limRampShutDown", optional=True),
        DgsExactOptionalProperty("minUpTime", "r", "Stored ElmXnet field minUpTime", py_name="minUpTime", optional=True),
        DgsExactOptionalProperty("minDownTime", "r", "Stored ElmXnet field minDownTime", py_name="minDownTime", optional=True),
        DgsExactOptionalProperty("targetQ", "r", "Stored ElmXnet field targetQ", py_name="targetQ", optional=True),
        DgsExactOptionalProperty("targetV", "r", "Stored ElmXnet field targetV", py_name="targetV", optional=True),
        DgsExactOptionalProperty("fixedCostsSetpChangeQ", "r", "Stored ElmXnet field fixedCostsSetpChangeQ", py_name="fixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("zeroFixedCostsSetpChangeQ", "r", "Stored ElmXnet field zeroFixedCostsSetpChangeQ", py_name="zeroFixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("costRedispatchV", "r", "Stored ElmXnet field costRedispatchV", py_name="costRedispatchV", optional=True),
        DgsExactOptionalProperty("curativeLimP", "r", "Stored ElmXnet field curativeLimP", py_name="curativeLimP", optional=True),
        DgsExactOptionalProperty("curativeLimQ", "r", "Stored ElmXnet field curativeLimQ", py_name="curativeLimQ", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmXnet field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("penaltyCosts_Q", "r", "Stored ElmXnet field penaltyCosts_Q", py_name="penaltyCosts_Q", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmXnet field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmXnet field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmXnet field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmXnet field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmXnet field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("scaleQmin", "r", "Stored ElmXnet field scaleQmin", py_name="scaleQmin", optional=True),
        DgsExactOptionalProperty("scaleQmax", "r", "Stored ElmXnet field scaleQmax", py_name="scaleQmax", optional=True),
        DgsExactOptionalProperty("cQ_min", "r", "Stored ElmXnet field cQ_min", py_name="cQ_min", optional=True),
        DgsExactOptionalProperty("cQ_max", "r", "Stored ElmXnet field cQ_max", py_name="cQ_max", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmXnet field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmXnet field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmXnet reference root_id", py_name="root_id", optional=True),
        DgsProperty("bus1", "p", "Stored ElmXnet reference bus1", py_name="bus1", optional=True),
        DgsProperty("bus1n", "p", "Stored ElmXnet reference bus1n", py_name="bus1n", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmXnet reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmXnet reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmXnet reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("p_uctrl", "p", "Stored ElmXnet reference p_uctrl", py_name="p_uctrl", optional=True),
        DgsProperty("pBMU", "p", "Stored ElmXnet reference pBMU", py_name="pBMU", optional=True),
        DgsProperty("pStorage", "p", "Stored ElmXnet reference pStorage", py_name="pStorage", optional=True),
        DgsProperty("efficiencyCurveGen", "p", "Stored ElmXnet reference efficiencyCurveGen", py_name="efficiencyCurveGen", optional=True),
        DgsProperty("efficiencyCurveConsum", "p", "Stored ElmXnet reference efficiencyCurveConsum", py_name="efficiencyCurveConsum", optional=True),
        DgsProperty("pOpCostCurve", "p", "Stored ElmXnet reference pOpCostCurve", py_name="pOpCostCurve", optional=True),
        DgsProperty("phmc", "p", "Stored ElmXnet reference phmc", py_name="phmc", optional=True),
        DgsProperty("fcharR1", "p", "Stored ElmXnet reference fcharR1", py_name="fcharR1", optional=True),
        DgsProperty("fcharL1", "p", "Stored ElmXnet reference fcharL1", py_name="fcharL1", optional=True),
        DgsProperty("fcharR0", "p", "Stored ElmXnet reference fcharR0", py_name="fcharR0", optional=True),
        DgsProperty("fcharL0", "p", "Stored ElmXnet reference fcharL0", py_name="fcharL0", optional=True),
        DgsProperty("fcharR2", "p", "Stored ElmXnet reference fcharR2", py_name="fcharR2", optional=True),
        DgsProperty("fcharL2", "p", "Stored ElmXnet reference fcharL2", py_name="fcharL2", optional=True),
        DgsProperty("fcharX1", "p", "Stored ElmXnet reference fcharX1", py_name="fcharX1", optional=True),
        DgsProperty("fcharX2", "p", "Stored ElmXnet reference fcharX2", py_name="fcharX2", optional=True),
        DgsProperty("fcharX0", "p", "Stored ElmXnet reference fcharX0", py_name="fcharX0", optional=True),
        DgsProperty("fcharC0", "p", "Stored ElmXnet reference fcharC0", py_name="fcharC0", optional=True),
        DgsProperty("pQlimType", "p", "Stored ElmXnet reference pQlimType", py_name="pQlimType", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.outserv: int = 0
        self.snss: float = 0.0
        self.rntxn: float = 0.0
        self.z2tz1: float = 0.0
        self.snssmin: float = 0.0
        self.rntxnmin: float = 0.0
        self.z2tz1min: float = 0.0
        self.chr_name: str = ""
        self.bustp: str = ""
        self.pgini: float = 0.0
        self.qgini: float = 0.0
        self.phiini: float = 0.0
        self.usetp: float = 0.0
        self.cgnd: int = 0
        self.iintgnd: int = 0
        self.ikssmin: float = 0.0
        self.r0tx0: float = 0.0
        self.r0tx0min: float = 0.0
        self.cmax: float = 1.0
        self.xd: float = 0.2
        self.xq: float = 0.2
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.mode_inp: str | None = None
        self.iSchemeStatus: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.cused: int | None = None
        self.cusedhrm: int | None = None
        self.ignd: int | None = None
        self.ip_ctrl: int | None = None
        self.iv_mode: int | None = None
        self.priority: int | None = None
        self.fixed: int | None = None
        self.dispatch: int | None = None
        self.iInterPol: int | None = None
        self.ictpg: int | None = None
        self.ictqg: int | None = None
        self.iOPFCPmin: int | None = None
        self.iOPFCPmax: int | None = None
        self.iOPFCQmin: int | None = None
        self.iOPFCQmax: int | None = None
        self.QtargetBase: int | None = None
        self.isRPR: int | None = None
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
        self.Pctrl: int | None = None
        self.i_prty: int | None = None
        self.uset_mode: int | None = None
        self.iHmcType: int | None = None
        self.chaInputOpt: int | None = None
        self.outServPzero: int | None = None
        self.iAstabint: int | None = None
        self.isCtrlPplacement: int | None = None
        self.xntrn: float | None = None
        self.cmin: float | None = None
        self.x0tx1: float | None = None
        self.C0: float | None = None
        self.Re: float | None = None
        self.Xe: float | None = None
        self.xntrnmin: float | None = None
        self.curpreld: float | None = None
        self.cospreld: float | None = None
        self.curpreldmin: float | None = None
        self.cospreldmin: float | None = None
        self.x0tx1min: float | None = None
        self.C0min: float | None = None
        self.MaxS: float | None = None
        self.ecost: float | None = None
        self.cmonth: float | None = None
        self.round: float | None = None
        self.q_min: float | None = None
        self.q_max: float | None = None
        self.smoothfac_Q: float | None = None
        self.Pmin_uc: float | None = None
        self.Kpf: float | None = None
        self.P1hrm: float | None = None
        self.Q1hrm: float | None = None
        self.u1hrm: float | None = None
        self.SkV: float | None = None
        self.psikV: float | None = None
        self.z2tz1kV: float | None = None
        self.x0tx1kV: float | None = None
        self.r0tx0kV: float | None = None
        self.C0kV: float | None = None
        self.cosn: float | None = None
        self.tds: float | None = None
        self.tqs: float | None = None
        self.tdss: float | None = None
        self.tqss: float | None = None
        self.xds: float | None = None
        self.xqs: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.tag: float | None = None
        self.K: float | None = None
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
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.scaleQmin: float | None = None
        self.scaleQmax: float | None = None
        self.cQ_min: float | None = None
        self.cQ_max: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.bus1: str | None = None
        self.bus1n: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.p_uctrl: str | None = None
        self.pBMU: str | None = None
        self.pStorage: str | None = None
        self.efficiencyCurveGen: str | None = None
        self.efficiencyCurveConsum: str | None = None
        self.pOpCostCurve: str | None = None
        self.phmc: str | None = None
        self.fcharR1: str | None = None
        self.fcharL1: str | None = None
        self.fcharR0: str | None = None
        self.fcharL0: str | None = None
        self.fcharR2: str | None = None
        self.fcharL2: str | None = None
        self.fcharX1: str | None = None
        self.fcharX2: str | None = None
        self.fcharX0: str | None = None
        self.fcharC0: str | None = None
        self.pQlimType: str | None = None
