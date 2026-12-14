# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComAddlabel(DGSElement):
    """PowerFactory ComAddlabel command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'iopt_var', 'iSchemeStatus', 'iopt_ex', 'iopt_filt', 'stepSizeDots', 'order', 'stepSizeVals', 'ciLevel', 'gnrl_modif', 'root_id', "raw_pfd_payload")
    element_type = "ComAddlabel"
    pfd_field_kinds = [('loc_name', 200), ('chr_name', 200), ('for_name', 200), ('dat_src', 200), ('gnrl_modby', 200), ('addoptions', 200), ('iopt_var', 200), ('iSchemeStatus', 101), ('iopt_ex', 101), ('iopt_filt', 101), ('stepSizeDots', 101), ('order', 102), ('stepSizeVals', 102), ('ciLevel', 103), ('gnrl_modif', 104), ('dataExtBlob', 303), ('root_id', 400), ('fold_id', 400), ('charact', 500)]
    properties_list = [
        DgsProperty("ID", "a:40", "ID", py_name="ID"),
        DgsProperty("fold_id", "p", "fold_id", py_name="fold_id"),
        DgsProperty("loc_name", "a:80", "loc_name", py_name="loc_name"),
        DgsProperty("chr_name", "a:40", "chr_name", py_name="chr_name"),
        DgsProperty("for_name", "a:100", "for_name", py_name="for_name"),
        DgsProperty("dat_src", "a:6", "dat_src", py_name="dat_src"),
        DgsProperty("gnrl_modby", "a:80", "gnrl_modby", py_name="gnrl_modby"),
        DgsProperty("addoptions", "a:512", "addoptions", py_name="addoptions"),
        DgsProperty("iopt_var", "a:6", "iopt_var", py_name="iopt_var"),
        DgsProperty("iSchemeStatus", "i", "iSchemeStatus", py_name="iSchemeStatus"),
        DgsProperty("iopt_ex", "i", "iopt_ex", py_name="iopt_ex"),
        DgsProperty("iopt_filt", "i", "iopt_filt", py_name="iopt_filt"),
        DgsProperty("stepSizeDots", "i", "stepSizeDots", py_name="stepSizeDots"),
        DgsProperty("order", "r", "order", py_name="order"),
        DgsProperty("stepSizeVals", "r", "stepSizeVals", py_name="stepSizeVals"),
        DgsProperty("ciLevel", "r", "ciLevel", py_name="ciLevel"),
        DgsProperty("gnrl_modif", "i", "gnrl_modif", py_name="gnrl_modif"),
        DgsProperty("root_id", "p", "root_id", py_name="root_id"),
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
        self.iopt_var: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_ex: int = 0
        self.iopt_filt: int = 0
        self.stepSizeDots: int = 0
        self.order: float = 0.0
        self.stepSizeVals: float = 0.0
        self.ciLevel: float = 0.0
        self.gnrl_modif: int = 0
        self.root_id: str | None = None
        self.raw_pfd_payload: bytes | None = None
