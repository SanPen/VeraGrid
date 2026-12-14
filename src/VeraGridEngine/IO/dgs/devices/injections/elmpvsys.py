# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class ElmPvsys(DGSElement):
    """Photovoltaic system settings retained from PowerFactory."""

    __slots__ = ("ID", "loc_name", "fold_id", "typ_id", "bus1", "bus1n", "pQlimType", "pStoch",
                 "outserv", "ngnum", "npnum", "mode_inp", "sgn", "cosn", "pini", "qini", "cosini",
                 "scale0", "usetp", "usp_min", "usp_max", "q_min", "q_max", "Pmin_uc", "Pmax_uc",
                 "ip_ctrl", "iv_mode", "inveff", "orient", "tilt", "ghi", "dhi", "dni", "Tamb",
                 'root_id', 'phmc', 'fcharr1', 'fcharx1', 'fcharr2', 'fcharx2', 'fcharr0', 'fcharx0', 'pFlicker', 'pStorage', 'efficiencyCurveGen', 'efficiencyCurveConsum', 'pOpCostCurve', 'doc_id', 'pOwner', 'pOperator', 'pSubModel', 'pQPcurve', 'pQVcurve', 'pBMU', 'pGRStoch', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'timezone', 'psutype', 'sernum', 'commissionDate', 'appr_modby', 'iSchemeStatus', 'mode_pgi', 'pfrecap', 'iopt_loc', 'mount', 'iopt_rad', 'iopt_glo', 'iopt_dir', 'iopt_dif', 'iconfed', 'iNoShcContr', 'searchBlockTrf', 'iShcModel', 'shcDeadband', 'iearthed', 'pinput', 'qinput', 'icurref', 'iSimModel', 'iDelay', 'iUseZsr', 'iUseNegSeqAngle', 'ictpg', 'ictqg', 'iOPFCPmin', 'iOPFCPmax', 'iOPFCQmin', 'iOPFCQmax', 'isRPR', 'QtargetBase', 'iInterPol', 'polyDegree', 'isVRE', 'isCtrlP', 'isCtrlQ', 'isLimPmax', 'isLimPmin', 'isLimQmax', 'isLimQmin', 'isMustRunUC', 'isCtrlFixedToLdfVal', 'is4SpinReserve', 'allowConsumMode', 'isConsCostOp', 'discMethCostOp', 'numBreakpointsCostOp', 'isConsCostsRedispatch', 'isConsStartUpCost', 'isConsShutDownCost', 'isConstrRamp', 'isConstrUpDown', 'isDiscreteCtrlP', 'isPcurrAllowed', 'ctrlUsageP', 'ctrlUsageQ', 'iestp', 'iestq', 'constr', 'appr_status', 'iAstabint', 'iopt_tdr', 'priority', 'fixed', 'idisp', 'outServPzero', 'nphase', 'nneutral', 'isCtrlPplacement', 'pginirnd', 'Egpv', 'kt', 'shfdir', 'shfdiff', 'albedo', 'Skss', 'Sks', 'rtox', 'Kfactor', 'imax', 'uDeadband', 'r0', 'x0', 'r2', 'x2', 'r2shc', 'x2shc', 'tdss', 'tds', 'Sk', 'r1hmc', 'x1hmc', 'r2hmc', 'x2hmc', 'r0hmc', 'x0hmc', 'Kd', 'Kq', 'Td', 'Tq', 'uk', 'Pcu', 'R0toR1', 'X0toX1', 'umin', 'uonthr', 'Tondelay', 'Tdelay', 'Kp_pllu', 'Ki_pllu', 'T1_pllu', 'Kp_plli', 'Ki_plli', 'T1_plli', 'smoothfac', 'phiini', 'ddroop', 'dsecres', 'pmaxratf', 'Kpf', 'ddroopue', 'Qfu_min', 'Qfu_max', 'udeadbup', 'udeadblow', 'pf_under', 'pf_over', 'p_under', 'p_over', 'availFactor', 'GPSlat', 'GPSlon', 'Ikss3PF', 'Ikss2PF', 'Ikss1PF', 'IkPFmax', 'IkPFmin', 'r2iec', 'x2iec', 'r0iec', 'x0iec', 'QtargetRPR', 'genShiftKey', 'PminInv', 'PmaxInv', 'costCurtailment', 'penaltyCosts', 'fixedCosts', 'consumCosts', 'costRedispatchUp', 'costRedispatchDown', 'costRedispatchQ', 'cost_up', 'costColdStart', 'coldStartTime', 'costShutDown', 'limRampUp', 'limRampDown', 'limRampStartUp', 'limRampShutDown', 'minUpTime', 'minDownTime', 'curativeLimP', 'curativeLimQ', 'curativeCosts', 'scaleQmin', 'scaleQmax', 'dpl1', 'dpl2', 'dpl3', 'dpl4', 'dpl5', 'gnrl_modif', 'appr_modif', 'cpower', 'ccost', 'vecBreakpointsP', 'vecPowerRedispatchUp', 'vecCostRedispatchUp', 'vecPowerRedispatchDown', 'vecCostRedispatchDown', 'vecStartUpTimes', 'vecStartUpCosts', 'vecDiscreteCtrlPvals', 'cimRdfId', 'desc', 'sOpComment', "pfd_source_attributes", "raw_pfd_payload")
    element_type = "ElmPvsys"
    pfd_field_layout = [('loc_name', 200, 80), ('chr_name', 200, 40), ('for_name', 200, 100), ('dat_src', 200, 6), ('gnrl_modby', 200, 80), ('timezone', 200, 11), ('psutype', 200, 8), ('sernum', 200, 40), ('commissionDate', 200, 21), ('appr_modby', 200, 80), ('mode_inp', 200, 6), ('iSchemeStatus', 101, 0), ('outserv', 101, 0), ('ngnum', 101, 0), ('npnum', 101, 0), ('mode_pgi', 101, 0), ('pfrecap', 101, 0), ('iopt_loc', 101, 0), ('mount', 101, 0), ('iopt_rad', 101, 0), ('iopt_glo', 101, 0), ('iopt_dir', 101, 0), ('iopt_dif', 101, 0), ('iconfed', 101, 0), ('iNoShcContr', 101, 0), ('searchBlockTrf', 101, 0), ('iShcModel', 101, 0), ('shcDeadband', 101, 0), ('iearthed', 101, 0), ('pinput', 101, 0), ('qinput', 101, 0), ('icurref', 101, 0), ('iSimModel', 101, 0), ('iDelay', 101, 0), ('iUseZsr', 101, 0), ('iUseNegSeqAngle', 101, 0), ('ictpg', 101, 0), ('ictqg', 101, 0), ('iOPFCPmin', 101, 0), ('iOPFCPmax', 101, 0), ('iOPFCQmin', 101, 0), ('iOPFCQmax', 101, 0), ('isRPR', 101, 0), ('QtargetBase', 101, 0), ('iInterPol', 101, 0), ('polyDegree', 101, 0), ('isVRE', 101, 0), ('isCtrlP', 101, 0), ('isCtrlQ', 101, 0), ('isLimPmax', 101, 0), ('isLimPmin', 101, 0), ('isLimQmax', 101, 0), ('isLimQmin', 101, 0), ('isMustRunUC', 101, 0), ('isCtrlFixedToLdfVal', 101, 0), ('is4SpinReserve', 101, 0), ('allowConsumMode', 101, 0), ('isConsCostOp', 101, 0), ('discMethCostOp', 101, 0), ('numBreakpointsCostOp', 101, 0), ('isConsCostsRedispatch', 101, 0), ('isConsStartUpCost', 101, 0), ('isConsShutDownCost', 101, 0), ('isConstrRamp', 101, 0), ('isConstrUpDown', 101, 0), ('isDiscreteCtrlP', 101, 0), ('isPcurrAllowed', 101, 0), ('ctrlUsageP', 101, 0), ('ctrlUsageQ', 101, 0), ('iestp', 101, 0), ('iestq', 101, 0), ('iv_mode', 101, 0), ('ip_ctrl', 101, 0), ('constr', 101, 0), ('appr_status', 101, 0), ('iAstabint', 101, 0), ('iopt_tdr', 101, 0), ('priority', 101, 0), ('fixed', 101, 0), ('idisp', 101, 0), ('outServPzero', 101, 0), ('nphase', 101, 0), ('nneutral', 101, 0), ('isCtrlPplacement', 101, 0), ('sgn', 102, 0), ('cosn', 102, 0), ('pini', 102, 0), ('pginirnd', 102, 0), ('qini', 102, 0), ('cosini', 102, 0), ('scale0', 102, 0), ('Egpv', 102, 0), ('orient', 102, 0), ('tilt', 102, 0), ('inveff', 102, 0), ('ghi', 102, 0), ('dhi', 102, 0), ('dni', 102, 0), ('kt', 102, 0), ('Tamb', 102, 0), ('shfdir', 102, 0), ('shfdiff', 102, 0), ('albedo', 102, 0), ('Skss', 102, 0), ('Sks', 102, 0), ('rtox', 102, 0), ('Kfactor', 102, 0), ('imax', 102, 0), ('uDeadband', 102, 0), ('r0', 102, 0), ('x0', 102, 0), ('r2', 102, 0), ('x2', 102, 0), ('r2shc', 102, 0), ('x2shc', 102, 0), ('tdss', 102, 0), ('tds', 102, 0), ('Sk', 102, 0), ('r1hmc', 102, 0), ('x1hmc', 102, 0), ('r2hmc', 102, 0), ('x2hmc', 102, 0), ('r0hmc', 102, 0), ('x0hmc', 102, 0), ('Kd', 102, 0), ('Kq', 102, 0), ('Td', 102, 0), ('Tq', 102, 0), ('uk', 102, 0), ('Pcu', 102, 0), ('R0toR1', 102, 0), ('X0toX1', 102, 0), ('umin', 102, 0), ('uonthr', 102, 0), ('Tondelay', 102, 0), ('Tdelay', 102, 0), ('Kp_pllu', 102, 0), ('Ki_pllu', 102, 0), ('T1_pllu', 102, 0), ('Kp_plli', 102, 0), ('Ki_plli', 102, 0), ('T1_plli', 102, 0), ('smoothfac', 102, 0), ('usetp', 102, 0), ('usp_max', 102, 0), ('usp_min', 102, 0), ('phiini', 102, 0), ('ddroop', 102, 0), ('dsecres', 102, 0), ('q_min', 102, 0), ('q_max', 102, 0), ('pmaxratf', 102, 0), ('Pmax_uc', 102, 0), ('Pmin_uc', 102, 0), ('Kpf', 102, 0), ('ddroopue', 102, 0), ('Qfu_min', 102, 0), ('Qfu_max', 102, 0), ('udeadbup', 102, 0), ('udeadblow', 102, 0), ('pf_under', 102, 0), ('pf_over', 102, 0), ('p_under', 102, 0), ('p_over', 102, 0), ('availFactor', 102, 0), ('GPSlat', 103, 0), ('GPSlon', 103, 0), ('Ikss3PF', 103, 0), ('Ikss2PF', 103, 0), ('Ikss1PF', 103, 0), ('IkPFmax', 103, 0), ('IkPFmin', 103, 0), ('r2iec', 103, 0), ('x2iec', 103, 0), ('r0iec', 103, 0), ('x0iec', 103, 0), ('QtargetRPR', 103, 0), ('genShiftKey', 103, 0), ('PminInv', 103, 0), ('PmaxInv', 103, 0), ('costCurtailment', 103, 0), ('penaltyCosts', 103, 0), ('fixedCosts', 103, 0), ('consumCosts', 103, 0), ('costRedispatchUp', 103, 0), ('costRedispatchDown', 103, 0), ('costRedispatchQ', 103, 0), ('cost_up', 103, 0), ('costColdStart', 103, 0), ('coldStartTime', 103, 0), ('costShutDown', 103, 0), ('limRampUp', 103, 0), ('limRampDown', 103, 0), ('limRampStartUp', 103, 0), ('limRampShutDown', 103, 0), ('minUpTime', 103, 0), ('minDownTime', 103, 0), ('curativeLimP', 103, 0), ('curativeLimQ', 103, 0), ('curativeCosts', 103, 0), ('scaleQmin', 103, 0), ('scaleQmax', 103, 0), ('dpl1', 103, 0), ('dpl2', 103, 0), ('dpl3', 103, 0), ('dpl4', 103, 0), ('dpl5', 103, 0), ('gnrl_modif', 104, 0), ('appr_modif', 104, 0), ('cpower', 300, 0), ('ccost', 300, 0), ('vecBreakpointsP', 300, 0), ('vecPowerRedispatchUp', 300, 0), ('vecCostRedispatchUp', 300, 0), ('vecPowerRedispatchDown', 300, 0), ('vecCostRedispatchDown', 300, 0), ('vecStartUpTimes', 300, 0), ('vecStartUpCosts', 300, 0), ('vecDiscreteCtrlPvals', 300, 0), ('cimRdfId', 302, 0), ('desc', 302, 0), ('sOpComment', 302, 0), ('dataExtBlob', 303, 0), ('root_id', 400, 2048), ('fold_id', 400, 2048), ('typ_id', 400, 2048), ('bus1', 400, 2048), ('bus1n', 400, 2048), ('phmc', 400, 2048), ('fcharr1', 400, 2048), ('fcharx1', 400, 2048), ('fcharr2', 400, 2048), ('fcharx2', 400, 2048), ('fcharr0', 400, 2048), ('fcharx0', 400, 2048), ('pFlicker', 400, 2048), ('pStorage', 400, 2048), ('efficiencyCurveGen', 400, 2048), ('efficiencyCurveConsum', 400, 2048), ('pOpCostCurve', 400, 2048), ('doc_id', 400, 2048), ('pOwner', 400, 2048), ('pOperator', 400, 2048), ('pStoch', 400, 2048), ('pSubModel', 400, 2048), ('pQlimType', 400, 2048), ('pQPcurve', 400, 2048), ('pQVcurve', 400, 2048), ('pBMU', 400, 2048), ('pGRStoch', 400, 2048), ('charact', 500, 0)]
    numeric_names = ('cpower', 'ccost', 'vecBreakpointsP', 'vecPowerRedispatchUp', 'vecCostRedispatchUp', 'vecPowerRedispatchDown', 'vecCostRedispatchDown', 'vecStartUpTimes', 'vecStartUpCosts', 'vecDiscreteCtrlPvals')
    properties_list = [
        DgsProperty("ID", "a:40", "Unique identifier", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "In folder", py_name="fold_id"),
        DgsProperty("typ_id", "p", "Photovoltaic type", py_name="typ_id"),
        DgsProperty("bus1", "p", "Connected cubicle", py_name="bus1"),
        DgsProperty("bus1n", "p", "Neutral cubicle", py_name="bus1n"),
        DgsProperty("pQlimType", "p", "Reactive capability curve", py_name="pQlimType"),
        DgsProperty("pStoch", "p", "Stochastic model", py_name="pStoch"),
        DgsProperty("root_id", "p", "PowerFactory root_id reference", py_name="root_id"),
        DgsProperty("phmc", "p", "PowerFactory phmc reference", py_name="phmc"),
        DgsProperty("fcharr1", "p", "PowerFactory fcharr1 reference", py_name="fcharr1"),
        DgsProperty("fcharx1", "p", "PowerFactory fcharx1 reference", py_name="fcharx1"),
        DgsProperty("fcharr2", "p", "PowerFactory fcharr2 reference", py_name="fcharr2"),
        DgsProperty("fcharx2", "p", "PowerFactory fcharx2 reference", py_name="fcharx2"),
        DgsProperty("fcharr0", "p", "PowerFactory fcharr0 reference", py_name="fcharr0"),
        DgsProperty("fcharx0", "p", "PowerFactory fcharx0 reference", py_name="fcharx0"),
        DgsProperty("pFlicker", "p", "PowerFactory pFlicker reference", py_name="pFlicker"),
        DgsProperty("pStorage", "p", "PowerFactory pStorage reference", py_name="pStorage"),
        DgsProperty("efficiencyCurveGen", "p", "PowerFactory efficiencyCurveGen reference", py_name="efficiencyCurveGen"),
        DgsProperty("efficiencyCurveConsum", "p", "PowerFactory efficiencyCurveConsum reference", py_name="efficiencyCurveConsum"),
        DgsProperty("pOpCostCurve", "p", "PowerFactory pOpCostCurve reference", py_name="pOpCostCurve"),
        DgsProperty("doc_id", "p", "PowerFactory doc_id reference", py_name="doc_id"),
        DgsProperty("pOwner", "p", "PowerFactory pOwner reference", py_name="pOwner"),
        DgsProperty("pOperator", "p", "PowerFactory pOperator reference", py_name="pOperator"),
        DgsProperty("pSubModel", "p", "PowerFactory pSubModel reference", py_name="pSubModel"),
        DgsProperty("pQPcurve", "p", "PowerFactory pQPcurve reference", py_name="pQPcurve"),
        DgsProperty("pQVcurve", "p", "PowerFactory pQVcurve reference", py_name="pQVcurve"),
        DgsProperty("pBMU", "p", "PowerFactory pBMU reference", py_name="pBMU"),
        DgsProperty("pGRStoch", "p", "PowerFactory pGRStoch reference", py_name="pGRStoch"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("ngnum", "i", "Number of parallel inverters", py_name="ngnum"),
        DgsProperty("npnum", "i", "Number of parallel panels", py_name="npnum"),
        DgsProperty("mode_inp", "a:6", "Input mode", py_name="mode_inp"),
        DgsProperty("sgn", "r", "Rated apparent power", py_name="sgn"),
        DgsProperty("cosn", "r", "Rated power factor", py_name="cosn"),
        DgsProperty("pini", "r", "Initial active power", py_name="pini"),
        DgsProperty("qini", "r", "Initial reactive power", py_name="qini"),
        DgsProperty("cosini", "r", "Initial power factor", py_name="cosini"),
        DgsProperty("scale0", "r", "Scaling factor", py_name="scale0"),
        DgsProperty("usetp", "r", "Voltage setpoint", py_name="usetp"),
        DgsProperty("usp_min", "r", "Minimum voltage setpoint", py_name="usp_min"),
        DgsProperty("usp_max", "r", "Maximum voltage setpoint", py_name="usp_max"),
        DgsProperty("q_min", "r", "Minimum reactive power", py_name="q_min"),
        DgsProperty("q_max", "r", "Maximum reactive power", py_name="q_max"),
        DgsProperty("Pmin_uc", "r", "Minimum active power", py_name="Pmin_uc"),
        DgsProperty("Pmax_uc", "r", "Maximum active power", py_name="Pmax_uc"),
        DgsProperty("ip_ctrl", "i", "Active power control", py_name="ip_ctrl"),
        DgsProperty("iv_mode", "i", "Voltage control mode", py_name="iv_mode"),
        DgsProperty("inveff", "r", "Inverter efficiency", py_name="inveff"),
        DgsProperty("orient", "r", "Panel orientation", py_name="orient"),
        DgsProperty("tilt", "r", "Panel tilt", py_name="tilt"),
        DgsProperty("ghi", "r", "Global horizontal irradiance", py_name="ghi"),
        DgsProperty("dhi", "r", "Diffuse horizontal irradiance", py_name="dhi"),
        DgsProperty("dni", "r", "Direct normal irradiance", py_name="dni"),
        DgsProperty("Tamb", "r", "Ambient temperature", py_name="Tamb"),
        DgsExactOptionalProperty("chr_name", "a:40", "PowerFactory chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "PowerFactory for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "PowerFactory dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "PowerFactory gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("timezone", "a:11", "PowerFactory timezone", py_name="timezone", optional=True),
        DgsExactOptionalProperty("psutype", "a:8", "PowerFactory psutype", py_name="psutype", optional=True),
        DgsExactOptionalProperty("sernum", "a:40", "PowerFactory sernum", py_name="sernum", optional=True),
        DgsExactOptionalProperty("commissionDate", "a:21", "PowerFactory commissionDate", py_name="commissionDate", optional=True),
        DgsExactOptionalProperty("appr_modby", "a:80", "PowerFactory appr_modby", py_name="appr_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "PowerFactory iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("mode_pgi", "i", "PowerFactory mode_pgi", py_name="mode_pgi", optional=True),
        DgsExactOptionalProperty("pfrecap", "i", "PowerFactory pfrecap", py_name="pfrecap", optional=True),
        DgsExactOptionalProperty("iopt_loc", "i", "PowerFactory iopt_loc", py_name="iopt_loc", optional=True),
        DgsExactOptionalProperty("mount", "i", "PowerFactory mount", py_name="mount", optional=True),
        DgsExactOptionalProperty("iopt_rad", "i", "PowerFactory iopt_rad", py_name="iopt_rad", optional=True),
        DgsExactOptionalProperty("iopt_glo", "i", "PowerFactory iopt_glo", py_name="iopt_glo", optional=True),
        DgsExactOptionalProperty("iopt_dir", "i", "PowerFactory iopt_dir", py_name="iopt_dir", optional=True),
        DgsExactOptionalProperty("iopt_dif", "i", "PowerFactory iopt_dif", py_name="iopt_dif", optional=True),
        DgsExactOptionalProperty("iconfed", "i", "PowerFactory iconfed", py_name="iconfed", optional=True),
        DgsExactOptionalProperty("iNoShcContr", "i", "PowerFactory iNoShcContr", py_name="iNoShcContr", optional=True),
        DgsExactOptionalProperty("searchBlockTrf", "i", "PowerFactory searchBlockTrf", py_name="searchBlockTrf", optional=True),
        DgsExactOptionalProperty("iShcModel", "i", "PowerFactory iShcModel", py_name="iShcModel", optional=True),
        DgsExactOptionalProperty("shcDeadband", "i", "PowerFactory shcDeadband", py_name="shcDeadband", optional=True),
        DgsExactOptionalProperty("iearthed", "i", "PowerFactory iearthed", py_name="iearthed", optional=True),
        DgsExactOptionalProperty("pinput", "i", "PowerFactory pinput", py_name="pinput", optional=True),
        DgsExactOptionalProperty("qinput", "i", "PowerFactory qinput", py_name="qinput", optional=True),
        DgsExactOptionalProperty("icurref", "i", "PowerFactory icurref", py_name="icurref", optional=True),
        DgsExactOptionalProperty("iSimModel", "i", "PowerFactory iSimModel", py_name="iSimModel", optional=True),
        DgsExactOptionalProperty("iDelay", "i", "PowerFactory iDelay", py_name="iDelay", optional=True),
        DgsExactOptionalProperty("iUseZsr", "i", "PowerFactory iUseZsr", py_name="iUseZsr", optional=True),
        DgsExactOptionalProperty("iUseNegSeqAngle", "i", "PowerFactory iUseNegSeqAngle", py_name="iUseNegSeqAngle", optional=True),
        DgsExactOptionalProperty("ictpg", "i", "PowerFactory ictpg", py_name="ictpg", optional=True),
        DgsExactOptionalProperty("ictqg", "i", "PowerFactory ictqg", py_name="ictqg", optional=True),
        DgsExactOptionalProperty("iOPFCPmin", "i", "PowerFactory iOPFCPmin", py_name="iOPFCPmin", optional=True),
        DgsExactOptionalProperty("iOPFCPmax", "i", "PowerFactory iOPFCPmax", py_name="iOPFCPmax", optional=True),
        DgsExactOptionalProperty("iOPFCQmin", "i", "PowerFactory iOPFCQmin", py_name="iOPFCQmin", optional=True),
        DgsExactOptionalProperty("iOPFCQmax", "i", "PowerFactory iOPFCQmax", py_name="iOPFCQmax", optional=True),
        DgsExactOptionalProperty("isRPR", "i", "PowerFactory isRPR", py_name="isRPR", optional=True),
        DgsExactOptionalProperty("QtargetBase", "i", "PowerFactory QtargetBase", py_name="QtargetBase", optional=True),
        DgsExactOptionalProperty("iInterPol", "i", "PowerFactory iInterPol", py_name="iInterPol", optional=True),
        DgsExactOptionalProperty("polyDegree", "i", "PowerFactory polyDegree", py_name="polyDegree", optional=True),
        DgsExactOptionalProperty("isVRE", "i", "PowerFactory isVRE", py_name="isVRE", optional=True),
        DgsExactOptionalProperty("isCtrlP", "i", "PowerFactory isCtrlP", py_name="isCtrlP", optional=True),
        DgsExactOptionalProperty("isCtrlQ", "i", "PowerFactory isCtrlQ", py_name="isCtrlQ", optional=True),
        DgsExactOptionalProperty("isLimPmax", "i", "PowerFactory isLimPmax", py_name="isLimPmax", optional=True),
        DgsExactOptionalProperty("isLimPmin", "i", "PowerFactory isLimPmin", py_name="isLimPmin", optional=True),
        DgsExactOptionalProperty("isLimQmax", "i", "PowerFactory isLimQmax", py_name="isLimQmax", optional=True),
        DgsExactOptionalProperty("isLimQmin", "i", "PowerFactory isLimQmin", py_name="isLimQmin", optional=True),
        DgsExactOptionalProperty("isMustRunUC", "i", "PowerFactory isMustRunUC", py_name="isMustRunUC", optional=True),
        DgsExactOptionalProperty("isCtrlFixedToLdfVal", "i", "PowerFactory isCtrlFixedToLdfVal", py_name="isCtrlFixedToLdfVal", optional=True),
        DgsExactOptionalProperty("is4SpinReserve", "i", "PowerFactory is4SpinReserve", py_name="is4SpinReserve", optional=True),
        DgsExactOptionalProperty("allowConsumMode", "i", "PowerFactory allowConsumMode", py_name="allowConsumMode", optional=True),
        DgsExactOptionalProperty("isConsCostOp", "i", "PowerFactory isConsCostOp", py_name="isConsCostOp", optional=True),
        DgsExactOptionalProperty("discMethCostOp", "i", "PowerFactory discMethCostOp", py_name="discMethCostOp", optional=True),
        DgsExactOptionalProperty("numBreakpointsCostOp", "i", "PowerFactory numBreakpointsCostOp", py_name="numBreakpointsCostOp", optional=True),
        DgsExactOptionalProperty("isConsCostsRedispatch", "i", "PowerFactory isConsCostsRedispatch", py_name="isConsCostsRedispatch", optional=True),
        DgsExactOptionalProperty("isConsStartUpCost", "i", "PowerFactory isConsStartUpCost", py_name="isConsStartUpCost", optional=True),
        DgsExactOptionalProperty("isConsShutDownCost", "i", "PowerFactory isConsShutDownCost", py_name="isConsShutDownCost", optional=True),
        DgsExactOptionalProperty("isConstrRamp", "i", "PowerFactory isConstrRamp", py_name="isConstrRamp", optional=True),
        DgsExactOptionalProperty("isConstrUpDown", "i", "PowerFactory isConstrUpDown", py_name="isConstrUpDown", optional=True),
        DgsExactOptionalProperty("isDiscreteCtrlP", "i", "PowerFactory isDiscreteCtrlP", py_name="isDiscreteCtrlP", optional=True),
        DgsExactOptionalProperty("isPcurrAllowed", "i", "PowerFactory isPcurrAllowed", py_name="isPcurrAllowed", optional=True),
        DgsExactOptionalProperty("ctrlUsageP", "i", "PowerFactory ctrlUsageP", py_name="ctrlUsageP", optional=True),
        DgsExactOptionalProperty("ctrlUsageQ", "i", "PowerFactory ctrlUsageQ", py_name="ctrlUsageQ", optional=True),
        DgsExactOptionalProperty("iestp", "i", "PowerFactory iestp", py_name="iestp", optional=True),
        DgsExactOptionalProperty("iestq", "i", "PowerFactory iestq", py_name="iestq", optional=True),
        DgsExactOptionalProperty("constr", "i", "PowerFactory constr", py_name="constr", optional=True),
        DgsExactOptionalProperty("appr_status", "i", "PowerFactory appr_status", py_name="appr_status", optional=True),
        DgsExactOptionalProperty("iAstabint", "i", "PowerFactory iAstabint", py_name="iAstabint", optional=True),
        DgsExactOptionalProperty("iopt_tdr", "i", "PowerFactory iopt_tdr", py_name="iopt_tdr", optional=True),
        DgsExactOptionalProperty("priority", "i", "PowerFactory priority", py_name="priority", optional=True),
        DgsExactOptionalProperty("fixed", "i", "PowerFactory fixed", py_name="fixed", optional=True),
        DgsExactOptionalProperty("idisp", "i", "PowerFactory idisp", py_name="idisp", optional=True),
        DgsExactOptionalProperty("outServPzero", "i", "PowerFactory outServPzero", py_name="outServPzero", optional=True),
        DgsExactOptionalProperty("nphase", "i", "PowerFactory nphase", py_name="nphase", optional=True),
        DgsExactOptionalProperty("nneutral", "i", "PowerFactory nneutral", py_name="nneutral", optional=True),
        DgsExactOptionalProperty("isCtrlPplacement", "i", "PowerFactory isCtrlPplacement", py_name="isCtrlPplacement", optional=True),
        DgsExactOptionalProperty("pginirnd", "r", "PowerFactory pginirnd", py_name="pginirnd", optional=True),
        DgsExactOptionalProperty("Egpv", "r", "PowerFactory Egpv", py_name="Egpv", optional=True),
        DgsExactOptionalProperty("kt", "r", "PowerFactory kt", py_name="kt", optional=True),
        DgsExactOptionalProperty("shfdir", "r", "PowerFactory shfdir", py_name="shfdir", optional=True),
        DgsExactOptionalProperty("shfdiff", "r", "PowerFactory shfdiff", py_name="shfdiff", optional=True),
        DgsExactOptionalProperty("albedo", "r", "PowerFactory albedo", py_name="albedo", optional=True),
        DgsExactOptionalProperty("Skss", "r", "PowerFactory Skss", py_name="Skss", optional=True),
        DgsExactOptionalProperty("Sks", "r", "PowerFactory Sks", py_name="Sks", optional=True),
        DgsExactOptionalProperty("rtox", "r", "PowerFactory rtox", py_name="rtox", optional=True),
        DgsExactOptionalProperty("Kfactor", "r", "PowerFactory Kfactor", py_name="Kfactor", optional=True),
        DgsExactOptionalProperty("imax", "r", "PowerFactory imax", py_name="imax", optional=True),
        DgsExactOptionalProperty("uDeadband", "r", "PowerFactory uDeadband", py_name="uDeadband", optional=True),
        DgsExactOptionalProperty("r0", "r", "PowerFactory r0", py_name="r0", optional=True),
        DgsExactOptionalProperty("x0", "r", "PowerFactory x0", py_name="x0", optional=True),
        DgsExactOptionalProperty("r2", "r", "PowerFactory r2", py_name="r2", optional=True),
        DgsExactOptionalProperty("x2", "r", "PowerFactory x2", py_name="x2", optional=True),
        DgsExactOptionalProperty("r2shc", "r", "PowerFactory r2shc", py_name="r2shc", optional=True),
        DgsExactOptionalProperty("x2shc", "r", "PowerFactory x2shc", py_name="x2shc", optional=True),
        DgsExactOptionalProperty("tdss", "r", "PowerFactory tdss", py_name="tdss", optional=True),
        DgsExactOptionalProperty("tds", "r", "PowerFactory tds", py_name="tds", optional=True),
        DgsExactOptionalProperty("Sk", "r", "PowerFactory Sk", py_name="Sk", optional=True),
        DgsExactOptionalProperty("r1hmc", "r", "PowerFactory r1hmc", py_name="r1hmc", optional=True),
        DgsExactOptionalProperty("x1hmc", "r", "PowerFactory x1hmc", py_name="x1hmc", optional=True),
        DgsExactOptionalProperty("r2hmc", "r", "PowerFactory r2hmc", py_name="r2hmc", optional=True),
        DgsExactOptionalProperty("x2hmc", "r", "PowerFactory x2hmc", py_name="x2hmc", optional=True),
        DgsExactOptionalProperty("r0hmc", "r", "PowerFactory r0hmc", py_name="r0hmc", optional=True),
        DgsExactOptionalProperty("x0hmc", "r", "PowerFactory x0hmc", py_name="x0hmc", optional=True),
        DgsExactOptionalProperty("Kd", "r", "PowerFactory Kd", py_name="Kd", optional=True),
        DgsExactOptionalProperty("Kq", "r", "PowerFactory Kq", py_name="Kq", optional=True),
        DgsExactOptionalProperty("Td", "r", "PowerFactory Td", py_name="Td", optional=True),
        DgsExactOptionalProperty("Tq", "r", "PowerFactory Tq", py_name="Tq", optional=True),
        DgsExactOptionalProperty("uk", "r", "PowerFactory uk", py_name="uk", optional=True),
        DgsExactOptionalProperty("Pcu", "r", "PowerFactory Pcu", py_name="Pcu", optional=True),
        DgsExactOptionalProperty("R0toR1", "r", "PowerFactory R0toR1", py_name="R0toR1", optional=True),
        DgsExactOptionalProperty("X0toX1", "r", "PowerFactory X0toX1", py_name="X0toX1", optional=True),
        DgsExactOptionalProperty("umin", "r", "PowerFactory umin", py_name="umin", optional=True),
        DgsExactOptionalProperty("uonthr", "r", "PowerFactory uonthr", py_name="uonthr", optional=True),
        DgsExactOptionalProperty("Tondelay", "r", "PowerFactory Tondelay", py_name="Tondelay", optional=True),
        DgsExactOptionalProperty("Tdelay", "r", "PowerFactory Tdelay", py_name="Tdelay", optional=True),
        DgsExactOptionalProperty("Kp_pllu", "r", "PowerFactory Kp_pllu", py_name="Kp_pllu", optional=True),
        DgsExactOptionalProperty("Ki_pllu", "r", "PowerFactory Ki_pllu", py_name="Ki_pllu", optional=True),
        DgsExactOptionalProperty("T1_pllu", "r", "PowerFactory T1_pllu", py_name="T1_pllu", optional=True),
        DgsExactOptionalProperty("Kp_plli", "r", "PowerFactory Kp_plli", py_name="Kp_plli", optional=True),
        DgsExactOptionalProperty("Ki_plli", "r", "PowerFactory Ki_plli", py_name="Ki_plli", optional=True),
        DgsExactOptionalProperty("T1_plli", "r", "PowerFactory T1_plli", py_name="T1_plli", optional=True),
        DgsExactOptionalProperty("smoothfac", "r", "PowerFactory smoothfac", py_name="smoothfac", optional=True),
        DgsExactOptionalProperty("phiini", "r", "PowerFactory phiini", py_name="phiini", optional=True),
        DgsExactOptionalProperty("ddroop", "r", "PowerFactory ddroop", py_name="ddroop", optional=True),
        DgsExactOptionalProperty("dsecres", "r", "PowerFactory dsecres", py_name="dsecres", optional=True),
        DgsExactOptionalProperty("pmaxratf", "r", "PowerFactory pmaxratf", py_name="pmaxratf", optional=True),
        DgsExactOptionalProperty("Kpf", "r", "PowerFactory Kpf", py_name="Kpf", optional=True),
        DgsExactOptionalProperty("ddroopue", "r", "PowerFactory ddroopue", py_name="ddroopue", optional=True),
        DgsExactOptionalProperty("Qfu_min", "r", "PowerFactory Qfu_min", py_name="Qfu_min", optional=True),
        DgsExactOptionalProperty("Qfu_max", "r", "PowerFactory Qfu_max", py_name="Qfu_max", optional=True),
        DgsExactOptionalProperty("udeadbup", "r", "PowerFactory udeadbup", py_name="udeadbup", optional=True),
        DgsExactOptionalProperty("udeadblow", "r", "PowerFactory udeadblow", py_name="udeadblow", optional=True),
        DgsExactOptionalProperty("pf_under", "r", "PowerFactory pf_under", py_name="pf_under", optional=True),
        DgsExactOptionalProperty("pf_over", "r", "PowerFactory pf_over", py_name="pf_over", optional=True),
        DgsExactOptionalProperty("p_under", "r", "PowerFactory p_under", py_name="p_under", optional=True),
        DgsExactOptionalProperty("p_over", "r", "PowerFactory p_over", py_name="p_over", optional=True),
        DgsExactOptionalProperty("availFactor", "r", "PowerFactory availFactor", py_name="availFactor", optional=True),
        DgsExactOptionalProperty("GPSlat", "r", "PowerFactory GPSlat", py_name="GPSlat", optional=True),
        DgsExactOptionalProperty("GPSlon", "r", "PowerFactory GPSlon", py_name="GPSlon", optional=True),
        DgsExactOptionalProperty("Ikss3PF", "r", "PowerFactory Ikss3PF", py_name="Ikss3PF", optional=True),
        DgsExactOptionalProperty("Ikss2PF", "r", "PowerFactory Ikss2PF", py_name="Ikss2PF", optional=True),
        DgsExactOptionalProperty("Ikss1PF", "r", "PowerFactory Ikss1PF", py_name="Ikss1PF", optional=True),
        DgsExactOptionalProperty("IkPFmax", "r", "PowerFactory IkPFmax", py_name="IkPFmax", optional=True),
        DgsExactOptionalProperty("IkPFmin", "r", "PowerFactory IkPFmin", py_name="IkPFmin", optional=True),
        DgsExactOptionalProperty("r2iec", "r", "PowerFactory r2iec", py_name="r2iec", optional=True),
        DgsExactOptionalProperty("x2iec", "r", "PowerFactory x2iec", py_name="x2iec", optional=True),
        DgsExactOptionalProperty("r0iec", "r", "PowerFactory r0iec", py_name="r0iec", optional=True),
        DgsExactOptionalProperty("x0iec", "r", "PowerFactory x0iec", py_name="x0iec", optional=True),
        DgsExactOptionalProperty("QtargetRPR", "r", "PowerFactory QtargetRPR", py_name="QtargetRPR", optional=True),
        DgsExactOptionalProperty("genShiftKey", "r", "PowerFactory genShiftKey", py_name="genShiftKey", optional=True),
        DgsExactOptionalProperty("PminInv", "r", "PowerFactory PminInv", py_name="PminInv", optional=True),
        DgsExactOptionalProperty("PmaxInv", "r", "PowerFactory PmaxInv", py_name="PmaxInv", optional=True),
        DgsExactOptionalProperty("costCurtailment", "r", "PowerFactory costCurtailment", py_name="costCurtailment", optional=True),
        DgsExactOptionalProperty("penaltyCosts", "r", "PowerFactory penaltyCosts", py_name="penaltyCosts", optional=True),
        DgsExactOptionalProperty("fixedCosts", "r", "PowerFactory fixedCosts", py_name="fixedCosts", optional=True),
        DgsExactOptionalProperty("consumCosts", "r", "PowerFactory consumCosts", py_name="consumCosts", optional=True),
        DgsExactOptionalProperty("costRedispatchUp", "r", "PowerFactory costRedispatchUp", py_name="costRedispatchUp", optional=True),
        DgsExactOptionalProperty("costRedispatchDown", "r", "PowerFactory costRedispatchDown", py_name="costRedispatchDown", optional=True),
        DgsExactOptionalProperty("costRedispatchQ", "r", "PowerFactory costRedispatchQ", py_name="costRedispatchQ", optional=True),
        DgsExactOptionalProperty("cost_up", "r", "PowerFactory cost_up", py_name="cost_up", optional=True),
        DgsExactOptionalProperty("costColdStart", "r", "PowerFactory costColdStart", py_name="costColdStart", optional=True),
        DgsExactOptionalProperty("coldStartTime", "r", "PowerFactory coldStartTime", py_name="coldStartTime", optional=True),
        DgsExactOptionalProperty("costShutDown", "r", "PowerFactory costShutDown", py_name="costShutDown", optional=True),
        DgsExactOptionalProperty("limRampUp", "r", "PowerFactory limRampUp", py_name="limRampUp", optional=True),
        DgsExactOptionalProperty("limRampDown", "r", "PowerFactory limRampDown", py_name="limRampDown", optional=True),
        DgsExactOptionalProperty("limRampStartUp", "r", "PowerFactory limRampStartUp", py_name="limRampStartUp", optional=True),
        DgsExactOptionalProperty("limRampShutDown", "r", "PowerFactory limRampShutDown", py_name="limRampShutDown", optional=True),
        DgsExactOptionalProperty("minUpTime", "r", "PowerFactory minUpTime", py_name="minUpTime", optional=True),
        DgsExactOptionalProperty("minDownTime", "r", "PowerFactory minDownTime", py_name="minDownTime", optional=True),
        DgsExactOptionalProperty("curativeLimP", "r", "PowerFactory curativeLimP", py_name="curativeLimP", optional=True),
        DgsExactOptionalProperty("curativeLimQ", "r", "PowerFactory curativeLimQ", py_name="curativeLimQ", optional=True),
        DgsExactOptionalProperty("curativeCosts", "r", "PowerFactory curativeCosts", py_name="curativeCosts", optional=True),
        DgsExactOptionalProperty("scaleQmin", "r", "PowerFactory scaleQmin", py_name="scaleQmin", optional=True),
        DgsExactOptionalProperty("scaleQmax", "r", "PowerFactory scaleQmax", py_name="scaleQmax", optional=True),
        DgsExactOptionalProperty("dpl1", "r", "PowerFactory dpl1", py_name="dpl1", optional=True),
        DgsExactOptionalProperty("dpl2", "r", "PowerFactory dpl2", py_name="dpl2", optional=True),
        DgsExactOptionalProperty("dpl3", "r", "PowerFactory dpl3", py_name="dpl3", optional=True),
        DgsExactOptionalProperty("dpl4", "r", "PowerFactory dpl4", py_name="dpl4", optional=True),
        DgsExactOptionalProperty("dpl5", "r", "PowerFactory dpl5", py_name="dpl5", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "PowerFactory gnrl_modif", py_name="gnrl_modif", optional=True),
        DgsExactOptionalProperty("appr_modif", "i", "PowerFactory appr_modif", py_name="appr_modif", optional=True),
        DgsExactOptionalProperty("cimRdfId", "a:2048", "PowerFactory cimRdfId", py_name="cimRdfId", optional=True),
        DgsExactOptionalProperty("desc", "a:2048", "PowerFactory desc", py_name="desc", optional=True),
        DgsExactOptionalProperty("sOpComment", "a:2048", "PowerFactory sOpComment", py_name="sOpComment", optional=True),
    ]

    def __init__(self) -> None:
        """Initialize photovoltaic settings and retained PFD source data.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.typ_id: str = ""
        self.bus1: str = ""
        self.bus1n: str = ""
        self.pQlimType: str = ""
        self.pStoch: str = ""
        self.root_id: str | None = None
        self.phmc: str | None = None
        self.fcharr1: str | None = None
        self.fcharx1: str | None = None
        self.fcharr2: str | None = None
        self.fcharx2: str | None = None
        self.fcharr0: str | None = None
        self.fcharx0: str | None = None
        self.pFlicker: str | None = None
        self.pStorage: str | None = None
        self.efficiencyCurveGen: str | None = None
        self.efficiencyCurveConsum: str | None = None
        self.pOpCostCurve: str | None = None
        self.doc_id: str | None = None
        self.pOwner: str | None = None
        self.pOperator: str | None = None
        self.pSubModel: str | None = None
        self.pQPcurve: str | None = None
        self.pQVcurve: str | None = None
        self.pBMU: str | None = None
        self.pGRStoch: str | None = None
        self.outserv: int = 0
        self.ngnum: int = 1
        self.npnum: int = 1
        self.mode_inp: str = ""
        self.sgn: float = 0.0
        self.cosn: float = 0.0
        self.pini: float = 0.0
        self.qini: float = 0.0
        self.cosini: float = 0.0
        self.scale0: float = 0.0
        self.usetp: float = 0.0
        self.usp_min: float = 0.0
        self.usp_max: float = 0.0
        self.q_min: float = 0.0
        self.q_max: float = 0.0
        self.Pmin_uc: float = 0.0
        self.Pmax_uc: float = 0.0
        self.ip_ctrl: int = 0
        self.iv_mode: int = 0
        self.inveff: float = 0.0
        self.orient: float = 0.0
        self.tilt: float = 0.0
        self.ghi: float = 0.0
        self.dhi: float = 0.0
        self.dni: float = 0.0
        self.Tamb: float = 0.0
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.timezone: str | None = None
        self.psutype: str | None = None
        self.sernum: str | None = None
        self.commissionDate: str | None = None
        self.appr_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.mode_pgi: int | None = None
        self.pfrecap: int | None = None
        self.iopt_loc: int | None = None
        self.mount: int | None = None
        self.iopt_rad: int | None = None
        self.iopt_glo: int | None = None
        self.iopt_dir: int | None = None
        self.iopt_dif: int | None = None
        self.iconfed: int | None = None
        self.iNoShcContr: int | None = None
        self.searchBlockTrf: int | None = None
        self.iShcModel: int | None = None
        self.shcDeadband: int | None = None
        self.iearthed: int | None = None
        self.pinput: int | None = None
        self.qinput: int | None = None
        self.icurref: int | None = None
        self.iSimModel: int | None = None
        self.iDelay: int | None = None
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
        self.ctrlUsageP: int | None = None
        self.ctrlUsageQ: int | None = None
        self.iestp: int | None = None
        self.iestq: int | None = None
        self.constr: int | None = None
        self.appr_status: int | None = None
        self.iAstabint: int | None = None
        self.iopt_tdr: int | None = None
        self.priority: int | None = None
        self.fixed: int | None = None
        self.idisp: int | None = None
        self.outServPzero: int | None = None
        self.nphase: int | None = None
        self.nneutral: int | None = None
        self.isCtrlPplacement: int | None = None
        self.pginirnd: float | None = None
        self.Egpv: float | None = None
        self.kt: float | None = None
        self.shfdir: float | None = None
        self.shfdiff: float | None = None
        self.albedo: float | None = None
        self.Skss: float | None = None
        self.Sks: float | None = None
        self.rtox: float | None = None
        self.Kfactor: float | None = None
        self.imax: float | None = None
        self.uDeadband: float | None = None
        self.r0: float | None = None
        self.x0: float | None = None
        self.r2: float | None = None
        self.x2: float | None = None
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
        self.Kd: float | None = None
        self.Kq: float | None = None
        self.Td: float | None = None
        self.Tq: float | None = None
        self.uk: float | None = None
        self.Pcu: float | None = None
        self.R0toR1: float | None = None
        self.X0toX1: float | None = None
        self.umin: float | None = None
        self.uonthr: float | None = None
        self.Tondelay: float | None = None
        self.Tdelay: float | None = None
        self.Kp_pllu: float | None = None
        self.Ki_pllu: float | None = None
        self.T1_pllu: float | None = None
        self.Kp_plli: float | None = None
        self.Ki_plli: float | None = None
        self.T1_plli: float | None = None
        self.smoothfac: float | None = None
        self.phiini: float | None = None
        self.ddroop: float | None = None
        self.dsecres: float | None = None
        self.pmaxratf: float | None = None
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
        self.IkPFmax: float | None = None
        self.IkPFmin: float | None = None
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
        self.curativeLimP: float | None = None
        self.curativeLimQ: float | None = None
        self.curativeCosts: float | None = None
        self.scaleQmin: float | None = None
        self.scaleQmax: float | None = None
        self.dpl1: float | None = None
        self.dpl2: float | None = None
        self.dpl3: float | None = None
        self.dpl4: float | None = None
        self.dpl5: float | None = None
        self.gnrl_modif: int | None = None
        self.appr_modif: int | None = None
        self.cpower: List[float | None] = list()
        self.ccost: List[float | None] = list()
        self.vecBreakpointsP: List[float | None] = list()
        self.vecPowerRedispatchUp: List[float | None] = list()
        self.vecCostRedispatchUp: List[float | None] = list()
        self.vecPowerRedispatchDown: List[float | None] = list()
        self.vecCostRedispatchDown: List[float | None] = list()
        self.vecStartUpTimes: List[float | None] = list()
        self.vecStartUpCosts: List[float | None] = list()
        self.vecDiscreteCtrlPvals: List[float | None] = list()
        self.cimRdfId: str | None = None
        self.desc: str | None = None
        self.sOpComment: str | None = None
        self.pfd_source_attributes: Dict[str, Any] = dict()
        self.raw_pfd_payload: bytes | None = None


    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return photovoltaic numeric vectors in source order.

        :return: Ordered source vectors.
        """
        return (self.cpower, self.ccost, self.vecBreakpointsP, self.vecPowerRedispatchUp, self.vecCostRedispatchUp, self.vecPowerRedispatchDown, self.vecCostRedispatchDown, self.vecStartUpTimes, self.vecStartUpCosts, self.vecDiscreteCtrlPvals)

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ElmPvsys:
        """Read source vectors and text without trimming their contents.

        :param line: DGS record.
        :param header_map: Column names and indices.
        :return: Parsed photovoltaic object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ElmPvsys = super().parse_line(line, header_map)
        raw_loc_name: str | None = dgs_get(parts, header_map, "loc_name")
        if raw_loc_name is not None and raw_loc_name != "*":
            obj.loc_name = raw_loc_name
        else:
            pass
        raw_mode_inp: str | None = dgs_get(parts, header_map, "mode_inp")
        if raw_mode_inp is not None and raw_mode_inp != "*":
            obj.mode_inp = raw_mode_inp
        else:
            pass
        obj.cpower = parse_dgs_bounded_float_vector(parts, header_map, "cpower", len(header_map))
        obj.ccost = parse_dgs_bounded_float_vector(parts, header_map, "ccost", len(header_map))
        obj.vecBreakpointsP = parse_dgs_bounded_float_vector(parts, header_map, "vecBreakpointsP", len(header_map))
        obj.vecPowerRedispatchUp = parse_dgs_bounded_float_vector(parts, header_map, "vecPowerRedispatchUp", len(header_map))
        obj.vecCostRedispatchUp = parse_dgs_bounded_float_vector(parts, header_map, "vecCostRedispatchUp", len(header_map))
        obj.vecPowerRedispatchDown = parse_dgs_bounded_float_vector(parts, header_map, "vecPowerRedispatchDown", len(header_map))
        obj.vecCostRedispatchDown = parse_dgs_bounded_float_vector(parts, header_map, "vecCostRedispatchDown", len(header_map))
        obj.vecStartUpTimes = parse_dgs_bounded_float_vector(parts, header_map, "vecStartUpTimes", len(header_map))
        obj.vecStartUpCosts = parse_dgs_bounded_float_vector(parts, header_map, "vecStartUpCosts", len(header_map))
        obj.vecDiscreteCtrlPvals = parse_dgs_bounded_float_vector(parts, header_map, "vecDiscreteCtrlPvals", len(header_map))
        raw_chr_name: str | None = dgs_get(parts, header_map, "chr_name")
        if raw_chr_name is not None and raw_chr_name not in ("", "*"):
            obj.chr_name = raw_chr_name
        else:
            pass
        raw_for_name: str | None = dgs_get(parts, header_map, "for_name")
        if raw_for_name is not None and raw_for_name not in ("", "*"):
            obj.for_name = raw_for_name
        else:
            pass
        raw_dat_src: str | None = dgs_get(parts, header_map, "dat_src")
        if raw_dat_src is not None and raw_dat_src not in ("", "*"):
            obj.dat_src = raw_dat_src
        else:
            pass
        raw_gnrl_modby: str | None = dgs_get(parts, header_map, "gnrl_modby")
        if raw_gnrl_modby is not None and raw_gnrl_modby not in ("", "*"):
            obj.gnrl_modby = raw_gnrl_modby
        else:
            pass
        raw_timezone: str | None = dgs_get(parts, header_map, "timezone")
        if raw_timezone is not None and raw_timezone not in ("", "*"):
            obj.timezone = raw_timezone
        else:
            pass
        raw_psutype: str | None = dgs_get(parts, header_map, "psutype")
        if raw_psutype is not None and raw_psutype not in ("", "*"):
            obj.psutype = raw_psutype
        else:
            pass
        raw_sernum: str | None = dgs_get(parts, header_map, "sernum")
        if raw_sernum is not None and raw_sernum not in ("", "*"):
            obj.sernum = raw_sernum
        else:
            pass
        raw_commissionDate: str | None = dgs_get(parts, header_map, "commissionDate")
        if raw_commissionDate is not None and raw_commissionDate not in ("", "*"):
            obj.commissionDate = raw_commissionDate
        else:
            pass
        raw_appr_modby: str | None = dgs_get(parts, header_map, "appr_modby")
        if raw_appr_modby is not None and raw_appr_modby not in ("", "*"):
            obj.appr_modby = raw_appr_modby
        else:
            pass
        raw_cimRdfId: str | None = dgs_get(parts, header_map, "cimRdfId")
        if raw_cimRdfId is not None and raw_cimRdfId not in ("", "*"):
            obj.cimRdfId = raw_cimRdfId
        else:
            pass
        raw_desc: str | None = dgs_get(parts, header_map, "desc")
        if raw_desc is not None and raw_desc not in ("", "*"):
            obj.desc = raw_desc
        else:
            pass
        raw_sOpComment: str | None = dgs_get(parts, header_map, "sOpComment")
        if raw_sOpComment is not None and raw_sOpComment not in ("", "*"):
            obj.sOpComment = raw_sOpComment
        else:
            pass
        return obj
