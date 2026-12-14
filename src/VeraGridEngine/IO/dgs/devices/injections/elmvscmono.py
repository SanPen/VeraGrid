# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmVscmono(DGSElement):
    """Represent one native two-terminal monopolar voltage-source converter."""

    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "for_name",
        "fold_id",
        "c_pmod",
        "outserv",
        "Unom",
        "usetp",
        "psetp",
        "qsetp",
        "Pnold",
        "P_max",
        "Snom",
        "Pcu",
        "uk",
        "Rarm",
        "Larm",
        "mmcCmod",
        "NmmcSM",
        "MmmcSM",
        "iZarmDCside",
        "swtLossFactor",
        "resLossFactor",
        "usetpdc",
        "Unomdc",
        "vsctype",
        "Cdc",
        "i_acdc",
        "phisetp",
        "i_ctrl",
        "i_mod",
        "iVIsource",
        "iVacMax",
        "Rac",
        "Lac",
        "Rdc",
        "Ldc",
        "Pmmax",
        "Kd",
        "Td",
        "Kq",
        "Tq",
        "i_det",
        "m_p_busac",
        "m_q_busac",
        "m_p_busdc",
        "m_q_busdc",
        "chr_name",
        "dat_src",
        "gnrl_modby",
        "aCategory",
        "aSubCategory",
        "sernum",
        "manuf",
        "commissionDate",
        "appr_modby",
        "psutype",
        "iSchemeStatus",
        "iZoneBus",
        "iAreaBus",
        "nparnum",
        "iQorient",
        "ctrlStruct",
        "iPphidrp",
        "considerPset",
        "ivacdroop",
        "pf_recap",
        "idroop",
        "iPpart",
        "priority",
        "iThiPWM",
        "icurref",
        "considerAddz0",
        "islandOper",
        "iArmFilt",
        "mmcModel",
        "mmcModType",
        "sampling",
        "iShcModel",
        "shcDeadband",
        "constr",
        "appr_status",
        "iconfed",
        "iNoShcContr",
        "searchBlockTrf",
        "ictrltp",
        "iAstabint",
        "iWindGen",
        "isOpfCtrlP",
        "isOpfCtrlQ",
        "isLimPminOPF",
        "isLimPmaxOPF",
        "isLimQminOPF",
        "isLimQmaxOPF",
        "isCtrlP",
        "isCtrlQ",
        "isLimPmin",
        "isLimPmax",
        "isLimQmin",
        "isLimQmax",
        "isCtrlFixedToLdfVal",
        "ctrlUsageP",
        "ctrlUsageQ",
        "isConsCostOp_Q",
        "iInterPol_Q",
        "polyDegree_Q",
        "discMethCostOp_Q",
        "isConsCostsRedispatch",
        "consCostsRedispatchQ",
        "refValueQ",
        "refValueV",
        "Pmax_uc",
        "Pmin_uc",
        "Kpphi",
        "ddroop",
        "pmsetp",
        "pmd_max",
        "pmd_min",
        "pmq_max",
        "pmq_min",
        "usp_max",
        "usp_min",
        "pfsetp",
        "K",
        "Kpf",
        "Kpart",
        "r1hmc",
        "x1hmc",
        "r2hmc",
        "x2hmc",
        "r0hmc",
        "x0hmc",
        "P1hrm",
        "Q1hrm",
        "u1hrm",
        "fmod",
        "Ron",
        "Goff",
        "Cvalve",
        "Gvalve",
        "R0toR1",
        "X0toX1",
        "Tdeadtime",
        "Xd",
        "Lfilt",
        "Cfilt",
        "mmcGcap",
        "Rdon",
        "Gdoff",
        "fmodMmc",
        "R0toR1ac",
        "X0toX1ac",
        "q_max",
        "q_min",
        "r0",
        "x0",
        "r2",
        "x2",
        "Ikss",
        "Iks",
        "rtox",
        "Kfactor",
        "imax",
        "uDeadband",
        "r2shc",
        "x2shc",
        "smoothfac_Q",
        "GPSlat",
        "GPSlon",
        "Tsampling",
        "scaleQmin",
        "scaleQmax",
        "Ikss2PF",
        "Ikss1PF",
        "Ikss3PF",
        "IkPFmax",
        "IkPFmin",
        "r2iec",
        "x2iec",
        "r0iec",
        "x0iec",
        "penaltyCosts",
        "curativeLimP",
        "curativeLimQ",
        "curativeCosts",
        "penaltyCosts_Q",
        "targetQ",
        "targetV",
        "fixedCostsSetpChangeQ",
        "costRedispatchV",
        "costRedispatchQ",
        "gnrl_modif",
        "appr_modif",
        "root_id",
        "busac",
        "busdc",
        "p_uctrl",
        "p_uctrldc",
        "p_pctrl",
        "p_b1phiu",
        "p_b2phiu",
        "p_pmeas",
        "phmc",
        "phmcv",
        "fcharr1",
        "fcharx1",
        "fcharr2",
        "fcharx2",
        "fcharr0",
        "fcharx0",
        "pFlicker",
        "pSubModel",
        "pQlimType",
        "doc_id",
        "pOwner",
        "pOperator",
    )

    element_type = "ElmVscmono"
    properties_list = [
        DgsProperty("c_pmod", "p", "Assigned composite dynamic model", py_name="c_pmod", optional=True),
        DgsProperty("FID", "a:40", "Unique identifier", py_name="ID"),
        DgsProperty("OP", "a:1", "DGS operation marker", py_name="OP"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("for_name", "a:100", "Foreign key", py_name="for_name"),
        DgsProperty("fold_id", "p", "Parent folder", py_name="fold_id"),
        DgsProperty("outserv", "i", "Out-of-service flag", py_name="outserv"),
        DgsProperty("Unom", "r", "Nominal converter voltage in kV", py_name="Unom"),
        DgsProperty("usetp", "r", "Voltage setpoint in p.u.", py_name="usetp"),
        DgsProperty("psetp", "r", "Active-power setpoint in MW", py_name="psetp"),
        DgsProperty("qsetp", "r", "Reactive-power setpoint in MVAr", py_name="qsetp"),
        DgsProperty("Pnold", "r", "No-load loss in kW", py_name="Pnold"),
        DgsProperty("P_max", "r", "Maximum active power in MW", py_name="P_max"),
        DgsProperty("Snom", "r", "Rated converter power in MVA", py_name="Snom", optional=True),
        DgsProperty("Pcu", "r", "Series-reactor copper losses in kW", py_name="Pcu", optional=True),
        DgsProperty("uk", "r", "Series-reactor short-circuit voltage in percent", py_name="uk", optional=True),
        DgsProperty("Rarm", "r", "MMC arm-reactor resistance in ohm", py_name="Rarm", optional=True),
        DgsProperty("Larm", "r", "MMC arm-reactor inductance in mH", py_name="Larm", optional=True),
        DgsProperty("mmcCmod", "r", "MMC submodule capacitance in uF", py_name="mmcCmod", optional=True),
        DgsProperty("NmmcSM", "i", "Number of MMC submodules per arm", py_name="NmmcSM", optional=True),
        DgsProperty("MmmcSM", "i", "Legacy MMC submodule count", py_name="MmmcSM", optional=True),
        DgsProperty("iZarmDCside", "i", "Place MMC arm reactor on the DC side", py_name="iZarmDCside", optional=True),
        DgsProperty("swtLossFactor", "r", "Switching loss factor in kW/A", py_name="swtLossFactor", optional=True),
        DgsProperty("resLossFactor", "r", "Resistive loss factor in ohm", py_name="resLossFactor", optional=True),
        DgsProperty("usetpdc", "r", "DC voltage setpoint in p.u.", py_name="usetpdc", optional=True),
        DgsProperty("Unomdc", "r", "Nominal DC voltage in kV", py_name="Unomdc", optional=True),
        DgsProperty("vsctype", "i", "Native converter topology selector", py_name="vsctype", optional=True),
        DgsProperty("Cdc", "r", "Two-level DC-link capacitance in uF", py_name="Cdc", optional=True),
        DgsProperty("i_acdc", "i", "Native AC/DC control-mode selector", py_name="i_acdc"),
        DgsProperty("phisetp", "r", "AC terminal phase setpoint in degrees", py_name="phisetp", optional=True),
        DgsProperty("i_ctrl", "i", "Use integrated current controller", py_name="i_ctrl", optional=True),
        DgsProperty("i_mod", "i", "Native modulation selector", py_name="i_mod", optional=True),
        DgsProperty("iVIsource", "i", "Independent AC and DC voltage/current source model", py_name="iVIsource", optional=True),
        DgsProperty("iVacMax", "i", "Consider modulation index limit", py_name="iVacMax", optional=True),
        DgsProperty("Rac", "r", "Independent AC source resistance in ohm", py_name="Rac", optional=True),
        DgsProperty("Lac", "r", "Independent AC source inductance in mH", py_name="Lac", optional=True),
        DgsProperty("Rdc", "r", "Independent DC source resistance in ohm", py_name="Rdc", optional=True),
        DgsProperty("Ldc", "r", "Independent DC source inductance in mH", py_name="Ldc", optional=True),
        DgsProperty("Pmmax", "r", "Maximum PWM factor", py_name="Pmmax", optional=True),
        DgsProperty("Kd", "r", "Integrated current controller d-axis proportional gain", py_name="Kd", optional=True),
        DgsProperty("Td", "r", "Integrated current controller d-axis integration time constant", py_name="Td", optional=True),
        DgsProperty("Kq", "r", "Integrated current controller q-axis proportional gain", py_name="Kq", optional=True),
        DgsProperty("Tq", "r", "Integrated current controller q-axis integration time constant", py_name="Tq", optional=True),
        DgsProperty("i_det", "i", "Native two-level EMT model selector", py_name="i_det", optional=True),
        DgsProperty(
            "m:P:busac", "r", "Optional solved AC active-power evidence in MW",
            py_name="m_p_busac", optional=True,
        ),
        DgsProperty(
            "m:Q:busac", "r", "Optional solved AC reactive-power evidence in MVAr",
            py_name="m_q_busac", optional=True,
        ),
        DgsProperty(
            "m:P:busdc", "r", "Optional solved DC active-power evidence in MW",
            py_name="m_p_busdc", optional=True,
        ),
        DgsProperty(
            "m:Q:busdc", "r", "Optional solved DC reactive-power evidence in MVAr",
            py_name="m_q_busdc", optional=True,
        ),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored ElmVscmono field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored ElmVscmono field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored ElmVscmono field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("aCategory", "a:40", "Stored ElmVscmono field aCategory", py_name="aCategory", optional=True),
        DgsExactOptionalProperty("aSubCategory", "a:40", "Stored ElmVscmono field aSubCategory", py_name="aSubCategory", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "Stored ElmVscmono field sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("manuf", "a:40", "Stored ElmVscmono field manuf", py_name="manuf", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "Stored ElmVscmono field commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "Stored ElmVscmono field appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("psutype", "a:8", "Stored ElmVscmono field psutype", py_name="psutype", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored ElmVscmono field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("iZoneBus", "i", "Stored ElmVscmono field iZoneBus", py_name="iZoneBus", optional=True),
        DgsExactOptionalProperty("iAreaBus", "i", "Stored ElmVscmono field iAreaBus", py_name="iAreaBus", optional=True),
        DgsExactOptionalProperty("nparnum", "i", "Stored ElmVscmono field nparnum", py_name="nparnum", optional=True),
        DgsExactOptionalProperty("iQorient", "i", "Stored ElmVscmono field iQorient", py_name="iQorient", optional=True),
        DgsExactOptionalProperty("ctrlStruct", "i", "Stored ElmVscmono field ctrlStruct", py_name="ctrlStruct", optional=True),
        DgsExactOptionalProperty("iPphidrp", "i", "Stored ElmVscmono field iPphidrp", py_name="iPphidrp", optional=True),
        DgsExactOptionalProperty("considerPset", "i", "Stored ElmVscmono field considerPset", py_name="considerPset", optional=True),
        DgsExactOptionalProperty("ivacdroop", "i", "Stored ElmVscmono field ivacdroop", py_name="ivacdroop", optional=True),
        DgsExactOptionalProperty("pf_recap", "i", "Stored ElmVscmono field pf_recap", py_name="pf_recap", optional=True),
        DgsExactOptionalProperty("idroop", "i", "Stored ElmVscmono field idroop", py_name="idroop", optional=True),
        DgsExactOptionalProperty("iPpart", "i", "Stored ElmVscmono field iPpart", py_name="iPpart", optional=True),
        DgsExactOptionalProperty("priority", "i", "Stored ElmVscmono field priority", py_name="priority", optional=True),
        DgsExactOptionalProperty("iThiPWM", "i", "Stored ElmVscmono field iThiPWM", py_name="iThiPWM", optional=True),
        DgsExactOptionalProperty("icurref", "i", "Stored ElmVscmono field icurref", py_name="icurref", optional=True),
        DgsExactOptionalProperty("considerAddz0", "i", "Stored ElmVscmono field considerAddz0", py_name="considerAddz0", optional=True),
        DgsExactOptionalProperty("islandOper", "i", "Stored ElmVscmono field islandOper", py_name="islandOper", optional=True),
        DgsExactOptionalProperty("iArmFilt", "i", "Stored ElmVscmono field iArmFilt", py_name="iArmFilt", optional=True),
        DgsExactOptionalProperty("mmcModel", "i", "Stored ElmVscmono field mmcModel", py_name="mmcModel", optional=True),
        DgsExactOptionalProperty("mmcModType", "i", "Stored ElmVscmono field mmcModType", py_name="mmcModType", optional=True),
        DgsExactOptionalProperty("sampling", "i", "Stored ElmVscmono field sampling", py_name="sampling", optional=True),
        DgsExactOptionalProperty("iShcModel", "i", "Stored ElmVscmono field iShcModel", py_name="iShcModel", optional=True),
        DgsExactOptionalProperty("shcDeadband", "i", "Stored ElmVscmono field shcDeadband", py_name="shcDeadband", optional=True),
        DgsExactOptionalProperty("constr", "i", "Stored ElmVscmono field constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "Stored ElmVscmono field appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iconfed", "i", "Stored ElmVscmono field iconfed", py_name="iconfed", optional=True),
        DgsExactOptionalProperty("iNoShcContr", "i", "Stored ElmVscmono field iNoShcContr", py_name="iNoShcContr", optional=True),
        DgsExactOptionalProperty("searchBlockTrf", "i", "Stored ElmVscmono field searchBlockTrf", py_name="searchBlockTrf", optional=True),
        DgsExactOptionalProperty("ictrltp", "i", "Stored ElmVscmono field ictrltp", py_name="ictrltp", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "Stored ElmVscmono field iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iWindGen", "i", "Stored ElmVscmono field iWindGen", py_name="iWindGen", optional=True),
        DgsExactOptionalProperty("isOpfCtrlP", "i", "Stored ElmVscmono field isOpfCtrlP", py_name="isOpfCtrlP", optional=True),
        DgsExactOptionalProperty("isOpfCtrlQ", "i", "Stored ElmVscmono field isOpfCtrlQ", py_name="isOpfCtrlQ", optional=True),
        DgsExactOptionalProperty("isLimPminOPF", "i", "Stored ElmVscmono field isLimPminOPF", py_name="isLimPminOPF", optional=True),
        DgsExactOptionalProperty("isLimPmaxOPF", "i", "Stored ElmVscmono field isLimPmaxOPF", py_name="isLimPmaxOPF", optional=True),
        DgsExactOptionalProperty("isLimQminOPF", "i", "Stored ElmVscmono field isLimQminOPF", py_name="isLimQminOPF", optional=True),
        DgsExactOptionalProperty("isLimQmaxOPF", "i", "Stored ElmVscmono field isLimQmaxOPF", py_name="isLimQmaxOPF", optional=True),
        DgsExactOptionalProperty("isCtrlP", "i", "Stored ElmVscmono field isCtrlP", py_name="isCtrlP", optional=True),
        DgsExactOptionalProperty("isCtrlQ", "i", "Stored ElmVscmono field isCtrlQ", py_name="isCtrlQ", optional=True),
        DgsExactOptionalProperty("isLimPmin", "i", "Stored ElmVscmono field isLimPmin", py_name="isLimPmin", optional=True),
        DgsExactOptionalProperty("isLimPmax", "i", "Stored ElmVscmono field isLimPmax", py_name="isLimPmax", optional=True),
        DgsExactOptionalProperty("isLimQmin", "i", "Stored ElmVscmono field isLimQmin", py_name="isLimQmin", optional=True),
        DgsExactOptionalProperty("isLimQmax", "i", "Stored ElmVscmono field isLimQmax", py_name="isLimQmax", optional=True),
        DgsExactOptionalProperty("isCtrlFixedToLdfVal", "i", "Stored ElmVscmono field isCtrlFixedToLdfVal", py_name="isCtrlFixedToLdfVal", optional=True),
        DgsExactOptionalProperty("ctrlUsageP", "i", "Stored ElmVscmono field ctrlUsageP", py_name="ctrlUsageP", optional=True),
        DgsExactOptionalProperty("ctrlUsageQ", "i", "Stored ElmVscmono field ctrlUsageQ", py_name="ctrlUsageQ", optional=True),
        DgsExactOptionalProperty("isConsCostOp_Q", "i", "Stored ElmVscmono field isConsCostOp_Q", py_name="isConsCostOp_Q", optional=True),
        DgsExactOptionalProperty("iInterPol_Q", "i", "Stored ElmVscmono field iInterPol_Q", py_name="iInterPol_Q", optional=True),
        DgsExactOptionalProperty("polyDegree_Q", "i", "Stored ElmVscmono field polyDegree_Q", py_name="polyDegree_Q", optional=True),
        DgsExactOptionalProperty("discMethCostOp_Q", "i", "Stored ElmVscmono field discMethCostOp_Q", py_name="discMethCostOp_Q", optional=True),
        DgsExactOptionalProperty("isConsCostsRedispatch", "i", "Stored ElmVscmono field isConsCostsRedispatch", py_name="isConsCostsRedispatch", optional=True),
        DgsExactOptionalProperty("consCostsRedispatchQ", "i", "Stored ElmVscmono field consCostsRedispatchQ", py_name="consCostsRedispatchQ", optional=True),
        DgsExactOptionalProperty("refValueQ", "i", "Stored ElmVscmono field refValueQ", py_name="refValueQ", optional=True),
        DgsExactOptionalProperty("refValueV", "i", "Stored ElmVscmono field refValueV", py_name="refValueV", optional=True),
        DgsExactOptionalProperty("Pmax_uc", "r", "Stored ElmVscmono field Pmax_uc", py_name="Pmax_uc", optional=True),
        DgsExactOptionalProperty("Pmin_uc", "r", "Stored ElmVscmono field Pmin_uc", py_name="Pmin_uc", optional=True),
        DgsExactOptionalProperty("Kpphi", "r", "Stored ElmVscmono field Kpphi", py_name="Kpphi", optional=True),
        DgsExactOptionalProperty("ddroop", "r", "Stored ElmVscmono field ddroop", py_name="ddroop", optional=True),
        DgsExactOptionalProperty("pmsetp", "r", "Stored ElmVscmono field pmsetp", py_name="pmsetp", optional=True),
        DgsExactOptionalProperty("pmd_max", "r", "Stored ElmVscmono field pmd_max", py_name="pmd_max", optional=True),
        DgsExactOptionalProperty("pmd_min", "r", "Stored ElmVscmono field pmd_min", py_name="pmd_min", optional=True),
        DgsExactOptionalProperty("pmq_max", "r", "Stored ElmVscmono field pmq_max", py_name="pmq_max", optional=True),
        DgsExactOptionalProperty("pmq_min", "r", "Stored ElmVscmono field pmq_min", py_name="pmq_min", optional=True),
        DgsExactOptionalProperty("usp_max", "r", "Stored ElmVscmono field usp_max", py_name="usp_max", optional=True),
        DgsExactOptionalProperty("usp_min", "r", "Stored ElmVscmono field usp_min", py_name="usp_min", optional=True),
        DgsExactOptionalProperty("pfsetp", "r", "Stored ElmVscmono field pfsetp", py_name="pfsetp", optional=True),
        DgsExactOptionalProperty("K", "r", "Stored ElmVscmono field K", py_name="K", optional=True),
        DgsExactOptionalProperty("Kpf", "r", "Stored ElmVscmono field Kpf", py_name="Kpf", optional=True),
        DgsExactOptionalProperty("Kpart", "r", "Stored ElmVscmono field Kpart", py_name="Kpart", optional=True),
        DgsExactOptionalProperty("r1hmc", "r", "Stored ElmVscmono field r1hmc", py_name="r1hmc", optional=True),
        DgsExactOptionalProperty("x1hmc", "r", "Stored ElmVscmono field x1hmc", py_name="x1hmc", optional=True),
        DgsExactOptionalProperty("r2hmc", "r", "Stored ElmVscmono field r2hmc", py_name="r2hmc", optional=True),
        DgsExactOptionalProperty("x2hmc", "r", "Stored ElmVscmono field x2hmc", py_name="x2hmc", optional=True),
        DgsExactOptionalProperty("r0hmc", "r", "Stored ElmVscmono field r0hmc", py_name="r0hmc", optional=True),
        DgsExactOptionalProperty("x0hmc", "r", "Stored ElmVscmono field x0hmc", py_name="x0hmc", optional=True),
        DgsExactOptionalProperty("P1hrm", "r", "Stored ElmVscmono field P1hrm", py_name="P1hrm", optional=True),
        DgsExactOptionalProperty("Q1hrm", "r", "Stored ElmVscmono field Q1hrm", py_name="Q1hrm", optional=True),
        DgsExactOptionalProperty("u1hrm", "r", "Stored ElmVscmono field u1hrm", py_name="u1hrm", optional=True),
        DgsExactOptionalProperty("fmod", "r", "Stored ElmVscmono field fmod", py_name="fmod", optional=True),
        DgsExactOptionalProperty("Ron", "r", "Stored ElmVscmono field Ron", py_name="Ron", optional=True),
        DgsExactOptionalProperty("Goff", "r", "Stored ElmVscmono field Goff", py_name="Goff", optional=True),
        DgsExactOptionalProperty("Cvalve", "r", "Stored ElmVscmono field Cvalve", py_name="Cvalve", optional=True),
        DgsExactOptionalProperty("Gvalve", "r", "Stored ElmVscmono field Gvalve", py_name="Gvalve", optional=True),
        DgsExactOptionalProperty("R0toR1", "r", "Stored ElmVscmono field R0toR1", py_name="R0toR1", optional=True),
        DgsExactOptionalProperty("X0toX1", "r", "Stored ElmVscmono field X0toX1", py_name="X0toX1", optional=True),
        DgsExactOptionalProperty("Tdeadtime", "r", "Stored ElmVscmono field Tdeadtime", py_name="Tdeadtime", optional=True),
        DgsExactOptionalProperty("Xd", "r", "Stored ElmVscmono field Xd", py_name="Xd", optional=True),
        DgsExactOptionalProperty("Lfilt", "r", "Stored ElmVscmono field Lfilt", py_name="Lfilt", optional=True),
        DgsExactOptionalProperty("Cfilt", "r", "Stored ElmVscmono field Cfilt", py_name="Cfilt", optional=True),
        DgsExactOptionalProperty("mmcGcap", "r", "Stored ElmVscmono field mmcGcap", py_name="mmcGcap", optional=True),
        DgsExactOptionalProperty("Rdon", "r", "Stored ElmVscmono field Rdon", py_name="Rdon", optional=True),
        DgsExactOptionalProperty("Gdoff", "r", "Stored ElmVscmono field Gdoff", py_name="Gdoff", optional=True),
        DgsExactOptionalProperty("fmodMmc", "r", "Stored ElmVscmono field fmodMmc", py_name="fmodMmc", optional=True),
        DgsExactOptionalProperty("R0toR1ac", "r", "Stored ElmVscmono field R0toR1ac", py_name="R0toR1ac", optional=True),
        DgsExactOptionalProperty("X0toX1ac", "r", "Stored ElmVscmono field X0toX1ac", py_name="X0toX1ac", optional=True),
        DgsExactOptionalProperty("q_max", "r", "Stored ElmVscmono field q_max", py_name="q_max", optional=True),
        DgsExactOptionalProperty("q_min", "r", "Stored ElmVscmono field q_min", py_name="q_min", optional=True),
        DgsExactOptionalProperty("r0", "r", "Stored ElmVscmono field r0", py_name="r0", optional=True),
        DgsExactOptionalProperty("x0", "r", "Stored ElmVscmono field x0", py_name="x0", optional=True),
        DgsExactOptionalProperty("r2", "r", "Stored ElmVscmono field r2", py_name="r2", optional=True),
        DgsExactOptionalProperty("x2", "r", "Stored ElmVscmono field x2", py_name="x2", optional=True),
        DgsExactOptionalProperty("Ikss", "r", "Stored ElmVscmono field Ikss", py_name="Ikss", optional=True),
        DgsExactOptionalProperty("Iks", "r", "Stored ElmVscmono field Iks", py_name="Iks", optional=True),
        DgsExactOptionalProperty("rtox", "r", "Stored ElmVscmono field rtox", py_name="rtox", optional=True),
        DgsExactOptionalProperty("Kfactor", "r", "Stored ElmVscmono field Kfactor", py_name="Kfactor", optional=True),
        DgsExactOptionalProperty("imax", "r", "Stored ElmVscmono field imax", py_name="imax", optional=True),
        DgsExactOptionalProperty("uDeadband", "r", "Stored ElmVscmono field uDeadband", py_name="uDeadband", optional=True),
        DgsExactOptionalProperty("r2shc", "r", "Stored ElmVscmono field r2shc", py_name="r2shc", optional=True),
        DgsExactOptionalProperty("x2shc", "r", "Stored ElmVscmono field x2shc", py_name="x2shc", optional=True),
        DgsExactOptionalProperty("smoothfac_Q", "r", "Stored ElmVscmono field smoothfac_Q", py_name="smoothfac_Q", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "Stored ElmVscmono field GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "Stored ElmVscmono field GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("Tsampling", "r", "Stored ElmVscmono field Tsampling", py_name="Tsampling", optional=True),
        DgsExactOptionalProperty("scaleQmin", "r", "Stored ElmVscmono field scaleQmin", py_name="scaleQmin", optional=True),
        DgsExactOptionalProperty("scaleQmax", "r", "Stored ElmVscmono field scaleQmax", py_name="scaleQmax", optional=True),
        DgsExactOptionalProperty("Ikss2PF", "r", "Stored ElmVscmono field Ikss2PF", py_name="Ikss2PF", optional=True),
        DgsExactOptionalProperty("Ikss1PF", "r", "Stored ElmVscmono field Ikss1PF", py_name="Ikss1PF", optional=True),
        DgsExactOptionalProperty("Ikss3PF", "r", "Stored ElmVscmono field Ikss3PF", py_name="Ikss3PF", optional=True),
        DgsExactOptionalProperty("IkPFmax", "r", "Stored ElmVscmono field IkPFmax", py_name="IkPFmax", optional=True),
        DgsExactOptionalProperty("IkPFmin", "r", "Stored ElmVscmono field IkPFmin", py_name="IkPFmin", optional=True),
        DgsExactOptionalProperty("r2iec", "r", "Stored ElmVscmono field r2iec", py_name="r2iec", optional=True),
        DgsExactOptionalProperty("x2iec", "r", "Stored ElmVscmono field x2iec", py_name="x2iec", optional=True),
        DgsExactOptionalProperty("r0iec", "r", "Stored ElmVscmono field r0iec", py_name="r0iec", optional=True),
        DgsExactOptionalProperty("x0iec", "r", "Stored ElmVscmono field x0iec", py_name="x0iec", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "Stored ElmVscmono field penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("curativeLimP", "r", "Stored ElmVscmono field curativeLimP", py_name="curativeLimP", optional=True),
        DgsExactOptionalProperty("curativeLimQ", "r", "Stored ElmVscmono field curativeLimQ", py_name="curativeLimQ", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "Stored ElmVscmono field curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("penaltyCosts_Q", "r", "Stored ElmVscmono field penaltyCosts_Q", py_name="penaltyCosts_Q", optional=True),
        DgsExactOptionalProperty("targetQ", "r", "Stored ElmVscmono field targetQ", py_name="targetQ", optional=True),
        DgsExactOptionalProperty("targetV", "r", "Stored ElmVscmono field targetV", py_name="targetV", optional=True),
        DgsExactOptionalProperty("fixedCostsSetpChangeQ", "r", "Stored ElmVscmono field fixedCostsSetpChangeQ", py_name="fixedCostsSetpChangeQ", optional=True),
        DgsExactOptionalProperty("costRedispatchV", "r", "Stored ElmVscmono field costRedispatchV", py_name="costRedispatchV", optional=True),
        DgsExactOptionalProperty("costRedispatchQ", "r", "Stored ElmVscmono field costRedispatchQ", py_name="costRedispatchQ", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored ElmVscmono field gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "Stored ElmVscmono field appr_modif", py_name="appr_modif", optional=True),
        DgsProperty("root_id", "p", "Stored ElmVscmono reference root_id", py_name="root_id", optional=True),
        DgsProperty("busac", "p", "Stored ElmVscmono reference busac", py_name="busac", optional=True),
        DgsProperty("busdc", "p", "Stored ElmVscmono reference busdc", py_name="busdc", optional=True),
        DgsProperty("p_uctrl", "p", "Stored ElmVscmono reference p_uctrl", py_name="p_uctrl", optional=True),
        DgsProperty("p_uctrldc", "p", "Stored ElmVscmono reference p_uctrldc", py_name="p_uctrldc", optional=True),
        DgsProperty("p_pctrl", "p", "Stored ElmVscmono reference p_pctrl", py_name="p_pctrl", optional=True),
        DgsProperty("p_b1phiu", "p", "Stored ElmVscmono reference p_b1phiu", py_name="p_b1phiu", optional=True),
        DgsProperty("p_b2phiu", "p", "Stored ElmVscmono reference p_b2phiu", py_name="p_b2phiu", optional=True),
        DgsProperty("p_pmeas", "p", "Stored ElmVscmono reference p_pmeas", py_name="p_pmeas", optional=True),
        DgsProperty("phmc", "p", "Stored ElmVscmono reference phmc", py_name="phmc", optional=True),
        DgsProperty("phmcv", "p", "Stored ElmVscmono reference phmcv", py_name="phmcv", optional=True),
        DgsProperty("fcharr1", "p", "Stored ElmVscmono reference fcharr1", py_name="fcharr1", optional=True),
        DgsProperty("fcharx1", "p", "Stored ElmVscmono reference fcharx1", py_name="fcharx1", optional=True),
        DgsProperty("fcharr2", "p", "Stored ElmVscmono reference fcharr2", py_name="fcharr2", optional=True),
        DgsProperty("fcharx2", "p", "Stored ElmVscmono reference fcharx2", py_name="fcharx2", optional=True),
        DgsProperty("fcharr0", "p", "Stored ElmVscmono reference fcharr0", py_name="fcharr0", optional=True),
        DgsProperty("fcharx0", "p", "Stored ElmVscmono reference fcharx0", py_name="fcharx0", optional=True),
        DgsProperty("pFlicker", "p", "Stored ElmVscmono reference pFlicker", py_name="pFlicker", optional=True),
        DgsProperty("pSubModel", "p", "Stored ElmVscmono reference pSubModel", py_name="pSubModel", optional=True),
        DgsProperty("pQlimType", "p", "Stored ElmVscmono reference pQlimType", py_name="pQlimType", optional=True),
        DgsProperty("doc_id", "p", "Stored ElmVscmono reference doc_id", py_name="doc_id", optional=True),
        DgsProperty("pOwner", "p", "Stored ElmVscmono reference pOwner", py_name="pOwner", optional=True),
        DgsProperty("pOperator", "p", "Stored ElmVscmono reference pOperator", py_name="pOperator", optional=True),
    ]

    def __init__(self) -> None:
        self.c_pmod: str | None = None
        """Initialize one empty typed monopolar converter row.

        :return: None.
        """
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.for_name: str = ""
        self.fold_id: str = ""
        self.outserv: int = 0
        self.Unom: float = 0.0
        self.usetp: float = 1.0
        self.psetp: float = 0.0
        self.qsetp: float = 0.0
        self.Pnold: float = 0.0
        self.P_max: float = 0.0
        self.Snom: float | None = None
        self.Pcu: float | None = None
        self.uk: float | None = None
        self.Rarm: float | None = None
        self.Larm: float | None = None
        self.mmcCmod: float | None = None
        self.NmmcSM: int | None = None
        self.MmmcSM: int | None = None
        self.iZarmDCside: int | None = None
        self.swtLossFactor: float | None = None
        self.resLossFactor: float | None = None
        self.usetpdc: float | None = None
        self.Unomdc: float | None = None
        self.vsctype: int | None = None
        self.Cdc: float | None = None
        self.i_acdc: int = 5
        self.phisetp: float | None = None
        self.i_ctrl: int | None = None
        self.i_mod: int | None = None
        self.iVIsource: int | None = None
        self.iVacMax: int | None = None
        self.Rac: float | None = None
        self.Lac: float | None = None
        self.Rdc: float | None = None
        self.Ldc: float | None = None
        self.Pmmax: float | None = None
        self.Kd: float | None = None
        self.Td: float | None = None
        self.Kq: float | None = None
        self.Tq: float | None = None
        self.i_det: int | None = None
        self.m_p_busac: float | None = None
        self.m_q_busac: float | None = None
        self.m_p_busdc: float | None = None
        self.m_q_busdc: float | None = None
        self.chr_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.aCategory: str | None = None
        self.aSubCategory: str | None = None
        self.sernum: str | None = None
        self.manuf: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.psutype: str | None = None
        self.iSchemeStatus: int | None = None
        self.iZoneBus: int | None = None
        self.iAreaBus: int | None = None
        self.nparnum: int | None = None
        self.iQorient: int | None = None
        self.ctrlStruct: int | None = None
        self.iPphidrp: int | None = None
        self.considerPset: int | None = None
        self.ivacdroop: int | None = None
        self.pf_recap: int | None = None
        self.idroop: int | None = None
        self.iPpart: int | None = None
        self.priority: int | None = None
        self.iThiPWM: int | None = None
        self.icurref: int | None = None
        self.considerAddz0: int | None = None
        self.islandOper: int | None = None
        self.iArmFilt: int | None = None
        self.mmcModel: int | None = None
        self.mmcModType: int | None = None
        self.sampling: int | None = None
        self.iShcModel: int | None = None
        self.shcDeadband: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iconfed: int | None = None
        self.iNoShcContr: int | None = None
        self.searchBlockTrf: int | None = None
        self.ictrltp: int | None = None
        self.iAstabint: int | None = None
        self.iWindGen: int | None = None
        self.isOpfCtrlP: int | None = None
        self.isOpfCtrlQ: int | None = None
        self.isLimPminOPF: int | None = None
        self.isLimPmaxOPF: int | None = None
        self.isLimQminOPF: int | None = None
        self.isLimQmaxOPF: int | None = None
        self.isCtrlP: int | None = None
        self.isCtrlQ: int | None = None
        self.isLimPmin: int | None = None
        self.isLimPmax: int | None = None
        self.isLimQmin: int | None = None
        self.isLimQmax: int | None = None
        self.isCtrlFixedToLdfVal: int | None = None
        self.ctrlUsageP: int | None = None
        self.ctrlUsageQ: int | None = None
        self.isConsCostOp_Q: int | None = None
        self.iInterPol_Q: int | None = None
        self.polyDegree_Q: int | None = None
        self.discMethCostOp_Q: int | None = None
        self.isConsCostsRedispatch: int | None = None
        self.consCostsRedispatchQ: int | None = None
        self.refValueQ: int | None = None
        self.refValueV: int | None = None
        self.Pmax_uc: float | None = None
        self.Pmin_uc: float | None = None
        self.Kpphi: float | None = None
        self.ddroop: float | None = None
        self.pmsetp: float | None = None
        self.pmd_max: float | None = None
        self.pmd_min: float | None = None
        self.pmq_max: float | None = None
        self.pmq_min: float | None = None
        self.usp_max: float | None = None
        self.usp_min: float | None = None
        self.pfsetp: float | None = None
        self.K: float | None = None
        self.Kpf: float | None = None
        self.Kpart: float | None = None
        self.r1hmc: float | None = None
        self.x1hmc: float | None = None
        self.r2hmc: float | None = None
        self.x2hmc: float | None = None
        self.r0hmc: float | None = None
        self.x0hmc: float | None = None
        self.P1hrm: float | None = None
        self.Q1hrm: float | None = None
        self.u1hrm: float | None = None
        self.fmod: float | None = None
        self.Ron: float | None = None
        self.Goff: float | None = None
        self.Cvalve: float | None = None
        self.Gvalve: float | None = None
        self.R0toR1: float | None = None
        self.X0toX1: float | None = None
        self.Tdeadtime: float | None = None
        self.Xd: float | None = None
        self.Lfilt: float | None = None
        self.Cfilt: float | None = None
        self.mmcGcap: float | None = None
        self.Rdon: float | None = None
        self.Gdoff: float | None = None
        self.fmodMmc: float | None = None
        self.R0toR1ac: float | None = None
        self.X0toX1ac: float | None = None
        self.q_max: float | None = None
        self.q_min: float | None = None
        self.r0: float | None = None
        self.x0: float | None = None
        self.r2: float | None = None
        self.x2: float | None = None
        self.Ikss: float | None = None
        self.Iks: float | None = None
        self.rtox: float | None = None
        self.Kfactor: float | None = None
        self.imax: float | None = None
        self.uDeadband: float | None = None
        self.r2shc: float | None = None
        self.x2shc: float | None = None
        self.smoothfac_Q: float | None = None
        self.GPSlat: float | None = None
        self.GPSlon: float | None = None
        self.Tsampling: float | None = None
        self.scaleQmin: float | None = None
        self.scaleQmax: float | None = None
        self.Ikss2PF: float | None = None
        self.Ikss1PF: float | None = None
        self.Ikss3PF: float | None = None
        self.IkPFmax: float | None = None
        self.IkPFmin: float | None = None
        self.r2iec: float | None = None
        self.x2iec: float | None = None
        self.r0iec: float | None = None
        self.x0iec: float | None = None
        self.penaltyCosts: float | None = None
        self.curativeLimP: float | None = None
        self.curativeLimQ: float | None = None
        self.curativeCosts: float | None = None
        self.penaltyCosts_Q: float | None = None
        self.targetQ: float | None = None
        self.targetV: float | None = None
        self.fixedCostsSetpChangeQ: float | None = None
        self.costRedispatchV: float | None = None
        self.costRedispatchQ: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.root_id: str | None = None
        self.busac: str | None = None
        self.busdc: str | None = None
        self.p_uctrl: str | None = None
        self.p_uctrldc: str | None = None
        self.p_pctrl: str | None = None
        self.p_b1phiu: str | None = None
        self.p_b2phiu: str | None = None
        self.p_pmeas: str | None = None
        self.phmc: str | None = None
        self.phmcv: str | None = None
        self.fcharr1: str | None = None
        self.fcharx1: str | None = None
        self.fcharr2: str | None = None
        self.fcharx2: str | None = None
        self.fcharr0: str | None = None
        self.fcharx0: str | None = None
        self.pFlicker: str | None = None
        self.pSubModel: str | None = None
        self.pQlimType: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
