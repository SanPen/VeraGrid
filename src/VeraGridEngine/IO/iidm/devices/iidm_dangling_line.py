# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmDanglingLine(IidmObject):
    """
    IIDM dangling line element.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "p0",
        "q0",
        "r",
        "x",
        "g",
        "b",
        "pairingKey",
        "generationMinP",
        "generationMaxP",
        "generationVoltageRegulationOn",
        "generationTargetP",
        "generationTargetQ",
        "generationTargetV",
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
        p0: float = 0.0,
        q0: float = 0.0,
        r: float = 0.0,
        x: float = 0.0,
        g: float = 0.0,
        b: float = 0.0,
        pairing_key: str = "",
        generation_min_p: float | None = None,
        generation_max_p: float | None = None,
        generation_voltage_regulation_on: bool = False,
        generation_target_p: float | None = None,
        generation_target_q: float | None = None,
        generation_target_v: float | None = None,
        p: float | None = None,
        q: float | None = None,
    ) -> None:
        """
        Initialize an IIDM dangling line.

        :param id_: Dangling line ID.
        :param name: Dangling line name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param p0: Boundary active load in MW.
        :param q0: Boundary reactive load in MVAr.
        :param r: Series resistance in Ohm.
        :param x: Series reactance in Ohm.
        :param g: Shunt conductance in S.
        :param b: Shunt susceptance in S.
        :param pairing_key: Tie-line pairing key.
        :param generation_min_p: Optional boundary generation min P in MW.
        :param generation_max_p: Optional boundary generation max P in MW.
        :param generation_voltage_regulation_on: Optional voltage regulation flag.
        :param generation_target_p: Optional generation target P in MW.
        :param generation_target_q: Optional generation target Q in MVAr.
        :param generation_target_v: Optional generation target V in kV.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.p0: float = p0
        self.q0: float = q0
        self.r: float = r
        self.x: float = x
        self.g: float = g
        self.b: float = b
        self.pairingKey: str = pairing_key
        self.generationMinP: float | None = generation_min_p
        self.generationMaxP: float | None = generation_max_p
        self.generationVoltageRegulationOn: bool = generation_voltage_regulation_on
        self.generationTargetP: float | None = generation_target_p
        self.generationTargetQ: float | None = generation_target_q
        self.generationTargetV: float | None = generation_target_v
        self.p: float | None = p
        self.q: float | None = q
