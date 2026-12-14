# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypFdetabb(DGSElement):
    """PowerFactory TypFdetabb protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'rIPM', 'rINM', 'rIstartVDep', 'rUPEVDep', 'rUPPVDep', 'rARGLd', 'rRLd', 'rX1RvPP', 'rX1FwPP', 'rX1PP', 'rRFPP', 'rX1RvPE', 'rX1FwPE', 'rX0RvPE', 'rX0FwPE', 'rX0PE', 'rRFPE', 'rRFRvPP', 'rRFRvPE', 'rIMinOp', 'rIMinOpPP', 'rIMinOpPE', 'rINReleasePE', 'rINBlockPP', 'rINmM', 'rU0x3M', 'rUPNm', 'rUPPm', 'rINXC', 'rtPP', 'rtPE', 'prodname', 'rX1PE', 'iSchemeStatus', 'model', 'KrI', 'KrIs', 'KrU', 'KrUs', 'KrRX', 'Ts', 'Tr', 'gnrl_modif', 'fold_id', 'root_id')
    element_type = "TypFdetabb"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("rIPM", "a:80", "rIPM", py_name="rIPM"),
        DgsProperty("rINM", "a:80", "rINM", py_name="rINM"),
        DgsProperty("rIstartVDep", "a:80", "rIstartVDep", py_name="rIstartVDep"),
        DgsProperty("rUPEVDep", "a:80", "rUPEVDep", py_name="rUPEVDep"),
        DgsProperty("rUPPVDep", "a:80", "rUPPVDep", py_name="rUPPVDep"),
        DgsProperty("rARGLd", "a:80", "rARGLd", py_name="rARGLd"),
        DgsProperty("rRLd", "a:80", "rRLd", py_name="rRLd"),
        DgsProperty("rX1RvPP", "a:80", "rX1RvPP", py_name="rX1RvPP"),
        DgsProperty("rX1FwPP", "a:80", "rX1FwPP", py_name="rX1FwPP"),
        DgsProperty("rX1PP", "a:80", "rX1PP", py_name="rX1PP"),
        DgsProperty("rRFPP", "a:80", "rRFPP", py_name="rRFPP"),
        DgsProperty("rX1RvPE", "a:80", "rX1RvPE", py_name="rX1RvPE"),
        DgsProperty("rX1FwPE", "a:80", "rX1FwPE", py_name="rX1FwPE"),
        DgsProperty("rX0RvPE", "a:80", "rX0RvPE", py_name="rX0RvPE"),
        DgsProperty("rX0FwPE", "a:80", "rX0FwPE", py_name="rX0FwPE"),
        DgsProperty("rX0PE", "a:80", "rX0PE", py_name="rX0PE"),
        DgsProperty("rRFPE", "a:80", "rRFPE", py_name="rRFPE"),
        DgsProperty("rRFRvPP", "a:80", "rRFRvPP", py_name="rRFRvPP"),
        DgsProperty("rRFRvPE", "a:80", "rRFRvPE", py_name="rRFRvPE"),
        DgsProperty("rIMinOp", "a:80", "rIMinOp", py_name="rIMinOp"),
        DgsProperty("rIMinOpPP", "a:80", "rIMinOpPP", py_name="rIMinOpPP"),
        DgsProperty("rIMinOpPE", "a:80", "rIMinOpPE", py_name="rIMinOpPE"),
        DgsProperty("rINReleasePE", "a:80", "rINReleasePE", py_name="rINReleasePE"),
        DgsProperty("rINBlockPP", "a:80", "rINBlockPP", py_name="rINBlockPP"),
        DgsProperty("rINmM", "a:80", "rINmM", py_name="rINmM"),
        DgsProperty("rU0x3M", "a:80", "rU0x3M", py_name="rU0x3M"),
        DgsProperty("rUPNm", "a:80", "rUPNm", py_name="rUPNm"),
        DgsProperty("rUPPm", "a:80", "rUPPm", py_name="rUPPm"),
        DgsProperty("rINXC", "a:80", "rINXC", py_name="rINXC"),
        DgsProperty("rtPP", "a:80", "rtPP", py_name="rtPP"),
        DgsProperty("rtPE", "a:80", "rtPE", py_name="rtPE"),
        DgsProperty("prodname", "a:20", "prodname", py_name="prodname"),
        DgsProperty("rX1PE", "a:80", "rX1PE", py_name="rX1PE"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("model", "i", "model", py_name="model"),
        DgsProperty("KrI", "r", "KrI", py_name="KrI"),
        DgsProperty("KrIs", "r", "KrIs", py_name="KrIs"),
        DgsProperty("KrU", "r", "KrU", py_name="KrU"),
        DgsProperty("KrUs", "r", "KrUs", py_name="KrUs"),
        DgsProperty("KrRX", "r", "KrRX", py_name="KrRX"),
        DgsProperty("Ts", "r", "Ts", py_name="Ts"),
        DgsProperty("Tr", "r", "Tr", py_name="Tr"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize TypFdetabb fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.rIPM: str = ""
        self.rINM: str = ""
        self.rIstartVDep: str = ""
        self.rUPEVDep: str = ""
        self.rUPPVDep: str = ""
        self.rARGLd: str = ""
        self.rRLd: str = ""
        self.rX1RvPP: str = ""
        self.rX1FwPP: str = ""
        self.rX1PP: str = ""
        self.rRFPP: str = ""
        self.rX1RvPE: str = ""
        self.rX1FwPE: str = ""
        self.rX0RvPE: str = ""
        self.rX0FwPE: str = ""
        self.rX0PE: str = ""
        self.rRFPE: str = ""
        self.rRFRvPP: str = ""
        self.rRFRvPE: str = ""
        self.rIMinOp: str = ""
        self.rIMinOpPP: str = ""
        self.rIMinOpPE: str = ""
        self.rINReleasePE: str = ""
        self.rINBlockPP: str = ""
        self.rINmM: str = ""
        self.rU0x3M: str = ""
        self.rUPNm: str = ""
        self.rUPPm: str = ""
        self.rINXC: str = ""
        self.rtPP: str = ""
        self.rtPE: str = ""
        self.prodname: str = ""
        self.rX1PE: str = ""
        self.iSchemeStatus: int = 0
        self.model: int = 0
        self.KrI: float = 0.0
        self.KrIs: float = 0.0
        self.KrU: float = 0.0
        self.KrUs: float = 0.0
        self.KrRX: float = 0.0
        self.Ts: float = 0.0
        self.Tr: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
