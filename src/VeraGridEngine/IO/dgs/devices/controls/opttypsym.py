# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgsoption import DgsOption



class OptTypsym(DgsOption):
    """PowerFactory OptTypsym option settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'iopt_lim', 'iopt_r', 'iopt_tag', 'iopt_t', 'iopt_s', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "OptTypsym"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('iopt_lim', 101), ('iopt_r', 101), ('iopt_tag', 101), ('iopt_t', 101), ('iopt_s', 101), ('gnrl_modif', 104), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_lim", "i", "iopt_lim", py_name="iopt_lim"),
        DgsProperty("iopt_r", "i", "iopt_r", py_name="iopt_r"),
        DgsProperty("iopt_tag", "i", "iopt_tag", py_name="iopt_tag"),
        DgsProperty("iopt_t", "i", "iopt_t", py_name="iopt_t"),
        DgsProperty("iopt_s", "i", "iopt_s", py_name="iopt_s"),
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
        self.iopt_lim: int = 0
        self.iopt_r: int = 0
        self.iopt_tag: int = 0
        self.iopt_t: int = 0
        self.iopt_s: int = 0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
