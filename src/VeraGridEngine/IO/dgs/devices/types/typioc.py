# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypIoc(DGSElement):
    """PowerFactory instantaneous overcurrent protection type."""

    __slots__ = ("ID", "loc_name", "fold_id", "chr_name", "for_name", "dat_src", "gnrl_modby", "sfiec",
                 "sfansi", "rIpset", "atype", "rTset", "rTrelblock", "iSchemeStatus", "iunit", "irecltarget",
                 "idirpos", "iextstart", "iincTs", "itunit", "ienabled", "tmcunit", "imcunit", "iinclbreakt",
                 "inegout", "iblockmode", "Ts", "Kr", "Tr", "tshifter", "ishifter", "tmultiplier",
                 "imultiplier", "gnrl_modif", "pIref", "ptref")
    element_type = "TypIoc"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "Name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("chr_name", "a:40", "Description", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "Foreign name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "Data source", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "Last modifying user", py_name="gnrl_modby"),
        DgsProperty("sfiec", "a:20", "IEC designation", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "ANSI designation", py_name="sfansi"),
        DgsProperty("rIpset", "a:80", "Current setting expression", py_name="rIpset"),
        DgsProperty("atype", "a:4", "Characteristic type", py_name="atype"),
        DgsProperty("rTset", "a:80", "Time setting expression", py_name="rTset"),
        DgsProperty("rTrelblock", "a:80", "Blocking release expression", py_name="rTrelblock"),
        DgsProperty("iSchemeStatus", "i", "Scheme status", py_name="iSchemeStatus"),
        DgsProperty("iunit", "i", "Current unit option", py_name="iunit"),
        DgsProperty("irecltarget", "i", "Reclosing target", py_name="irecltarget"),
        DgsProperty("idirpos", "i", "Direction option", py_name="idirpos"),
        DgsProperty("iextstart", "i", "External starting option", py_name="iextstart"),
        DgsProperty("iincTs", "i", "Time inclusion option", py_name="iincTs"),
        DgsProperty("itunit", "i", "Time unit option", py_name="itunit"),
        DgsProperty("ienabled", "i", "Enabled option", py_name="ienabled"),
        DgsProperty("tmcunit", "i", "Time multiplier unit", py_name="tmcunit"),
        DgsProperty("imcunit", "i", "Current multiplier unit", py_name="imcunit"),
        DgsProperty("iinclbreakt", "i", "Breaker time option", py_name="iinclbreakt"),
        DgsProperty("inegout", "i", "Negated output", py_name="inegout"),
        DgsProperty("iblockmode", "i", "Blocking mode", py_name="iblockmode"),
        DgsProperty("Ts", "r", "Time setting", py_name="Ts"),
        DgsProperty("Kr", "r", "Reset setting", py_name="Kr"),
        DgsProperty("Tr", "r", "Reset time", py_name="Tr"),
        DgsProperty("tshifter", "r", "Time shift", py_name="tshifter"),
        DgsProperty("ishifter", "r", "Current shift", py_name="ishifter"),
        DgsProperty("tmultiplier", "r", "Time multiplier", py_name="tmultiplier"),
        DgsProperty("imultiplier", "r", "Current multiplier", py_name="imultiplier"),
        DgsProperty("gnrl_modif", "i", "Modification timestamp", py_name="gnrl_modif"),
        DgsProperty("pIref", "p", "Current reference", py_name="pIref"),
        DgsProperty("ptref", "p", "Time reference", py_name="ptref"),
    ]

    def __init__(self) -> None:
        """Initialize the instantaneous overcurrent type fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.rIpset: str = ""
        self.atype: str = ""
        self.rTset: str = ""
        self.rTrelblock: str = ""
        self.iSchemeStatus: int = 0
        self.iunit: int = 0
        self.irecltarget: int = 0
        self.idirpos: int = 0
        self.iextstart: int = 0
        self.iincTs: int = 0
        self.itunit: int = 0
        self.ienabled: int = 0
        self.tmcunit: int = 0
        self.imcunit: int = 0
        self.iinclbreakt: int = 0
        self.inegout: int = 0
        self.iblockmode: int = 0
        self.Ts: float = 0.0
        self.Kr: float = 0.0
        self.Tr: float = 0.0
        self.tshifter: float = 0.0
        self.ishifter: float = 0.0
        self.tmultiplier: float = 0.0
        self.imultiplier: float = 0.0
        self.gnrl_modif: int = 0
        self.pIref: str = ""
        self.ptref: str = ""
