# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelFdetalst(DGSElement):
    """PowerFactory RelFdetalst fault-start settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'PhasePref', 'iSchemeStatus', 'outserv', 'ioverc', 'iimped', 'ineutrearth', 'iutripen', 'ienabled', 'linelen', 'R1', 'X1', 'SIr', 'SUr', 'Temp', 'S1', 'S2', 'R01', 'X01', 'R02', 'X02', 'gnrl_modif', 'root_id', 'typ_id', "raw_pfd_payload")
    element_type = "RelFdetalst"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("PhasePref", "a:15", "PhasePref", py_name="PhasePref"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("ioverc", "i", "ioverc", py_name="ioverc"),
        DgsProperty("iimped", "i", "iimped", py_name="iimped"),
        DgsProperty("ineutrearth", "i", "ineutrearth", py_name="ineutrearth"),
        DgsProperty("iutripen", "i", "iutripen", py_name="iutripen"),
        DgsProperty("ienabled", "i", "ienabled", py_name="ienabled"),
        DgsProperty("linelen", "r", "linelen", py_name="linelen"),
        DgsProperty("R1", "r", "R1", py_name="R1"),
        DgsProperty("X1", "r", "X1", py_name="X1"),
        DgsProperty("SIr", "r", "SIr", py_name="SIr"),
        DgsProperty("SUr", "r", "SUr", py_name="SUr"),
        DgsProperty("Temp", "r", "Temp", py_name="Temp"),
        DgsProperty("S1", "r", "S1", py_name="S1"),
        DgsProperty("S2", "r", "S2", py_name="S2"),
        DgsProperty("R01", "r", "R01", py_name="R01"),
        DgsProperty("X01", "r", "X01", py_name="X01"),
        DgsProperty("R02", "r", "R02", py_name="R02"),
        DgsProperty("X02", "r", "X02", py_name="X02"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize fault-start settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.PhasePref: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.ioverc: int = 0
        self.iimped: int = 0
        self.ineutrearth: int = 0
        self.iutripen: int = 0
        self.ienabled: int = 0
        self.linelen: float = 0.0
        self.R1: float = 0.0
        self.X1: float = 0.0
        self.SIr: float = 0.0
        self.SUr: float = 0.0
        self.Temp: float = 0.0
        self.S1: float = 0.0
        self.S2: float = 0.0
        self.R01: float = 0.0
        self.X01: float = 0.0
        self.R02: float = 0.0
        self.X02: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
