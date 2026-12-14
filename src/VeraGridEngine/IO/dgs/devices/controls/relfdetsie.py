# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelFdetsie(DGSElement):
    """PowerFactory RelFdetsie protection settings."""

    __slots__ = ('ID', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'atype', 'iSchemeStatus', 'outserv', 'isysstar', 'iProgUI', 'iProgZA', 'iEarthdet', 'iPhPhE', 'i3PhDet', 'i1PhFLT', 'iPHPRE', 'effectphi', 'Ieg', 'Ue', 'Ueiso', 'Iegg', 'Estabfac', 'Iphgg', 'Iphg', 'UpheIg', 'UpheIgg', 'UphphIg', 'UphphIgg', 'Iphmin', 'Iphggd', 'XpA', 'XmA', 'RA1', 'RA2', 'RA1E', 'RA2E', 'PHIA', 'PHIAE', 'Iphig', 'UpheIgphi', 'UphphIgphi', 'phig', 'phis', 'gnrl_modif', 'fold_id', 'root_id', 'typ_id')
    element_type = "RelFdetsie"
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("atype", "a:3", "atype", py_name="atype"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("isysstar", "i", "isysstar", py_name="isysstar"),
        DgsProperty("iProgUI", "i", "iProgUI", py_name="iProgUI"),
        DgsProperty("iProgZA", "i", "iProgZA", py_name="iProgZA"),
        DgsProperty("iEarthdet", "i", "iEarthdet", py_name="iEarthdet"),
        DgsProperty("iPhPhE", "i", "iPhPhE", py_name="iPhPhE"),
        DgsProperty("i3PhDet", "i", "i3PhDet", py_name="i3PhDet"),
        DgsProperty("i1PhFLT", "i", "i1PhFLT", py_name="i1PhFLT"),
        DgsProperty("iPHPRE", "i", "iPHPRE", py_name="iPHPRE"),
        DgsProperty("effectphi", "i", "effectphi", py_name="effectphi"),
        DgsProperty("Ieg", "r", "Ieg", py_name="Ieg"),
        DgsProperty("Ue", "r", "Ue", py_name="Ue"),
        DgsProperty("Ueiso", "r", "Ueiso", py_name="Ueiso"),
        DgsProperty("Iegg", "r", "Iegg", py_name="Iegg"),
        DgsProperty("Estabfac", "r", "Estabfac", py_name="Estabfac"),
        DgsProperty("Iphgg", "r", "Iphgg", py_name="Iphgg"),
        DgsProperty("Iphg", "r", "Iphg", py_name="Iphg"),
        DgsProperty("UpheIg", "r", "UpheIg", py_name="UpheIg"),
        DgsProperty("UpheIgg", "r", "UpheIgg", py_name="UpheIgg"),
        DgsProperty("UphphIg", "r", "UphphIg", py_name="UphphIg"),
        DgsProperty("UphphIgg", "r", "UphphIgg", py_name="UphphIgg"),
        DgsProperty("Iphmin", "r", "Iphmin", py_name="Iphmin"),
        DgsProperty("Iphggd", "r", "Iphggd", py_name="Iphggd"),
        DgsProperty("XpA", "r", "XpA", py_name="XpA"),
        DgsProperty("XmA", "r", "XmA", py_name="XmA"),
        DgsProperty("RA1", "r", "RA1", py_name="RA1"),
        DgsProperty("RA2", "r", "RA2", py_name="RA2"),
        DgsProperty("RA1E", "r", "RA1E", py_name="RA1E"),
        DgsProperty("RA2E", "r", "RA2E", py_name="RA2E"),
        DgsProperty("PHIA", "r", "PHIA", py_name="PHIA"),
        DgsProperty("PHIAE", "r", "PHIAE", py_name="PHIAE"),
        DgsProperty("Iphig", "r", "Iphig", py_name="Iphig"),
        DgsProperty("UpheIgphi", "r", "UpheIgphi", py_name="UpheIgphi"),
        DgsProperty("UphphIgphi", "r", "UphphIgphi", py_name="UphphIgphi"),
        DgsProperty("phig", "r", "phig", py_name="phig"),
        DgsProperty("phis", "r", "phis", py_name="phis"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize RelFdetsie fields.

        :return: None.
        """
        self.ID: str = ""
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.atype: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.isysstar: int = 0
        self.iProgUI: int = 0
        self.iProgZA: int = 0
        self.iEarthdet: int = 0
        self.iPhPhE: int = 0
        self.i3PhDet: int = 0
        self.i1PhFLT: int = 0
        self.iPHPRE: int = 0
        self.effectphi: int = 0
        self.Ieg: float = 0.0
        self.Ue: float = 0.0
        self.Ueiso: float = 0.0
        self.Iegg: float = 0.0
        self.Estabfac: float = 0.0
        self.Iphgg: float = 0.0
        self.Iphg: float = 0.0
        self.UpheIg: float = 0.0
        self.UpheIgg: float = 0.0
        self.UphphIg: float = 0.0
        self.UphphIgg: float = 0.0
        self.Iphmin: float = 0.0
        self.Iphggd: float = 0.0
        self.XpA: float = 0.0
        self.XmA: float = 0.0
        self.RA1: float = 0.0
        self.RA2: float = 0.0
        self.RA1E: float = 0.0
        self.RA2E: float = 0.0
        self.PHIA: float = 0.0
        self.PHIAE: float = 0.0
        self.Iphig: float = 0.0
        self.UpheIgphi: float = 0.0
        self.UphphIgphi: float = 0.0
        self.phig: float = 0.0
        self.phis: float = 0.0
        self.gnrl_modif: int = 0
        self.fold_id: str | None = None
        self.root_id: str | None = None
        self.typ_id: str | None = None
