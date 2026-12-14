# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmVco__1(DGSElement):
    """PowerFactory legacy ElmVco__1 dynamic-model parameters."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'iAstabint', 'tvm', 'vspp', 'tspi', 'ur_mx', 'ur_mn', 'terr', 'vss', 'tst', 'efdmx', 'efdmn', 'kur', 'kui', 'kir', 'kii', 'ib_sl', 'gnrl_modif', 'root_id', 'typ_id', "raw_pfd_payload")
    element_type = "ElmVco__1"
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
        DgsProperty("tvm", "r", "tvm", py_name="tvm"),
        DgsProperty("vspp", "r", "vspp", py_name="vspp"),
        DgsProperty("tspi", "r", "tspi", py_name="tspi"),
        DgsProperty("ur_mx", "r", "ur_mx", py_name="ur_mx"),
        DgsProperty("ur_mn", "r", "ur_mn", py_name="ur_mn"),
        DgsProperty("terr", "r", "terr", py_name="terr"),
        DgsProperty("vss", "r", "vss", py_name="vss"),
        DgsProperty("tst", "r", "tst", py_name="tst"),
        DgsProperty("efdmx", "r", "efdmx", py_name="efdmx"),
        DgsProperty("efdmn", "r", "efdmn", py_name="efdmn"),
        DgsProperty("kur", "r", "kur", py_name="kur"),
        DgsProperty("kui", "r", "kui", py_name="kui"),
        DgsProperty("kir", "r", "kir", py_name="kir"),
        DgsProperty("kii", "r", "kii", py_name="kii"),
        DgsProperty("ib_sl", "r", "ib_sl", py_name="ib_sl"),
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
        self.tvm: float = 0.0
        self.vspp: float = 0.0
        self.tspi: float = 0.0
        self.ur_mx: float = 0.0
        self.ur_mn: float = 0.0
        self.terr: float = 0.0
        self.vss: float = 0.0
        self.tst: float = 0.0
        self.efdmx: float = 0.0
        self.efdmn: float = 0.0
        self.kur: float = 0.0
        self.kui: float = 0.0
        self.kir: float = 0.0
        self.kii: float = 0.0
        self.ib_sl: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
