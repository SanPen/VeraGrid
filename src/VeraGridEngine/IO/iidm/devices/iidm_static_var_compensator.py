# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_enums import StaticVarCompensatorRegulationMode
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef


class IidmStaticVarCompensator(IidmObject):
    """
    IIDM static var compensator (SVC) element.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "bMin",
        "bMax",
        "voltageSetpoint",
        "reactivePowerSetpoint",
        "regulationMode",
        "regulating",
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
        b_min: float = 0.0,
        b_max: float = 0.0,
        voltage_setpoint: float | None = None,
        reactive_power_setpoint: float | None = None,
        regulation_mode: StaticVarCompensatorRegulationMode = StaticVarCompensatorRegulationMode.OFF,
        regulating: bool = False,
        regulating_terminal: IidmTerminalRef | None = None,
        p: float | None = None,
        q: float | None = None,
    ) -> None:
        """
        Initialize an IIDM SVC.

        :param id_: SVC ID.
        :param name: SVC name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param b_min: Minimum susceptance in S.
        :param b_max: Maximum susceptance in S.
        :param voltage_setpoint: Target voltage in kV.
        :param reactive_power_setpoint: Target reactive power in MVAr.
        :param regulation_mode: SVC regulation mode enum.
        :param regulating: Regulating flag.
        :param regulating_terminal: Regulating terminal reference.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.bMin: float = b_min
        self.bMax: float = b_max
        self.voltageSetpoint: float | None = voltage_setpoint
        self.reactivePowerSetpoint: float | None = reactive_power_setpoint
        self.regulationMode: StaticVarCompensatorRegulationMode = regulation_mode
        self.regulating: bool = regulating
        self.regulatingTerminal: IidmTerminalRef | None = regulating_terminal
        self.p: float | None = p
        self.q: float | None = q
