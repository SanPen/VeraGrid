# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_float_vector, split_dgs_line



class ComSimoutage(DGSElement):
    """PowerFactory ComSimoutage analysis settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'useSensMethod', 'sensMethod', 'rasActive', 'rasOutput', 'checkSynch', 'iopt_asc', 'iopt_Shw', 'iopt_Linear', 'i_qbsens', 'iopt_init', 'scrCritSimple', 'scrCritComb', 'iIgnCriticalBC', 'iRedUnsupplied', 'iStopIfOverLd', 'iStopIfVlim', 'iBusFaultProc', 'iMsgOutput', 'iEnableParal', 'iEnableParalDC', 'iEnableParalTS', 'minCntcyAC', 'minCntcyDC', 'minCtParal', 'blockSize', 'stdBlockSize', 'blockSizeDC', 'stdBlockSizeDC', 'SleepTime', 'iShowDebug', 'iopt_action', 'iopt_method', 'iACDCCombine', 'iEnableTS', 'calcPeriod', 'date', 'month', 'year', 'stepSize', 'stepUnit', 'isPlannedOutages', 'isPlannedOutagesDummy', 'iPerformOpt', 'numDegree', 'iRecalcBase', 'iNewTopo', 'forceStd', 'iUpdt', 'screeningMeth', 'screenRecOnly', 'dynamicCase', 'iDynamicMode', 'iopt_noloss', 'recLimit_nk', 'i_gensens', 'iopt_cntldf', 'iopt_cnttime', 'iopt_evts', 'iopt_record', 'diffLoadRestr', 'minVoltRestr', 'maxVoltRestr', 'diffVoltRestr', 'recTermLoad', 'addSumResults', 'iConsSwSc', 'iQBEffMeth', 'order', 'loadmax', 'vlmin', 'vlmax', 'vmax_step', 'loadmax_nk', 'vlmin_nk', 'vlmax_nk', 'vmax_step_nk', 'sensThreshBus', 'sensThreshBra', 'maxLoadAbs', 'maxLoad', 'stepLoad', 'maxld_nk', 'vmin_nk', 'vmax_nk', 'maxLoadBase', 'diffLoadBase', 'minVoltBase', 'maxVoltBase', 'diffVoltBase', 'phiu_step', 'phiu_step_nk', 'asynchLim', 'PostContTime', 'upd_time', 'termLoadThres', 'gnrl_modif', 'startTime', 'endTime', 'caseNum', 'root_id', 'setExclude', 'addObjs2Transfer', 'pRegion', 'pFilter', 'p_rescnt', 'p_rescntDC', "studyTime", "bIgnoreTime", "timePhases", "raw_pfd_payload")
    element_type = "ComSimoutage"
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
        DgsProperty("useSensMethod", "i", "useSensMethod", py_name="useSensMethod"),
        DgsProperty("sensMethod", "i", "sensMethod", py_name="sensMethod"),
        DgsProperty("rasActive", "i", "rasActive", py_name="rasActive"),
        DgsProperty("rasOutput", "i", "rasOutput", py_name="rasOutput"),
        DgsProperty("checkSynch", "i", "checkSynch", py_name="checkSynch"),
        DgsProperty("iopt_asc", "i", "iopt_asc", py_name="iopt_asc"),
        DgsProperty("iopt_Shw", "i", "iopt_Shw", py_name="iopt_Shw"),
        DgsProperty("iopt_Linear", "i", "iopt_Linear", py_name="iopt_Linear"),
        DgsProperty("i_qbsens", "i", "i_qbsens", py_name="i_qbsens"),
        DgsProperty("iopt_init", "i", "iopt_init", py_name="iopt_init"),
        DgsProperty("scrCritSimple", "i", "scrCritSimple", py_name="scrCritSimple"),
        DgsProperty("scrCritComb", "i", "scrCritComb", py_name="scrCritComb"),
        DgsProperty("iIgnCriticalBC", "i", "iIgnCriticalBC", py_name="iIgnCriticalBC"),
        DgsProperty("iRedUnsupplied", "i", "iRedUnsupplied", py_name="iRedUnsupplied"),
        DgsProperty("iStopIfOverLd", "i", "iStopIfOverLd", py_name="iStopIfOverLd"),
        DgsProperty("iStopIfVlim", "i", "iStopIfVlim", py_name="iStopIfVlim"),
        DgsProperty("iBusFaultProc", "i", "iBusFaultProc", py_name="iBusFaultProc"),
        DgsProperty("iMsgOutput", "i", "iMsgOutput", py_name="iMsgOutput"),
        DgsProperty("iEnableParal", "i", "iEnableParal", py_name="iEnableParal"),
        DgsProperty("iEnableParalDC", "i", "iEnableParalDC", py_name="iEnableParalDC"),
        DgsProperty("iEnableParalTS", "i", "iEnableParalTS", py_name="iEnableParalTS"),
        DgsProperty("minCntcyAC", "i", "minCntcyAC", py_name="minCntcyAC"),
        DgsProperty("minCntcyDC", "i", "minCntcyDC", py_name="minCntcyDC"),
        DgsProperty("minCtParal", "i", "minCtParal", py_name="minCtParal"),
        DgsProperty("blockSize", "i", "blockSize", py_name="blockSize"),
        DgsProperty("stdBlockSize", "i", "stdBlockSize", py_name="stdBlockSize"),
        DgsProperty("blockSizeDC", "i", "blockSizeDC", py_name="blockSizeDC"),
        DgsProperty("stdBlockSizeDC", "i", "stdBlockSizeDC", py_name="stdBlockSizeDC"),
        DgsProperty("SleepTime", "i", "SleepTime", py_name="SleepTime"),
        DgsProperty("iShowDebug", "i", "iShowDebug", py_name="iShowDebug"),
        DgsProperty("iopt_action", "i", "iopt_action", py_name="iopt_action"),
        DgsProperty("iopt_method", "i", "iopt_method", py_name="iopt_method"),
        DgsProperty("iACDCCombine", "i", "iACDCCombine", py_name="iACDCCombine"),
        DgsProperty("iEnableTS", "i", "iEnableTS", py_name="iEnableTS"),
        DgsProperty("calcPeriod", "i", "calcPeriod", py_name="calcPeriod", optional=True),
        DgsProperty("date", "i", "date", py_name="date", optional=True),
        DgsProperty("month", "i", "month", py_name="month", optional=True),
        DgsProperty("year", "i", "year", py_name="year", optional=True),
        DgsProperty("stepSize", "i", "stepSize", py_name="stepSize", optional=True),
        DgsProperty("stepUnit", "i", "stepUnit", py_name="stepUnit", optional=True),
        DgsProperty("isPlannedOutages", "i", "isPlannedOutages", py_name="isPlannedOutages"),
        DgsProperty("isPlannedOutagesDummy", "i", "isPlannedOutagesDummy", py_name="isPlannedOutagesDummy", optional=True),
        DgsProperty("iPerformOpt", "i", "iPerformOpt", py_name="iPerformOpt"),
        DgsProperty("numDegree", "i", "numDegree", py_name="numDegree"),
        DgsProperty("iRecalcBase", "i", "iRecalcBase", py_name="iRecalcBase"),
        DgsProperty("iNewTopo", "i", "iNewTopo", py_name="iNewTopo"),
        DgsProperty("forceStd", "i", "forceStd", py_name="forceStd"),
        DgsProperty("iUpdt", "i", "iUpdt", py_name="iUpdt"),
        DgsProperty("screeningMeth", "i", "screeningMeth", py_name="screeningMeth"),
        DgsProperty("screenRecOnly", "i", "screenRecOnly", py_name="screenRecOnly"),
        DgsProperty("dynamicCase", "i", "dynamicCase", py_name="dynamicCase"),
        DgsProperty("iDynamicMode", "i", "iDynamicMode", py_name="iDynamicMode"),
        DgsProperty("iopt_noloss", "i", "iopt_noloss", py_name="iopt_noloss"),
        DgsProperty("recLimit_nk", "i", "recLimit_nk", py_name="recLimit_nk"),
        DgsProperty("i_gensens", "i", "i_gensens", py_name="i_gensens"),
        DgsProperty("iopt_cntldf", "i", "iopt_cntldf", py_name="iopt_cntldf"),
        DgsProperty("iopt_cnttime", "i", "iopt_cnttime", py_name="iopt_cnttime"),
        DgsProperty("iopt_evts", "i", "iopt_evts", py_name="iopt_evts"),
        DgsProperty("iopt_record", "i", "iopt_record", py_name="iopt_record"),
        DgsProperty("diffLoadRestr", "i", "diffLoadRestr", py_name="diffLoadRestr"),
        DgsProperty("minVoltRestr", "i", "minVoltRestr", py_name="minVoltRestr"),
        DgsProperty("maxVoltRestr", "i", "maxVoltRestr", py_name="maxVoltRestr"),
        DgsProperty("diffVoltRestr", "i", "diffVoltRestr", py_name="diffVoltRestr"),
        DgsProperty("recTermLoad", "i", "recTermLoad", py_name="recTermLoad"),
        DgsProperty("addSumResults", "i", "addSumResults", py_name="addSumResults"),
        DgsProperty("iConsSwSc", "i", "iConsSwSc", py_name="iConsSwSc"),
        DgsProperty("iQBEffMeth", "i", "iQBEffMeth", py_name="iQBEffMeth"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("loadmax", "r", "loadmax", py_name="loadmax"),
        DgsProperty("vlmin", "r", "vlmin", py_name="vlmin"),
        DgsProperty("vlmax", "r", "vlmax", py_name="vlmax"),
        DgsProperty("vmax_step", "r", "vmax_step", py_name="vmax_step"),
        DgsProperty("loadmax_nk", "r", "loadmax_nk", py_name="loadmax_nk"),
        DgsProperty("vlmin_nk", "r", "vlmin_nk", py_name="vlmin_nk"),
        DgsProperty("vlmax_nk", "r", "vlmax_nk", py_name="vlmax_nk"),
        DgsProperty("vmax_step_nk", "r", "vmax_step_nk", py_name="vmax_step_nk"),
        DgsProperty("sensThreshBus", "r", "sensThreshBus", py_name="sensThreshBus"),
        DgsProperty("sensThreshBra", "r", "sensThreshBra", py_name="sensThreshBra"),
        DgsProperty("maxLoadAbs", "r", "maxLoadAbs", py_name="maxLoadAbs"),
        DgsProperty("maxLoad", "r", "maxLoad", py_name="maxLoad"),
        DgsProperty("stepLoad", "r", "stepLoad", py_name="stepLoad"),
        DgsProperty("maxld_nk", "r", "maxld_nk", py_name="maxld_nk"),
        DgsProperty("vmin_nk", "r", "vmin_nk", py_name="vmin_nk"),
        DgsProperty("vmax_nk", "r", "vmax_nk", py_name="vmax_nk"),
        DgsProperty("maxLoadBase", "r", "maxLoadBase", py_name="maxLoadBase"),
        DgsProperty("diffLoadBase", "r", "diffLoadBase", py_name="diffLoadBase"),
        DgsProperty("minVoltBase", "r", "minVoltBase", py_name="minVoltBase"),
        DgsProperty("maxVoltBase", "r", "maxVoltBase", py_name="maxVoltBase"),
        DgsProperty("diffVoltBase", "r", "diffVoltBase", py_name="diffVoltBase"),
        DgsProperty("phiu_step", "r", "phiu_step", py_name="phiu_step"),
        DgsProperty("phiu_step_nk", "r", "phiu_step_nk", py_name="phiu_step_nk"),
        DgsProperty("asynchLim", "r", "asynchLim", py_name="asynchLim"),
        DgsProperty("PostContTime", "r", "PostContTime", py_name="PostContTime"),
        DgsProperty("upd_time", "r", "upd_time", py_name="upd_time"),
        DgsProperty("termLoadThres", "r", "termLoadThres", py_name="termLoadThres"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("startTime", "i", "startTime", py_name="startTime", optional=True),
        DgsProperty("endTime", "i", "endTime", py_name="endTime", optional=True),
        DgsProperty("caseNum", "a:2048", "caseNum", py_name="caseNum"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("setExclude", "p", "setExclude", py_name="setExclude"),
        DgsProperty("addObjs2Transfer", "p", "addObjs2Transfer", py_name="addObjs2Transfer"),
        DgsProperty("pRegion", "p", "pRegion", py_name="pRegion"),
        DgsProperty("pFilter", "p", "pFilter", py_name="pFilter"),
        DgsProperty("p_rescnt", "p", "p_rescnt", py_name="p_rescnt"),
        DgsProperty("p_rescntDC", "p", "p_rescntDC", py_name="p_rescntDC"),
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
        self.useSensMethod: int = 0
        self.sensMethod: int = 0
        self.rasActive: int = 0
        self.rasOutput: int = 0
        self.checkSynch: int = 0
        self.iopt_asc: int = 0
        self.iopt_Shw: int = 0
        self.iopt_Linear: int = 0
        self.i_qbsens: int = 0
        self.iopt_init: int = 0
        self.scrCritSimple: int = 0
        self.scrCritComb: int = 0
        self.iIgnCriticalBC: int = 0
        self.iRedUnsupplied: int = 0
        self.iStopIfOverLd: int = 0
        self.iStopIfVlim: int = 0
        self.iBusFaultProc: int = 0
        self.iMsgOutput: int = 0
        self.iEnableParal: int = 0
        self.iEnableParalDC: int = 0
        self.iEnableParalTS: int = 0
        self.minCntcyAC: int = 0
        self.minCntcyDC: int = 0
        self.minCtParal: int = 0
        self.blockSize: int = 0
        self.stdBlockSize: int = 0
        self.blockSizeDC: int = 0
        self.stdBlockSizeDC: int = 0
        self.SleepTime: int = 0
        self.iShowDebug: int = 0
        self.iopt_action: int = 0
        self.iopt_method: int = 0
        self.iACDCCombine: int = 0
        self.iEnableTS: int = 0
        self.calcPeriod: int | None = None
        self.date: int | None = None
        self.month: int | None = None
        self.year: int | None = None
        self.stepSize: int | None = None
        self.stepUnit: int | None = None
        self.isPlannedOutages: int = 0
        self.isPlannedOutagesDummy: int | None = None
        self.iPerformOpt: int = 0
        self.numDegree: int = 0
        self.iRecalcBase: int = 0
        self.iNewTopo: int = 0
        self.forceStd: int = 0
        self.iUpdt: int = 0
        self.screeningMeth: int = 0
        self.screenRecOnly: int = 0
        self.dynamicCase: int = 0
        self.iDynamicMode: int = 0
        self.iopt_noloss: int = 0
        self.recLimit_nk: int = 0
        self.i_gensens: int = 0
        self.iopt_cntldf: int = 0
        self.iopt_cnttime: int = 0
        self.iopt_evts: int = 0
        self.iopt_record: int = 0
        self.diffLoadRestr: int = 0
        self.minVoltRestr: int = 0
        self.maxVoltRestr: int = 0
        self.diffVoltRestr: int = 0
        self.recTermLoad: int = 0
        self.addSumResults: int = 0
        self.iConsSwSc: int = 0
        self.iQBEffMeth: int = 0
        self.order: float = 0.0
        self.loadmax: float = 0.0
        self.vlmin: float = 0.0
        self.vlmax: float = 0.0
        self.vmax_step: float = 0.0
        self.loadmax_nk: float = 0.0
        self.vlmin_nk: float = 0.0
        self.vlmax_nk: float = 0.0
        self.vmax_step_nk: float = 0.0
        self.sensThreshBus: float = 0.0
        self.sensThreshBra: float = 0.0
        self.maxLoadAbs: float = 0.0
        self.maxLoad: float = 0.0
        self.stepLoad: float = 0.0
        self.maxld_nk: float = 0.0
        self.vmin_nk: float = 0.0
        self.vmax_nk: float = 0.0
        self.maxLoadBase: float = 0.0
        self.diffLoadBase: float = 0.0
        self.minVoltBase: float = 0.0
        self.maxVoltBase: float = 0.0
        self.diffVoltBase: float = 0.0
        self.phiu_step: float = 0.0
        self.phiu_step_nk: float = 0.0
        self.asynchLim: float = 0.0
        self.PostContTime: float = 0.0
        self.upd_time: float = 0.0
        self.termLoadThres: float = 0.0
        self.gnrl_modif: int = 0
        self.startTime: int | None = None
        self.endTime: int | None = None
        self.caseNum: str = ""
        self.root_id: str | None = None
        self.setExclude: str | None = None
        self.addObjs2Transfer: str | None = None
        self.pRegion: str | None = None
        self.pFilter: str | None = None
        self.p_rescnt: str | None = None
        self.p_rescntDC: str | None = None
        self.studyTime: List[float | None] = list()
        self.bIgnoreTime: List[float | None] = list()
        self.timePhases: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComSimoutage:
        """Read the stored analysis text and vectors.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed analysis command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComSimoutage = super().parse_line(line, header_map)
        raw_caseNum: str | None = dgs_get(parts, header_map, "caseNum")
        if raw_caseNum is not None and raw_caseNum != "*":
            obj.caseNum = raw_caseNum
        else:
            pass
        obj.studyTime = parse_dgs_float_vector(parts, header_map, "studyTime")
        obj.bIgnoreTime = parse_dgs_float_vector(parts, header_map, "bIgnoreTime")
        obj.timePhases = parse_dgs_float_vector(parts, header_map, "timePhases")
        return obj
