# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmBus(IidmObject):
    """
    IIDM bus-breaker topology bus.
    """

    __slots__ = (
        "v",
        "angle",
        "fictitiousP0",
        "fictitiousQ0",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        v: float | None = None,
        angle: float | None = None,
        fictitious_p0: float = 0.0,
        fictitious_q0: float = 0.0,
    ) -> None:
        """
        Initialize an IIDM bus.

        :param id_: Bus ID.
        :param name: Bus name.
        :param fictitious: Fictitious flag.
        :param v: Voltage magnitude in kV (optional).
        :param angle: Voltage angle in degrees (optional).
        :param fictitious_p0: Fictitious active power in MW.
        :param fictitious_q0: Fictitious reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.v: float | None = v
        self.angle: float | None = angle
        self.fictitiousP0: float = fictitious_p0
        self.fictitiousQ0: float = fictitious_q0
