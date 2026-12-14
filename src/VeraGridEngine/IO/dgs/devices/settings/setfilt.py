# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, parse_dgs_string_vector, split_dgs_line



class SetFilt(DGSElement):
    """PowerFactory SetFilt selection or filtering object."""

    __slots__ = ('ID', 'loc_name', 'fold_id', 'root_id', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'gnrl_modif', 'varName', 'outserv', 'isubfold', 'icalcrel', 'iopt_sgl', 'color', 'iautocol', 'icolbr', 'icoups', 'istopmatch', 'isrchstr', 'invers', 'icase', 'ireg', 'iword', 'ibinsgl', 'filterFromNodes', 'order', 'pstart', 'pGraphic', 'cmpObj', 'objset', 'expr', 'sInFold', 'ptrName')
    element_type = "SetFilt"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("varName", "a:512", "varName", py_name="varName"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("isubfold", "i", "isubfold", py_name="isubfold"),
        DgsProperty("icalcrel", "i", "icalcrel", py_name="icalcrel"),
        DgsProperty("iopt_sgl", "i", "iopt_sgl", py_name="iopt_sgl"),
        DgsProperty("color", "i", "color", py_name="color"),
        DgsProperty("iautocol", "i", "iautocol", py_name="iautocol"),
        DgsProperty("icolbr", "i", "icolbr", py_name="icolbr"),
        DgsProperty("icoups", "i", "icoups", py_name="icoups"),
        DgsProperty("istopmatch", "i", "istopmatch", py_name="istopmatch"),
        DgsProperty("isrchstr", "i", "isrchstr", py_name="isrchstr"),
        DgsProperty("invers", "i", "invers", py_name="invers"),
        DgsProperty("icase", "i", "icase", py_name="icase"),
        DgsProperty("ireg", "i", "ireg", py_name="ireg"),
        DgsProperty("iword", "i", "iword", py_name="iword"),
        DgsProperty("ibinsgl", "i", "ibinsgl", py_name="ibinsgl"),
        DgsProperty("filterFromNodes", "i", "filterFromNodes", py_name="filterFromNodes"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("pstart", "p", "pstart", py_name="pstart"),
        DgsProperty("pGraphic", "p", "pGraphic", py_name="pGraphic"),
        DgsProperty("cmpObj", "p", "cmpObj", py_name="cmpObj"),
    ]

    def __init__(self) -> None:
        """Initialize SetFilt fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.varName: str = ""
        self.outserv: int = 0
        self.isubfold: int = 0
        self.icalcrel: int = 0
        self.iopt_sgl: int = 0
        self.color: int = 0
        self.iautocol: int = 0
        self.icolbr: int = 0
        self.icoups: int = 0
        self.istopmatch: int = 0
        self.isrchstr: int = 0
        self.invers: int = 0
        self.icase: int = 0
        self.ireg: int = 0
        self.iword: int = 0
        self.ibinsgl: int = 0
        self.filterFromNodes: int = 0
        self.order: float = 0.0
        self.pstart: str | None = None
        self.pGraphic: str | None = None
        self.cmpObj: str | None = None
        self.objset: str = ""
        self.expr: str = ""
        self.sInFold: str = ""
        self.ptrName: str | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetFilt:
        """Parse the variable fields alongside scalar properties.

        :param line: DGS record.
        :param header_map: Column names and their indices.
        :return: Parsed selection or filter.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetFilt = super().parse_line(line, header_map)
        objset: str | None = parse_dgs_string_vector(parts, header_map, "objset")
        if objset is not None:
            obj.objset = objset
        else:
            pass
        expr: str | None = parse_dgs_string_vector(parts, header_map, "expr")
        if expr is not None:
            obj.expr = expr
        else:
            pass
        sInFold: str | None = parse_dgs_string_vector(parts, header_map, "sInFold")
        if sInFold is not None:
            obj.sInFold = sInFold
        else:
            pass
        ptrName: str | None = parse_dgs_string_vector(parts, header_map, "ptrName")
        if dgs_get(parts, header_map, "ptrName:SIZEROW") == "*":
            ptrName = None
        else:
            pass
        if ptrName is not None:
            obj.ptrName = ptrName
        else:
            pass
        return obj
