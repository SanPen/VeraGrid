# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class RelDispoly(DGSElement):
    """Polygonal distance protection element."""

    __slots__ = (
        "ID",
        "fold_id",
        "loc_name",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "outserv",
        "idir",
        "hsalg",
        "Xmax",
        "X1PP",
        "X1RvPP",
        "X1PE",
        "X1RvPE",
        "Zmax",
        "Xmin",
        "kxmin",
        "Rmax",
        "R1PP",
        "R1PE",
        "X0RvPE",
        "krmax",
        "REmax",
        "RFPP",
        "RFRvPP",
        "RFPE",
        "RFRvPE",
        "Rmin",
        "krmin",
        "phi",
        "alpha",
        "beta",
        "X0PE",
        "R0PE",
        "Rtilt",
        "krtilt",
        "k0",
        "phik0",
        "dR",
        "dX",
        "kR",
        "kX",
        "dZ",
        "Zmaxrev",
        "krzmaxrev",
        "phi2",
        "nonhomogang",
        "gamma",
        "gamma2",
        "R1z",
        "kR1",
        "R2z",
        "kR2",
        "R3z",
        "kR3",
        "R4z",
        "kR4",
        "gnrl_modif",
        "typ_id",
    )
    element_type = "RelDispoly"
    properties_list = [
        DgsProperty("ID", "a:40", "Object ID", py_name="ID"),
        DgsProperty("fold_id", "p", "Parent", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("outserv", "i", "outserv", py_name="outserv"),
        DgsProperty("idir", "i", "idir", py_name="idir"),
        DgsProperty("hsalg", "i", "hsalg", py_name="hsalg"),
        DgsProperty("Xmax", "r", "Xmax", py_name="Xmax"),
        DgsProperty("X1PP", "r", "X1PP", py_name="X1PP"),
        DgsProperty("X1RvPP", "r", "X1RvPP", py_name="X1RvPP"),
        DgsProperty("X1PE", "r", "X1PE", py_name="X1PE"),
        DgsProperty("X1RvPE", "r", "X1RvPE", py_name="X1RvPE"),
        DgsProperty("Zmax", "r", "Zmax", py_name="Zmax"),
        DgsProperty("Xmin", "r", "Xmin", py_name="Xmin"),
        DgsProperty("kxmin", "r", "kxmin", py_name="kxmin"),
        DgsProperty("Rmax", "r", "Rmax", py_name="Rmax"),
        DgsProperty("R1PP", "r", "R1PP", py_name="R1PP"),
        DgsProperty("R1PE", "r", "R1PE", py_name="R1PE"),
        DgsProperty("X0RvPE", "r", "X0RvPE", py_name="X0RvPE"),
        DgsProperty("krmax", "r", "krmax", py_name="krmax"),
        DgsProperty("REmax", "r", "REmax", py_name="REmax"),
        DgsProperty("RFPP", "r", "RFPP", py_name="RFPP"),
        DgsProperty("RFRvPP", "r", "RFRvPP", py_name="RFRvPP"),
        DgsProperty("RFPE", "r", "RFPE", py_name="RFPE"),
        DgsProperty("RFRvPE", "r", "RFRvPE", py_name="RFRvPE"),
        DgsProperty("Rmin", "r", "Rmin", py_name="Rmin"),
        DgsProperty("krmin", "r", "krmin", py_name="krmin"),
        DgsProperty("phi", "r", "phi", py_name="phi"),
        DgsProperty("alpha", "r", "alpha", py_name="alpha"),
        DgsProperty("beta", "r", "beta", py_name="beta"),
        DgsProperty("X0PE", "r", "X0PE", py_name="X0PE"),
        DgsProperty("R0PE", "r", "R0PE", py_name="R0PE"),
        DgsProperty("Rtilt", "r", "Rtilt", py_name="Rtilt"),
        DgsProperty("krtilt", "r", "krtilt", py_name="krtilt"),
        DgsProperty("k0", "r", "k0", py_name="k0"),
        DgsProperty("phik0", "r", "phik0", py_name="phik0"),
        DgsProperty("dR", "r", "dR", py_name="dR"),
        DgsProperty("dX", "r", "dX", py_name="dX"),
        DgsProperty("kR", "r", "kR", py_name="kR"),
        DgsProperty("kX", "r", "kX", py_name="kX"),
        DgsProperty("dZ", "r", "dZ", py_name="dZ"),
        DgsProperty("Zmaxrev", "r", "Zmaxrev", py_name="Zmaxrev"),
        DgsProperty("krzmaxrev", "r", "krzmaxrev", py_name="krzmaxrev"),
        DgsProperty("phi2", "r", "phi2", py_name="phi2"),
        DgsProperty("nonhomogang", "r", "nonhomogang", py_name="nonhomogang"),
        DgsProperty("gamma", "r", "gamma", py_name="gamma"),
        DgsProperty("gamma2", "r", "gamma2", py_name="gamma2"),
        DgsProperty("R1z", "r", "R1z", py_name="R1z"),
        DgsProperty("kR1", "r", "kR1", py_name="kR1"),
        DgsProperty("R2z", "r", "R2z", py_name="R2z"),
        DgsProperty("kR2", "r", "kR2", py_name="kR2"),
        DgsProperty("R3z", "r", "R3z", py_name="R3z"),
        DgsProperty("kR3", "r", "kR3", py_name="kR3"),
        DgsProperty("R4z", "r", "R4z", py_name="R4z"),
        DgsProperty("kR4", "r", "kR4", py_name="kR4"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("typ_id", "p", "typ_id", py_name="typ_id"),
    ]

    def __init__(self) -> None:
        """Initialize the polygonal distance protection element fields.

        :return: None.
        """
        self.ID: str = ""
        self.fold_id: str | None = None
        self.loc_name: str = ""
        self.chr_name: str = ""
        self.for_name: str = ""
        self.dat_src: str = ""
        self.gnrl_modby: str = ""
        self.iSchemeStatus: int = 0
        self.outserv: int = 0
        self.idir: int = 0
        self.hsalg: int = 0
        self.Xmax: float = 0.0
        self.X1PP: float = 0.0
        self.X1RvPP: float = 0.0
        self.X1PE: float = 0.0
        self.X1RvPE: float = 0.0
        self.Zmax: float = 0.0
        self.Xmin: float = 0.0
        self.kxmin: float = 0.0
        self.Rmax: float = 0.0
        self.R1PP: float = 0.0
        self.R1PE: float = 0.0
        self.X0RvPE: float = 0.0
        self.krmax: float = 0.0
        self.REmax: float = 0.0
        self.RFPP: float = 0.0
        self.RFRvPP: float = 0.0
        self.RFPE: float = 0.0
        self.RFRvPE: float = 0.0
        self.Rmin: float = 0.0
        self.krmin: float = 0.0
        self.phi: float = 0.0
        self.alpha: float = 0.0
        self.beta: float = 0.0
        self.X0PE: float = 0.0
        self.R0PE: float = 0.0
        self.Rtilt: float = 0.0
        self.krtilt: float = 0.0
        self.k0: float = 0.0
        self.phik0: float = 0.0
        self.dR: float = 0.0
        self.dX: float = 0.0
        self.kR: float = 0.0
        self.kX: float = 0.0
        self.dZ: float = 0.0
        self.Zmaxrev: float = 0.0
        self.krzmaxrev: float = 0.0
        self.phi2: float = 0.0
        self.nonhomogang: float = 0.0
        self.gamma: float = 0.0
        self.gamma2: float = 0.0
        self.R1z: float = 0.0
        self.kR1: float = 0.0
        self.R2z: float = 0.0
        self.kR2: float = 0.0
        self.R3z: float = 0.0
        self.kR3: float = 0.0
        self.R4z: float = 0.0
        self.kR4: float = 0.0
        self.gnrl_modif: int = 0
        self.typ_id: str | None = None
