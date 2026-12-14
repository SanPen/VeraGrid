# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypDispspoly(DGSElement):
    """PowerFactory TypDispspoly protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'rXmax', 'rX1IN', 'rZmax', 'rXmin', 'rkxmin', 'rRmax', 'rR1IN', 'rkrmax', 'rRmin', 'rkrmin', 'rphi', 'ralpha', 'rbeta', 'rRtilt', 'rkrtilt', 'rtP1', 'rtP2', 'rtW', 'rtH', 'rKX', 'rKR', 'rdR', 'rdX', 'rdZ', 'riooscrossnum', 'rnphases', 'iSchemeStatus', 'iphases', 'ichatp', 'iRmax', 'iXmin', 'iRmin', 'iRtilt', 'izallblockconf', 'iz1blockconf', 'iz2blockconf', 'ihzonesblockconf', 'ioosconf', 'ioosintripconf', 'ipolyconf', 'Ts', 'Tr', 'Kr', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "TypDispspoly"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("rXmax", "a:80", "rXmax", py_name="rXmax"),
        DgsProperty("rX1IN", "a:80", "rX1IN", py_name="rX1IN"),
        DgsProperty("rZmax", "a:80", "rZmax", py_name="rZmax"),
        DgsProperty("rXmin", "a:80", "rXmin", py_name="rXmin"),
        DgsProperty("rkxmin", "a:80", "rkxmin", py_name="rkxmin"),
        DgsProperty("rRmax", "a:80", "rRmax", py_name="rRmax"),
        DgsProperty("rR1IN", "a:80", "rR1IN", py_name="rR1IN"),
        DgsProperty("rkrmax", "a:80", "rkrmax", py_name="rkrmax"),
        DgsProperty("rRmin", "a:80", "rRmin", py_name="rRmin"),
        DgsProperty("rkrmin", "a:80", "rkrmin", py_name="rkrmin"),
        DgsProperty("rphi", "a:80", "rphi", py_name="rphi"),
        DgsProperty("ralpha", "a:80", "ralpha", py_name="ralpha"),
        DgsProperty("rbeta", "a:80", "rbeta", py_name="rbeta"),
        DgsProperty("rRtilt", "a:80", "rRtilt", py_name="rRtilt"),
        DgsProperty("rkrtilt", "a:80", "rkrtilt", py_name="rkrtilt"),
        DgsProperty("rtP1", "a:80", "rtP1", py_name="rtP1"),
        DgsProperty("rtP2", "a:80", "rtP2", py_name="rtP2"),
        DgsProperty("rtW", "a:80", "rtW", py_name="rtW"),
        DgsProperty("rtH", "a:80", "rtH", py_name="rtH"),
        DgsProperty("rKX", "a:80", "rKX", py_name="rKX"),
        DgsProperty("rKR", "a:80", "rKR", py_name="rKR"),
        DgsProperty("rdR", "a:80", "rdR", py_name="rdR"),
        DgsProperty("rdX", "a:80", "rdX", py_name="rdX"),
        DgsProperty("rdZ", "a:80", "rdZ", py_name="rdZ"),
        DgsProperty("riooscrossnum", "a:10", "riooscrossnum", py_name="riooscrossnum"),
        DgsProperty("rnphases", "a:10", "rnphases", py_name="rnphases"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iphases", "i", "iphases", py_name="iphases"),
        DgsProperty("ichatp", "i", "ichatp", py_name="ichatp"),
        DgsProperty("iRmax", "i", "iRmax", py_name="iRmax"),
        DgsProperty("iXmin", "i", "iXmin", py_name="iXmin"),
        DgsProperty("iRmin", "i", "iRmin", py_name="iRmin"),
        DgsProperty("iRtilt", "i", "iRtilt", py_name="iRtilt"),
        DgsProperty("izallblockconf", "i", "izallblockconf", py_name="izallblockconf"),
        DgsProperty("iz1blockconf", "i", "iz1blockconf", py_name="iz1blockconf"),
        DgsProperty("iz2blockconf", "i", "iz2blockconf", py_name="iz2blockconf"),
        DgsProperty("ihzonesblockconf", "i", "ihzonesblockconf", py_name="ihzonesblockconf"),
        DgsProperty("ioosconf", "i", "ioosconf", py_name="ioosconf"),
        DgsProperty("ioosintripconf", "i", "ioosintripconf", py_name="ioosintripconf"),
        DgsProperty("ipolyconf", "i", "ipolyconf", py_name="ipolyconf"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize TypDispspoly fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.rXmax: str = ""
        self.rX1IN: str = ""
        self.rZmax: str = ""
        self.rXmin: str = ""
        self.rkxmin: str = ""
        self.rRmax: str = ""
        self.rR1IN: str = ""
        self.rkrmax: str = ""
        self.rRmin: str = ""
        self.rkrmin: str = ""
        self.rphi: str = ""
        self.ralpha: str = ""
        self.rbeta: str = ""
        self.rRtilt: str = ""
        self.rkrtilt: str = ""
        self.rtP1: str = ""
        self.rtP2: str = ""
        self.rtW: str = ""
        self.rtH: str = ""
        self.rKX: str = ""
        self.rKR: str = ""
        self.rdR: str = ""
        self.rdX: str = ""
        self.rdZ: str = ""
        self.riooscrossnum: str = ""
        self.rnphases: str = ""
        self.iSchemeStatus: int = 0
        self.iphases: int = 0
        self.ichatp: int = 0
        self.iRmax: int = 0
        self.iXmin: int = 0
        self.iRmin: int = 0
        self.iRtilt: int = 0
        self.izallblockconf: int = 0
        self.iz1blockconf: int = 0
        self.iz2blockconf: int = 0
        self.ihzonesblockconf: int = 0
        self.ioosconf: int = 0
        self.ioosintripconf: int = 0
        self.ipolyconf: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
