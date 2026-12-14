# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_reactive_limits import IidmReactiveLimits


class IidmBattery(IidmObject):
    """
    IIDM battery element.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "minP",
        "maxP",
        "targetP",
        "targetQ",
        "p",
        "q",
        "reactiveLimits",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        bus: str = "",
        connectable_bus: str = "",
        node: int | None = None,
        min_p: float = -9999.99,
        max_p: float = 9999.99,
        target_p: float = 0.0,
        target_q: float = 0.0,
        p: float | None = None,
        q: float | None = None,
        reactive_limits: IidmReactiveLimits | None = None,
    ) -> None:
        """
        Initialize an IIDM battery.

        :param id_: Battery ID.
        :param name: Battery name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param min_p: Minimum active power in MW.
        :param max_p: Maximum active power in MW.
        :param target_p: Target active power in MW.
        :param target_q: Target reactive power in MVAr.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        :param reactive_limits: Reactive power limits.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.minP: float = min_p
        self.maxP: float = max_p
        self.targetP: float = target_p
        self.targetQ: float = target_q
        self.p: float | None = p
        self.q: float | None = q
        self.reactiveLimits: IidmReactiveLimits = (
            IidmReactiveLimits() if reactive_limits is None else reactive_limits
        )
