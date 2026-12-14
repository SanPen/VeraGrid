# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class ElmPhi(DGSElement):
    """Represent one native PowerFactory phase-locked-loop measurement."""

    __slots__ = (
        "ID", "OP", "loc_name", "fold_id", "pbusbar", "outserv",
        "Kp", "Ki",
    )

    element_type = "ElmPhi"
    properties_list = [
        DgsProperty("FID", "a:40", "Unique PLL identifier", py_name="ID"),
        DgsProperty("OP", "a:1", "DGS operation marker", py_name="OP"),
        DgsProperty("loc_name", "a:80", "PLL name", py_name="loc_name"),
        DgsProperty("fold_id", "p", "Owning composite", py_name="fold_id"),
        DgsProperty("pbusbar", "p", "Measured terminal or cubicle", py_name="pbusbar"),
        DgsProperty("outserv", "i", "Out-of-service flag", py_name="outserv"),
        DgsProperty("Kp", "r", "PLL proportional gain", py_name="Kp"),
        DgsProperty("Ki", "r", "PLL integration gain", py_name="Ki"),
    ]

    def __init__(self) -> None:
        """Initialize one empty typed PLL row.

        :return: None.
        """
        self.ID: str = ""
        self.OP: str = ""
        self.loc_name: str = ""
        self.fold_id: str = ""
        self.pbusbar: str = ""
        self.outserv: int = 0
        self.Kp: float = 0.0
        self.Ki: float = 0.0
