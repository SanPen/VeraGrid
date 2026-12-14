# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Union
from VeraGridEngine.Devices.Parents.editable_device import DeviceType
from VeraGridEngine.Devices.Aggregation.area import GenericAreaGroup


class BiddingZone(GenericAreaGroup):
    """
    Electricity market bidding zone device.
    """
    __slots__ = ()

    def __init__(self,
                 name: str = 'BiddingZone',
                 idtag: Union[str, None] = None,
                 code: str = '',
                 latitude: float = 0.0,
                 longitude: float = 0.0) -> None:
        """
        Initialize a BiddingZone device.

        :param name: Name of the bidding zone
        :param idtag: UUID code
        :param code: Secondary identifier
        :param latitude: Latitude (deg)
        :param longitude: Longitude (deg)
        """
        GenericAreaGroup.__init__(self,
                                  name=name,
                                  idtag=idtag,
                                  code=code,
                                  device_type=DeviceType.BiddingZoneDevice,
                                  latitude=latitude,
                                  longitude=longitude)
