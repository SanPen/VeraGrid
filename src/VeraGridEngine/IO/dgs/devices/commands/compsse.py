# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ComPsse(DGSElement):
    """PowerFactory ComPsse command settings."""

    __slots__ = ('ID', 'fold_id', 'loc_name', 'chr_name', 'for_name', 'dat_src', 'gnrl_modby', 'addoptions', 'targname', 'iSchemeStatus', 'iopt_prj', 'iopt_mil', 'order', 'gnrl_modif', 'rawname', 'seqname', 'dynname', 'root_id', 'targpath', "raw_pfd_payload")
    element_type = "ComPsse"
    properties_list = [
        DgsProperty('ID', 'a:40', 'ID', py_name='ID'),
        DgsProperty('fold_id', 'p', 'fold_id', py_name='fold_id'),
        DgsProperty('loc_name', 'a:80', 'loc_name', py_name='loc_name'),
        DgsProperty('chr_name', 'a:40', 'chr_name', py_name='chr_name'),
        DgsProperty('for_name', 'a:100', 'for_name', py_name='for_name'),
        DgsProperty('dat_src', 'a:6', 'dat_src', py_name='dat_src'),
        DgsProperty('gnrl_modby', 'a:80', 'gnrl_modby', py_name='gnrl_modby'),
        DgsProperty('addoptions', 'a:512', 'addoptions', py_name='addoptions'),
        DgsProperty('targname', 'a:80', 'targname', py_name='targname'),
        DgsProperty('iSchemeStatus', 'i', 'iSchemeStatus', py_name='iSchemeStatus'),
        DgsProperty('iopt_prj', 'i', 'iopt_prj', py_name='iopt_prj'),
        DgsProperty('iopt_mil', 'i', 'iopt_mil', py_name='iopt_mil'),
        DgsProperty('order', 'r', 'order', py_name='order'),
        DgsProperty('gnrl_modif', 'i', 'gnrl_modif', py_name='gnrl_modif'),
        DgsProperty('rawname', 'a:2048', 'rawname', py_name='rawname'),
        DgsProperty('seqname', 'a:2048', 'seqname', py_name='seqname'),
        DgsProperty('dynname', 'a:2048', 'dynname', py_name='dynname'),
        DgsProperty('root_id', 'p', 'root_id', py_name='root_id'),
        DgsProperty('targpath', 'p', 'targpath', py_name='targpath'),
    ]

    def __init__(self) -> None:
        """Initialize command fields.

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
        self.targname: str = ""
        self.iSchemeStatus: int = 0
        self.iopt_prj: int = 0
        self.iopt_mil: int = 0
        self.order: float = 0.0
        self.gnrl_modif: int = 0
        self.rawname: str = ""
        self.seqname: str = ""
        self.dynname: str = ""
        self.root_id: str | None = None
        self.targpath: str | None = None
        self.raw_pfd_payload: bytes | None = None
