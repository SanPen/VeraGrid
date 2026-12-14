# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComShcsweep(DGSElement):
    """PowerFactory ComShcsweep command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iopt_itr', 'iSchemeStatus', 'valusage', 'order', 'eps', 'ceps', 'epsrel', 'cepsrel', 'minLength', 'gnrl_modif', 'root_id', 'path', 'res', 'rels', "raw_pfd_payload")
    element_type = "ComShcsweep"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iopt_itr', 200), ('iSchemeStatus', 101), ('valusage', 101), ('order', 102), ('eps', 102), ('ceps', 102), ('epsrel', 102), ('cepsrel', 102), ('minLength', 102), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('path', 400), ('res', 400), ('rels', 400), ('charact', 500), ('cmds', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iopt_itr", "a:6", "iopt_itr", py_name="iopt_itr"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("valusage", "i", "valusage", py_name="valusage"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("eps", "r", "eps", py_name="eps"),
        DgsProperty("ceps", "r", "ceps", py_name="ceps"),
        DgsProperty("epsrel", "r", "epsrel", py_name="epsrel"),
        DgsProperty("cepsrel", "r", "cepsrel", py_name="cepsrel"),
        DgsProperty("minLength", "r", "minLength", py_name="minLength"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
        DgsProperty("path", "p", "path", py_name="path"),
        DgsProperty("res", "p", "res", py_name="res"),
        DgsProperty("rels", "p", "rels", py_name="rels"),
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
        self.iopt_itr: str = ""
        self.iSchemeStatus: int = 0
        self.valusage: int = 0
        self.order: float = 0.0
        self.eps: float = 0.0
        self.ceps: float = 0.0
        self.epsrel: float = 0.0
        self.cepsrel: float = 0.0
        self.minLength: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.path: str | None = None
        self.res: str | None = None
        self.rels: str | None = None
        self.raw_pfd_payload: bytes | None = None
