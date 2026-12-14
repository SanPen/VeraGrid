# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_battery import IidmBattery
from VeraGridEngine.IO.iidm.devices.iidm_bus import IidmBus
from VeraGridEngine.IO.iidm.devices.iidm_busbar_section import IidmBusbarSection
from VeraGridEngine.IO.iidm.devices.iidm_calculated_bus import IidmCalculatedBus
from VeraGridEngine.IO.iidm.devices.iidm_dangling_line import IidmDanglingLine
from VeraGridEngine.IO.iidm.devices.iidm_enums import TopologyKind
from VeraGridEngine.IO.iidm.devices.iidm_fictitious_injection import IidmFictitiousInjection
from VeraGridEngine.IO.iidm.devices.iidm_generator import IidmGenerator
from VeraGridEngine.IO.iidm.devices.iidm_ground import IidmGround
from VeraGridEngine.IO.iidm.devices.iidm_internal_connection import IidmInternalConnection
from VeraGridEngine.IO.iidm.devices.iidm_lcc_converter_station import IidmLccConverterStation
from VeraGridEngine.IO.iidm.devices.iidm_line_commutated_converter import IidmLineCommutatedConverter
from VeraGridEngine.IO.iidm.devices.iidm_load import IidmLoad
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_shunt import IidmShunt
from VeraGridEngine.IO.iidm.devices.iidm_static_var_compensator import IidmStaticVarCompensator
from VeraGridEngine.IO.iidm.devices.iidm_switch import IidmSwitch
from VeraGridEngine.IO.iidm.devices.iidm_voltage_source_converter import IidmVoltageSourceConverter
from VeraGridEngine.IO.iidm.devices.iidm_vsc_converter_station import IidmVscConverterStation


class IidmVoltageLevel(IidmObject):
    """
    IIDM voltage level container.
    """

    __slots__ = (
        "substation_id",
        "nominalV",
        "topologyKind",
        "lowVoltageLimit",
        "highVoltageLimit",
        "buses",
        "calculated_buses",
        "busbar_sections",
        "switches",
        "internal_connections",
        "generators",
        "batteries",
        "loads",
        "shunts",
        "dangling_lines",
        "svcs",
        "vsc_converter_stations",
        "lcc_converter_stations",
        "grounds",
        "fictitious_injections",
        "voltage_source_converters",
        "line_commutated_converters",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        substation_id: str = "",
        nominal_v: float = 0.0,
        topology_kind: TopologyKind = TopologyKind.BUS_BREAKER,
        low_voltage_limit: float | None = None,
        high_voltage_limit: float | None = None,
    ) -> None:
        """
        Initialize an IIDM voltage level.

        :param id_: Voltage level ID.
        :param name: Voltage level name.
        :param fictitious: Fictitious flag.
        :param substation_id: Parent substation ID (empty if standalone).
        :param nominal_v: Nominal voltage in kV.
        :param topology_kind: BUS_BREAKER or NODE_BREAKER.
        :param low_voltage_limit: Optional low voltage limit in kV.
        :param high_voltage_limit: Optional high voltage limit in kV.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.substation_id: str = substation_id
        self.nominalV: float = nominal_v
        self.topologyKind: TopologyKind = topology_kind
        self.lowVoltageLimit: float | None = low_voltage_limit
        self.highVoltageLimit: float | None = high_voltage_limit
        self.buses: List[IidmBus] = list()
        self.calculated_buses: List[IidmCalculatedBus] = list()
        self.busbar_sections: List[IidmBusbarSection] = list()
        self.switches: List[IidmSwitch] = list()
        self.internal_connections: List[IidmInternalConnection] = list()
        self.generators: List[IidmGenerator] = list()
        self.batteries: List[IidmBattery] = list()
        self.loads: List[IidmLoad] = list()
        self.shunts: List[IidmShunt] = list()
        self.dangling_lines: List[IidmDanglingLine] = list()
        self.svcs: List[IidmStaticVarCompensator] = list()
        self.vsc_converter_stations: List[IidmVscConverterStation] = list()
        self.lcc_converter_stations: List[IidmLccConverterStation] = list()
        self.grounds: List[IidmGround] = list()
        self.fictitious_injections: List[IidmFictitiousInjection] = list()
        self.voltage_source_converters: List[IidmVoltageSourceConverter] = list()
        self.line_commutated_converters: List[IidmLineCommutatedConverter] = list()
