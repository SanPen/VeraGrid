# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_enums import Side
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmTripping:
    """
    Tripping rule inside an IIDM OverloadManagementSystem.
    """

    __slots__ = (
        "tripping_type",
        "key",
        "name",
        "currentLimit",
        "openAction",
        "targetId",
        "side",
    )

    def __init__(
        self,
        tripping_type: str = "branchTripping",
        key: str = "",
        name: str = "",
        current_limit: float = 0.0,
        open_action: bool = True,
        target_id: str = "",
        side: Side | None = None,
    ) -> None:
        """
        Initialize a tripping action.

        :param tripping_type: XML tag ('branchTripping', 'switchTripping', 'threeWindingsTransformerTripping').
        :param key: Tripping rule key.
        :param name: Tripping rule name.
        :param current_limit: Current threshold in A.
        :param open_action: True to open on overload.
        :param target_id: Target branch, switch, or 3W transformer ID.
        :param side: Optional monitored side.
        """
        self.tripping_type: str = tripping_type
        self.key: str = key
        self.name: str = name
        self.currentLimit: float = current_limit
        self.openAction: bool = open_action
        self.targetId: str = target_id
        self.side: Side | None = side


class IidmOverloadManagementSystem(IidmObject):
    """
    IIDM overload management automation system.
    """

    __slots__ = (
        "enabled",
        "monitoredElementId",
        "side",
        "trippings",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        enabled: bool = True,
        monitored_element_id: str = "",
        side: Side | None = None,
        trippings: List[IidmTripping] | None = None,
    ) -> None:
        """
        Initialize an overload management system.

        :param id_: System ID.
        :param name: System name.
        :param fictitious: Fictitious flag.
        :param enabled: Enabled flag.
        :param monitored_element_id: Monitored branch/transformer ID.
        :param side: Optional monitored side.
        :param trippings: List of tripping rules.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.enabled: bool = enabled
        self.monitoredElementId: str = monitored_element_id
        self.side: Side | None = side
        self.trippings: List[IidmTripping] = list() if trippings is None else trippings
