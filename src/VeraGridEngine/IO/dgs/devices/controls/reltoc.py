# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelToc(DGSElement):
    """PowerFactory time-overcurrent protection element."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "iSchemeStatus",
                 "outserv", "idir", "iacceptblock", "ModFrame", "resetdis", "calcuse", "Ipset", "Ipsetr",
                 "Tpset", "ResetT", "udeftmin", "udeftmax", "Tshift", "Tadder", "minresptime", "Trelblock",
                 "gnrl_modif", "typ_id", "pcharac")
    element_type = "RelToc"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "Out of service", py_name="outserv"),
        DgsProperty("idir", "i", "Direction option", py_name="idir"),
        DgsProperty("iacceptblock", "i", "Blocking option", py_name="iacceptblock"),
        DgsProperty("ModFrame", "i", "Model frame option", py_name="ModFrame"),
        DgsProperty("resetdis", "i", "Reset option", py_name="resetdis"),
        DgsProperty("calcuse", "i", "Calculation option", py_name="calcuse"),
        DgsProperty("Ipset", "r", "Current setting", py_name="Ipset"),
        DgsProperty("Ipsetr", "r", "Current reset setting", py_name="Ipsetr"),
        DgsProperty("Tpset", "r", "Time setting", py_name="Tpset"),
        DgsProperty("ResetT", "r", "Reset time", py_name="ResetT"),
        DgsProperty("udeftmin", "r", "Minimum definite time", py_name="udeftmin"),
        DgsProperty("udeftmax", "r", "Maximum definite time", py_name="udeftmax"),
        DgsProperty("Tshift", "r", "Time shift", py_name="Tshift"),
        DgsProperty("Tadder", "r", "Time adder", py_name="Tadder"),
        DgsProperty("minresptime", "r", "Minimum response time", py_name="minresptime"),
        DgsProperty("Trelblock", "r", "Release blocking time", py_name="Trelblock"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "Protection type", py_name="typ_id"),
        DgsProperty("pcharac", "p", "Characteristic reference", py_name="pcharac"),
    ]

    def __init__(self) -> None:
        """Initialize the time-overcurrent protection settings.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.idir: int = 0
        self.iacceptblock: int = 0
        self.ModFrame: int = 0
        self.resetdis: int = 0
        self.calcuse: int = 0
        self.Ipset: float = 0.0
        self.Ipsetr: float = 0.0
        self.Tpset: float = 0.0
        self.ResetT: float = 0.0
        self.udeftmin: float = 0.0
        self.udeftmax: float = 0.0
        self.Tshift: float = 0.0
        self.Tadder: float = 0.0
        self.minresptime: float = 0.0
        self.Trelblock: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str = ""
        self.pcharac: str = ""
