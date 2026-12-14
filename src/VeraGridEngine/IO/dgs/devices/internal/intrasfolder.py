# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty



from VeraGridEngine.IO.dgs.devices.internal.intnetworkfolder import IntNetworkFolder



class IntRasfolder(IntNetworkFolder):
    """PowerFactory IntRasfolder hierarchy container."""

    __slots__ = ("share",)
    element_type = "IntRasfolder"
    properties_list = [prop for prop in IntNetworkFolder.properties_list if prop.name != "desc"]
    properties_list.append(DgsProperty("share", "i", "share", py_name="share"))

    def __init__(self) -> None:
        """Initialize the folder and sharing flag.

        :return: None.
        """
        super().__init__()
        self.share: int = 0
