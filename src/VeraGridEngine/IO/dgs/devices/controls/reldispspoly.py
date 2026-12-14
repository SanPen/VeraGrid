# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelDispspoly(DGSElement):
    """PowerFactory RelDispspoly protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'outserv', 'idir', 'iblockconf', 'ioos', 'ipoly', 'iooscrossnum', 'ioosintrip', 'nphases', 'Xmax', 'X1IN', 'Zmax', 'Xmin', 'kxmin', 'Rmax', 'R1IN', 'krmax', 'Rmin', 'krmin', 'phi', 'alpha', 'beta', 'Rtilt', 'krtilt', 'tP1', 'tP2', 'tW', 'tH', 'KX', 'KR', 'dR', 'dX', 'dZ', 'gnrl_modif', 'fold_id', 'root_id', 'typ_id')
    element_type = "RelDispspoly"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("idir", "i", "idir", py_name="idir"),
        DgsProperty("iblockconf", "i", "iblockconf", py_name="iblockconf"),
        DgsProperty("ioos", "i", "ioos", py_name="ioos"),
        DgsProperty("ipoly", "i", "ipoly", py_name="ipoly"),
        DgsProperty("iooscrossnum", "i", "iooscrossnum", py_name="iooscrossnum"),
        DgsProperty("ioosintrip", "i", "ioosintrip", py_name="ioosintrip"),
        DgsProperty("nphases", "i", "nphases", py_name="nphases"),
        DgsProperty("Xmax", "r", "Xmax", py_name="Xmax"),
        DgsProperty("X1IN", "r", "X1IN", py_name="X1IN"),
        DgsProperty("Zmax", "r", "Zmax", py_name="Zmax"),
        DgsProperty("Xmin", "r", "Xmin", py_name="Xmin"),
        DgsProperty("kxmin", "r", "kxmin", py_name="kxmin"),
        DgsProperty("Rmax", "r", "Rmax", py_name="Rmax"),
        DgsProperty("R1IN", "r", "R1IN", py_name="R1IN"),
        DgsProperty("krmax", "r", "krmax", py_name="krmax"),
        DgsProperty("Rmin", "r", "Rmin", py_name="Rmin"),
        DgsProperty("krmin", "r", "krmin", py_name="krmin"),
        DgsProperty("phi", "r", "phi", py_name="phi"),
        DgsProperty("alpha", "r", "alpha", py_name="alpha"),
        DgsProperty("beta", "r", "beta", py_name="beta"),
        DgsProperty("Rtilt", "r", "Rtilt", py_name="Rtilt"),
        DgsProperty("krtilt", "r", "krtilt", py_name="krtilt"),
        DgsProperty("tP1", "r", "tP1", py_name="tP1"),
        DgsProperty("tP2", "r", "tP2", py_name="tP2"),
        DgsProperty("tW", "r", "tW", py_name="tW"),
        DgsProperty("tH", "r", "tH", py_name="tH"),
        DgsProperty("KX", "r", "KX", py_name="KX"),
        DgsProperty("KR", "r", "KR", py_name="KR"),
        DgsProperty("dR", "r", "dR", py_name="dR"),
        DgsProperty("dX", "r", "dX", py_name="dX"),
        DgsProperty("dZ", "r", "dZ", py_name="dZ"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize RelDispspoly fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.idir: int = 0
        self.iblockconf: int = 0
        self.ioos: int = 0
        self.ipoly: int = 0
        self.iooscrossnum: int = 0
        self.ioosintrip: int = 0
        self.nphases: int = 0
        self.Xmax: float = 0.0
        self.X1IN: float = 0.0
        self.Zmax: float = 0.0
        self.Xmin: float = 0.0
        self.kxmin: float = 0.0
        self.Rmax: float = 0.0
        self.R1IN: float = 0.0
        self.krmax: float = 0.0
        self.Rmin: float = 0.0
        self.krmin: float = 0.0
        self.phi: float = 0.0
        self.alpha: float = 0.0
        self.beta: float = 0.0
        self.Rtilt: float = 0.0
        self.krtilt: float = 0.0
        self.tP1: float = 0.0
        self.tP2: float = 0.0
        self.tW: float = 0.0
        self.tH: float = 0.0
        self.KX: float = 0.0
        self.KR: float = 0.0
        self.dR: float = 0.0
        self.dX: float = 0.0
        self.dZ: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
