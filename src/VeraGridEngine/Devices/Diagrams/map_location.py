# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.  
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from typing import Any, Dict


class MapLocation:
    """
    GraphicLocation
    """

    __slots__ = (
        '_latitude',
        '_longitude',
        '_altitude',
        'draw_labels',
        'label_offset_x',
        'label_offset_y',
        'api_object',
    )

    def __init__(self,
                 latitude: float = 0.0,
                 longitude: float = 0.0,
                 altitude: float = 0.0,
                 api_object=None,
                 draw_labels: bool = True,
                 label_offset_x: float = 0.0,
                 label_offset_y: float = 0.0):
        """

        :param latitude:
        :param longitude:
        :param altitude:
        :param api_object:
        :param draw_labels:
        """

        self._latitude = latitude if latitude is not None else 0.0
        self._longitude = longitude if longitude is not None else 0.0
        self._altitude = altitude if altitude is not None else 0.0
        self.draw_labels = draw_labels
        self.label_offset_x: float = label_offset_x
        self.label_offset_y: float = label_offset_y
        self.api_object = api_object

    @property
    def latitude(self):
        """

        :return:
        """
        return self._latitude

    @latitude.setter
    def latitude(self, val: float):
        """

        :param val:
        :return:
        """
        self._latitude = val if val is not None else 0.0

    @property
    def longitude(self):
        """

        :return:
        """
        return self._longitude

    @longitude.setter
    def longitude(self, val: float):
        """

        :param val:
        :return:
        """
        self._longitude = val if val is not None else 0.0

    @property
    def altitude(self):
        """

        :return:
        """
        return self._altitude

    @altitude.setter
    def altitude(self, val: float):
        """

        :param val:
        :return:
        """
        self._altitude = val if val is not None else 0.0

    def get_properties_dict(self) -> Dict[str, float]:
        """
        get as a dictionary point
        :return:
        """
        return {'latitude': self.latitude,
                'longitude': self.longitude,
                'altitude': self.altitude,
                'draw_labels': self.draw_labels,
                'label_offset_x': self.label_offset_x,
                'label_offset_y': self.label_offset_y}

    def copy(self, api_object=None) -> "MapLocation":
        """
        Return a detached copy while preserving the API object as a pointer.
        """
        return MapLocation(latitude=self.latitude,
                           longitude=self.longitude,
                           altitude=self.altitude,
                           api_object=self.api_object if api_object is None else api_object,
                           draw_labels=self.draw_labels,
                           label_offset_x=self.label_offset_x,
                           label_offset_y=self.label_offset_y)

    def __deepcopy__(self, memo: Dict[int, Any]) -> "MapLocation":
        """
        Deep-copy the map location without deep-copying the pointed API object.
        """
        if id(self) in memo:
            return memo[id(self)]

        cpy = self.copy()
        memo[id(self)] = cpy
        return cpy
