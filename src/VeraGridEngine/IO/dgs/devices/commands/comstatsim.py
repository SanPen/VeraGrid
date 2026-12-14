# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_bounded_float_vector, split_dgs_line



class ComStatsim(DGSElement):
    """PowerFactory ComStatsim source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_net', 'calcPeriod', 'iopt_maint', 'date', 'month', 'year', 'stepSize', 'stepUnit', 'iConsTimeDepMod', 'maxCtrlLoops', 'realTime', 'useRealTimeFac', 'iEnableParal', 'minCases', 'blockSize', 'iopt_action', 'iopt_rep', 'initType', 'isConsEvents', 'useNn', 'checkNn', 'order', 'realTimeFacRel', 'realTimeFacAbs', 'gnrl_modif', 'startTime', 'endTime', 'caseNum', 'root_id', 'results', 'addObjs2Transfer', 'pEvents', 'nnet', 'vecTimes', 'vecTimesIgn', 'raw_pfd_payload',)
    element_type = "ComStatsim"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('iopt_net', 101), ('calcPeriod', 101), ('iopt_maint', 101), ('date', 101), ('month', 101), ('year', 101), ('stepSize', 101), ('stepUnit', 101), ('iConsTimeDepMod', 101), ('maxCtrlLoops', 101), ('realTime', 101), ('useRealTimeFac', 101), ('iEnableParal', 101), ('minCases', 101), ('blockSize', 101), ('iopt_action', 101), ('iopt_rep', 101), ('initType', 101), ('isConsEvents', 101), ('useNn', 101), ('checkNn', 101), ('order', 102), ('realTimeFacRel', 102), ('realTimeFacAbs', 102), ('gnrl_modif', 104), ('startTime', 104), ('endTime', 104), ('vecTimes', 300), ('vecTimesIgn', 300), ('caseNum', 302), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('results', 400), ('addObjs2Transfer', 400), ('pEvents', 400), ('nnet', 400), ('charact', 500)]
    numeric_names = ('vecTimes', 'vecTimesIgn')
    reference_names = ()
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
        DgsProperty("iopt_net", "i", "iopt_net", py_name="iopt_net"),
        DgsProperty("calcPeriod", "i", "calcPeriod", py_name="calcPeriod"),
        DgsProperty("iopt_maint", "i", "iopt_maint", py_name="iopt_maint"),
        DgsProperty("date", "i", "date", py_name="date"),
        DgsProperty("month", "i", "month", py_name="month"),
        DgsProperty("year", "i", "year", py_name="year"),
        DgsProperty("stepSize", "i", "stepSize", py_name="stepSize"),
        DgsProperty("stepUnit", "i", "stepUnit", py_name="stepUnit"),
        DgsProperty("iConsTimeDepMod", "i", "iConsTimeDepMod", py_name="iConsTimeDepMod"),
        DgsProperty("maxCtrlLoops", "i", "maxCtrlLoops", py_name="maxCtrlLoops"),
        DgsProperty("realTime", "i", "realTime", py_name="realTime"),
        DgsProperty("useRealTimeFac", "i", "useRealTimeFac", py_name="useRealTimeFac"),
        DgsProperty("iEnableParal", "i", "iEnableParal", py_name="iEnableParal"),
        DgsProperty("minCases", "i", "minCases", py_name="minCases"),
        DgsProperty("blockSize", "i", "blockSize", py_name="blockSize"),
        DgsProperty("iopt_action", "i", "iopt_action", py_name="iopt_action"),
        DgsProperty("iopt_rep", "i", "iopt_rep", py_name="iopt_rep"),
        DgsProperty("initType", "i", "initType", py_name="initType"),
        DgsProperty("isConsEvents", "i", "isConsEvents", py_name="isConsEvents"),
        DgsProperty("useNn", "i", "useNn", py_name="useNn"),
        DgsProperty("checkNn", "i", "checkNn", py_name="checkNn"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("realTimeFacRel", "r", "realTimeFacRel", py_name="realTimeFacRel"),
        DgsProperty("realTimeFacAbs", "r", "realTimeFacAbs", py_name="realTimeFacAbs"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("startTime", "i", "startTime", py_name="startTime"),
        DgsProperty("endTime", "i", "endTime", py_name="endTime"),
        DgsProperty("caseNum", "a:2048", "caseNum", py_name="caseNum"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("results", "p", "results", py_name="results"),
        DgsProperty("addObjs2Transfer", "p", "addObjs2Transfer", py_name="addObjs2Transfer"),
        DgsProperty("pEvents", "p", "pEvents", py_name="pEvents"),
        DgsProperty("nnet", "p", "nnet", py_name="nnet"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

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
        self.iopt_net: int = 0
        self.calcPeriod: int = 0
        self.iopt_maint: int = 0
        self.date: int = 0
        self.month: int = 0
        self.year: int = 0
        self.stepSize: int = 0
        self.stepUnit: int = 0
        self.iConsTimeDepMod: int = 0
        self.maxCtrlLoops: int = 0
        self.realTime: int = 0
        self.useRealTimeFac: int = 0
        self.iEnableParal: int = 0
        self.minCases: int = 0
        self.blockSize: int = 0
        self.iopt_action: int = 0
        self.iopt_rep: int = 0
        self.initType: int = 0
        self.isConsEvents: int = 0
        self.useNn: int = 0
        self.checkNn: int = 0
        self.order: float = 0.0
        self.realTimeFacRel: float = 0.0
        self.realTimeFacAbs: float = 0.0
        self.gnrl_modif: int = 0
        self.startTime: int = 0
        self.endTime: int = 0
        self.caseNum: str = ""
        self.root_id: str | None = None
        self.results: str | None = None
        self.addObjs2Transfer: str | None = None
        self.pEvents: str | None = None
        self.nnet: str | None = None
        self.vecTimes: List[float | None] = list()
        self.vecTimesIgn: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    def numeric_vectors(self) -> Tuple[List[float | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return (self.vecTimes, self.vecTimesIgn)

    def reference_vectors(self) -> Tuple[List[str | None], ...]:
        """Return source vectors in field order.

        :return: Ordered source vectors.
        """
        return ()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComStatsim:
        """Read stored vectors and text.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed source object.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComStatsim = super().parse_line(line, header_map)
        obj.vecTimes = parse_dgs_bounded_float_vector(parts, header_map, "vecTimes", len(header_map))
        obj.vecTimesIgn = parse_dgs_bounded_float_vector(parts, header_map, "vecTimesIgn", len(header_map))
        raw_caseNum: str | None = dgs_get(parts, header_map, "caseNum")
        if raw_caseNum is not None and raw_caseNum != "*":
            obj.caseNum = raw_caseNum
        else:
            pass
        return obj
