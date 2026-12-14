# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmLccConverterStation(IidmObject):
    """
    IIDM LCC converter station for HVDC lines.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "lossFactor",
        "powerFactor",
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
        loss_factor: float = 0.0,
        power_factor: float = 1.0,
        p: float | None = None,
        q: float | None = None,
    ) -> None:
        """
        Initialize an IIDM LCC converter station.

        :param id_: Station ID.
        :param name: Station name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param loss_factor: Loss factor in %.
        :param power_factor: Power factor.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.lossFactor: float = loss_factor
        self.powerFactor: float = power_factor
        self.p: float | None = p
        self.q: float | None = q
