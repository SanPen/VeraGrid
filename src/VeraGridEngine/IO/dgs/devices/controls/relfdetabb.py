# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelFdetabb(DGSElement):
    """PowerFactory RelFdetabb protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'PhasePref', 'iSchemeStatus', 'outserv', 'ioverc', 'iimped', 'ivdepoverc', 'shape', 'GndFmode', 'PhSelMode', 'isysstar', 'iPhPhE', 'IPM', 'INM', 'IstartVDep', 'UPEVDep', 'UPPVDep', 'ARGLd', 'RLd', 'X1RvPP', 'X1FwPP', 'X1PP', 'RFPP', 'X1RvPE', 'X1FwPE', 'X0RvPE', 'X0FwPE', 'X0PE', 'RFPE', 'RFRvPP', 'RFRvPE', 'IMinOp', 'IMinOpPP', 'IMinOpPE', 'INReleasePE', 'INBlockPP', 'INmM', 'U0x3M', 'UPNm', 'UPPm', 'INXC', 'tPP', 'tPE', 'X1PE', 'gnrl_modif', 'fold_id', 'root_id', 'typ_id')
    element_type = "RelFdetabb"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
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
        DgsProperty("ivdepoverc", "i", "ivdepoverc", py_name="ivdepoverc"),
        DgsProperty("shape", "i", "shape", py_name="shape"),
        DgsProperty("GndFmode", "i", "GndFmode", py_name="GndFmode"),
        DgsProperty("PhSelMode", "i", "PhSelMode", py_name="PhSelMode"),
        DgsProperty("isysstar", "i", "isysstar", py_name="isysstar"),
        DgsProperty("iPhPhE", "i", "iPhPhE", py_name="iPhPhE"),
        DgsProperty("IPM", "r", "IPM", py_name="IPM"),
        DgsProperty("INM", "r", "INM", py_name="INM"),
        DgsProperty("IstartVDep", "r", "IstartVDep", py_name="IstartVDep"),
        DgsProperty("UPEVDep", "r", "UPEVDep", py_name="UPEVDep"),
        DgsProperty("UPPVDep", "r", "UPPVDep", py_name="UPPVDep"),
        DgsProperty("ARGLd", "r", "ARGLd", py_name="ARGLd"),
        DgsProperty("RLd", "r", "RLd", py_name="RLd"),
        DgsProperty("X1RvPP", "r", "X1RvPP", py_name="X1RvPP"),
        DgsProperty("X1FwPP", "r", "X1FwPP", py_name="X1FwPP"),
        DgsProperty("X1PP", "r", "X1PP", py_name="X1PP"),
        DgsProperty("RFPP", "r", "RFPP", py_name="RFPP"),
        DgsProperty("X1RvPE", "r", "X1RvPE", py_name="X1RvPE"),
        DgsProperty("X1FwPE", "r", "X1FwPE", py_name="X1FwPE"),
        DgsProperty("X0RvPE", "r", "X0RvPE", py_name="X0RvPE"),
        DgsProperty("X0FwPE", "r", "X0FwPE", py_name="X0FwPE"),
        DgsProperty("X0PE", "r", "X0PE", py_name="X0PE"),
        DgsProperty("RFPE", "r", "RFPE", py_name="RFPE"),
        DgsProperty("RFRvPP", "r", "RFRvPP", py_name="RFRvPP"),
        DgsProperty("RFRvPE", "r", "RFRvPE", py_name="RFRvPE"),
        DgsProperty("IMinOp", "r", "IMinOp", py_name="IMinOp"),
        DgsProperty("IMinOpPP", "r", "IMinOpPP", py_name="IMinOpPP"),
        DgsProperty("IMinOpPE", "r", "IMinOpPE", py_name="IMinOpPE"),
        DgsProperty("INReleasePE", "r", "INReleasePE", py_name="INReleasePE"),
        DgsProperty("INBlockPP", "r", "INBlockPP", py_name="INBlockPP"),
        DgsProperty("INmM", "r", "INmM", py_name="INmM"),
        DgsProperty("U0x3M", "r", "U0x3M", py_name="U0x3M"),
        DgsProperty("UPNm", "r", "UPNm", py_name="UPNm"),
        DgsProperty("UPPm", "r", "UPPm", py_name="UPPm"),
        DgsProperty("INXC", "r", "INXC", py_name="INXC"),
        DgsProperty("tPP", "r", "tPP", py_name="tPP"),
        DgsProperty("tPE", "r", "tPE", py_name="tPE"),
        DgsProperty("X1PE", "r", "X1PE", py_name="X1PE"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize RelFdetabb fields.

        :return: None.
        """
        self.ID: str = ""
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
        self.ivdepoverc: int = 0
        self.shape: int = 0
        self.GndFmode: int = 0
        self.PhSelMode: int = 0
        self.isysstar: int = 0
        self.iPhPhE: int = 0
        self.IPM: float = 0.0
        self.INM: float = 0.0
        self.IstartVDep: float = 0.0
        self.UPEVDep: float = 0.0
        self.UPPVDep: float = 0.0
        self.ARGLd: float = 0.0
        self.RLd: float = 0.0
        self.X1RvPP: float = 0.0
        self.X1FwPP: float = 0.0
        self.X1PP: float = 0.0
        self.RFPP: float = 0.0
        self.X1RvPE: float = 0.0
        self.X1FwPE: float = 0.0
        self.X0RvPE: float = 0.0
        self.X0FwPE: float = 0.0
        self.X0PE: float = 0.0
        self.RFPE: float = 0.0
        self.RFRvPP: float = 0.0
        self.RFRvPE: float = 0.0
        self.IMinOp: float = 0.0
        self.IMinOpPP: float = 0.0
        self.IMinOpPE: float = 0.0
        self.INReleasePE: float = 0.0
        self.INBlockPP: float = 0.0
        self.INmM: float = 0.0
        self.U0x3M: float = 0.0
        self.UPNm: float = 0.0
        self.UPPm: float = 0.0
        self.INXC: float = 0.0
        self.tPP: float = 0.0
        self.tPE: float = 0.0
        self.X1PE: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
