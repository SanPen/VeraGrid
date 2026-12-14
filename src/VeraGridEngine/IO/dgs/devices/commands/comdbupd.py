# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComDbupd(DGSElement):
    """PowerFactory ComDbupd source data."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_trf', 'iopt_distTrf', 'iopt_shnt', 'iopt_svs', 'iopt_lodpq', 'iopt_asmpq', 'iopt_sympqv', 'iopt_gstatpqv', 'iopt_xnet', 'iopt_ward', 'iopt_vscpq', 'iopt_upd', 'fr_elm', 'optSel', 'order', 'gnrl_modif', 'root_id', 'sel_user', 'sel_filter', "raw_pfd_payload")
    element_type = "ComDbupd"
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
        DgsProperty("iopt_trf", "i", "iopt_trf", py_name="iopt_trf"),
        DgsProperty("iopt_distTrf", "i", "iopt_distTrf", py_name="iopt_distTrf"),
        DgsProperty("iopt_shnt", "i", "iopt_shnt", py_name="iopt_shnt"),
        DgsProperty("iopt_svs", "i", "iopt_svs", py_name="iopt_svs"),
        DgsProperty("iopt_lodpq", "i", "iopt_lodpq", py_name="iopt_lodpq"),
        DgsProperty("iopt_asmpq", "i", "iopt_asmpq", py_name="iopt_asmpq"),
        DgsProperty("iopt_sympqv", "i", "iopt_sympqv", py_name="iopt_sympqv"),
        DgsProperty("iopt_gstatpqv", "i", "iopt_gstatpqv", py_name="iopt_gstatpqv"),
        DgsProperty("iopt_xnet", "i", "iopt_xnet", py_name="iopt_xnet"),
        DgsProperty("iopt_ward", "i", "iopt_ward", py_name="iopt_ward"),
        DgsProperty("iopt_vscpq", "i", "iopt_vscpq", py_name="iopt_vscpq"),
        DgsProperty("iopt_upd", "i", "iopt_upd", py_name="iopt_upd"),
        DgsProperty("fr_elm", "i", "fr_elm", py_name="fr_elm"),
        DgsProperty("optSel", "i", "optSel", py_name="optSel"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("sel_user", "p", "sel_user", py_name="sel_user"),
        DgsProperty("sel_filter", "p", "sel_filter", py_name="sel_filter"),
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
        self.iopt_trf: int = 0
        self.iopt_distTrf: int = 0
        self.iopt_shnt: int = 0
        self.iopt_svs: int = 0
        self.iopt_lodpq: int = 0
        self.iopt_asmpq: int = 0
        self.iopt_sympqv: int = 0
        self.iopt_gstatpqv: int = 0
        self.iopt_xnet: int = 0
        self.iopt_ward: int = 0
        self.iopt_vscpq: int = 0
        self.iopt_upd: int = 0
        self.fr_elm: int = 0
        self.optSel: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.sel_user: str | None = None
        self.sel_filter: str | None = None
        self.raw_pfd_payload: bytes | None = None
