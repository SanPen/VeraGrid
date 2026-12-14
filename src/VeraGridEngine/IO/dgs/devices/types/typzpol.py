# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypZpol(DGSElement):
    """Impedance polarization type."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "rk0",
        "rphik0",
        "rReRl",
        "rXeXl",
        "rk0m",
        "rphik0m",
        "rRmRl",
        "rXmXl",
        "rPcompRatio",
        "rlineangle",
        "rpol2k",
        "rmemuse",
        "rmemreset",
        "rTmem",
        "radaptCross",
        "radaptSelf",
        "rpol2k_me",
        "rCompAngle0",
        "rCompAngle2",
        "iSchemeStatus",
        "itype",
        "izone",
        "iImpUnit",
        "iEFactRep",
        "iEFactInp",
        "iEFactRepm",
        "iPcompDef",
        "ipol",
        "ipol2",
        "imemtype",
        "iTmemDef",
        "iremfloop",
        "iSCLineConf",
        "ipol_me",
        "ipol2_me",
        "iRXsigs",
        "iRXCMethod",
        "imem",
        "tmem",
        "gnrl_modif",
    )
    element_type = "TypZpol"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("rk0", "a:80", "rk0", py_name="rk0"),
        DgsProperty("rphik0", "a:80", "rphik0", py_name="rphik0"),
        DgsProperty("rReRl", "a:80", "rReRl", py_name="rReRl"),
        DgsProperty("rXeXl", "a:80", "rXeXl", py_name="rXeXl"),
        DgsProperty("rk0m", "a:80", "rk0m", py_name="rk0m"),
        DgsProperty("rphik0m", "a:80", "rphik0m", py_name="rphik0m"),
        DgsProperty("rRmRl", "a:80", "rRmRl", py_name="rRmRl"),
        DgsProperty("rXmXl", "a:80", "rXmXl", py_name="rXmXl"),
        DgsProperty("rPcompRatio", "a:80", "rPcompRatio", py_name="rPcompRatio"),
        DgsProperty("rlineangle", "a:80", "rlineangle", py_name="rlineangle"),
        DgsProperty("rpol2k", "a:80", "rpol2k", py_name="rpol2k"),
        DgsProperty("rmemuse", "a:80", "rmemuse", py_name="rmemuse"),
        DgsProperty("rmemreset", "a:80", "rmemreset", py_name="rmemreset"),
        DgsProperty("rTmem", "a:80", "rTmem", py_name="rTmem"),
        DgsProperty("radaptCross", "a:80", "radaptCross", py_name="radaptCross"),
        DgsProperty("radaptSelf", "a:80", "radaptSelf", py_name="radaptSelf"),
        DgsProperty("rpol2k_me", "a:80", "rpol2k_me", py_name="rpol2k_me"),
        DgsProperty("rCompAngle0", "a:80", "rCompAngle0", py_name="rCompAngle0"),
        DgsProperty("rCompAngle2", "a:80", "rCompAngle2", py_name="rCompAngle2"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("itype", "i", "itype", py_name="itype"),
        DgsProperty("izone", "i", "izone", py_name="izone"),
        DgsProperty("iImpUnit", "i", "iImpUnit", py_name="iImpUnit"),
        DgsProperty("iEFactRep", "i", "iEFactRep", py_name="iEFactRep"),
        DgsProperty("iEFactInp", "i", "iEFactInp", py_name="iEFactInp"),
        DgsProperty("iEFactRepm", "i", "iEFactRepm", py_name="iEFactRepm"),
        DgsProperty("iPcompDef", "i", "iPcompDef", py_name="iPcompDef"),
        DgsProperty("ipol", "i", "ipol", py_name="ipol"),
        DgsProperty("ipol2", "i", "ipol2", py_name="ipol2"),
        DgsProperty("imemtype", "i", "imemtype", py_name="imemtype"),
        DgsProperty("iTmemDef", "i", "iTmemDef", py_name="iTmemDef"),
        DgsProperty("iremfloop", "i", "iremfloop", py_name="iremfloop"),
        DgsProperty("iSCLineConf", "i", "iSCLineConf", py_name="iSCLineConf"),
        DgsProperty("ipol_me", "i", "ipol_me", py_name="ipol_me"),
        DgsProperty("ipol2_me", "i", "ipol2_me", py_name="ipol2_me"),
        DgsProperty("iRXsigs", "i", "iRXsigs", py_name="iRXsigs"),
        DgsProperty("iRXCMethod", "i", "iRXCMethod", py_name="iRXCMethod"),
        DgsProperty("imem", "i", "imem", py_name="imem"),
        DgsProperty("tmem", "i", "tmem", py_name="tmem"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
    ]

    def __init__(self) -> None:
        """Initialize the impedance polarization type fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.rk0: str = ""
        self.rphik0: str = ""
        self.rReRl: str = ""
        self.rXeXl: str = ""
        self.rk0m: str = ""
        self.rphik0m: str = ""
        self.rRmRl: str = ""
        self.rXmXl: str = ""
        self.rPcompRatio: str = ""
        self.rlineangle: str = ""
        self.rpol2k: str = ""
        self.rmemuse: str = ""
        self.rmemreset: str = ""
        self.rTmem: str = ""
        self.radaptCross: str = ""
        self.radaptSelf: str = ""
        self.rpol2k_me: str = ""
        self.rCompAngle0: str = ""
        self.rCompAngle2: str = ""
        self.iSchemeStatus: int = 0
        self.itype: int = 0
        self.izone: int = 0
        self.iImpUnit: int = 0
        self.iEFactRep: int = 0
        self.iEFactInp: int = 0
        self.iEFactRepm: int = 0
        self.iPcompDef: int = 0
        self.ipol: int = 0
        self.ipol2: int = 0
        self.imemtype: int = 0
        self.iTmemDef: int = 0
        self.iremfloop: int = 0
        self.iSCLineConf: int = 0
        self.ipol_me: int = 0
        self.ipol2_me: int = 0
        self.iRXsigs: int = 0
        self.iRXCMethod: int = 0
        self.imem: int = 0
        self.tmem: int = 0
        self.gnrl_modif: int = 0
