# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement
from VeraGridEngine.IO.dgs.devices._parsing import dgs_get, split_dgs_line



class SetDesktop(DGSElement):
    """PowerFactory graphics board settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'xgrid_item', 'tabSplitGeometry', 'floatingGroupGeometry', 'iSchemeStatus', 'fit', 'map', 'iopt_onl', 'iopt_tim', 'auto_xscl', 'sh_tit', 'chart', 'iShown', 'iopt_col', 'curveTracking', 'editcmd', 'iorder', 'colour1', 'colour2', 'width1', 'width2', 'xgrid', 'xgrid_count', 'pfm_default', 'trg', 'dSplit', 'min', 'max', 'trigger', 'last', 'drel', 'gnrl_modif', 'Objectx', 'Variablex', 'descx', 'pfm_type', 'root_id', 'PlotTyp', 'pObjx', 'pRes', "raw_pfd_payload")
    element_type = "SetDesktop"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("xgrid_item", "a:4", "xgrid_item", py_name="xgrid_item"),
        DgsProperty("tabSplitGeometry", "a:512", "tabSplitGeometry", py_name="tabSplitGeometry"),
        DgsProperty("floatingGroupGeometry", "a:512", "floatingGroupGeometry", py_name="floatingGroupGeometry"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("fit", "i", "fit", py_name="fit"),
        DgsProperty("map", "i", "map", py_name="map"),
        DgsProperty("iopt_onl", "i", "iopt_onl", py_name="iopt_onl"),
        DgsProperty("iopt_tim", "i", "iopt_tim", py_name="iopt_tim"),
        DgsProperty("auto_xscl", "i", "auto_xscl", py_name="auto_xscl"),
        DgsProperty("sh_tit", "i", "sh_tit", py_name="sh_tit"),
        DgsProperty("chart", "i", "chart", py_name="chart"),
        DgsProperty("iShown", "i", "iShown", py_name="iShown"),
        DgsProperty("iopt_col", "i", "iopt_col", py_name="iopt_col"),
        DgsProperty("curveTracking", "i", "curveTracking", py_name="curveTracking"),
        DgsProperty("editcmd", "i", "editcmd", py_name="editcmd"),
        DgsProperty("iorder", "i", "iorder", py_name="iorder"),
        DgsProperty("colour1", "i", "colour1", py_name="colour1"),
        DgsProperty("colour2", "i", "colour2", py_name="colour2"),
        DgsProperty("width1", "i", "width1", py_name="width1"),
        DgsProperty("width2", "i", "width2", py_name="width2"),
        DgsProperty("xgrid", "i", "xgrid", py_name="xgrid"),
        DgsProperty("xgrid_count", "i", "xgrid_count", py_name="xgrid_count"),
        DgsProperty("pfm_default", "i", "pfm_default", py_name="pfm_default"),
        DgsProperty("trg", "r", "trg", py_name="trg"),
        DgsProperty("dSplit", "r", "dSplit", py_name="dSplit"),
        DgsProperty("min", "r", "min", py_name="min"),
        DgsProperty("max", "r", "max", py_name="max"),
        DgsProperty("trigger", "r", "trigger", py_name="trigger"),
        DgsProperty("last", "r", "last", py_name="last"),
        DgsProperty("drel", "r", "drel", py_name="drel"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("Objectx", "a:2048", "Objectx", py_name="Objectx"),
        DgsProperty("Variablex", "a:2048", "Variablex", py_name="Variablex"),
        DgsProperty("descx", "a:2048", "descx", py_name="descx"),
        DgsProperty("pfm_type", "a:2048", "pfm_type", py_name="pfm_type"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("PlotTyp", "p", "PlotTyp", py_name="PlotTyp"),
        DgsProperty("pObjx", "p", "pObjx", py_name="pObjx"),
        DgsProperty("pRes", "p", "pRes", py_name="pRes"),
    ]

    def __init__(self) -> None:
        """Initialize graphics board settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.xgrid_item: str = ""
        self.tabSplitGeometry: str = ""
        self.floatingGroupGeometry: str = ""
        self.iSchemeStatus: int = 0
        self.fit: int = 0
        self.map: int = 0
        self.iopt_onl: int = 0
        self.iopt_tim: int = 0
        self.auto_xscl: int = 0
        self.sh_tit: int = 0
        self.chart: int = 0
        self.iShown: int = 0
        self.iopt_col: int = 0
        self.curveTracking: int = 0
        self.editcmd: int = 0
        self.iorder: int = 0
        self.colour1: int = 0
        self.colour2: int = 0
        self.width1: int = 0
        self.width2: int = 0
        self.xgrid: int = 0
        self.xgrid_count: int = 0
        self.pfm_default: int = 0
        self.trg: float = 0.0
        self.dSplit: float = 0.0
        self.min: float = 0.0
        self.max: float = 0.0
        self.trigger: float = 0.0
        self.last: float = 0.0
        self.drel: float = 0.0
        self.gnrl_modif: int = 0
        self.Objectx: str = ""
        self.Variablex: str = ""
        self.descx: str = ""
        self.pfm_type: str = ""
        self.root_id: str | None = None
        self.PlotTyp: str | None = None
        self.pObjx: str | None = None
        self.pRes: str | None = None
        self.raw_pfd_payload: bytes | None = None

    @classmethod
    def parse_line(cls, line: str, header_map: dict[str, int]) -> SetDesktop:
        """Read graphics board text without removing whitespace.

        :param line: Complete DGS record.
        :param header_map: Column names and indices.
        :return: Parsed graphics board settings.
        """
        parts: List[str] = split_dgs_line(line)
        obj: SetDesktop = super().parse_line(line, header_map)
        raw_Objectx: str | None = dgs_get(parts, header_map, "Objectx")
        if raw_Objectx is not None and raw_Objectx != "*":
            obj.Objectx = raw_Objectx
        else:
            pass
        raw_Variablex: str | None = dgs_get(parts, header_map, "Variablex")
        if raw_Variablex is not None and raw_Variablex != "*":
            obj.Variablex = raw_Variablex
        else:
            pass
        raw_descx: str | None = dgs_get(parts, header_map, "descx")
        if raw_descx is not None and raw_descx != "*":
            obj.descx = raw_descx
        else:
            pass
        raw_pfm_type: str | None = dgs_get(parts, header_map, "pfm_type")
        if raw_pfm_type is not None and raw_pfm_type != "*":
            obj.pfm_type = raw_pfm_type
        else:
            pass
        return obj
