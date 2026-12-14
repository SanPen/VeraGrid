# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, split_dgs_line



class ComHldf(DGSElement):
    """PowerFactory ComHldf analysis settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_net', 'iopt_allfrq', 'iopt_thd', 'iFilterVars', 'outMsgType', 'iopt_hrmsrc', 'calcCont', 'iopt_flicker', 'iopt_SkV', 'iopt_pseq', 'maxHrmOrder', 'userDefHrmOrder', 'iopt_HF', 'ioutall', 'order', 'frnom', 'fshow', 'ifshow', 'minTHD', 'minHD', 'expQ', 'ifstart', 'ifstop', 'gnrl_modif', 'root_id', 'p_resvar', 'pInputCont', 'hrm_userdef1', 'alpha_userdef1', 'hrm_userdef2', 'alpha_userdef2', "raw_pfd_payload")
    element_type = "ComHldf"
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
        DgsProperty("iopt_allfrq", "i", "iopt_allfrq", py_name="iopt_allfrq"),
        DgsProperty("iopt_thd", "i", "iopt_thd", py_name="iopt_thd"),
        DgsProperty("iFilterVars", "i", "iFilterVars", py_name="iFilterVars"),
        DgsProperty("outMsgType", "i", "outMsgType", py_name="outMsgType"),
        DgsProperty("iopt_hrmsrc", "i", "iopt_hrmsrc", py_name="iopt_hrmsrc"),
        DgsProperty("calcCont", "i", "calcCont", py_name="calcCont"),
        DgsProperty("iopt_flicker", "i", "iopt_flicker", py_name="iopt_flicker"),
        DgsProperty("iopt_SkV", "i", "iopt_SkV", py_name="iopt_SkV"),
        DgsProperty("iopt_pseq", "i", "iopt_pseq", py_name="iopt_pseq"),
        DgsProperty("maxHrmOrder", "i", "maxHrmOrder", py_name="maxHrmOrder"),
        DgsProperty("userDefHrmOrder", "i", "userDefHrmOrder", py_name="userDefHrmOrder"),
        DgsProperty("iopt_HF", "i", "iopt_HF", py_name="iopt_HF"),
        DgsProperty("ioutall", "i", "ioutall", py_name="ioutall"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("frnom", "r", "frnom", py_name="frnom"),
        DgsProperty("fshow", "r", "fshow", py_name="fshow"),
        DgsProperty("ifshow", "r", "ifshow", py_name="ifshow"),
        DgsProperty("minTHD", "r", "minTHD", py_name="minTHD"),
        DgsProperty("minHD", "r", "minHD", py_name="minHD"),
        DgsProperty("expQ", "r", "expQ", py_name="expQ"),
        DgsProperty("ifstart", "r", "ifstart", py_name="ifstart"),
        DgsProperty("ifstop", "r", "ifstop", py_name="ifstop"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_resvar", "p", "p_resvar", py_name="p_resvar"),
        DgsProperty("pInputCont", "p", "pInputCont", py_name="pInputCont"),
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
        self.iopt_net: int = 0
        self.iopt_allfrq: int = 0
        self.iopt_thd: int = 0
        self.iFilterVars: int = 0
        self.outMsgType: int = 0
        self.iopt_hrmsrc: int = 0
        self.calcCont: int = 0
        self.iopt_flicker: int = 0
        self.iopt_SkV: int = 0
        self.iopt_pseq: int = 0
        self.maxHrmOrder: int = 0
        self.userDefHrmOrder: int = 0
        self.iopt_HF: int = 0
        self.ioutall: int = 0
        self.order: float = 0.0
        self.frnom: float = 0.0
        self.fshow: float = 0.0
        self.ifshow: float = 0.0
        self.minTHD: float = 0.0
        self.minHD: float = 0.0
        self.expQ: float = 0.0
        self.ifstart: float = 0.0
        self.ifstop: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.p_resvar: str | None = None
        self.pInputCont: str | None = None
        self.hrm_userdef1: List[float | None] = list()
        self.alpha_userdef1: List[float | None] = list()
        self.hrm_userdef2: List[float | None] = list()
        self.alpha_userdef2: List[float | None] = list()
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComHldf:
        """Read source vectors or file paths.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed analysis command.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComHldf = super().parse_line(line, header_map)
        obj.hrm_userdef1 = parse_dgs_float_vector(parts, header_map, "hrm_userdef1")
        obj.alpha_userdef1 = parse_dgs_float_vector(parts, header_map, "alpha_userdef1")
        obj.hrm_userdef2 = parse_dgs_float_vector(parts, header_map, "hrm_userdef2")
        obj.alpha_userdef2 = parse_dgs_float_vector(parts, header_map, "alpha_userdef2")
        return obj
