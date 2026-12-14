# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmPco__17(DGSElement):
    """PowerFactory legacy ElmPco__17 dynamic-model parameters."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'iAstabint', 'w_', 'x_', 'y_', 'z_', 'etd', 'trate', 'tdel', 'pc_mx', 'pc_mn', 'ecr', 'k3', 'a_', 'b_', 'c_', 'tauf', 'kf', 'k5', 'k4', 't3', 't4', 'taut', 't5', 'af1', 'bf1', 'thetr', 'k6', 'gnrl_modif', 'root_id', 'typ_id', "raw_pfd_payload")
    element_type = "ElmPco__17"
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
        DgsProperty("w_", "r", "w_", py_name="w_"),
        DgsProperty("x_", "r", "x_", py_name="x_"),
        DgsProperty("y_", "r", "y_", py_name="y_"),
        DgsProperty("z_", "r", "z_", py_name="z_"),
        DgsProperty("etd", "r", "etd", py_name="etd"),
        DgsProperty("trate", "r", "trate", py_name="trate"),
        DgsProperty("tdel", "r", "tdel", py_name="tdel"),
        DgsProperty("pc_mx", "r", "pc_mx", py_name="pc_mx"),
        DgsProperty("pc_mn", "r", "pc_mn", py_name="pc_mn"),
        DgsProperty("ecr", "r", "ecr", py_name="ecr"),
        DgsProperty("k3", "r", "k3", py_name="k3"),
        DgsProperty("a_", "r", "a_", py_name="a_"),
        DgsProperty("b_", "r", "b_", py_name="b_"),
        DgsProperty("c_", "r", "c_", py_name="c_"),
        DgsProperty("tauf", "r", "tauf", py_name="tauf"),
        DgsProperty("kf", "r", "kf", py_name="kf"),
        DgsProperty("k5", "r", "k5", py_name="k5"),
        DgsProperty("k4", "r", "k4", py_name="k4"),
        DgsProperty("t3", "r", "t3", py_name="t3"),
        DgsProperty("t4", "r", "t4", py_name="t4"),
        DgsProperty("taut", "r", "taut", py_name="taut"),
        DgsProperty("t5", "r", "t5", py_name="t5"),
        DgsProperty("af1", "r", "af1", py_name="af1"),
        DgsProperty("bf1", "r", "bf1", py_name="bf1"),
        DgsProperty("thetr", "r", "thetr", py_name="thetr"),
        DgsProperty("k6", "r", "k6", py_name="k6"),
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
        self.w_: float = 0.0
        self.x_: float = 0.0
        self.y_: float = 0.0
        self.z_: float = 0.0
        self.etd: float = 0.0
        self.trate: float = 0.0
        self.tdel: float = 0.0
        self.pc_mx: float = 0.0
        self.pc_mn: float = 0.0
        self.ecr: float = 0.0
        self.k3: float = 0.0
        self.a_: float = 0.0
        self.b_: float = 0.0
        self.c_: float = 0.0
        self.tauf: float = 0.0
        self.kf: float = 0.0
        self.k5: float = 0.0
        self.k4: float = 0.0
        self.t3: float = 0.0
        self.t4: float = 0.0
        self.taut: float = 0.0
        self.t5: float = 0.0
        self.af1: float = 0.0
        self.bf1: float = 0.0
        self.thetr: float = 0.0
        self.k6: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
