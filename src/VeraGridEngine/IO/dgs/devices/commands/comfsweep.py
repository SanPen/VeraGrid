# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComFsweep(DGSElement):
    """PowerFactory ComFsweep analysis settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_net', 'i_adapt', 'calcCont', 'ninc', 'ioutall', 'iopt_tem', 'ildfinit', 'outMsgType', 'order', 'frnom', 'fshow', 'ifshow', 'fstart', 'fstop', 'fstep', 'errmax', 'errinc', 'temperature', 'gnrl_modif', 'root_id', 'p_resvar', 'pInputCont', "raw_pfd_payload")
    element_type = "ComFsweep"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_net", "i", "iopt_net", py_name="iopt_net"),
        DgsProperty("i_adapt", "i", "i_adapt", py_name="i_adapt"),
        DgsProperty("calcCont", "i", "calcCont", py_name="calcCont"),
        DgsProperty("ninc", "i", "ninc", py_name="ninc"),
        DgsProperty("ioutall", "i", "ioutall", py_name="ioutall"),
        DgsProperty("iopt_tem", "i", "iopt_tem", py_name="iopt_tem"),
        DgsProperty("ildfinit", "i", "ildfinit", py_name="ildfinit"),
        DgsProperty("outMsgType", "i", "outMsgType", py_name="outMsgType"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("frnom", "r", "frnom", py_name="frnom"),
        DgsProperty("fshow", "r", "fshow", py_name="fshow"),
        DgsProperty("ifshow", "r", "ifshow", py_name="ifshow"),
        DgsProperty("fstart", "r", "fstart", py_name="fstart"),
        DgsProperty("fstop", "r", "fstop", py_name="fstop"),
        DgsProperty("fstep", "r", "fstep", py_name="fstep"),
        DgsProperty("errmax", "r", "errmax", py_name="errmax"),
        DgsProperty("errinc", "r", "errinc", py_name="errinc"),
        DgsProperty("temperature", "r", "temperature", py_name="temperature"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_resvar", "p", "p_resvar", py_name="p_resvar"),
        DgsProperty("pInputCont", "p", "pInputCont", py_name="pInputCont"),
    ]

    def __init__(self) -> None:
        """Initialize analysis settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.addoptions: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_net: int = 0
        self.i_adapt: int = 0
        self.calcCont: int = 0
        self.ninc: int = 0
        self.ioutall: int = 0
        self.iopt_tem: int = 0
        self.ildfinit: int = 0
        self.outMsgType: int = 0
        self.order: float = 0.0
        self.frnom: float = 0.0
        self.fshow: float = 0.0
        self.ifshow: float = 0.0
        self.fstart: float = 0.0
        self.fstop: float = 0.0
        self.fstep: float = 0.0
        self.errmax: float = 0.0
        self.errinc: float = 0.0
        self.temperature: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.p_resvar: str | None = None
        self.pInputCont: str | None = None
        self.raw_pfd_payload: bytes | None = None
