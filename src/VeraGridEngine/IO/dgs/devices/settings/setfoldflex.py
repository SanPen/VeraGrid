# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.internal.intnetworkfolder import IntNetworkFolder



class SetFoldflex(IntNetworkFolder):
    """PowerFactory SetFoldflex hierarchy container."""

    __slots__ = ("iTabPos",)
    element_type = "SetFoldflex"
    properties_list = [prop for prop in IntNetworkFolder.properties_list if prop.name != "desc"]
    properties_list.append(DgsProperty("iTabPos", "i", "iTabPos", py_name="iTabPos"))

    def __init__(self) -> None:
        """Initialize the flexible folder and its tab position.

        :return: None.
        """
        super().__init__()
        self.iTabPos: int = 0
