# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_phase_tap_changer import IidmPhaseTapChanger
from VeraGridEngine.IO.iidm.devices.iidm_ratio_tap_changer import IidmRatioTapChanger


class IidmThreeWindingsTransformer(IidmObject):
    """
    IIDM three-windings transformer.
    """

    __slots__ = (
        "ratedU0",
        "voltageLevelId1",
        "bus1",
        "connectableBus1",
        "node1",
        "r1",
        "x1",
        "g1",
        "b1",
        "ratedU1",
        "ratedS1",
        "voltageLevelId2",
        "bus2",
        "connectableBus2",
        "node2",
        "r2",
        "x2",
        "g2",
        "b2",
        "ratedU2",
        "ratedS2",
        "voltageLevelId3",
        "bus3",
        "connectableBus3",
        "node3",
        "r3",
        "x3",
        "g3",
        "b3",
        "ratedU3",
        "ratedS3",
        "ratioTapChanger1",
        "phaseTapChanger1",
        "ratioTapChanger2",
        "phaseTapChanger2",
        "ratioTapChanger3",
        "phaseTapChanger3",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        rated_u0: float = 0.0,
        voltage_level_id1: str = "",
        bus1: str = "",
        connectable_bus1: str = "",
        node1: int | None = None,
        r1: float = 0.0,
        x1: float = 0.0,
        g1: float = 0.0,
        b1: float = 0.0,
        rated_u1: float = 0.0,
        rated_s1: float | None = None,
        voltage_level_id2: str = "",
        bus2: str = "",
        connectable_bus2: str = "",
        node2: int | None = None,
        r2: float = 0.0,
        x2: float = 0.0,
        g2: float = 0.0,
        b2: float = 0.0,
        rated_u2: float = 0.0,
        rated_s2: float | None = None,
        voltage_level_id3: str = "",
        bus3: str = "",
        connectable_bus3: str = "",
        node3: int | None = None,
        r3: float = 0.0,
        x3: float = 0.0,
        g3: float = 0.0,
        b3: float = 0.0,
        rated_u3: float = 0.0,
        rated_s3: float | None = None,
        ratio_tap_changer1: IidmRatioTapChanger | None = None,
        phase_tap_changer1: IidmPhaseTapChanger | None = None,
        ratio_tap_changer2: IidmRatioTapChanger | None = None,
        phase_tap_changer2: IidmPhaseTapChanger | None = None,
        ratio_tap_changer3: IidmRatioTapChanger | None = None,
        phase_tap_changer3: IidmPhaseTapChanger | None = None,
    ) -> None:
        """
        Initialize an IIDM three-windings transformer.

        :param id_: Transformer ID.
        :param name: Transformer name.
        :param fictitious: Fictitious flag.
        :param rated_u0: Star point rated voltage in kV.
        :param voltage_level_id1: Leg 1 voltage level ID.
        :param bus1: Leg 1 connected bus ID.
        :param connectable_bus1: Leg 1 connectable bus ID.
        :param node1: Leg 1 node index.
        :param r1: Leg 1 resistance in Ohm.
        :param x1: Leg 1 reactance in Ohm.
        :param g1: Leg 1 conductance in S.
        :param b1: Leg 1 susceptance in S.
        :param rated_u1: Leg 1 rated voltage in kV.
        :param rated_s1: Leg 1 rated apparent power in MVA.
        :param voltage_level_id2: Leg 2 voltage level ID.
        :param bus2: Leg 2 connected bus ID.
        :param connectable_bus2: Leg 2 connectable bus ID.
        :param node2: Leg 2 node index.
        :param r2: Leg 2 resistance in Ohm.
        :param x2: Leg 2 reactance in Ohm.
        :param g2: Leg 2 conductance in S.
        :param b2: Leg 2 susceptance in S.
        :param rated_u2: Leg 2 rated voltage in kV.
        :param rated_s2: Leg 2 rated apparent power in MVA.
        :param voltage_level_id3: Leg 3 voltage level ID.
        :param bus3: Leg 3 connected bus ID.
        :param connectable_bus3: Leg 3 connectable bus ID.
        :param node3: Leg 3 node index.
        :param r3: Leg 3 resistance in Ohm.
        :param x3: Leg 3 reactance in Ohm.
        :param g3: Leg 3 conductance in S.
        :param b3: Leg 3 susceptance in S.
        :param rated_u3: Leg 3 rated voltage in kV.
        :param rated_s3: Leg 3 rated apparent power in MVA.
        :param ratio_tap_changer1: Leg 1 ratio tap changer.
        :param phase_tap_changer1: Leg 1 phase tap changer.
        :param ratio_tap_changer2: Leg 2 ratio tap changer.
        :param phase_tap_changer2: Leg 2 phase tap changer.
        :param ratio_tap_changer3: Leg 3 ratio tap changer.
        :param phase_tap_changer3: Leg 3 phase tap changer.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.ratedU0: float = rated_u0
        self.voltageLevelId1: str = voltage_level_id1
        self.bus1: str = bus1
        self.connectableBus1: str = connectable_bus1
        self.node1: int | None = node1
        self.r1: float = r1
        self.x1: float = x1
        self.g1: float = g1
        self.b1: float = b1
        self.ratedU1: float = rated_u1
        self.ratedS1: float | None = rated_s1
        self.voltageLevelId2: str = voltage_level_id2
        self.bus2: str = bus2
        self.connectableBus2: str = connectable_bus2
        self.node2: int | None = node2
        self.r2: float = r2
        self.x2: float = x2
        self.g2: float = g2
        self.b2: float = b2
        self.ratedU2: float = rated_u2
        self.ratedS2: float | None = rated_s2
        self.voltageLevelId3: str = voltage_level_id3
        self.bus3: str = bus3
        self.connectableBus3: str = connectable_bus3
        self.node3: int | None = node3
        self.r3: float = r3
        self.x3: float = x3
        self.g3: float = g3
        self.b3: float = b3
        self.ratedU3: float = rated_u3
        self.ratedS3: float | None = rated_s3
        self.ratioTapChanger1: IidmRatioTapChanger | None = ratio_tap_changer1
        self.phaseTapChanger1: IidmPhaseTapChanger | None = phase_tap_changer1
        self.ratioTapChanger2: IidmRatioTapChanger | None = ratio_tap_changer2
        self.phaseTapChanger2: IidmPhaseTapChanger | None = phase_tap_changer2
        self.ratioTapChanger3: IidmRatioTapChanger | None = ratio_tap_changer3
        self.phaseTapChanger3: IidmPhaseTapChanger | None = phase_tap_changer3
