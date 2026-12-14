# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetAutofilter(DGSElement):
    """PowerFactory SetAutofilter source data."""

    __slots__ = ('ID', 'loc_name', 'fold_id', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'sOperator1', 'sOperator2', 'sValue2', 'iOperator1', 'iOperator2', 'dOperator1', 'dOperator2', 'tOperator1', 'tOperator2', 'oOperator1', 'format', 'iSchemeStatus', 'filterType', 'sRelation', 'iRelation', 'iValue1', 'iValue2', 'dRelation', 'tRelation', 'specialColumn', 'dValue1', 'dValue2', 'gnrl_modif', 'tValue1', 'tValue2', 'sValue1', 'columnVariable', 'root_id', 'colObject', "raw_pfd_payload")
    element_type = "SetAutofilter"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sOperator1", "a:20", "sOperator1", py_name="sOperator1"),
        DgsProperty("sOperator2", "a:20", "sOperator2", py_name="sOperator2"),
        DgsProperty("sValue2", "a:512", "sValue2", py_name="sValue2"),
        DgsProperty("iOperator1", "a:20", "iOperator1", py_name="iOperator1"),
        DgsProperty("iOperator2", "a:20", "iOperator2", py_name="iOperator2"),
        DgsProperty("dOperator1", "a:20", "dOperator1", py_name="dOperator1"),
        DgsProperty("dOperator2", "a:20", "dOperator2", py_name="dOperator2"),
        DgsProperty("tOperator1", "a:20", "tOperator1", py_name="tOperator1"),
        DgsProperty("tOperator2", "a:20", "tOperator2", py_name="tOperator2"),
        DgsProperty("oOperator1", "a:20", "oOperator1", py_name="oOperator1"),
        DgsProperty("format", "a:40", "format", py_name="format"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("filterType", "i", "filterType", py_name="filterType"),
        DgsProperty("sRelation", "i", "sRelation", py_name="sRelation"),
        DgsProperty("iRelation", "i", "iRelation", py_name="iRelation"),
        DgsProperty("iValue1", "i", "iValue1", py_name="iValue1"),
        DgsProperty("iValue2", "i", "iValue2", py_name="iValue2"),
        DgsProperty("dRelation", "i", "dRelation", py_name="dRelation"),
        DgsProperty("tRelation", "i", "tRelation", py_name="tRelation"),
        DgsProperty("specialColumn", "i", "specialColumn", py_name="specialColumn"),
        DgsProperty("dValue1", "r", "dValue1", py_name="dValue1"),
        DgsProperty("dValue2", "r", "dValue2", py_name="dValue2"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("tValue1", "i", "tValue1", py_name="tValue1"),
        DgsProperty("tValue2", "i", "tValue2", py_name="tValue2"),
        DgsProperty("sValue1", "a:512", "sValue1", py_name="sValue1"),
        DgsProperty("columnVariable", "a:255", "columnVariable", py_name="columnVariable"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("colObject", "p", "colObject", py_name="colObject"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str | None = None
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sOperator1: str = ""
        self.sOperator2: str = ""
        self.sValue2: str = ""
        self.iOperator1: str = ""
        self.iOperator2: str = ""
        self.dOperator1: str = ""
        self.dOperator2: str = ""
        self.tOperator1: str = ""
        self.tOperator2: str = ""
        self.oOperator1: str = ""
        self.format: str = ""
        self.iSchemeStatus: int = 0
        self.filterType: int = 0
        self.sRelation: int = 0
        self.iRelation: int = 0
        self.iValue1: int = 0
        self.iValue2: int = 0
        self.dRelation: int = 0
        self.tRelation: int = 0
        self.specialColumn: int = 0
        self.dValue1: float = 0.0
        self.dValue2: float = 0.0
        self.gnrl_modif: int = 0
        self.tValue1: int = 0
        self.tValue2: int = 0
        self.sValue1: str = ""
        self.columnVariable: str = ""
        self.root_id: str | None = None
        self.colObject: str | None = None
        self.raw_pfd_payload: bytes | None = None
