# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_enums import ShuntModelType
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef


class IidmShuntSection:
    """
    Section of a non-linear IIDM shunt compensator.
    """

    __slots__ = (
        "g",
        "b",
    )

    def __init__(self, g: float = 0.0, b: float = 0.0) -> None:
        """
        Initialize a shunt section.

        :param g: Conductance in S.
        :param b: Susceptance in S.
        """
        self.g: float = g
        self.b: float = b


class IidmShunt(IidmObject):
    """
    IIDM shunt compensator element.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "modelType",
        "sectionCount",
        "maximumSectionCount",
        "gPerSection",
        "bPerSection",
        "sections",
        "voltageRegulatorOn",
        "targetV",
        "targetDeadband",
        "regulatingTerminal",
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
        model_type: ShuntModelType = ShuntModelType.LINEAR,
        section_count: int = 1,
        maximum_section_count: int = 1,
        g_per_section: float = 0.0,
        b_per_section: float = 0.0,
        sections: List[IidmShuntSection] | None = None,
        voltage_regulator_on: bool = False,
        target_v: float | None = None,
        target_deadband: float = 0.0,
        regulating_terminal: IidmTerminalRef | None = None,
        p: float | None = None,
        q: float | None = None,
    ) -> None:
        """
        Initialize an IIDM shunt compensator.

        :param id_: Shunt ID.
        :param name: Shunt name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param model_type: Linear or non-linear model enum.
        :param section_count: Active section count.
        :param maximum_section_count: Maximum section count.
        :param g_per_section: Conductance per section in S (linear model).
        :param b_per_section: Susceptance per section in S (linear model).
        :param sections: List of sections (non-linear model).
        :param voltage_regulator_on: Voltage regulation flag.
        :param target_v: Target voltage in kV.
        :param target_deadband: Deadband in kV.
        :param regulating_terminal: Regulating terminal reference.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.modelType: ShuntModelType = model_type
        self.sectionCount: int = section_count
        self.maximumSectionCount: int = maximum_section_count
        self.gPerSection: float = g_per_section
        self.bPerSection: float = b_per_section
        self.sections: List[IidmShuntSection] = list() if sections is None else sections
        self.voltageRegulatorOn: bool = voltage_regulator_on
        self.targetV: float | None = target_v
        self.targetDeadband: float = target_deadband
        self.regulatingTerminal: IidmTerminalRef | None = regulating_terminal
        self.p: float | None = p
        self.q: float | None = q
