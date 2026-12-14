# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmDcLine(IidmObject):
    """
    IIDM detailed DC line (IIDM >= 1.15).
    """

    __slots__ = (
        "dcNode1",
        "dcNode2",
        "r",
        "connected1",
        "connected2",
        "dcP1",
        "dcI1",
        "dcP2",
        "dcI2",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        dc_node1: str = "",
        dc_node2: str = "",
        r: float = 0.0,
        connected1: bool = True,
        connected2: bool = True,
        dc_p1: float | None = None,
        dc_i1: float | None = None,
        dc_p2: float | None = None,
        dc_i2: float | None = None,
    ) -> None:
        """
        Initialize an IIDM DC line.

        :param id_: DC line ID.
        :param name: DC line name.
        :param fictitious: Fictitious flag.
        :param dc_node1: Side 1 DC node ID.
        :param dc_node2: Side 2 DC node ID.
        :param r: Series resistance in Ohm.
        :param connected1: Side 1 connected flag.
        :param connected2: Side 2 connected flag.
        :param dc_p1: Solved DC power side 1 in MW.
        :param dc_i1: Solved DC current side 1 in A.
        :param dc_p2: Solved DC power side 2 in MW.
        :param dc_i2: Solved DC current side 2 in A.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.dcNode1: str = dc_node1
        self.dcNode2: str = dc_node2
        self.r: float = r
        self.connected1: bool = connected1
        self.connected2: bool = connected2
        self.dcP1: float | None = dc_p1
        self.dcI1: float | None = dc_i1
        self.dcP2: float | None = dc_p2
        self.dcI2: float | None = dc_i2
