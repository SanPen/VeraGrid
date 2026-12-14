# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComVsag(DGSElement):
    """PowerFactory ComVsag command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_L3psc', 'iopt_L2psc', 'iopt_Lspgf', 'iopt_L2pgf', 'iopt_C3psc', 'iopt_Cspgf', 'order', 'maxVsag', 'frac_L3psc', 'frac_L2psc', 'frac_Lspgf', 'frac_L2pgf', 'frac_C3psc', 'frac_Cspgf', 'gnrl_modif', 'root_id', 'sel_id', 'p_resvar', "raw_pfd_payload")
    element_type = "ComVsag"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('iopt_L3psc', 101), ('iopt_L2psc', 101), ('iopt_Lspgf', 101), ('iopt_L2pgf', 101), ('iopt_C3psc', 101), ('iopt_Cspgf', 101), ('order', 102), ('maxVsag', 102), ('frac_L3psc', 102), ('frac_L2psc', 102), ('frac_Lspgf', 102), ('frac_L2pgf', 102), ('frac_C3psc', 102), ('frac_Cspgf', 102), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('sel_id', 400), ('p_resvar', 400), ('charact', 500), ('contents', 500)]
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
        DgsProperty("iopt_L3psc", "i", "iopt_L3psc", py_name="iopt_L3psc"),
        DgsProperty("iopt_L2psc", "i", "iopt_L2psc", py_name="iopt_L2psc"),
        DgsProperty("iopt_Lspgf", "i", "iopt_Lspgf", py_name="iopt_Lspgf"),
        DgsProperty("iopt_L2pgf", "i", "iopt_L2pgf", py_name="iopt_L2pgf"),
        DgsProperty("iopt_C3psc", "i", "iopt_C3psc", py_name="iopt_C3psc"),
        DgsProperty("iopt_Cspgf", "i", "iopt_Cspgf", py_name="iopt_Cspgf"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("maxVsag", "r", "maxVsag", py_name="maxVsag"),
        DgsProperty("frac_L3psc", "r", "frac_L3psc", py_name="frac_L3psc"),
        DgsProperty("frac_L2psc", "r", "frac_L2psc", py_name="frac_L2psc"),
        DgsProperty("frac_Lspgf", "r", "frac_Lspgf", py_name="frac_Lspgf"),
        DgsProperty("frac_L2pgf", "r", "frac_L2pgf", py_name="frac_L2pgf"),
        DgsProperty("frac_C3psc", "r", "frac_C3psc", py_name="frac_C3psc"),
        DgsProperty("frac_Cspgf", "r", "frac_Cspgf", py_name="frac_Cspgf"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("sel_id", "p", "sel_id", py_name="sel_id"),
        DgsProperty("p_resvar", "p", "p_resvar", py_name="p_resvar"),
    ]

    def __init__(self) -> None:
        """Initialize source command settings.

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
        self.iopt_L3psc: int = 0
        self.iopt_L2psc: int = 0
        self.iopt_Lspgf: int = 0
        self.iopt_L2pgf: int = 0
        self.iopt_C3psc: int = 0
        self.iopt_Cspgf: int = 0
        self.order: float = 0.0
        self.maxVsag: float = 0.0
        self.frac_L3psc: float = 0.0
        self.frac_L2psc: float = 0.0
        self.frac_Lspgf: float = 0.0
        self.frac_L2pgf: float = 0.0
        self.frac_C3psc: float = 0.0
        self.frac_Cspgf: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.sel_id: str | None = None
        self.p_resvar: str | None = None
        self.raw_pfd_payload: bytes | None = None
