# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations
from typing import Dict, Union, Tuple, TYPE_CHECKING
from VeraGridEngine.Devices.Diagrams.base_diagram import BaseDiagram
from VeraGridEngine.Devices.Diagrams.graphic_location import GraphicLocation
from VeraGridEngine.Devices.Diagrams.map_location import MapLocation
from VeraGridEngine.enumerations import DiagramType, DeviceType
from VeraGridEngine.basic_structures import Logger
from VeraGridEngine.enumerations import Colormaps

if TYPE_CHECKING:
    from VeraGridEngine.Devices.types import ALL_DEV_TYPES


class MapDiagram(BaseDiagram):
    """
    MapDiagram
    """

    __slots__ = (
        'tile_source',
        'start_level',
        'longitude',
        'latitude',
        'show_substation_names',
        'map_layers',
        'automatic_device_scaling',
    )

    def __init__(self, idtag: Union[None, str] = None, name: str = '',
                 tile_source: str = '', start_level: int = 11,
                 longitude: float = -15.41, latitude: float = 40.11,
                 use_flow_based_width: bool = False,
                 min_branch_width: float = 1.0,
                 max_branch_width: float = 5,
                 min_bus_width: float = 1.0,
                 max_bus_width: float = 20,
                 arrow_size: float = 20,
                 palette: Colormaps = Colormaps.VeraGrid,
                 default_bus_voltage: float = 10) -> None:
        """
        MapDiagram
        :param idtag: uuid
        :param name: name of the diagram
        :param tile_source: tiles' source
        :param start_level: zoom level
        """
        BaseDiagram.__init__(self,
                             idtag=idtag,
                             name=name,
                             diagram_type=DiagramType.SubstationLineMap,
                             use_flow_based_width=use_flow_based_width,
                             min_branch_width=min_branch_width,
                             max_branch_width=max_branch_width,
                             min_bus_width=min_bus_width,
                             max_bus_width=max_bus_width,
                             arrow_size=arrow_size,
                             palette=palette,
                             default_bus_voltage=default_bus_voltage)

        self.tile_source: str = tile_source

        self.start_level: int = start_level

        self.longitude: float = longitude  # longitude

        self.latitude: float = latitude  # latitude
        self.show_substation_names: bool = False
        self.map_layers: int = 63
        self.automatic_device_scaling: bool = True

    def copy(self, obj_dict: Dict[str, Dict[str, ALL_DEV_TYPES]] | Dict[str | DeviceType, Dict[str, ALL_DEV_TYPES]] | None = None) -> "MapDiagram":
        """
        Copy the map diagram layout while treating API objects as pointers.
        """
        cpy: MapDiagram = super().copy(obj_dict=obj_dict)  # type: ignore
        cpy.tile_source = self.tile_source
        cpy.start_level = self.start_level
        cpy.longitude = self.longitude
        cpy.latitude = self.latitude
        cpy.show_substation_names = self.show_substation_names
        cpy.map_layers = self.map_layers
        cpy.automatic_device_scaling = self.automatic_device_scaling
        return cpy

    def get_data_dict(self) -> Dict[str, Union[str, int, float, Dict[str, Union[GraphicLocation, MapLocation]]]]:
        """
        get the properties dictionary to save
        :return: dictionary to serialize
        """
        data = super().get_data_dict()
        data['tile_source'] = self.tile_source
        data['start_level'] = self.start_level
        data['longitude'] = self.longitude
        data['latitude'] = self.latitude
        data['show_substation_names'] = self.show_substation_names
        data['map_layers'] = self.map_layers
        data['automatic_device_scaling'] = self.automatic_device_scaling
        return data

    def set_center(self) -> None:
        """
        Set the middle coordinates as diagram origin
        :return: Nothing
        """
        if len(self.data):
            self.longitude, self.latitude = self.get_middle_coordinates()

    def get_middle_coordinates(self) -> Tuple[float, float]:
        """
        Find the middle coordinates as diagram origin
        :return: Longitude and Latitude
        """
        lon = 0.0
        lat = 0.0
        count = 0
        for dev_tpe_str, points_group in self.data.items():
            for idtag, location in points_group.locations.items():
                if isinstance(location, MapLocation):
                    lon += location.longitude
                    lat += location.latitude
                    count += 1
                else:
                    pass

        if count > 0:
            lat /= count
            lon /= count

        return lon, lat

    def parse_data(self,
                   data: Dict[str, Dict[str, Dict[str, Union[int, float]]]],
                   obj_dict: Dict[str, Dict[str, ALL_DEV_TYPES]],
                   logger: Logger):
        """
        Parse file data ito this class
        :param data: json dictionary
        :param obj_dict: dictionary of circuit objects by type to fincd the api objects back from file loading
        :param logger: logger object
        """
        super().parse_data(data=data, obj_dict=obj_dict, logger=logger)

        self.tile_source = data.get('tile_source', '')
        self.start_level = data.get('start_level', 11)
        self.longitude = data.get('longitude', -15.41)
        self.latitude = data.get('latitude', 40.11)
        self.show_substation_names = data.get('show_substation_names', False)
        self.map_layers = data.get('map_layers', 63)
        self.automatic_device_scaling = data.get('automatic_device_scaling', True)
