# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelSeldir(DGSElement):
    """PowerFactory RelSeldir protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'ORDER', 'DIR1', 'DIR2', 'DIR3', 'DIR4', 'DIR5', 'ELOP', 's51PTC', 's51NTC', 's51QTC', 'iSchemeStatus', 'outserv', 's3PVOLT', 'E32IV', 's50P32P', 's50GFP', 's50GRP', 'Z0F', 'Z0R', 'Z0', 'phi0', 's50LP', 'a0', 's50QF', 's50QR', 'Z2F', 'Z2R', 'Zm', 'phi', 'a2', 'k2', 'gnrl_modif', 'fold_id', 'root_id', 'typ_id')
    element_type = "RelSeldir"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("ORDER", "a:15", "ORDER", py_name="ORDER"),
        DgsProperty("DIR1", "a:7", "DIR1", py_name="DIR1"),
        DgsProperty("DIR2", "a:7", "DIR2", py_name="DIR2"),
        DgsProperty("DIR3", "a:7", "DIR3", py_name="DIR3"),
        DgsProperty("DIR4", "a:7", "DIR4", py_name="DIR4"),
        DgsProperty("DIR5", "a:7", "DIR5", py_name="DIR5"),
        DgsProperty("ELOP", "a:2", "ELOP", py_name="ELOP"),
        DgsProperty("s51PTC", "a:4", "s51PTC", py_name="s51PTC"),
        DgsProperty("s51NTC", "a:4", "s51NTC", py_name="s51NTC"),
        DgsProperty("s51QTC", "a:4", "s51QTC", py_name="s51QTC"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("s3PVOLT", "i", "s3PVOLT", py_name="s3PVOLT"),
        DgsProperty("E32IV", "i", "E32IV", py_name="E32IV"),
        DgsProperty("s50P32P", "r", "s50P32P", py_name="s50P32P"),
        DgsProperty("s50GFP", "r", "s50GFP", py_name="s50GFP"),
        DgsProperty("s50GRP", "r", "s50GRP", py_name="s50GRP"),
        DgsProperty("Z0F", "r", "Z0F", py_name="Z0F"),
        DgsProperty("Z0R", "r", "Z0R", py_name="Z0R"),
        DgsProperty("Z0", "r", "Z0", py_name="Z0"),
        DgsProperty("phi0", "r", "phi0", py_name="phi0"),
        DgsProperty("s50LP", "r", "s50LP", py_name="s50LP"),
        DgsProperty("a0", "r", "a0", py_name="a0"),
        DgsProperty("s50QF", "r", "s50QF", py_name="s50QF"),
        DgsProperty("s50QR", "r", "s50QR", py_name="s50QR"),
        DgsProperty("Z2F", "r", "Z2F", py_name="Z2F"),
        DgsProperty("Z2R", "r", "Z2R", py_name="Z2R"),
        DgsProperty("Zm", "r", "Zm", py_name="Zm"),
        DgsProperty("phi", "r", "phi", py_name="phi"),
        DgsProperty("a2", "r", "a2", py_name="a2"),
        DgsProperty("k2", "r", "k2", py_name="k2"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize RelSeldir fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.ORDER: str = ""
        self.DIR1: str = ""
        self.DIR2: str = ""
        self.DIR3: str = ""
        self.DIR4: str = ""
        self.DIR5: str = ""
        self.ELOP: str = ""
        self.s51PTC: str = ""
        self.s51NTC: str = ""
        self.s51QTC: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.s3PVOLT: int = 0
        self.E32IV: int = 0
        self.s50P32P: float = 0.0
        self.s50GFP: float = 0.0
        self.s50GRP: float = 0.0
        self.Z0F: float = 0.0
        self.Z0R: float = 0.0
        self.Z0: float = 0.0
        self.phi0: float = 0.0
        self.s50LP: float = 0.0
        self.a0: float = 0.0
        self.s50QF: float = 0.0
        self.s50QR: float = 0.0
        self.Z2F: float = 0.0
        self.Z2R: float = 0.0
        self.Zm: float = 0.0
        self.phi: float = 0.0
        self.a2: float = 0.0
        self.k2: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
