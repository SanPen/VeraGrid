# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_enums import SwitchKind
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmSwitch(IidmObject):
    """
    IIDM switch (bus-breaker or node-breaker).
    """

    __slots__ = (
        "kind",
        "retained",
        "open",
        "bus1",
        "bus2",
        "node1",
        "node2",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        kind: SwitchKind = SwitchKind.BREAKER,
        retained: bool = False,
        open_: bool = False,
        bus1: str = "",
        bus2: str = "",
        node1: int | None = None,
        node2: int | None = None,
    ) -> None:
        """
        Initialize an IIDM switch.

        :param id_: Switch ID.
        :param name: Switch name.
        :param fictitious: Fictitious flag.
        :param kind: Switch kind enum.
        :param retained: Retained flag.
        :param open_: Whether the switch is open.
        :param bus1: Side 1 bus ID (bus-breaker).
        :param bus2: Side 2 bus ID (bus-breaker).
        :param node1: Side 1 node index (node-breaker).
        :param node2: Side 2 node index (node-breaker).
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.kind: SwitchKind = kind
        self.retained: bool = retained
        self.open: bool = open_
        self.bus1: str = bus1
        self.bus2: str = bus2
        self.node1: int | None = node1
        self.node2: int | None = node2
