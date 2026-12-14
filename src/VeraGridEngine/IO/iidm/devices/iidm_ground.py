# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmGround(IidmObject):
    """
    IIDM ground injection element.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "p",
        "q",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        bus: str = "",
        connectable_bus: str = "",
        node: int | None = None,
        p: float | None = None,
        q: float | None = None,
    ) -> None:
        """
        Initialize an IIDM ground element.

        :param id_: Ground ID.
        :param name: Ground name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param p: Active power in MW.
        :param q: Reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.p: float | None = p
        self.q: float | None = q
