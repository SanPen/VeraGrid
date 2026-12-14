# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_enums import ConvertersMode
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmHvdcLine(IidmObject):
    """
    IIDM HVDC line connecting two converter stations.
    """

    __slots__ = (
        "r",
        "nominalV",
        "activePowerSetpoint",
        "maxP",
        "convertersMode",
        "converterStation1",
        "converterStation2",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        r: float = 0.0,
        nominal_v: float = 0.0,
        active_power_setpoint: float = 0.0,
        max_p: float = 0.0,
        converters_mode: ConvertersMode = ConvertersMode.SIDE_1_RECTIFIER_SIDE_2_INVERTER,
        converter_station1: str = "",
        converter_station2: str = "",
    ) -> None:
        """
        Initialize an IIDM HVDC line.

        :param id_: HVDC line ID.
        :param name: HVDC line name.
        :param fictitious: Fictitious flag.
        :param r: DC resistance in Ohm.
        :param nominal_v: Nominal DC voltage in kV.
        :param active_power_setpoint: Active power setpoint in MW.
        :param max_p: Maximum active power in MW.
        :param converters_mode: ConvertersMode enum.
        :param converter_station1: Converter station 1 ID.
        :param converter_station2: Converter station 2 ID.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.r: float = r
        self.nominalV: float = nominal_v
        self.activePowerSetpoint: float = active_power_setpoint
        self.maxP: float = max_p
        self.convertersMode: ConvertersMode = converters_mode
        self.converterStation1: str = converter_station1
        self.converterStation2: str = converter_station2
