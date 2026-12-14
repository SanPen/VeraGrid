# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_enums import SwitchKind
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmDcSwitch(IidmObject):
    """
    IIDM detailed DC switch (IIDM >= 1.15).
    """

    __slots__ = (
        "kind",
        "open",
        "dcNode1",
        "dcNode2",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        kind: SwitchKind = SwitchKind.BREAKER,
        open_: bool = False,
        dc_node1: str = "",
        dc_node2: str = "",
    ) -> None:
        """
        Initialize an IIDM DC switch.

        :param id_: DC switch ID.
        :param name: DC switch name.
        :param fictitious: Fictitious flag.
        :param kind: SwitchKind enum.
        :param open_: Whether the switch is open.
        :param dc_node1: Side 1 DC node ID.
        :param dc_node2: Side 2 DC node ID.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.kind: SwitchKind = kind
        self.open: bool = open_
        self.dcNode1: str = dc_node1
        self.dcNode2: str = dc_node2
