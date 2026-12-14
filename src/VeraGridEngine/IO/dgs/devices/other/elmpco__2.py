# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmPco__2(DGSElement):
    """PowerFactory legacy ElmPco__2 dynamic-model parameters."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'iAstabint', 'dband', 'bp', 'bt', 'tp', 'td', 'tr', 'ty', 'tyo', 'tyc', 'yt_mx', 'yt_mn', 'gnrl_modif', 'root_id', 'typ_id', "raw_pfd_payload")
    element_type = "ElmPco__2"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("iAstabint", "i", "iAstabint", py_name="iAstabint"),
        DgsProperty("dband", "r", "dband", py_name="dband"),
        DgsProperty("bp", "r", "bp", py_name="bp"),
        DgsProperty("bt", "r", "bt", py_name="bt"),
        DgsProperty("tp", "r", "tp", py_name="tp"),
        DgsProperty("td", "r", "td", py_name="td"),
        DgsProperty("tr", "r", "tr", py_name="tr"),
        DgsProperty("ty", "r", "ty", py_name="ty"),
        DgsProperty("tyo", "r", "tyo", py_name="tyo"),
        DgsProperty("tyc", "r", "tyc", py_name="tyc"),
        DgsProperty("yt_mx", "r", "yt_mx", py_name="yt_mx"),
        DgsProperty("yt_mn", "r", "yt_mn", py_name="yt_mn"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize source parameters.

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
        self.outserv: int = 0
        self.iAstabint: int = 0
        self.dband: float = 0.0
        self.bp: float = 0.0
        self.bt: float = 0.0
        self.tp: float = 0.0
        self.td: float = 0.0
        self.tr: float = 0.0
        self.ty: float = 0.0
        self.tyo: float = 0.0
        self.tyc: float = 0.0
        self.yt_mx: float = 0.0
        self.yt_mn: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
