# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class TypSind(DGSElement):
    """PowerFactory Series Reactor type (TypSind)."""
    __slots__ = (
        "ID",
        "loc_name",
        "fold_id",
        "Re",
        "Xe",
    )
    element_type = 'TypSind'
    properties_list = [
        DgsProperty('ID', 'a:40', 'DGS field ID (a:40)', py_name='ID'),
        DgsProperty('loc_name', 'a:40', 'DGS field loc_name (a:40)', py_name='loc_name'),
        DgsProperty('fold_id', 'p', 'DGS field fold_id (p)', py_name='fold_id'),

        # Type impedance parameters (same naming as ElmSind in many exports)
        DgsProperty('Re', 'r', 'Type series resistance (Re)', py_name='Re'),
        DgsProperty('Xe', 'r', 'Type series reactance (Xe)', py_name='Xe'),
    ]

    def __init__(self) -> None:
        self.ID: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.Re: float = 0.0
        self.Xe: float = 0.0
