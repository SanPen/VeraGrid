# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class Matrix(DGSElement):
    __slots__ = (
        "ID",
        "MatRow",
        "MatColumn",
        "Val",
    )
    element_type = 'Matrix'
    properties_list = [
        DgsProperty('ID', 'a:40', 'Identifier of the matrix object', py_name='ID'),
        DgsProperty('MatRow', 'i', 'Row index of the matrix entry', py_name='MatRow'),
        DgsProperty('MatColumn', 'i', 'Column index of the matrix entry', py_name='MatColumn'),
        DgsProperty('Val', 'r', 'Numeric value stored at the given matrix row and column', py_name='Val'),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.MatRow: int = 0
        self.MatColumn: int = 0
        self.Val: float = 0.0
