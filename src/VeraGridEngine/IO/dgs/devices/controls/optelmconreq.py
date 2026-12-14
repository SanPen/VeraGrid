# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgsoption import DgsOption



class OptElmconreq(DgsOption):
    """PowerFactory OptElmconreq option settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'iopt_vchg_bdew', 'iopt_sc_bdew', 'iopt_vchg_vde', 'iopt_sc_vde', 'iopt_gensc_vde4110', 'iopt_loadsc_vde4110', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "OptElmconreq"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('iopt_vchg_bdew', 101), ('iopt_sc_bdew', 101), ('iopt_vchg_vde', 101), ('iopt_sc_vde', 101), ('iopt_gensc_vde4110', 101), ('iopt_loadsc_vde4110', 101), ('gnrl_modif', 104), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_vchg_bdew", "i", "iopt_vchg_bdew", py_name="iopt_vchg_bdew"),
        DgsProperty("iopt_sc_bdew", "i", "iopt_sc_bdew", py_name="iopt_sc_bdew"),
        DgsProperty("iopt_vchg_vde", "i", "iopt_vchg_vde", py_name="iopt_vchg_vde"),
        DgsProperty("iopt_sc_vde", "i", "iopt_sc_vde", py_name="iopt_sc_vde"),
        DgsProperty("iopt_gensc_vde4110", "i", "iopt_gensc_vde4110", py_name="iopt_gensc_vde4110"),
        DgsProperty("iopt_loadsc_vde4110", "i", "iopt_loadsc_vde4110", py_name="iopt_loadsc_vde4110"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
    ]

    def __init__(self) -> None:
        """Initialize source options.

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
        self.iopt_vchg_bdew: int = 0
        self.iopt_sc_bdew: int = 0
        self.iopt_vchg_vde: int = 0
        self.iopt_sc_vde: int = 0
        self.iopt_gensc_vde4110: int = 0
        self.iopt_loadsc_vde4110: int = 0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
