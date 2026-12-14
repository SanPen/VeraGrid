# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelFdetaegalst(DGSElement):
    """PowerFactory RelFdetaegalst source settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'atype', 'iSchemeStatus', 'outserv', 'iopt_i', 'iopt_u', 'iopt_z', 'iopt_ie', 'isysstar', 'dynrangeIP', 'dynrangeIN', 'iVOpMode', 'iZOpMode', 'iStart1pG', 'iStart2pG', 'iStart3pG', 'itransf1p', 'iphpriority', 'IMM', 'IMMM', 'Um', 'IM1', 'IM2', 'Xfw', 'ZbwZfw', 'RfPP', 'RfPG', 'ZfPP', 'ZfPG', 'Beta', 'INMM', 'INM', 'tINM', 'VNGMM', 'tVNGMM', 'VNGM', 'Estabfac', 'gnrl_modif', 'root_id', 'typ_id', "raw_pfd_payload")
    element_type = "RelFdetaegalst"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("atype", "a:4", "atype", py_name="atype"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("iopt_i", "i", "iopt_i", py_name="iopt_i"),
        DgsProperty("iopt_u", "i", "iopt_u", py_name="iopt_u"),
        DgsProperty("iopt_z", "i", "iopt_z", py_name="iopt_z"),
        DgsProperty("iopt_ie", "i", "iopt_ie", py_name="iopt_ie"),
        DgsProperty("isysstar", "i", "isysstar", py_name="isysstar"),
        DgsProperty("dynrangeIP", "i", "dynrangeIP", py_name="dynrangeIP"),
        DgsProperty("dynrangeIN", "i", "dynrangeIN", py_name="dynrangeIN"),
        DgsProperty("iVOpMode", "i", "iVOpMode", py_name="iVOpMode"),
        DgsProperty("iZOpMode", "i", "iZOpMode", py_name="iZOpMode"),
        DgsProperty("iStart1pG", "i", "iStart1pG", py_name="iStart1pG"),
        DgsProperty("iStart2pG", "i", "iStart2pG", py_name="iStart2pG"),
        DgsProperty("iStart3pG", "i", "iStart3pG", py_name="iStart3pG"),
        DgsProperty("itransf1p", "i", "itransf1p", py_name="itransf1p"),
        DgsProperty("iphpriority", "i", "iphpriority", py_name="iphpriority"),
        DgsProperty("IMM", "r", "IMM", py_name="IMM"),
        DgsProperty("IMMM", "r", "IMMM", py_name="IMMM"),
        DgsProperty("Um", "r", "Um", py_name="Um"),
        DgsProperty("IM1", "r", "IM1", py_name="IM1"),
        DgsProperty("IM2", "r", "IM2", py_name="IM2"),
        DgsProperty("Xfw", "r", "Xfw", py_name="Xfw"),
        DgsProperty("ZbwZfw", "r", "ZbwZfw", py_name="ZbwZfw"),
        DgsProperty("RfPP", "r", "RfPP", py_name="RfPP"),
        DgsProperty("RfPG", "r", "RfPG", py_name="RfPG"),
        DgsProperty("ZfPP", "r", "ZfPP", py_name="ZfPP"),
        DgsProperty("ZfPG", "r", "ZfPG", py_name="ZfPG"),
        DgsProperty("Beta", "r", "Beta", py_name="Beta"),
        DgsProperty("INMM", "r", "INMM", py_name="INMM"),
        DgsProperty("INM", "r", "INM", py_name="INM"),
        DgsProperty("tINM", "r", "tINM", py_name="tINM"),
        DgsProperty("VNGMM", "r", "VNGMM", py_name="VNGMM"),
        DgsProperty("tVNGMM", "r", "tVNGMM", py_name="tVNGMM"),
        DgsProperty("VNGM", "r", "VNGM", py_name="VNGM"),
        DgsProperty("Estabfac", "r", "Estabfac", py_name="Estabfac"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize source settings.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.atype: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.iopt_i: int = 0
        self.iopt_u: int = 0
        self.iopt_z: int = 0
        self.iopt_ie: int = 0
        self.isysstar: int = 0
        self.dynrangeIP: int = 0
        self.dynrangeIN: int = 0
        self.iVOpMode: int = 0
        self.iZOpMode: int = 0
        self.iStart1pG: int = 0
        self.iStart2pG: int = 0
        self.iStart3pG: int = 0
        self.itransf1p: int = 0
        self.iphpriority: int = 0
        self.IMM: float = 0.0
        self.IMMM: float = 0.0
        self.Um: float = 0.0
        self.IM1: float = 0.0
        self.IM2: float = 0.0
        self.Xfw: float = 0.0
        self.ZbwZfw: float = 0.0
        self.RfPP: float = 0.0
        self.RfPG: float = 0.0
        self.ZfPP: float = 0.0
        self.ZfPG: float = 0.0
        self.Beta: float = 0.0
        self.INMM: float = 0.0
        self.INM: float = 0.0
        self.tINM: float = 0.0
        self.VNGMM: float = 0.0
        self.tVNGMM: float = 0.0
        self.VNGM: float = 0.0
        self.Estabfac: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.typ_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
