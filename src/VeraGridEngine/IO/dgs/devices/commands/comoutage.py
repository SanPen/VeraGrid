# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import parse_dgs_float_vector, parse_dgs_reference_vector, split_dgs_line



class ComOutage(DGSElement):
    """PowerFactory ComOutage settings and associated references."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'restore', 'iopt_evts', 'iSchemeStatus', 'outserv', 'number', 'year', 'cluster', 'iPsensOnly', 'iOneSide', 'idynamic', 'n_k', 'BBFault', 'iNoSupply', 'order', 'gnrl_modif', 'studyTime', 'fold_id', 'root_id', 'pCase', 'IntState', 'Elms', 'Nodes', 'Couplers', 'CouplersClose', 'Faults', 'pSWSC')
    element_type = "ComOutage"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("restore", "a:6", "restore", py_name="restore"),
        DgsProperty("iopt_evts", "a:6", "iopt_evts", py_name="iopt_evts"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("number", "i", "number", py_name="number"),
        DgsProperty("year", "i", "year", py_name="year"),
        DgsProperty("cluster", "i", "cluster", py_name="cluster"),
        DgsProperty("iPsensOnly", "i", "iPsensOnly", py_name="iPsensOnly"),
        DgsProperty("iOneSide", "i", "iOneSide", py_name="iOneSide"),
        DgsProperty("idynamic", "i", "idynamic", py_name="idynamic"),
        DgsProperty("n_k", "i", "n_k", py_name="n_k"),
        DgsProperty("BBFault", "i", "BBFault", py_name="BBFault"),
        DgsProperty("iNoSupply", "i", "iNoSupply", py_name="iNoSupply"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("studyTime", "i", "studyTime", py_name="studyTime"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pCase", "p", "pCase", py_name="pCase"),
    ]

    def __init__(self) -> None:
        """Initialize ComOutage fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.addoptions: str = ""
        self.restore: str = ""
        self.iopt_evts: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.number: int = 0
        self.year: int = 0
        self.cluster: int = 0
        self.iPsensOnly: int = 0
        self.iOneSide: int = 0
        self.idynamic: int = 0
        self.n_k: int = 0
        self.BBFault: int = 0
        self.iNoSupply: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.studyTime: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.pCase: str | None = None
        self.IntState: List[float | None] = list()
        self.Elms: List[str | None] = list()
        self.Nodes: List[str | None] = list()
        self.Couplers: List[str | None] = list()
        self.CouplersClose: List[str | None] = list()
        self.Faults: List[str | None] = list()
        self.pSWSC: List[str | None] = list()

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> ComOutage:
        """Parse outage state and sparse reference vectors.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed outage.
        """
        parts: List[str] = split_dgs_line(line)
        obj: ComOutage = super().parse_line(line, header_map)
        obj.IntState = parse_dgs_float_vector(parts, header_map, "IntState")
        obj.Elms = parse_dgs_reference_vector(parts, header_map, "Elms")
        obj.Nodes = parse_dgs_reference_vector(parts, header_map, "Nodes")
        obj.Couplers = parse_dgs_reference_vector(parts, header_map, "Couplers")
        obj.CouplersClose = parse_dgs_reference_vector(parts, header_map, "CouplersClose")
        obj.Faults = parse_dgs_reference_vector(parts, header_map, "Faults")
        obj.pSWSC = parse_dgs_reference_vector(parts, header_map, "pSWSC")
        return obj
