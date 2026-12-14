# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgsoption import DgsOption



class OptElmshnt(DgsOption):
    """PowerFactory OptElmshnt option settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'ioin_', 'iorl_', 'irld_', 'iocl_', 'iocr_', 'iSchemeStatus', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "OptElmshnt"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('ioin_', 200), ('iorl_', 200), ('irld_', 200), ('iocl_', 200), ('iocr_', 200), ('iSchemeStatus', 101), ('gnrl_modif', 104), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("ioin_", "a:6", "ioin_", py_name="ioin_"),
        DgsProperty("iorl_", "a:6", "iorl_", py_name="iorl_"),
        DgsProperty("irld_", "a:6", "irld_", py_name="irld_"),
        DgsProperty("iocl_", "a:10", "iocl_", py_name="iocl_"),
        DgsProperty("iocr_", "a:10", "iocr_", py_name="iocr_"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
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
        self.ioin_: str = ""
        self.iorl_: str = ""
        self.irld_: str = ""
        self.iocl_: str = ""
        self.iocr_: str = ""
        self.iSchemeStatus: int = 0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
