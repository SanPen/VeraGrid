# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class SetVilytpage(DGSElement):
    """PowerFactory SetVilytpage presentation settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'WidthTit', 'iFontCmp', 'iFontLne1', 'iFontLne2', 'iFontDate', 'iFontTime', 'iFontPage', 'WidthFrm', 'hgtland', 'leftland', 'rightland', 'hgtpor', 'leftpor', 'rightpor', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "SetVilytpage"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("WidthTit", "i", "WidthTit", py_name="WidthTit"),
        DgsProperty("iFontCmp", "i", "iFontCmp", py_name="iFontCmp"),
        DgsProperty("iFontLne1", "i", "iFontLne1", py_name="iFontLne1"),
        DgsProperty("iFontLne2", "i", "iFontLne2", py_name="iFontLne2"),
        DgsProperty("iFontDate", "i", "iFontDate", py_name="iFontDate"),
        DgsProperty("iFontTime", "i", "iFontTime", py_name="iFontTime"),
        DgsProperty("iFontPage", "i", "iFontPage", py_name="iFontPage"),
        DgsProperty("WidthFrm", "i", "WidthFrm", py_name="WidthFrm"),
        DgsProperty("hgtland", "r", "hgtland", py_name="hgtland"),
        DgsProperty("leftland", "r", "leftland", py_name="leftland"),
        DgsProperty("rightland", "r", "rightland", py_name="rightland"),
        DgsProperty("hgtpor", "r", "hgtpor", py_name="hgtpor"),
        DgsProperty("leftpor", "r", "leftpor", py_name="leftpor"),
        DgsProperty("rightpor", "r", "rightpor", py_name="rightpor"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize presentation settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.WidthTit: int = 0
        self.iFontCmp: int = 0
        self.iFontLne1: int = 0
        self.iFontLne2: int = 0
        self.iFontDate: int = 0
        self.iFontTime: int = 0
        self.iFontPage: int = 0
        self.WidthFrm: int = 0
        self.hgtland: float = 0.0
        self.leftland: float = 0.0
        self.rightland: float = 0.0
        self.hgtpor: float = 0.0
        self.leftpor: float = 0.0
        self.rightpor: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
