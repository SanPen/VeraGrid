# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations



from VeraGridEngine.IO.dgs.devices.internal.intnetworkfolder import IntNetworkFolder


class SetDataext(IntNetworkFolder):
    """PowerFactory external-data settings and their source class-manager bytes."""

    __slots__ = ("currentClassManager",)
    element_type = "SetDataext"
    properties_list = [prop for prop in IntNetworkFolder.properties_list if prop.name != "desc"]

    def __init__(self) -> None:
        """Initialize the source class-manager payload.

        :return: None.
        """
        super().__init__()
        self.currentClassManager: bytes = bytes()
