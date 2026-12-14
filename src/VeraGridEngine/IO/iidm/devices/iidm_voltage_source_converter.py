# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_droop_curve import IidmDroopCurve
from VeraGridEngine.IO.iidm.devices.iidm_enums import AcDcConverterControlMode
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_reactive_limits import IidmReactiveLimits
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef


class IidmVoltageSourceConverter(IidmObject):
    """
    IIDM detailed Voltage Source Converter (VSC) for DC grids (IIDM >= 1.15).
    """

    __slots__ = (
        "dcNode1",
        "dcConnected1",
        "dcNode2",
        "dcConnected2",
        "idleLoss",
        "switchingLoss",
        "resistiveLoss",
        "controlMode",
        "targetP",
        "targetVdc",
        "node1",
        "bus1",
        "connectableBus1",
        "node2",
        "bus2",
        "connectableBus2",
        "voltageRegulatorOn",
        "voltageSetpoint",
        "reactivePowerSetpoint",
        "pccTerminal",
        "droopCurve",
        "reactiveLimits",
        "p1",
        "q1",
        "p2",
        "q2",
        "dcP1",
        "dcI1",
        "dcP2",
        "dcI2",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        dc_node1: str = "",
        dc_connected1: bool = True,
        dc_node2: str = "",
        dc_connected2: bool = True,
        idle_loss: float = 0.0,
        switching_loss: float = 0.0,
        resistive_loss: float = 0.0,
        control_mode: AcDcConverterControlMode = AcDcConverterControlMode.P_PCC,
        target_p: float | None = None,
        target_vdc: float | None = None,
        node1: int | None = None,
        bus1: str = "",
        connectable_bus1: str = "",
        node2: int | None = None,
        bus2: str = "",
        connectable_bus2: str = "",
        voltage_regulator_on: bool = False,
        voltage_setpoint: float | None = None,
        reactive_power_setpoint: float | None = None,
        pcc_terminal: IidmTerminalRef | None = None,
        droop_curve: IidmDroopCurve | None = None,
        reactive_limits: IidmReactiveLimits | None = None,
        p1: float | None = None,
        q1: float | None = None,
        p2: float | None = None,
        q2: float | None = None,
        dc_p1: float | None = None,
        dc_i1: float | None = None,
        dc_p2: float | None = None,
        dc_i2: float | None = None,
    ) -> None:
        """
        Initialize an IIDM detailed VSC converter.

        :param id_: Converter ID.
        :param name: Converter name.
        :param fictitious: Fictitious flag.
        :param dc_node1: DC pole 1 node ID.
        :param dc_connected1: DC pole 1 connected flag.
        :param dc_node2: DC pole 2 node ID.
        :param dc_connected2: DC pole 2 connected flag.
        :param idle_loss: Idle loss in MW.
        :param switching_loss: Switching loss coefficient.
        :param resistive_loss: Resistive loss in Ohm.
        :param control_mode: AcDcConverterControlMode enum.
        :param target_p: Target active power in MW.
        :param target_vdc: Target DC voltage in kV.
        :param node1: AC side 1 node index.
        :param bus1: AC side 1 bus ID.
        :param connectable_bus1: AC side 1 connectable bus ID.
        :param node2: AC side 2 node index.
        :param bus2: AC side 2 bus ID.
        :param connectable_bus2: AC side 2 connectable bus ID.
        :param voltage_regulator_on: AC voltage regulation flag.
        :param voltage_setpoint: AC voltage setpoint in kV.
        :param reactive_power_setpoint: AC reactive power setpoint in MVAr.
        :param pcc_terminal: PCC terminal reference.
        :param droop_curve: Optional droop curve.
        :param reactive_limits: Reactive power limits.
        :param p1: Solved AC active power side 1 in MW.
        :param q1: Solved AC reactive power side 1 in MVAr.
        :param p2: Solved AC active power side 2 in MW.
        :param q2: Solved AC reactive power side 2 in MVAr.
        :param dc_p1: Solved DC power pole 1 in MW.
        :param dc_i1: Solved DC current pole 1 in A.
        :param dc_p2: Solved DC power pole 2 in MW.
        :param dc_i2: Solved DC current pole 2 in A.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.dcNode1: str = dc_node1
        self.dcConnected1: bool = dc_connected1
        self.dcNode2: str = dc_node2
        self.dcConnected2: bool = dc_connected2
        self.idleLoss: float = idle_loss
        self.switchingLoss: float = switching_loss
        self.resistiveLoss: float = resistive_loss
        self.controlMode: AcDcConverterControlMode = control_mode
        self.targetP: float | None = target_p
        self.targetVdc: float | None = target_vdc
        self.node1: int | None = node1
        self.bus1: str = bus1
        self.connectableBus1: str = connectable_bus1
        self.node2: int | None = node2
        self.bus2: str = bus2
        self.connectableBus2: str = connectable_bus2
        self.voltageRegulatorOn: bool = voltage_regulator_on
        self.voltageSetpoint: float | None = voltage_setpoint
        self.reactivePowerSetpoint: float | None = reactive_power_setpoint
        self.pccTerminal: IidmTerminalRef | None = pcc_terminal
        self.droopCurve: IidmDroopCurve | None = droop_curve
        self.reactiveLimits: IidmReactiveLimits = (
            IidmReactiveLimits() if reactive_limits is None else reactive_limits
        )
        self.p1: float | None = p1
        self.q1: float | None = q1
        self.p2: float | None = p2
        self.q2: float | None = q2
        self.dcP1: float | None = dc_p1
        self.dcI1: float | None = dc_i1
        self.dcP2: float | None = dc_p2
        self.dcI2: float | None = dc_i2
