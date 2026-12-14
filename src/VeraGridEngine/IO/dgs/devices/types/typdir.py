# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypDir(DGSElement):
    """Directional protection type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "sfiec",
        "sfansi",
        "atype",
        "apol",
        "ameastp",
        "rmtau",
        "rmtac",
        "rphisec",
        "rphimax",
        "rphimin",
        "rphimaxrev",
        "rphiminrev",
        "rcuropu",
        "rupolu",
        "rprodu",
        "rcuropc",
        "rcpolc",
        "rmemuse",
        "rmemsync",
        "rTmem",
        "awattcon",
        "iSchemeStatus",
        "conSignal",
        "imtadir",
        "ichatp",
        "dpolex",
        "iunitc",
        "iunitu",
        "iunitpu",
        "ikeep",
        "idirfixpos",
        "imem",
        "iTmemDef",
        "tmem",
        "Ts",
        "Tr",
        "Kr",
        "gnrl_modif",
    )
    element_type = "TypDir"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("sfiec", "a:20", "sfiec", py_name="sfiec"),
        DgsProperty("sfansi", "a:20", "sfansi", py_name="sfansi"),
        DgsProperty("atype", "a:4", "atype", py_name="atype"),
        DgsProperty("apol", "a:4", "apol", py_name="apol"),
        DgsProperty("ameastp", "a:4", "ameastp", py_name="ameastp"),
        DgsProperty("rmtau", "a:80", "rmtau", py_name="rmtau"),
        DgsProperty("rmtac", "a:80", "rmtac", py_name="rmtac"),
        DgsProperty("rphisec", "a:80", "rphisec", py_name="rphisec"),
        DgsProperty("rphimax", "a:80", "rphimax", py_name="rphimax"),
        DgsProperty("rphimin", "a:80", "rphimin", py_name="rphimin"),
        DgsProperty("rphimaxrev", "a:80", "rphimaxrev", py_name="rphimaxrev"),
        DgsProperty("rphiminrev", "a:80", "rphiminrev", py_name="rphiminrev"),
        DgsProperty("rcuropu", "a:80", "rcuropu", py_name="rcuropu"),
        DgsProperty("rupolu", "a:80", "rupolu", py_name="rupolu"),
        DgsProperty("rprodu", "a:80", "rprodu", py_name="rprodu"),
        DgsProperty("rcuropc", "a:80", "rcuropc", py_name="rcuropc"),
        DgsProperty("rcpolc", "a:80", "rcpolc", py_name="rcpolc"),
        DgsProperty("rmemuse", "a:80", "rmemuse", py_name="rmemuse"),
        DgsProperty("rmemsync", "a:80", "rmemsync", py_name="rmemsync"),
        DgsProperty("rTmem", "a:80", "rTmem", py_name="rTmem"),
        DgsProperty("awattcon", "a:4", "awattcon", py_name="awattcon"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("conSignal", "i", "conSignal", py_name="conSignal"),
        DgsProperty("imtadir", "i", "imtadir", py_name="imtadir"),
        DgsProperty("ichatp", "i", "ichatp", py_name="ichatp"),
        DgsProperty("dpolex", "i", "dpolex", py_name="dpolex"),
        DgsProperty("iunitc", "i", "iunitc", py_name="iunitc"),
        DgsProperty("iunitu", "i", "iunitu", py_name="iunitu"),
        DgsProperty("iunitpu", "i", "iunitpu", py_name="iunitpu"),
        DgsProperty("ikeep", "i", "ikeep", py_name="ikeep"),
        DgsProperty("idirfixpos", "i", "idirfixpos", py_name="idirfixpos"),
        DgsProperty("imem", "i", "imem", py_name="imem"),
        DgsProperty("iTmemDef", "i", "iTmemDef", py_name="iTmemDef"),
        DgsProperty("tmem", "i", "tmem", py_name="tmem"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("Kr", "r", "Kr", py_name="Kr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize the directional protection type fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.sfiec: str = ""
        self.sfansi: str = ""
        self.atype: str = ""
        self.apol: str = ""
        self.ameastp: str = ""
        self.rmtau: str = ""
        self.rmtac: str = ""
        self.rphisec: str = ""
        self.rphimax: str = ""
        self.rphimin: str = ""
        self.rphimaxrev: str = ""
        self.rphiminrev: str = ""
        self.rcuropu: str = ""
        self.rupolu: str = ""
        self.rprodu: str = ""
        self.rcuropc: str = ""
        self.rcpolc: str = ""
        self.rmemuse: str = ""
        self.rmemsync: str = ""
        self.rTmem: str = ""
        self.awattcon: str = ""
        self.iSchemeStatus: int = 0
        self.conSignal: int = 0
        self.imtadir: int = 0
        self.ichatp: int = 0
        self.dpolex: int = 0
        self.iunitc: int = 0
        self.iunitu: int = 0
        self.iunitpu: int = 0
        self.ikeep: int = 0
        self.idirfixpos: int = 0
        self.imem: int = 0
        self.iTmemDef: int = 0
        self.tmem: int = 0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.Kr: float = 0.0
        self.gnrl_modif: int = 0
