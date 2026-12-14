# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmLine(IidmObject):
    """
    IIDM AC transmission line.
    """

    __slots__ = (
        "voltageLevelId1",
        "bus1",
        "connectableBus1",
        "node1",
        "voltageLevelId2",
        "bus2",
        "connectableBus2",
        "node2",
        "r",
        "x",
        "g1",
        "b1",
        "g2",
        "b2",
        "permanentLimit1",
        "permanentLimit2",
        "p1",
        "q1",
        "p2",
        "q2",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        voltage_level_id1: str = "",
        bus1: str = "",
        connectable_bus1: str = "",
        node1: int | None = None,
        voltage_level_id2: str = "",
        bus2: str = "",
        connectable_bus2: str = "",
        node2: int | None = None,
        r: float = 0.0,
        x: float = 0.0,
        g1: float = 0.0,
        b1: float = 0.0,
        g2: float = 0.0,
        b2: float = 0.0,
        permanent_limit1: float | None = None,
        permanent_limit2: float | None = None,
        p1: float | None = None,
        q1: float | None = None,
        p2: float | None = None,
        q2: float | None = None,
    ) -> None:
        """
        Initialize an IIDM line.

        :param id_: Line ID.
        :param name: Line name.
        :param fictitious: Fictitious flag.
        :param voltage_level_id1: Side 1 voltage level ID.
        :param bus1: Side 1 connected bus ID.
        :param connectable_bus1: Side 1 connectable bus ID.
        :param node1: Side 1 node index.
        :param voltage_level_id2: Side 2 voltage level ID.
        :param bus2: Side 2 connected bus ID.
        :param connectable_bus2: Side 2 connectable bus ID.
        :param node2: Side 2 node index.
        :param r: Series resistance in Ohm.
        :param x: Series reactance in Ohm.
        :param g1: Side 1 shunt conductance in S.
        :param b1: Side 1 shunt susceptance in S.
        :param g2: Side 2 shunt conductance in S.
        :param b2: Side 2 shunt susceptance in S.
        :param permanent_limit1: Side 1 permanent current limit in A.
        :param permanent_limit2: Side 2 permanent current limit in A.
        :param p1: Solved active power side 1 in MW.
        :param q1: Solved reactive power side 1 in MVAr.
        :param p2: Solved active power side 2 in MW.
        :param q2: Solved reactive power side 2 in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.voltageLevelId1: str = voltage_level_id1
        self.bus1: str = bus1
        self.connectableBus1: str = connectable_bus1
        self.node1: int | None = node1
        self.voltageLevelId2: str = voltage_level_id2
        self.bus2: str = bus2
        self.connectableBus2: str = connectable_bus2
        self.node2: int | None = node2
        self.r: float = r
        self.x: float = x
        self.g1: float = g1
        self.b1: float = b1
        self.g2: float = g2
        self.b2: float = b2
        self.permanentLimit1: float | None = permanent_limit1
        self.permanentLimit2: float | None = permanent_limit2
        self.p1: float | None = p1
        self.q1: float | None = q1
        self.p2: float | None = p2
        self.q2: float | None = q2
