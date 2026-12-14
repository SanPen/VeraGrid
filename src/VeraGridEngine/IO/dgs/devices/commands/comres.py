# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_reference_vector, split_dgs_line



class ComRes(DGSElement):
    """PowerFactory result export settings and selected objects."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'f_name', 'scols', 'separator', 'decseprtr', 'iSchemeStatus', 'iopt_exp', 'nsteps', 'filtered', 'iopt_tsel', 'iopt_csel', 'iopt_head', 'iopt_locn', 'iopt_vars', 'iopt_fkey', 'iSampling', 'iopt_rscl', 'funAutoSampling', 'iopt_time', 'iopt_hdct', 'iopt_inloc', 'iopt_sep', 'iopt_honly', 'iopt_newx', 'iopt_sort', 'numberFormat', 'numberPrecisionFixed', 'numberPrecisionScientific', 'comtradeVersion', 'comtradeFormat', 'comtradeIncludeTimeInfo', 'order', 'from_', 'to', 'dSampling', 'scl_start', 'funSamplingRate', 'gnrl_modif', 'tablename', 'variable', 'root_id', 'pResult', 'database', 'timeSclObj', 'timeRefObj', "element", "resultobj", "raw_pfd_payload")
    element_type = "ComRes"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("f_name", "a:2048", "f_name", py_name="f_name"),
        DgsProperty("scols", "a:100", "scols", py_name="scols"),
        DgsProperty("separator", "a:4", "separator", py_name="separator"),
        DgsProperty("decseprtr", "a:4", "decseprtr", py_name="decseprtr"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_exp", "i", "iopt_exp", py_name="iopt_exp"),
        DgsProperty("nsteps", "i", "nsteps", py_name="nsteps"),
        DgsProperty("filtered", "i", "filtered", py_name="filtered"),
        DgsProperty("iopt_tsel", "i", "iopt_tsel", py_name="iopt_tsel"),
        DgsProperty("iopt_csel", "i", "iopt_csel", py_name="iopt_csel"),
        DgsProperty("iopt_head", "i", "iopt_head", py_name="iopt_head"),
        DgsProperty("iopt_locn", "i", "iopt_locn", py_name="iopt_locn"),
        DgsProperty("iopt_vars", "i", "iopt_vars", py_name="iopt_vars"),
        DgsProperty("iopt_fkey", "i", "iopt_fkey", py_name="iopt_fkey"),
        DgsProperty("iSampling", "i", "iSampling", py_name="iSampling"),
        DgsProperty("iopt_rscl", "i", "iopt_rscl", py_name="iopt_rscl"),
        DgsProperty("funAutoSampling", "i", "funAutoSampling", py_name="funAutoSampling"),
        DgsProperty("iopt_time", "i", "iopt_time", py_name="iopt_time"),
        DgsProperty("iopt_hdct", "i", "iopt_hdct", py_name="iopt_hdct"),
        DgsProperty("iopt_inloc", "i", "iopt_inloc", py_name="iopt_inloc"),
        DgsProperty("iopt_sep", "i", "iopt_sep", py_name="iopt_sep"),
        DgsProperty("iopt_honly", "i", "iopt_honly", py_name="iopt_honly"),
        DgsProperty("iopt_newx", "i", "iopt_newx", py_name="iopt_newx"),
        DgsProperty("iopt_sort", "i", "iopt_sort", py_name="iopt_sort"),
        DgsProperty("numberFormat", "i", "numberFormat", py_name="numberFormat"),
        DgsProperty("numberPrecisionFixed", "i", "numberPrecisionFixed", py_name="numberPrecisionFixed"),
        DgsProperty("numberPrecisionScientific", "i", "numberPrecisionScientific", py_name="numberPrecisionScientific"),
        DgsProperty("comtradeVersion", "i", "comtradeVersion", py_name="comtradeVersion"),
        DgsProperty("comtradeFormat", "i", "comtradeFormat", py_name="comtradeFormat"),
        DgsProperty("comtradeIncludeTimeInfo", "i", "comtradeIncludeTimeInfo", py_name="comtradeIncludeTimeInfo"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("from", "r", "from", py_name="from_"),
        DgsProperty("to", "r", "to", py_name="to"),
        DgsProperty("dSampling", "r", "dSampling", py_name="dSampling"),
        DgsProperty("scl_start", "r", "scl_start", py_name="scl_start"),
        DgsProperty("funSamplingRate", "r", "funSamplingRate", py_name="funSamplingRate"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("tablename", "a:2048", "tablename", py_name="tablename"),
        DgsProperty("variable", "a:2048", "variable", py_name="variable"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pResult", "p", "pResult", py_name="pResult"),
        DgsProperty("database", "p", "database", py_name="database"),
        DgsProperty("timeSclObj", "p", "timeSclObj", py_name="timeSclObj"),
        DgsProperty("timeRefObj", "p", "timeRefObj", py_name="timeRefObj"),
    ]

    def __init__(self) -> None:
        """Initialize result-export settings.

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
        self.f_name: str = ""
        self.scols: str = ""
        self.separator: str = ""
        self.decseprtr: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_exp: int = 0
        self.nsteps: int = 0
        self.filtered: int = 0
        self.iopt_tsel: int = 0
        self.iopt_csel: int = 0
        self.iopt_head: int = 0
        self.iopt_locn: int = 0
        self.iopt_vars: int = 0
        self.iopt_fkey: int = 0
        self.iSampling: int = 0
        self.iopt_rscl: int = 0
        self.funAutoSampling: int = 0
        self.iopt_time: int = 0
        self.iopt_hdct: int = 0
        self.iopt_inloc: int = 0
        self.iopt_sep: int = 0
        self.iopt_honly: int = 0
        self.iopt_newx: int = 0
        self.iopt_sort: int = 0
        self.numberFormat: int = 0
        self.numberPrecisionFixed: int = 0
        self.numberPrecisionScientific: int = 0
        self.comtradeVersion: int = 0
        self.comtradeFormat: int = 0
        self.comtradeIncludeTimeInfo: int = 0
        self.order: float = 0.0
        self.from_: float = 0.0
        self.to: float = 0.0
        self.dSampling: float = 0.0
        self.scl_start: float = 0.0
        self.funSamplingRate: float = 0.0
        self.gnrl_modif: int = 0
        self.tablename: str = ""
        self.variable: str = ""
        self.root_id: str | None = None
        self.pResult: str | None = None
        self.database: str | None = None
        self.timeSclObj: str | None = None
        self.timeRefObj: str | None = None
        self.element: List[str | None] = list()
        self.resultobj: List[str | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComRes:
        """Read selected element and result references.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed result-export settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComRes = super().parse_line(line, header_map)
        raw_variables: str | None = dgs_get(parts, header_map, "variable")
        raw_tablename: str | None = dgs_get(parts, header_map, "tablename")
        if raw_variables is not None and raw_variables != "*":
            obj.variable = raw_variables
        else:
            pass
        if raw_tablename is not None and raw_tablename != "*":
            obj.tablename = raw_tablename
        else:
            pass
        obj.element = parse_dgs_reference_vector(parts, header_map, "element")
        obj.resultobj = parse_dgs_reference_vector(parts, header_map, "resultobj")
        return obj
