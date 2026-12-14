# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_phase_tap_changer import IidmPhaseTapChanger
from VeraGridEngine.IO.iidm.devices.iidm_ratio_tap_changer import IidmRatioTapChanger


class IidmTwoWindingsTransformer(IidmObject):
    """
    IIDM two-windings transformer.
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
        "g",
        "b",
        "ratedU1",
        "ratedU2",
        "ratedS",
        "ratioTapChanger",
        "phaseTapChanger",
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
        g: float = 0.0,
        b: float = 0.0,
        rated_u1: float = 0.0,
        rated_u2: float = 0.0,
        rated_s: float | None = None,
        ratio_tap_changer: IidmRatioTapChanger | None = None,
        phase_tap_changer: IidmPhaseTapChanger | None = None,
        permanent_limit1: float | None = None,
        permanent_limit2: float | None = None,
        p1: float | None = None,
        q1: float | None = None,
        p2: float | None = None,
        q2: float | None = None,
    ) -> None:
        """
        Initialize an IIDM two-windings transformer.

        :param id_: Transformer ID.
        :param name: Transformer name.
        :param fictitious: Fictitious flag.
        :param voltage_level_id1: Side 1 voltage level ID.
        :param bus1: Side 1 connected bus ID.
        :param connectable_bus1: Side 1 connectable bus ID.
        :param node1: Side 1 node index.
        :param voltage_level_id2: Side 2 voltage level ID.
        :param bus2: Side 2 connected bus ID.
        :param connectable_bus2: Side 2 connectable bus ID.
        :param node2: Side 2 node index.
        :param r: Resistance referred to side 2 in Ohm.
        :param x: Reactance referred to side 2 in Ohm.
        :param g: Conductance referred to side 2 in S.
        :param b: Susceptance referred to side 2 in S.
        :param rated_u1: Side 1 rated voltage in kV.
        :param rated_u2: Side 2 rated voltage in kV.
        :param rated_s: Rated apparent power in MVA.
        :param ratio_tap_changer: Optional ratio tap changer.
        :param phase_tap_changer: Optional phase tap changer.
        :param permanent_limit1: Side 1 current limit in A.
        :param permanent_limit2: Side 2 current limit in A.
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
        self.g: float = g
        self.b: float = b
        self.ratedU1: float = rated_u1
        self.ratedU2: float = rated_u2
        self.ratedS: float | None = rated_s
        self.ratioTapChanger: IidmRatioTapChanger | None = ratio_tap_changer
        self.phaseTapChanger: IidmPhaseTapChanger | None = phase_tap_changer
        self.permanentLimit1: float | None = permanent_limit1
        self.permanentLimit2: float | None = permanent_limit2
        self.p1: float | None = p1
        self.q1: float | None = q1
        self.p2: float | None = p2
        self.q2: float | None = q2
