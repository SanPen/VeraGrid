# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsexactoptionalproperty import DgsExactOptionalProperty
from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class IntRef(DGSElement):
    __slots__ = (
        "ID",
        "OP",
        "loc_name",
        "fold_id",
        "obj_id",
        "chr_name",
        "for_name",
        "dat_src",
        "gnrl_modby",
        "iSchemeStatus",
        "order",
        "gnrl_modif",
    )
    element_type = 'IntRef'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Unique identifier of the internal reference object', py_name='ID'),
        DgsProperty('OP', 'a:1', 'DGS operation marker for the internal reference object', py_name='OP'),
        DgsProperty('loc_name', 'a:80', 'Name of the internal reference object', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'Folder containing the internal reference object', py_name='fold_id'),
        DgsProperty('obj_id', 'p', 'Referenced PowerFactory object', py_name='obj_id'),
        DgsExactOptionalProperty("chr_name", "a:40", "Stored IntRef field chr_name", py_name="chr_name", optional=True),
        DgsExactOptionalProperty("for_name", "a:100", "Stored IntRef field for_name", py_name="for_name", optional=True),
        DgsExactOptionalProperty("dat_src", "a:6", "Stored IntRef field dat_src", py_name="dat_src", optional=True),
        DgsExactOptionalProperty("gnrl_modby", "a:80", "Stored IntRef field gnrl_modby", py_name="gnrl_modby", optional=True),
        DgsExactOptionalProperty("iSchemeStatus", "i", "Stored IntRef field iSchemeStatus", py_name="iSchemeStatus", optional=True),
        DgsExactOptionalProperty("order", "r", "Stored IntRef field order", py_name="order", optional=True),
        DgsExactOptionalProperty("gnrl_modif", "i", "Stored IntRef field gnrl_modif", py_name="gnrl_modif", optional=True),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.obj_id: str = ""
        self.chr_name: str | None = None
        self.for_name: str | None = None
        self.dat_src: str | None = None
        self.gnrl_modby: str | None = None
        self.iSchemeStatus: int | None = None
        self.order: float | None = None
        self.gnrl_modif: int | None = None
