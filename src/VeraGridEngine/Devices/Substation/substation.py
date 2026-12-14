# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Union, Tuple
import datetime
import numpy as np
from VeraGridEngine.Devices.Parents.physical_device import PhysicalDevice
from VeraGridEngine.Devices.Aggregation.area import Area
from VeraGridEngine.Devices.Aggregation.zone import Zone
from VeraGridEngine.Devices.Aggregation.bidding_zone import BiddingZone
from VeraGridEngine.Devices.Aggregation.country import Country
from VeraGridEngine.Devices.Aggregation.community import Community
from VeraGridEngine.Devices.Aggregation.region import Region
from VeraGridEngine.Devices.Aggregation.municipality import Municipality
from VeraGridEngine.Devices.Profiles import ProfileFloat
from VeraGridEngine.Devices.Parents.editable_device import get_at, GCProp
from VeraGridEngine.enumerations import BuildStatus, DeviceType, PrpCat


class Substation(PhysicalDevice):
    __slots__ = (
        '_area',
        '_zone',
        '_bidding_zone',
        '_country',
        '_community',
        '_region',
        '_municipality',
        'address',
        '_irradiation',
        '_irradiation_prof',
        '_temperature',
        '_temperature_prof',
        '_wind_speed',
        '_wind_speed_prof',
        '_terrain_roughness',
        'modelling_authority',
        '_latitude',
        '_longitude',
        'color',
    )

    LOCAL_PROPERTY_DECLARATIONS: Tuple[GCProp, ...] = (
        GCProp(
            prop_name='longitude',
            units='deg',
            tpe=float,
            definition='longitude.',
            profile_name='',
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name='latitude',
            units='deg',
            tpe=float,
            definition='latitude.',
            profile_name='',
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name='color',
            units='',
            tpe=str,
            definition='Color to paint the element in the map diagram',
            is_color=True,
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="area",
            units="",
            tpe=DeviceType.AreaDevice,
            definition="Substation area, alternatively this can be obtained from the zone",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="zone",
            units="",
            tpe=DeviceType.ZoneDevice,
            definition="Substation area",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="bidding_zone",
            units="",
            tpe=DeviceType.BiddingZoneDevice,
            definition="Substation market bidding zone",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="country",
            units="",
            tpe=DeviceType.CountryDevice,
            definition="Substation country, alternatively this can be obtained from the community",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="community",
            units="",
            tpe=DeviceType.CommunityDevice,
            definition="Substation community, alternatively this can be obtained from the region",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="region",
            units="",
            tpe=DeviceType.RegionDevice,
            definition="Substation region, alternatively this can be obtained from the municipality",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="municipality",
            units="",
            tpe=DeviceType.MunicipalityDevice,
            definition="Substation municipality",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="address",
            units="",
            tpe=str,
            definition="Substation address",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="irradiation",
            units="W/m^2",
            tpe=float,
            definition="Substation solar irradiation",
            profile_name="irradiation_prof",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="temperature",
            units="ºC",
            tpe=float,
            definition="Substation temperature",
            profile_name="temperature_prof",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="wind_speed",
            units="m/s",
            tpe=float,
            definition="Substation wind speed at 80m above the ground",
            profile_name="wind_speed_prof",
            cat=[PrpCat.TP],
        ),
        GCProp(
            prop_name="terrain_roughness",
            units="",
            tpe=float,
            definition="This value is ised for wind speed extrapolation.\n"
                                 "Typical values:\n"
                                 "Not rough (sand, snow, sea): 0~0.02\n"
                                 "Slightly rough (grass, cereal field): 0.02~0.2\n"
                                 "Rough (forest, small houses): 1.0~1.5\n"
                                 "Very rough (Large buildings):1.0~4.0",
        ),
    )

    def __init__(self,
                 name='Substation',
                 idtag: Union[str, None] = None,
                 code='',
                 latitude=0.0,
                 longitude=0.0,
                 area: Union[Area, None] = None,
                 zone: Union[Zone, None] = None,
                 bidding_zone: Union[BiddingZone, None] = None,
                 country: Union[Country, None] = None,
                 community: Union[Community, None] = None,
                 region: Union[Region, None] = None,
                 municipality: Union[Municipality, None] = None,
                 address: str = "",
                 irradiation: float = 0.0,
                 temperature: float = 0.0,
                 wind_speed: float = 0.0,
                 terrain_roughness: float = 0.20,
                 color: Union[str, None] = "#3d7d95",
                 build_status: BuildStatus = BuildStatus.Commissioned):
        """

        :param name:
        :param idtag:
        :param code:
        :param latitude:
        :param longitude:
        :param area: Area object
        :param zone: Zone object
        :param bidding_zone: BiddingZone object
        :param country: Country object
        :param community: Community object
        :param region: Region object
        :param municipality: Municipality object
        :param address: Substation address
        :param irradiation: Solar irradiation (W/m^2)
        :param temperature: Temperature (deg C)
        :param wind_speed: Wind speed (m/s)
        :param terrain_roughness: Terrain roughness
        :param color: hexadecimal color string (i.e. #AA00FF)
        :param build_status: Build status enum
        """
        PhysicalDevice.__init__(self,
                                name=name,
                                code=code,
                                idtag=idtag,
                                device_type=DeviceType.SubstationDevice,
                                build_status=build_status)

        self._area: Union[Area, None] = area
        self._zone: Union[Zone, None] = zone
        self._bidding_zone: Union[BiddingZone, None] = bidding_zone
        self._country: Union[Country, None] = country
        self._community: Union[Community, None] = community
        self._region: Union[Region, None] = region
        self._municipality: Union[Municipality, None] = municipality
        self.address: str = address

        self.irradiation: float = float(irradiation)
        self._irradiation_prof = ProfileFloat(default_value=self.irradiation)

        self.temperature: float = float(temperature)
        self._temperature_prof = ProfileFloat(default_value=self.temperature)

        self.wind_speed: float = float(wind_speed)
        self._wind_speed_prof = ProfileFloat(default_value=self.wind_speed)

        self.terrain_roughness: float = float(terrain_roughness)

        self.latitude = float(latitude)
        self.longitude = float(longitude)

        self.color = color if color is not None else self.rnd_color()

    @property
    def area(self) -> Union[Area, None]:
        """
        area getter
        :return: Union[Area, None]
        """
        return self._area

    @area.setter
    def area(self, val: Union[Area, None]):
        """
        area getter
        :param val: value
        """
        if isinstance(val, Union[Area, None]):
            self._area = val
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a area of type Union[Area, None]')

    @property
    def zone(self) -> Union[Zone, None]:
        """
        zone getter
        :return: Union[Zone, None]
        """
        return self._zone

    @zone.setter
    def zone(self, val: Union[Zone, None]):
        """
        zone getter
        :param val: value
        """
        if isinstance(val, Union[Zone, None]):
            self._zone = val

            if val is not None and self.auto_update_enabled:
                if val.area is not None and self.area is None:
                    self.area = val.area

        else:
            raise Exception(str(type(val)) + 'not supported to be set into a zone of type Union[Zone, None]')

    @property
    def bidding_zone(self) -> Union[BiddingZone, None]:
        """
        Get the substation bidding zone.

        :return: BiddingZone or None
        """
        return self._bidding_zone

    @bidding_zone.setter
    def bidding_zone(self, val: Union[BiddingZone, None]) -> None:
        """
        Set the substation bidding zone.

        :param val: BiddingZone or None
        :return: None
        """
        if val is None or isinstance(val, BiddingZone):
            self._bidding_zone = val
        else:
            raise TypeError(f"{type(val)} not supported to be set into bidding_zone")

    @property
    def country(self) -> Union[Country, None]:
        """
        country getter
        :return: Union[Country, None]
        """
        return self._country

    @country.setter
    def country(self, val: Union[Country, None]):
        """
        country getter
        :param val: value
        """
        if isinstance(val, Union[Country, None]):
            self._country = val
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a country of type Union[Country, None]')

    @property
    def community(self) -> Union[Community, None]:
        """
        community getter
        :return: Union[Community, None]
        """
        return self._community

    @community.setter
    def community(self, val: Union[Community, None]):
        """
        community getter
        :param val: value
        """
        if isinstance(val, Union[Community, None]):
            self._community = val

            if val is not None and self.auto_update_enabled:
                if val.country is not None and self.country is None:
                    self.country = val.country
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a community of type Union[Community, None]')

    @property
    def region(self) -> Union[Region, None]:
        """
        region getter
        :return: Union[Region, None]
        """
        return self._region

    @region.setter
    def region(self, val: Union[Region, None]):
        """
        region getter
        :param val: value
        """
        if isinstance(val, Union[Region, None]):
            self._region = val

            if val is not None and self.auto_update_enabled:
                if val.community is not None and self.community is None:
                    self.community = val.community

        else:
            raise Exception(str(type(val)) + 'not supported to be set into a region of type Union[Region, None]')

    @property
    def municipality(self) -> Union[Municipality, None]:
        """
        municipality getter
        :return: Union[Municipality, None]
        """
        return self._municipality

    @municipality.setter
    def municipality(self, val: Union[Municipality, None]):
        """
        municipality getter
        :param val: value
        """
        if isinstance(val, Union[Municipality, None]):
            self._municipality = val

            if val is not None and self.auto_update_enabled:
                if val.region is not None and self.region is None:
                    self.region = val.region

        else:
            raise Exception(
                str(type(val)) + 'not supported to be set into a municipality of type Union[Municipality, None]')

    @property
    def irradiation_prof(self) -> ProfileFloat:
        """
        Irradiation profile
        :return: Profile
        """
        return self._irradiation_prof

    @irradiation_prof.setter
    def irradiation_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._irradiation_prof = val
        elif isinstance(val, np.ndarray):
            self._irradiation_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a irradiation_prof')

    def get_irradiation_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :param scn_idx: Scenario index
        :return:
        """
        return get_at(self.irradiation, self.irradiation_prof, t, scn_idx)

    @property
    def temperature_prof(self) -> ProfileFloat:
        """
        Temperature profile
        :return: Profile
        """
        return self._temperature_prof

    @temperature_prof.setter
    def temperature_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._temperature_prof = val
        elif isinstance(val, np.ndarray):
            self._temperature_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a temperature_prof')

    def get_temperature_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.temperature, self.temperature_prof, t, scn_idx)

    @property
    def wind_speed_prof(self) -> ProfileFloat:
        """
        wind_speed_prof profile
        :return: Profile
        """
        return self._wind_speed_prof

    @wind_speed_prof.setter
    def wind_speed_prof(self, val: Union[ProfileFloat, np.ndarray]):
        if isinstance(val, ProfileFloat):
            self._wind_speed_prof = val
        elif isinstance(val, np.ndarray):
            self._wind_speed_prof.set(arr=val)
        else:
            raise Exception(str(type(val)) + 'not supported to be set into a wind_speed_prof')

    def get_wind_speed_at(self, t: int | None, scn_idx: int) -> float:
        """
        :param t:
        :return:
        """
        return get_at(self.wind_speed, self.wind_speed_prof, t, scn_idx)

    @property
    def commissioned_date(self) -> int:
        """

        :return:
        """
        return self._commissioned_date

    @commissioned_date.setter
    def commissioned_date(self, val: int | datetime.datetime):
        if isinstance(val, int):
            self._commissioned_date = val
        elif isinstance(val, datetime.datetime):
            self._commissioned_date = val.timestamp()

    def set_commissioned_year(self, year: int, month=1, day=1):
        """
        Helper function to set the commissioning date of the asset
        :param year: Year
        :param month: month number
        :param day: day number
        """
        self.commissioned_date = datetime.datetime(year=year, month=month, day=day).timestamp()

    def get_commissioned_date_as_date(self) -> datetime.datetime:
        """
        Get the commissioned date as datetime
        :return:
        """
        return datetime.datetime.fromtimestamp(self._commissioned_date)

    @property
    def decommissioned_date(self) -> int:
        """

        :return:
        """
        return self._decommissioned_date

    @decommissioned_date.setter
    def decommissioned_date(self, val: int | datetime.datetime):
        if isinstance(val, int):
            self._decommissioned_date = val
        elif isinstance(val, datetime.datetime):
            self._decommissioned_date = val.timestamp()

    def set_decommissioned_year(self, year: int, month=1, day=1):
        """
        Helper function to set the decommissioning date of the asset
        :param year: Year
        :param month: month number
        :param day: day number
        """
        self.decommissioned_date = datetime.datetime(year=year, month=month, day=day).timestamp()

    def get_decommissioned_date_as_date(self) -> datetime.datetime:
        """
        Get the commissioned date as datetime
        :return:
        """
        return datetime.datetime.fromtimestamp(self._decommissioned_date)

    # Scalar property accessors coerce assignments to the declared schema types.

    @property
    def longitude(self) -> float:
        """
        Get ``longitude``.

        :return: float
        """
        return self._longitude

    @longitude.setter
    def longitude(self, val: float) -> None:
        """
        Set ``longitude``.

        :param val: Value to assign.
        :return: None
        """
        self._longitude = float(val)

    @property
    def latitude(self) -> float:
        """
        Get ``latitude``.

        :return: float
        """
        return self._latitude

    @latitude.setter
    def latitude(self, val: float) -> None:
        """
        Set ``latitude``.

        :param val: Value to assign.
        :return: None
        """
        self._latitude = float(val)

    @property
    def irradiation(self) -> float:
        """
        Get ``irradiation``.

        :return: float
        """
        return self._irradiation

    @irradiation.setter
    def irradiation(self, val: float) -> None:
        """
        Set ``irradiation``.

        :param val: Value to assign.
        :return: None
        """
        self._irradiation = float(val)

    @property
    def temperature(self) -> float:
        """
        Get ``temperature``.

        :return: float
        """
        return self._temperature

    @temperature.setter
    def temperature(self, val: float) -> None:
        """
        Set ``temperature``.

        :param val: Value to assign.
        :return: None
        """
        self._temperature = float(val)

    @property
    def wind_speed(self) -> float:
        """
        Get ``wind_speed``.

        :return: float
        """
        return self._wind_speed

    @wind_speed.setter
    def wind_speed(self, val: float) -> None:
        """
        Set ``wind_speed``.

        :param val: Value to assign.
        :return: None
        """
        self._wind_speed = float(val)

    @property
    def terrain_roughness(self) -> float:
        """
        Get ``terrain_roughness``.

        :return: float
        """
        return self._terrain_roughness

    @terrain_roughness.setter
    def terrain_roughness(self, val: float) -> None:
        """
        Set ``terrain_roughness``.

        :param val: Value to assign.
        :return: None
        """
        self._terrain_roughness = float(val)
