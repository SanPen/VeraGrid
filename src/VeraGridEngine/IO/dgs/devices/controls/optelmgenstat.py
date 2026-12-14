# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgsoption import DgsOption



class OptElmgenstat(DgsOption):
    """PowerFactory OptElmgenstat option settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'iSchemeStatus', 'iopt_r', 'iopt_ds', 'iopt_s2', 'iopt_p', 'iopt_q', 'iopt_pf', 'opt_stateD', 'isPinPU', 'isRampinPU', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "OptElmgenstat"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('iSchemeStatus', 101), ('iopt_r', 101), ('iopt_ds', 101), ('iopt_s2', 101), ('iopt_p', 101), ('iopt_q', 101), ('iopt_pf', 101), ('opt_stateD', 101), ('isPinPU', 101), ('isRampinPU', 101), ('gnrl_modif', 104), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_r", "i", "iopt_r", py_name="iopt_r"),
        DgsProperty("iopt_ds", "i", "iopt_ds", py_name="iopt_ds"),
        DgsProperty("iopt_s2", "i", "iopt_s2", py_name="iopt_s2"),
        DgsProperty("iopt_p", "i", "iopt_p", py_name="iopt_p"),
        DgsProperty("iopt_q", "i", "iopt_q", py_name="iopt_q"),
        DgsProperty("iopt_pf", "i", "iopt_pf", py_name="iopt_pf"),
        DgsProperty("opt_stateD", "i", "opt_stateD", py_name="opt_stateD"),
        DgsProperty("isPinPU", "i", "isPinPU", py_name="isPinPU"),
        DgsProperty("isRampinPU", "i", "isRampinPU", py_name="isRampinPU"),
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
        self.iopt_r: int = 0
        self.iopt_ds: int = 0
        self.iopt_s2: int = 0
        self.iopt_p: int = 0
        self.iopt_q: int = 0
        self.iopt_pf: int = 0
        self.opt_stateD: int = 0
        self.isPinPU: int = 0
        self.isRampinPU: int = 0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
