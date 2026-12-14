# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmBusbarSection(IidmObject):
    """
    IIDM busbar section in a node-breaker topology.
    """

    __slots__ = (
        "node",
        "v",
        "angle",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        node: int = -1,
        v: float | None = None,
        angle: float | None = None,
    ) -> None:
        """
        Initialize an IIDM busbar section.

        :param id_: Busbar section ID.
        :param name: Busbar section name.
        :param fictitious: Fictitious flag.
        :param node: Node index in the node-breaker topology.
        :param v: Voltage magnitude in kV (optional).
        :param angle: Voltage angle in degrees (optional).
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.node: int = node
        self.v: float | None = v
        self.angle: float | None = angle
