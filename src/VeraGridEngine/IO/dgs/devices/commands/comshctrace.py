# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComShctrace(DGSElement):
    """PowerFactory ComShctrace command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'order', 'deltaT', 'gnrl_modif', 'root_id', 'p_shc', 'p_event', "raw_pfd_payload")
    element_type = "ComShctrace"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('order', 102), ('deltaT', 102), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('p_shc', 400), ('p_event', 400), ('charact', 500)]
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
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("deltaT", "r", "deltaT", py_name="deltaT"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("p_shc", "p", "p_shc", py_name="p_shc"),
        DgsProperty("p_event", "p", "p_event", py_name="p_event"),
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
        self.order: float = 0.0
        self.deltaT: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.p_shc: str | None = None
        self.p_event: str | None = None
        self.raw_pfd_payload: bytes | None = None
