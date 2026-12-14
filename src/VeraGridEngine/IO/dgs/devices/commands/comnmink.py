# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComNmink(DGSElement):
    """PowerFactory ComNmink source data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_cmd', 'iopt_lev', 'iopt_n1', 'iopt_n2', 'iopt_nc', 'fr_elm', 'optSel', 'iopt_lne', 'iopt_trf', 'iopt_sym', 'iopt_scap', 'iopt_sreac', 'iSaveto', 'cntNameDef', 'order', 'gnrl_modif', 'root_id', 'sel_user', 'sel_filter', 'sel_folder', "raw_pfd_payload")
    element_type = "ComNmink"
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
        DgsProperty("iopt_cmd", "i", "iopt_cmd", py_name="iopt_cmd"),
        DgsProperty("iopt_lev", "i", "iopt_lev", py_name="iopt_lev"),
        DgsProperty("iopt_n1", "i", "iopt_n1", py_name="iopt_n1"),
        DgsProperty("iopt_n2", "i", "iopt_n2", py_name="iopt_n2"),
        DgsProperty("iopt_nc", "i", "iopt_nc", py_name="iopt_nc"),
        DgsProperty("fr_elm", "i", "fr_elm", py_name="fr_elm"),
        DgsProperty("optSel", "i", "optSel", py_name="optSel"),
        DgsProperty("iopt_lne", "i", "iopt_lne", py_name="iopt_lne"),
        DgsProperty("iopt_trf", "i", "iopt_trf", py_name="iopt_trf"),
        DgsProperty("iopt_sym", "i", "iopt_sym", py_name="iopt_sym"),
        DgsProperty("iopt_scap", "i", "iopt_scap", py_name="iopt_scap"),
        DgsProperty("iopt_sreac", "i", "iopt_sreac", py_name="iopt_sreac"),
        DgsProperty("iSaveto", "i", "iSaveto", py_name="iSaveto"),
        DgsProperty("cntNameDef", "i", "cntNameDef", py_name="cntNameDef"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("sel_user", "p", "sel_user", py_name="sel_user"),
        DgsProperty("sel_filter", "p", "sel_filter", py_name="sel_filter"),
        DgsProperty("sel_folder", "p", "sel_folder", py_name="sel_folder"),
    ]

    def __init__(self) -> None:
        """Initialize source fields.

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
        self.iopt_cmd: int = 0
        self.iopt_lev: int = 0
        self.iopt_n1: int = 0
        self.iopt_n2: int = 0
        self.iopt_nc: int = 0
        self.fr_elm: int = 0
        self.optSel: int = 0
        self.iopt_lne: int = 0
        self.iopt_trf: int = 0
        self.iopt_sym: int = 0
        self.iopt_scap: int = 0
        self.iopt_sreac: int = 0
        self.iSaveto: int = 0
        self.cntNameDef: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.sel_user: str | None = None
        self.sel_filter: str | None = None
        self.sel_folder: str | None = None
        self.raw_pfd_payload: bytes | None = None
