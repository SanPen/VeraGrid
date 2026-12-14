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



class ElmSym(DGSElement):
    pfd_vector_names = ('cap_P', 'cap_Qmn', 'cap_Qmx', 'cpower', 'ccost', 'vecBreakpointsP', 'vecPowerRedispatchUp', 'vecCostRedispatchUp', 'vecPowerRedispatchDown', 'vecCostRedispatchDown', 'vecStartUpTimes', 'vecStartUpCosts', 'vecDiscreteCtrlPvals', 'cpower_Q', 'ccost_Q', 'vecBreakpointsQ')
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "typ_id",
        "ngnum",
        "i_mot",
        "chr_name",
        "outserv",
        "pgini",
        "qgini",
        "usetp",
        "iv_mode",
        "ip_mode",
        "mode_pgi",
        "mode_inp",
        "phiini",
        "aCategory",
        "aSubCategory",
        "q_min",
        "q_max",
        "Pmin_uc",
        "Pmax_uc",
        "iqtype",
        "for_name",
        "cCategory",
        "cosgini",
        "pf_recap",
        "av_mode",
        "ddroop",
        "phtech",
        "ip_ctrl",
        "c_pmod",
        "pQlimType",
        "scaleQmin",
        "scaleQmax",
        "cgnd",
        "iintgnd",
        "resy",
        "xesy",
        "bus1n",
        "excitation_base_mode",
        "excitation_current_base",
        "excitation_voltage_base_ratio",
        "constant_field_voltage",
        "rated_field_voltage",
        "dat_src",
        "gnrl_modby",
        "sernum",
        "commissionDate",
        "appr_modby",
        "iSchemeStatus",
        "iestp",
        "iestq",
        "i_spin",
        "constr",
        "appr_status",
        "Pctrl",
        "i_prty",
        "i_cap",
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
        "ignd",
        "iAstabint",
        "i_avr",
        "priority",
        "fixed",
        "dispatch",
        "iWindGen",
        "outServPzero",
        "drawInrush",
        "drawStall",
        "iHmcType",
        "cosimModel",
        "isCtrlPplacement",
        "stowind",
        "iopt_windm",
        "windspeed",
        "costp",
        "usp_max",
        "usp_min",
        "dsecres",
        "smoothfac",
        "smoothfac_Q",
        "P_min",
        "pmaxratf",
        "pG",
        "Kpf",
        "Jme",
        "gratio",
        "mdmex",
        "mdmlp",
        "rf_st",
        "speed_th",
        "speedinit",
        "Tstart",
        "availFactor",
        "GPSlat",
        "GPSlon",
        "dphi",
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
        "lambda_",
        "beta",
        "dpl1",
        "dpl2",
        "dpl3",
        "dpl4",
        "dpl5",
        "gnrl_modif",
        "appr_modif",
        "bus1",
        "doc_id",
        "pOwner",
        "pOperator",
        "pStoch",
        "pStorage",
        "efficiencyCurveGen",
        "efficiencyCurveConsum",
        "pOpCostCurve",
        "pQPcurve",
        "pBMU",
        "phmc",
        "pFlicker",
        "pGRStoch",
        "pPowerCrv",
        "pMeteostat",
        "root_id",
        "cimRdfId",
        "desc",
        "sOpComment",
        "pfd_vectors",
        "cap_P",
        "cap_Qmn",
        "cap_Qmx",
        "pCharYrMW",
        "pCharYrWS",
    )
    element_type = 'ElmSym'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier for DGS file', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'Name', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'In Folder', py_name='fold_id'),
        DgsProperty('typ_id', 'p', 'Type in TypSym', py_name='typ_id'),
        DgsProperty('ngnum', 'i', 'Number of Parallel Machines', py_name='ngnum'),
        DgsProperty('i_mot', 'i', 'Operating Mode: Generator:Motor', py_name='i_mot'),
        DgsProperty('chr_name', 'a:20', 'Characteristic Name', py_name='chr_name'),
        DgsProperty('outserv', 'i', 'Out of Service', py_name='outserv'),
        DgsProperty('pgini', 'r', 'Active Power Setpoint in MW', py_name='pgini'),
        DgsProperty('qgini', 'r', 'Reactive Power Setpoint in MVAr', py_name='qgini'),
        DgsProperty('usetp', 'r', 'Voltage Setpoint in p.u.', py_name='usetp'),
        DgsProperty('iv_mode', 'i', 'Voltage Control Mode Code', py_name='iv_mode'),
        DgsProperty('ip_mode', 'i', 'Active power control mode code', py_name='ip_mode', optional=True),
        DgsProperty('mode_pgi', 'i', 'Active power input selector', py_name='mode_pgi', optional=True),
        DgsProperty('mode_inp', 'a:6', 'Dispatch input mode', py_name='mode_inp', optional=True),
        DgsProperty('phiini', 'r', 'Initial power factor angle', py_name='phiini', optional=True),
        DgsProperty('aCategory', 'a:40', 'Source category code', py_name='aCategory', optional=True),
        DgsProperty('aSubCategory', 'a:40', 'Source subcategory code', py_name='aSubCategory', optional=True),
        DgsProperty('q_min', 'r', 'Minimum Reactive Power Limit in pu on machine nominal MVA', py_name='q_min'),
        DgsProperty('q_max', 'r', 'Maximum Reactive Power Limit in pu on machine nominal MVA', py_name='q_max'),
        DgsProperty('Pmin_uc', 'r', 'Minimum Active Power Limit in MW', py_name='Pmin_uc'),
        DgsProperty('Pmax_uc', 'r', 'Maximum Active Power Limit in MW', py_name='Pmax_uc'),
        DgsProperty('iqtype', 'i', 'Use fixed reactive power limits specified in type', py_name='iqtype'),
        DgsProperty('for_name', 'a:50', 'Foreign Key', py_name='for_name'),
        DgsProperty('cCategory', 'a', 'Generator Category', py_name='cCategory'),
        DgsProperty('cosgini', 'r', 'Initial Power Factor', py_name='cosgini'),
        DgsProperty('pf_recap', 'i', 'Power Factor Sign: Overexcited:Underexcited', py_name='pf_recap'),
        DgsProperty('av_mode', 'a', 'Local Controller Mode', py_name='av_mode'),
        DgsProperty('ddroop', 'r', 'Voltage droop in percent on rated apparent power', py_name='ddroop', optional=True),
        DgsProperty('phtech', 'i', 'Phase Technology Code', py_name='phtech'),
        DgsProperty('ip_ctrl', 'i', 'Reference machine', py_name='ip_ctrl'),
        DgsProperty('c_pmod', 'a:40', 'plant model', py_name='c_pmod'),
        DgsProperty('pQlimType', 'p', 'Capability curve in IntQlim', py_name='pQlimType'),
        DgsProperty('scaleQmin', 'r', 'Scaling of the lower reactive limit in percent', py_name='scaleQmin',
                    optional=True),
        DgsProperty('scaleQmax', 'r', 'Scaling of the upper reactive limit in percent', py_name='scaleQmax',
                    optional=True),
        DgsProperty('cgnd', 'i', 'Star Point:Connected:Not connected', py_name='cgnd', optional=True),
        DgsProperty('iintgnd', 'i', 'N-Connection:None:At terminal:Separate terminal',
                    py_name='iintgnd', optional=True),
        DgsProperty('resy', 'r', 'Internal Grounding Resistance in Ohm', py_name='resy', optional=True),
        DgsProperty('xesy', 'r', 'Internal Grounding Reactance in Ohm', py_name='xesy', optional=True),
        DgsProperty('bus1n', 'p', 'Separate Neutral Cubicle', py_name='bus1n', optional=True),
        DgsProperty('ifdBaseType', 'a:10', 'Field-current base selector', py_name='excitation_base_mode', optional=True),
        DgsProperty('ifdBaseValue', 'r', 'Field-current base value', py_name='excitation_current_base', optional=True),
        DgsProperty('efdBaseRatio', 'r', 'Field-voltage base ratio', py_name='excitation_voltage_base_ratio', optional=True),
        DgsProperty('ve_const', 'r', 'Constant field voltage', py_name='constant_field_voltage', optional=True),
        DgsProperty('ve_rated', 'r', 'Rated field voltage', py_name='rated_field_voltage', optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmSym field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmSym field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmSym field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmSym field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmSym field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmSym field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iestp", "i", "Stored ElmSym field iestp", py_name="iestp", optional=True),
        DgsExactOptionalProperty("iestq", "i", "Stored ElmSym field iestq", py_name="iestq", optional=True),
        DgsExactOptionalProperty("i_spin", "i", "Stored ElmSym field i_spin", py_name="i_spin", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmSym field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmSym field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("Pctrl", "i", "Stored ElmSym field Pctrl", py_name="Pctrl", optional=True),
        DgsExactOptionalProperty("i_prty", "i", "Stored ElmSym field i_prty", py_name="i_prty", optional=True),
        DgsExactOptionalProperty("i_cap", "i", "Stored ElmSym field i_cap", py_name="i_cap", optional=True),
        DgsExactOptionalProperty("ictpg", "i", "Stored ElmSym field ictpg", py_name="ictpg", optional=True),
        DgsExactOptionalProperty("ictqg", "i", "Stored ElmSym field ictqg", py_name="ictqg", optional=True),
        DgsExactOptionalProperty("iOPFCPmin", "i", "Stored ElmSym field iOPFCPmin", py_name="iOPFCPmin", optional=True),
        DgsExactOptionalProperty("iOPFCPmax", "i", "Stored ElmSym field iOPFCPmax", py_name="iOPFCPmax", optional=True),
        DgsExactOptionalProperty("iOPFCQmin", "i", "Stored ElmSym field iOPFCQmin", py_name="iOPFCQmin", optional=True),
        DgsExactOptionalProperty("iOPFCQmax", "i", "Stored ElmSym field iOPFCQmax", py_name="iOPFCQmax", optional=True),
        DgsExactOptionalProperty("isRPR", "i", "Stored ElmSym field isRPR", py_name="isRPR", optional=True),
        DgsExactOptionalProperty("QtargetBase", "i", "Stored ElmSym field QtargetBase", py_name="QtargetBase", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "Stored ElmSym field iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("polyDegree", "i", "Stored ElmSym field polyDegree", py_name="polyDegree", optional=True),
        DgsExactOptionalProperty("isVRE", "i", "Stored ElmSym field isVRE", py_name="isVRE", optional=True),
        DgsExactOptionalProperty("isCtrlP", "i", "Stored ElmSym field isCtrlP", py_name="isCtrlP", optional=True),
        DgsExactOptionalProperty("isCtrlQ", "i", "Stored ElmSym field isCtrlQ", py_name="isCtrlQ", optional=True),
        DgsExactOptionalProperty("isLimPmax", "i", "Stored ElmSym field isLimPmax", py_name="isLimPmax", optional=True),
        DgsExactOptionalProperty("isLimPmin", "i", "Stored ElmSym field isLimPmin", py_name="isLimPmin", optional=True),
        DgsExactOptionalProperty("isLimQmax", "i", "Stored ElmSym field isLimQmax", py_name="isLimQmax", optional=True),
        DgsExactOptionalProperty("isLimQmin", "i", "Stored ElmSym field isLimQmin", py_name="isLimQmin", optional=True),
        DgsExactOptionalProperty("isMustRunUC", "i", "Stored ElmSym field isMustRunUC", py_name="isMustRunUC", optional=True),
        DgsExactOptionalProperty("isCtrlFixedToLdfVal", "i", "Stored ElmSym field isCtrlFixedToLdfVal", py_name="isCtrlFixedToLdfVal", optional=True),
        DgsExactOptionalProperty("is4SpinReserve", "i", "Stored ElmSym field is4SpinReserve", py_name="is4SpinReserve", optional=True),
        DgsExactOptionalProperty("allowConsumMode", "i", "Stored ElmSym field allowConsumMode", py_name="allowConsumMode", optional=True),
        DgsExactOptionalProperty("isConsCostOp", "i", "Stored ElmSym field isConsCostOp", py_name="isConsCostOp", optional=True),
        DgsExactOptionalProperty("discMethCostOp", "i", "Stored ElmSym field discMethCostOp", py_name="discMethCostOp", optional=True),
        DgsExactOptionalProperty("numBreakpointsCostOp", "i", "Stored ElmSym field numBreakpointsCostOp", py_name="numBreakpointsCostOp", optional=True),
        DgsExactOptionalProperty("isConsCostsRedispatch", "i", "Stored ElmSym field isConsCostsRedispatch", py_name="isConsCostsRedispatch", optional=True),
        DgsExactOptionalProperty("isConsStartUpCost", "i", "Stored ElmSym field isConsStartUpCost", py_name="isConsStartUpCost", optional=True),
        DgsExactOptionalProperty("isConsShutDownCost", "i", "Stored ElmSym field isConsShutDownCost", py_name="isConsShutDownCost", optional=True),
        DgsExactOptionalProperty("isConstrRamp", "i", "Stored ElmSym field isConstrRamp", py_name="isConstrRamp", optional=True),
        DgsExactOptionalProperty("isConstrUpDown", "i", "Stored ElmSym field isConstrUpDown", py_name="isConstrUpDown", optional=True),
        DgsExactOptionalProperty("isDiscreteCtrlP", "i", "Stored ElmSym field isDiscreteCtrlP", py_name="isDiscreteCtrlP", optional=True),
        DgsExactOptionalProperty("isPcurrAllowed", "i", "Stored ElmSym field isPcurrAllowed", py_name="isPcurrAllowed", optional=True),
        DgsExactOptionalProperty("consCostsRedispatchQ", "i", "Stored ElmSym field consCostsRedispatchQ", py_name="consCostsRedispatchQ", optional=True),
        DgsExactOptionalProperty("refValueQ", "i", "Stored ElmSym field refValueQ", py_name="refValueQ", optional=True),
        DgsExactOptionalProperty("refValueLdfQ", "i", "Stored ElmSym field refValueLdfQ", py_name="refValueLdfQ", optional=True),
        DgsExactOptionalProperty("refValueV", "i", "Stored ElmSym field refValueV", py_name="refValueV", optional=True),
        DgsExactOptionalProperty("ctrlUsageP", "i", "Stored ElmSym field ctrlUsageP", py_name="ctrlUsageP", optional=True),
        DgsExactOptionalProperty("ctrlUsageQ", "i", "Stored ElmSym field ctrlUsageQ", py_name="ctrlUsageQ", optional=True),
        DgsExactOptionalProperty("isConsCostOp_Q", "i", "Stored ElmSym field isConsCostOp_Q", py_name="isConsCostOp_Q", optional=True),
        DgsExactOptionalProperty("iInterPol_Q", "i", "Stored ElmSym field iInterPol_Q", py_name="iInterPol_Q", optional=True),
        DgsExactOptionalProperty("polyDegree_Q", "i", "Stored ElmSym field polyDegree_Q", py_name="polyDegree_Q", optional=True),
        DgsExactOptionalProperty("discMethCostOp_Q", "i", "Stored ElmSym field discMethCostOp_Q", py_name="discMethCostOp_Q", optional=True),
        DgsExactOptionalProperty("ignd", "i", "Stored ElmSym field ignd", py_name="ignd", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmSym field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("i_avr", "i", "Stored ElmSym field i_avr", py_name="i_avr", optional=True),
        DgsExactOptionalProperty("priority", "i", "Stored ElmSym field priority", py_name="priority", optional=True),
        DgsExactOptionalProperty("fixed", "i", "Stored ElmSym field fixed", py_name="fixed", optional=True),
        DgsExactOptionalProperty("dispatch", "i", "Stored ElmSym field dispatch", py_name="dispatch", optional=True),
        DgsExactOptionalProperty("iWindGen", "i", "Stored ElmSym field iWindGen", py_name="iWindGen", optional=True),
        DgsExactOptionalProperty("outServPzero", "i", "Stored ElmSym field outServPzero", py_name="outServPzero", optional=True),
        DgsExactOptionalProperty("drawInrush", "i", "Stored ElmSym field drawInrush", py_name="drawInrush", optional=True),
        DgsExactOptionalProperty("drawStall", "i", "Stored ElmSym field drawStall", py_name="drawStall", optional=True),
        DgsExactOptionalProperty("iHmcType", "i", "Stored ElmSym field iHmcType", py_name="iHmcType", optional=True),
        DgsExactOptionalProperty("cosimModel", "i", "Stored ElmSym field cosimModel", py_name="cosimModel", optional=True),
        DgsExactOptionalProperty("isCtrlPplacement", "i", "Stored ElmSym field isCtrlPplacement", py_name="isCtrlPplacement", optional=True),
        DgsExactOptionalProperty("stowind", "i", "Stored ElmSym field stowind", py_name="stowind", optional=True),
        DgsExactOptionalProperty("iopt_windm", "i", "Stored ElmSym field iopt_windm", py_name="iopt_windm", optional=True),
        DgsExactOptionalProperty("windspeed", "r", "Stored ElmSym field windspeed", py_name="windspeed", optional=True),
        DgsExactOptionalProperty("costp", "r", "Stored ElmSym field costp", py_name="costp", optional=True),
        DgsExactOptionalProperty("usp_max", "r", "Stored ElmSym field usp_max", py_name="usp_max", optional=True),
        DgsExactOptionalProperty("usp_min", "r", "Stored ElmSym field usp_min", py_name="usp_min", optional=True),
        DgsExactOptionalProperty("dsecres", "r", "Stored ElmSym field dsecres", py_name="dsecres", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "Stored ElmSym field smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("smoothfac_Q", "r", "Stored ElmSym field smoothfac_Q", py_name="smoothfac_Q", optional=True),
        DgsExactOptionalProperty("P_min", "r", "Stored ElmSym field P_min", py_name="P_min", optional=True),
        DgsExactOptionalProperty("pmaxratf", "r", "Stored ElmSym field pmaxratf", py_name="pmaxratf", optional=True),
        DgsExactOptionalProperty("pG", "r", "Stored ElmSym field pG", py_name="pG", optional=True),
        DgsExactOptionalProperty("Kpf", "r", "Stored ElmSym field Kpf", py_name="Kpf", optional=True),
        DgsExactOptionalProperty("Jme", "r", "Stored ElmSym field Jme", py_name="Jme", optional=True),
        DgsExactOptionalProperty("gratio", "r", "Stored ElmSym field gratio", py_name="gratio", optional=True),
        DgsExactOptionalProperty("mdmex", "r", "Stored ElmSym field mdmex", py_name="mdmex", optional=True),
        DgsExactOptionalProperty("mdmlp", "r", "Stored ElmSym field mdmlp", py_name="mdmlp", optional=True),
        DgsExactOptionalProperty("rf_st", "r", "Stored ElmSym field rf_st", py_name="rf_st", optional=True),
        DgsExactOptionalProperty("speed_th", "r", "Stored ElmSym field speed_th", py_name="speed_th", optional=True),
        DgsExactOptionalProperty("speedinit", "r", "Stored ElmSym field speedinit", py_name="speedinit", optional=True),
        DgsExactOptionalProperty("Tstart", "r", "Stored ElmSym field Tstart", py_name="Tstart", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "Stored ElmSym field availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmSym field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmSym field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("dphi", "r", "Stored ElmSym field dphi", py_name="dphi", optional=True),
        DgsExactOptionalProperty("QtargetRPR", "r", "Stored ElmSym field QtargetRPR", py_name="QtargetRPR", optional=True),
        DgsExactOptionalProperty("genShiftKey", "r", "Stored ElmSym field genShiftKey", py_name="genShiftKey", optional=True),
        DgsExactOptionalProperty("PminInv", "r", "Stored ElmSym field PminInv", py_name="PminInv", optional=True),
        DgsExactOptionalProperty("PmaxInv", "r", "Stored ElmSym field PmaxInv", py_name="PmaxInv", optional=True),
        DgsExactOptionalProperty("costCurtailment", "r", "Stored ElmSym field costCurtailment", py_name="costCurtailment", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmSym field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("fixedCosts", "r", "Stored ElmSym field fixedCosts", py_name="fixedCosts", optional=True),
        DgsExactOptionalProperty("consumCosts", "r", "Stored ElmSym field consumCosts", py_name="consumCosts", optional=True),
        DgsExactOptionalProperty("costRedispatchUp", "r", "Stored ElmSym field costRedispatchUp", py_name="costRedispatchUp", optional=True),
        DgsExactOptionalProperty("costRedispatchDown", "r", "Stored ElmSym field costRedispatchDown", py_name="costRedispatchDown", optional=True),
        DgsExactOptionalProperty("costRedispatchQ", "r", "Stored ElmSym field costRedispatchQ", py_name="costRedispatchQ", optional=True),
        DgsExactOptionalProperty("cost_up", "r", "Stored ElmSym field cost_up", py_name="cost_up", optional=True),
        DgsExactOptionalProperty("costColdStart", "r", "Stored ElmSym field costColdStart", py_name="costColdStart", optional=True),
        DgsExactOptionalProperty("coldStartTime", "r", "Stored ElmSym field coldStartTime", py_name="coldStartTime", optional=True),
        DgsExactOptionalProperty("costShutDown", "r", "Stored ElmSym field costShutDown", py_name="costShutDown", optional=True),
        DgsExactOptionalProperty("limRampUp", "r", "Stored ElmSym field limRampUp", py_name="limRampUp", optional=True),
        DgsExactOptionalProperty("limRampDown", "r", "Stored ElmSym field limRampDown", py_name="limRampDown", optional=True),
        DgsExactOptionalProperty("limRampStartUp", "r", "Stored ElmSym field limRampStartUp", py_name="limRampStartUp", optional=True),
        DgsExactOptionalProperty("limRampShutDown", "r", "Stored ElmSym field limRampShutDown", py_name="limRampShutDown", optional=True),
        DgsExactOptionalProperty("minUpTime", "r", "Stored ElmSym field minUpTime", py_name="minUpTime", optional=True),
        DgsExactOptionalProperty("minDownTime", "r", "Stored ElmSym field minDownTime", py_name="minDownTime", optional=True),
        DgsExactOptionalProperty("targetQ", "r", "Stored ElmSym field targetQ", py_name="targetQ", optional=True),
        DgsExactOptionalProperty("targetV", "r", "Stored ElmSym field targetV", py_name="targetV", optional=True),
        DgsExactOptionalProperty("fixedCostsSetpChangeQ", "r", "Stored ElmSym field fixedCostsSetpChangeQ", py_name="fixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("zeroFixedCostsSetpChangeQ", "r", "Stored ElmSym field zeroFixedCostsSetpChangeQ", py_name="zeroFixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("costRedispatchV", "r", "Stored ElmSym field costRedispatchV", py_name="costRedispatchV", optional=True),
        DgsExactOptionalProperty("curativeLimP", "r", "Stored ElmSym field curativeLimP", py_name="curativeLimP", optional=True),
        DgsExactOptionalProperty("curativeLimQ", "r", "Stored ElmSym field curativeLimQ", py_name="curativeLimQ", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmSym field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("penaltyCosts_Q", "r", "Stored ElmSym field penaltyCosts_Q", py_name="penaltyCosts_Q", optional=True),
        DgsExactOptionalProperty("lambda", "r", "Stored ElmSym field lambda", py_name="lambda_", optional=True),
        DgsExactOptionalProperty("beta", "r", "Stored ElmSym field beta", py_name="beta", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "Stored ElmSym field dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "Stored ElmSym field dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "Stored ElmSym field dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "Stored ElmSym field dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "Stored ElmSym field dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmSym field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmSym field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("bus1", "p", "Stored ElmSym reference bus1", py_name="bus1", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmSym reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmSym reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmSym reference pOperator", py_name="pOperator", optional=True),
        DgsProperty("pStoch", "p", "Stored ElmSym reference pStoch", py_name="pStoch", optional=True),
        DgsProperty("pStorage", "p", "Stored ElmSym reference pStorage", py_name="pStorage", optional=True),
        DgsProperty("efficiencyCurveGen", "p", "Stored ElmSym reference efficiencyCurveGen", py_name="efficiencyCurveGen", optional=True),
        DgsProperty("efficiencyCurveConsum", "p", "Stored ElmSym reference efficiencyCurveConsum", py_name="efficiencyCurveConsum", optional=True),
        DgsProperty("pOpCostCurve", "p", "Stored ElmSym reference pOpCostCurve", py_name="pOpCostCurve", optional=True),
        DgsProperty("pQPcurve", "p", "Stored ElmSym reference pQPcurve", py_name="pQPcurve", optional=True),
        DgsProperty("pBMU", "p", "Stored ElmSym reference pBMU", py_name="pBMU", optional=True),
        DgsProperty("phmc", "p", "Stored ElmSym reference phmc", py_name="phmc", optional=True),
        DgsProperty("pFlicker", "p", "Stored ElmSym reference pFlicker", py_name="pFlicker", optional=True),
        DgsProperty("pGRStoch", "p", "Stored ElmSym reference pGRStoch", py_name="pGRStoch", optional=True),
        DgsProperty("pPowerCrv", "p", "Stored ElmSym reference pPowerCrv", py_name="pPowerCrv", optional=True),
        DgsProperty("pMeteostat", "p", "Stored ElmSym reference pMeteostat", py_name="pMeteostat", optional=True),
        DgsProperty("root_id", "p", "Stored ElmSym reference root_id", py_name="root_id", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "Stored ElmSym cimRdfId", py_name="cimRdfId", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "Stored ElmSym desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sOpComment", "a:2048", "Stored ElmSym sOpComment", py_name="sOpComment", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.ngnum: int = 1
        self.i_mot: int = 0
        self.chr_name: str = ""
        self.outserv: int = 0
        self.pgini: float = 0.0
        self.qgini: float = 0.0
        self.usetp: float = 0.0
        self.iv_mode: int = 0
        self.ip_mode: int | None = None
        self.mode_pgi: int | None = None
        self.mode_inp: str | None = None
        self.phiini: float | None = None
        self.aCategory: str | None = None
        self.aSubCategory: str | None = None
        self.q_min: float = 0.0
        self.q_max: float = 0.0
        self.Pmin_uc: float = 0.0
        self.Pmax_uc: float = 0.0
        self.iqtype: int = 0
        self.for_name: str = ""
        self.cCategory: str = ""
        self.cosgini: float = 0.0
        self.pf_recap: int = 0
        self.av_mode: str = ""
        self.ddroop: float | None = None
        self.phtech: int = 0
        self.ip_ctrl: int = 0
        self.c_pmod: str = ""
        self.pQlimType: str | None = None
        self.scaleQmin: float | None = None
        self.scaleQmax: float | None = None
        self.cgnd: int | None = None
        self.iintgnd: int | None = None
        self.resy: float | None = None
        self.xesy: float | None = None
        self.bus1n: str | None = None
        self.excitation_base_mode: str | None = None
        self.excitation_current_base: float | None = None
        self.excitation_voltage_base_ratio: float | None = None
        self.constant_field_voltage: float | None = None
        self.rated_field_voltage: float | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.iestp: int | None = None
        self.iestq: int | None = None
        self.i_spin: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.Pctrl: int | None = None
        self.i_prty: int | None = None
        self.i_cap: int | None = None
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
        self.ignd: int | None = None
        self.iAstabint: int | None = None
        self.i_avr: int | None = None
        self.priority: int | None = None
        self.fixed: int | None = None
        self.dispatch: int | None = None
        self.iWindGen: int | None = None
        self.outServPzero: int | None = None
        self.drawInrush: int | None = None
        self.drawStall: int | None = None
        self.iHmcType: int | None = None
        self.cosimModel: int | None = None
        self.isCtrlPplacement: int | None = None
        self.stowind: int | None = None
        self.iopt_windm: int | None = None
        self.windspeed: float | None = None
        self.costp: float | None = None
        self.usp_max: float | None = None
        self.usp_min: float | None = None
        self.dsecres: float | None = None
        self.smoothfac: float | None = None
        self.smoothfac_Q: float | None = None
        self.P_min: float | None = None
        self.pmaxratf: float | None = None
        self.pG: float | None = None
        self.Kpf: float | None = None
        self.Jme: float | None = None
        self.gratio: float | None = None
        self.mdmex: float | None = None
        self.mdmlp: float | None = None
        self.rf_st: float | None = None
        self.speed_th: float | None = None
        self.speedinit: float | None = None
        self.Tstart: float | None = None
        self.availFactor: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.dphi: float | None = None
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
        self.lambda_: float | None = None
        self.beta: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.bus1: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pStoch: str | None = None
        self.pStorage: str | None = None
        self.efficiencyCurveGen: str | None = None
        self.efficiencyCurveConsum: str | None = None
        self.pOpCostCurve: str | None = None
        self.pQPcurve: str | None = None
        self.pBMU: str | None = None
        self.phmc: str | None = None
        self.pFlicker: str | None = None
        self.pGRStoch: str | None = None
        self.pPowerCrv: str | None = None
        self.pMeteostat: str | None = None
        self.root_id: str | None = None
        self.cimRdfId: str | None = None
        self.desc: str | None = None
        self.sOpComment: str | None = None
        self.pfd_vectors: dict[str, list[float]] = dict()
        self.cap_P: list[float] = list()
        self.cap_Qmn: list[float] = list()
        self.cap_Qmx: list[float] = list()
        self.pCharYrMW: list[str | None] = list()
        self.pCharYrWS: list[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> "ElmSym":
        """Read machine settings and any exported capability vectors.

        :param line: Raw DGS row.
        :param header_map: DGS field-to-column mapping.
        :return: Parsed machine.
        """
        obj: ElmSym = super().parse_line(line, header_map)
        parts: List[str] = split_dgs_line(line)
        for name in obj.pfd_vector_names:
            if f"{name}:SIZEROW" in header_map:
                obj.pfd_vectors[name] = parse_dgs_bounded_float_vector(parts, header_map, name, len(header_map))
            else:
                pass
        obj.cap_P = obj.pfd_vectors.get("cap_P", list())
        obj.cap_Qmn = obj.pfd_vectors.get("cap_Qmn", list())
        obj.cap_Qmx = obj.pfd_vectors.get("cap_Qmx", list())
        obj.pCharYrMW = parse_dgs_reference_vector(parts, header_map, "pCharYrMW")
        obj.pCharYrWS = parse_dgs_reference_vector(parts, header_map, "pCharYrWS")
        return obj
