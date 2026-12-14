# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_area import IidmArea
from VeraGridEngine.IO.iidm.devices.iidm_dc_ground import IidmDcGround
from VeraGridEngine.IO.iidm.devices.iidm_dc_line import IidmDcLine
from VeraGridEngine.IO.iidm.devices.iidm_dc_node import IidmDcNode
from VeraGridEngine.IO.iidm.devices.iidm_dc_switch import IidmDcSwitch
from VeraGridEngine.IO.iidm.devices.iidm_extensions import (
    IidmLinePosition,
    IidmRawExtension,
    IidmSubstationPosition,
)
from VeraGridEngine.IO.iidm.devices.iidm_hvdc_line import IidmHvdcLine
from VeraGridEngine.IO.iidm.devices.iidm_line import IidmLine
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_substation import IidmSubstation
from VeraGridEngine.IO.iidm.devices.iidm_terminal_ref import IidmTerminalRef
from VeraGridEngine.IO.iidm.devices.iidm_three_windings_transformer import IidmThreeWindingsTransformer
from VeraGridEngine.IO.iidm.devices.iidm_tie_line import IidmTieLine
from VeraGridEngine.IO.iidm.devices.iidm_two_windings_transformer import IidmTwoWindingsTransformer
from VeraGridEngine.IO.iidm.devices.iidm_voltage_angle_limit import IidmVoltageAngleLimit
from VeraGridEngine.IO.iidm.devices.iidm_voltage_level import IidmVoltageLevel


class IidmCircuit(IidmObject):
    """
    Root IIDM network container.
    """

    __slots__ = (
        "caseDate",
        "forecastDistance",
        "sourceFormat",
        "minimumValidationLevel",
        "iidm_version",
        "substations",
        "voltage_levels",
        "lines",
        "tie_lines",
        "two_windings_transformers",
        "three_windings_transformers",
        "hvdc_lines",
        "areas",
        "slack_terminals",
        "subnetworks",
        "dc_nodes",
        "dc_grounds",
        "dc_lines",
        "dc_switches",
        "voltage_angle_limits",
        "substation_positions",
        "line_positions",
        "raw_extensions",
    )

    def __init__(
        self,
        id_: str = "sim1",
        name: str = "",
        fictitious: bool = False,
        case_date: str = "2020-01-01T00:00:00.000+00:00",
        forecast_distance: int = 0,
        source_format: str = "VeraGrid",
        minimum_validation_level: str = "STEADY_STATE_HYPOTHESIS",
        iidm_version: str = "1_12",
    ) -> None:
        """
        Initialize an IIDM network circuit.

        :param id_: Network ID.
        :param name: Network name.
        :param fictitious: Fictitious flag.
        :param case_date: ISO-8601 case date string.
        :param forecast_distance: Forecast distance in minutes.
        :param source_format: Original source format name.
        :param minimum_validation_level: Validation level string.
        :param iidm_version: IIDM schema version string (e.g. '1_12').
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.caseDate: str = case_date
        self.forecastDistance: int = forecast_distance
        self.sourceFormat: str = source_format
        self.minimumValidationLevel: str = minimum_validation_level
        self.iidm_version: str = iidm_version
        self.substations: List[IidmSubstation] = list()
        self.voltage_levels: List[IidmVoltageLevel] = list()
        self.lines: List[IidmLine] = list()
        self.tie_lines: List[IidmTieLine] = list()
        self.two_windings_transformers: List[IidmTwoWindingsTransformer] = list()
        self.three_windings_transformers: List[IidmThreeWindingsTransformer] = list()
        self.hvdc_lines: List[IidmHvdcLine] = list()
        self.areas: List[IidmArea] = list()
        self.slack_terminals: List[IidmTerminalRef] = list()
        self.subnetworks: List["IidmCircuit"] = list()
        self.dc_nodes: List[IidmDcNode] = list()
        self.dc_grounds: List[IidmDcGround] = list()
        self.dc_lines: List[IidmDcLine] = list()
        self.dc_switches: List[IidmDcSwitch] = list()
        self.voltage_angle_limits: List[IidmVoltageAngleLimit] = list()
        self.substation_positions: List[IidmSubstationPosition] = list()
        self.line_positions: List[IidmLinePosition] = list()
        self.raw_extensions: List[IidmRawExtension] = list()
