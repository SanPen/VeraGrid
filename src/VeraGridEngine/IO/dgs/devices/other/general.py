# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class General(DGSElement):
    __slots__ = (
        "ID",
        "Descr",
        "Val",
    )
    element_type = 'General'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('Descr', 'a:40', 'DGS field Descr (a:40)', py_name='Descr'),
        DgsProperty('Val', 'a:40', 'DGS field Val (a:40)', py_name='Val'),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.Descr: str = ""
        self.Val: str = ""
