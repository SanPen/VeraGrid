# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations



from VeraGridEngine.IO.dgs.devices.internal.intnetworkfolder import IntNetworkFolder


class IntVersionman(IntNetworkFolder):
    """PowerFactory IntVersionman hierarchy container."""

    __slots__ = ()
    element_type = "IntVersionman"
    properties_list = [prop for prop in IntNetworkFolder.properties_list if prop.name != "desc"]
