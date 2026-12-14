# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Union, Tuple
import numpy as np
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.Devices.Parents.editable_device import EditableDevice, DeviceType, GCProp, get_at, PrpCat
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.Devices.Aggregation.bidding_zone import BiddingZone
from VeraGridEngine.enumerations import AncillaryServiceDirection


class AncillaryService(EditableDevice):
    """
    Ancillary service (reserve product) co-optimized in OPF.
    """

    __slots__ = (
        'direction',
        '_response_time_min',
        '_duration_hours',
        '_requirement',
        '_requirement_prof',
        '_shortage_cost',
        '_area',
        '_bidding_zone',
        'color',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='direction',
            units='',
            tpe=AncillaryServiceDirection,
            definition='Reserve direction (Up, Down, or Symmetric)',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='response_time_min',
            units='min',
            tpe=float,
            definition='Required response window in minutes for ramp-limited reserve',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='duration_hours',
            units='h',
            tpe=float,
            definition='Sustained delivery duration in hours for storage SoC headroom',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='requirement',
            units='MW',
            tpe=float,
            definition='System or zonal reserve requirement in MW',
            profile_name='requirement_prof',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='shortage_cost',
            units='Currency/MWh',
            tpe=float,
            definition='Penalty cost for reserve shortfall (scarcity price)',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='area',
            units='',
            tpe=DeviceType.AreaDevice,
            definition='Optional Area scope (None means no Area filter)',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='bidding_zone',
            units='',
            tpe=DeviceType.BiddingZoneDevice,
            definition='Optional BiddingZone scope (None means no BiddingZone filter)',
            cat=[PrpCat.OPF],
        ),
        GCProp(
            prop_name='color',
            units='',
            tpe=str,
            definition='Color to paint',
            is_color=True,
        ),
    )

    def __init__(self,
                 name: str = 'Ancillary service',
                 code: str = '',
                 idtag: Union[str, None] = None,
                 direction: AncillaryServiceDirection = AncillaryServiceDirection.Up,
                 response_time_min: float = 15.0,
                 duration_hours: float = 1.0,
                 requirement: float = 0.0,
                 shortage_cost: float = 10000.0,
                 area: Union[Area, None] = None,
                 bidding_zone: Union[BiddingZone, None] = None,
                 color: Union[str, None] = None) -> None:
        """
        Initialize an AncillaryService device.

        :param name: Name of the ancillary service
        :param code: Secondary identifier
        :param idtag: UUID code
        :param direction: Reserve direction (Up, Down, Symmetric)
        :param response_time_min: Response window in minutes
        :param duration_hours: Sustained delivery duration in hours
        :param requirement: Reserve requirement in MW
        :param shortage_cost: Penalty cost for reserve shortage (Currency/MWh)
        :param area: Optional Area spatial scope
        :param bidding_zone: Optional BiddingZone spatial scope
        :param color: Hexadecimal color string
        """
        EditableDevice.__init__(self,
                                name=name,
                                code=code,
                                idtag=idtag,
                                device_type=DeviceType.AncillaryServiceDevice)

        self.direction: AncillaryServiceDirection = direction
        self._response_time_min: float = float(response_time_min)
        self._duration_hours: float = float(duration_hours)
        self._requirement: float = float(requirement)
        self._requirement_prof: ProfileFloat = ProfileFloat(default_value=self._requirement)
        self._shortage_cost: float = float(shortage_cost)
        self._area: Union[Area, None] = area
        self._bidding_zone: Union[BiddingZone, None] = bidding_zone

        if color is not None:
            self.color: str = color
        else:
            self.color: str = self.rnd_color()

    @property
    def response_time_min(self) -> float:
        """
        Get response window in minutes.

        :return: float
        """
        return self._response_time_min

    @response_time_min.setter
    def response_time_min(self, val: float) -> None:
        """
        Set response window in minutes.

        :param val: Value to assign
        :return: None
        """
        self._response_time_min = float(val)

    @property
    def duration_hours(self) -> float:
        """
        Get sustained delivery duration in hours.

        :return: float
        """
        return self._duration_hours

    @duration_hours.setter
    def duration_hours(self, val: float) -> None:
        """
        Set sustained delivery duration in hours.

        :param val: Value to assign
        :return: None
        """
        self._duration_hours = float(val)

    @property
    def requirement(self) -> float:
        """
        Get reserve requirement in MW.

        :return: float
        """
        return self._requirement

    @requirement.setter
    def requirement(self, val: float) -> None:
        """
        Set reserve requirement in MW.

        :param val: Value to assign
        :return: None
        """
        self._requirement = float(val)

    @property
    def requirement_prof(self) -> ProfileFloat:
        """
        Get reserve requirement profile.

        :return: ProfileFloat
        """
        return self._requirement_prof

    @requirement_prof.setter
    def requirement_prof(self, val: Union[ProfileFloat, np.ndarray]) -> None:
        """
        Set reserve requirement profile.

        :param val: ProfileFloat or ndarray
        :return: None
        """
        if isinstance(val, ProfileFloat):
            self._requirement_prof = val
        elif isinstance(val, np.ndarray):
            self._requirement_prof.set(arr=val)
        else:
            raise TypeError(f"{type(val)} not supported for requirement_prof")

    def get_requirement_at(self, t: Union[int, None], scn_idx: int) -> float:
        """
        Get reserve requirement at time step ``t`` and scenario ``scn_idx``.

        :param t: Time step index or None for snapshot
        :param scn_idx: Stochastic scenario index
        :return: float
        """
        return float(get_at(self.requirement, self.requirement_prof, t, scn_idx))

    @property
    def shortage_cost(self) -> float:
        """
        Get reserve shortage penalty cost.

        :return: float
        """
        return self._shortage_cost

    @shortage_cost.setter
    def shortage_cost(self, val: float) -> None:
        """
        Set reserve shortage penalty cost.

        :param val: Value to assign
        :return: None
        """
        self._shortage_cost = float(val)

    @property
    def area(self) -> Union[Area, None]:
        """
        Get optional Area scope.

        :return: Area or None
        """
        return self._area

    @area.setter
    def area(self, val: Union[Area, None]) -> None:
        """
        Set optional Area scope.

        :param val: Area or None
        :return: None
        """
        if val is None or isinstance(val, Area):
            self._area = val
        else:
            raise TypeError(f"{type(val)} not supported for area")

    @property
    def bidding_zone(self) -> Union[BiddingZone, None]:
        """
        Get optional BiddingZone scope.

        :return: BiddingZone or None
        """
        return self._bidding_zone

    @bidding_zone.setter
    def bidding_zone(self, val: Union[BiddingZone, None]) -> None:
        """
        Set optional BiddingZone scope.

        :param val: BiddingZone or None
        :return: None
        """
        if val is None or isinstance(val, BiddingZone):
            self._bidding_zone = val
        else:
            raise TypeError(f"{type(val)} not supported for bidding_zone")
