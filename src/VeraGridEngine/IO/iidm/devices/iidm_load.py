# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_enums import LoadType
from VeraGridEngine.IO.iidm.devices.iidm_exponential_load_model import IidmExponentialLoadModel
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_zip_load_model import IidmZipLoadModel


class IidmLoad(IidmObject):
    """
    IIDM load element.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "loadType",
        "p0",
        "q0",
        "p",
        "q",
        "zipModel",
        "exponentialModel",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        bus: str = "",
        connectable_bus: str = "",
        node: int | None = None,
        load_type: LoadType = LoadType.UNDEFINED,
        p0: float = 0.0,
        q0: float = 0.0,
        p: float | None = None,
        q: float | None = None,
        zip_model: IidmZipLoadModel | None = None,
        exponential_model: IidmExponentialLoadModel | None = None,
    ) -> None:
        """
        Initialize an IIDM load.

        :param id_: Load ID.
        :param name: Load name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID (empty if disconnected).
        :param connectable_bus: Connectable bus ID.
        :param node: Node index (for node-breaker topology).
        :param load_type: LoadType enum.
        :param p0: Active power setpoint in MW.
        :param q0: Reactive power setpoint in MVAr.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.loadType: LoadType = load_type
        self.p0: float = p0
        self.q0: float = q0
        self.p: float | None = p
        self.q: float | None = q
        self.zipModel: IidmZipLoadModel | None = zip_model
        self.exponentialModel: IidmExponentialLoadModel | None = exponential_model
