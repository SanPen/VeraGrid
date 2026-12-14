# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_reactive_limits import IidmReactiveLimits
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef


class IidmVscConverterStation(IidmObject):
    """
    IIDM VSC converter station for HVDC lines.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "lossFactor",
        "voltageRegulatorOn",
        "voltageSetpoint",
        "reactivePowerSetpoint",
        "regulatingTerminal",
        "reactiveLimits",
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
        voltage_regulator_on: bool = False,
        voltage_setpoint: float | None = None,
        reactive_power_setpoint: float | None = None,
        regulating_terminal: IidmTerminalRef | None = None,
        reactive_limits: IidmReactiveLimits | None = None,
        p: float | None = None,
        q: float | None = None,
    ) -> None:
        """
        Initialize an IIDM VSC converter station.

        :param id_: Station ID.
        :param name: Station name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param loss_factor: Loss factor in %.
        :param voltage_regulator_on: Voltage regulation flag.
        :param voltage_setpoint: Target voltage in kV.
        :param reactive_power_setpoint: Target reactive power in MVAr.
        :param regulating_terminal: Regulating terminal reference.
        :param reactive_limits: Reactive power limits.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.lossFactor: float = loss_factor
        self.voltageRegulatorOn: bool = voltage_regulator_on
        self.voltageSetpoint: float | None = voltage_setpoint
        self.reactivePowerSetpoint: float | None = reactive_power_setpoint
        self.regulatingTerminal: IidmTerminalRef | None = regulating_terminal
        self.reactiveLimits: IidmReactiveLimits = (
            IidmReactiveLimits() if reactive_limits is None else reactive_limits
        )
        self.p: float | None = p
        self.q: float | None = q
