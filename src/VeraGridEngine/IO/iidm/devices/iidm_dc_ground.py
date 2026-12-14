# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmDcGround(IidmObject):
    """
    IIDM detailed DC ground (IIDM >= 1.15).
    """

    __slots__ = (
        "dcNode",
        "r",
        "connected",
        "dcP",
        "dcI",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        dc_node: str = "",
        r: float = 0.0,
        connected: bool = True,
        dc_p: float | None = None,
        dc_i: float | None = None,
    ) -> None:
        """
        Initialize an IIDM DC ground.

        :param id_: DC ground ID.
        :param name: DC ground name.
        :param fictitious: Fictitious flag.
        :param dc_node: Connected DC node ID.
        :param r: Grounding resistance in Ohm.
        :param connected: Connected flag.
        :param dc_p: Solved DC power in MW.
        :param dc_i: Solved DC current in A.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.dcNode: str = dc_node
        self.r: float = r
        self.connected: bool = connected
        self.dcP: float | None = dc_p
        self.dcI: float | None = dc_i
