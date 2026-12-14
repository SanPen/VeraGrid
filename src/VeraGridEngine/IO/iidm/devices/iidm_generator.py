# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_enums import EnergySource
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_reactive_limits import IidmReactiveLimits
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef


class IidmGenerator(IidmObject):
    """
    IIDM generator element.
    """

    __slots__ = (
        "bus",
        "connectableBus",
        "node",
        "energySource",
        "minP",
        "maxP",
        "ratedS",
        "voltageRegulatorOn",
        "targetP",
        "targetQ",
        "targetV",
        "isCondenser",
        "p",
        "q",
        "regulatingTerminal",
        "reactiveLimits",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        bus: str = "",
        connectable_bus: str = "",
        node: int | None = None,
        energy_source: EnergySource = EnergySource.OTHER,
        min_p: float = -9999.99,
        max_p: float = 9999.99,
        rated_s: float | None = None,
        voltage_regulator_on: bool = False,
        target_p: float = 0.0,
        target_q: float = 0.0,
        target_v: float | None = None,
        is_condenser: bool = False,
        p: float | None = None,
        q: float | None = None,
        regulating_terminal: IidmTerminalRef | None = None,
        reactive_limits: IidmReactiveLimits | None = None,
    ) -> None:
        """
        Initialize an IIDM generator.

        :param id_: Generator ID.
        :param name: Generator name.
        :param fictitious: Fictitious flag.
        :param bus: Connected bus ID.
        :param connectable_bus: Connectable bus ID.
        :param node: Node index.
        :param energy_source: EnergySource enum.
        :param min_p: Minimum active power in MW.
        :param max_p: Maximum active power in MW.
        :param rated_s: Rated apparent power in MVA.
        :param voltage_regulator_on: Voltage regulation active flag.
        :param target_p: Target active power in MW.
        :param target_q: Target reactive power in MVAr.
        :param target_v: Target voltage in kV.
        :param is_condenser: Condenser flag.
        :param p: Solved active power in MW.
        :param q: Solved reactive power in MVAr.
        :param regulating_terminal: Remote regulating terminal reference.
        :param reactive_limits: Reactive power capability limits.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.bus: str = bus
        self.connectableBus: str = connectable_bus
        self.node: int | None = node
        self.energySource: EnergySource = energy_source
        self.minP: float = min_p
        self.maxP: float = max_p
        self.ratedS: float | None = rated_s
        self.voltageRegulatorOn: bool = voltage_regulator_on
        self.targetP: float = target_p
        self.targetQ: float = target_q
        self.targetV: float | None = target_v
        self.isCondenser: bool = is_condenser
        self.p: float | None = p
        self.q: float | None = q
        self.regulatingTerminal: IidmTerminalRef | None = regulating_terminal
        self.reactiveLimits: IidmReactiveLimits = (
            IidmReactiveLimits() if reactive_limits is None else reactive_limits
        )
