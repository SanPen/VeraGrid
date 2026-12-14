# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComFeedertool(DGSElement):
    """PowerFactory ComFeedertool command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iSchemeStatus', 'iopt_link', 'iopt_volt', 'iopt_techn', 'iopt_technew', 'order', 'vold', 'vnew', 'gnrl_modif', 'root_id', 'pStartElm', 'pLinkingElms', "raw_pfd_payload")
    element_type = "ComFeedertool"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iSchemeStatus', 101), ('iopt_link', 101), ('iopt_volt', 101), ('iopt_techn', 101), ('iopt_technew', 101), ('order', 102), ('vold', 102), ('vnew', 102), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('pStartElm', 400), ('pLinkingElms', 400), ('charact', 500)]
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
        DgsProperty("iopt_link", "i", "iopt_link", py_name="iopt_link"),
        DgsProperty("iopt_volt", "i", "iopt_volt", py_name="iopt_volt"),
        DgsProperty("iopt_techn", "i", "iopt_techn", py_name="iopt_techn"),
        DgsProperty("iopt_technew", "i", "iopt_technew", py_name="iopt_technew"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("vold", "r", "vold", py_name="vold"),
        DgsProperty("vnew", "r", "vnew", py_name="vnew"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("pStartElm", "p", "pStartElm", py_name="pStartElm"),
        DgsProperty("pLinkingElms", "p", "pLinkingElms", py_name="pLinkingElms"),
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
        self.iopt_link: int = 0
        self.iopt_volt: int = 0
        self.iopt_techn: int = 0
        self.iopt_technew: int = 0
        self.order: float = 0.0
        self.vold: float = 0.0
        self.vnew: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.pStartElm: str | None = None
        self.pLinkingElms: str | None = None
        self.raw_pfd_payload: bytes | None = None
