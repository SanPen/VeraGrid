# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List, Tuple


class IidmSubstationPosition:
    """
    IIDM substationPosition extension (latitude, longitude).
    """

    __slots__ = (
        "substation_id",
        "lat",
        "lon",
    )

    def __init__(self, substation_id: str = "", lat: float = 0.0, lon: float = 0.0) -> None:
        """
        Initialize a substation position extension.

        :param substation_id: Substation ID.
        :param lat: Latitude in degrees.
        :param lon: Longitude in degrees.
        """
        self.substation_id: str = substation_id
        self.lat: float = lat
        self.lon: float = lon


class IidmLinePosition:
    """
    IIDM linePosition extension (sequence of coordinates).
    """

    __slots__ = (
        "line_id",
        "coordinates",
    )

    def __init__(self, line_id: str = "", coordinates: List[Tuple[float, float]] | None = None) -> None:
        """
        Initialize a line position extension.

        :param line_id: Line ID.
        :param coordinates: List of (lat, lon) tuples.
        """
        self.line_id: str = line_id
        self.coordinates: List[Tuple[float, float]] = list() if coordinates is None else coordinates


class IidmRawExtension:
    """
    Generic container for additional IIDM extensions (short-circuit, fortescue, voltageRegulation, etc.).
    """

    __slots__ = (
        "identifiable_id",
        "extension_name",
        "attributes",
    )

    def __init__(
        self,
        identifiable_id: str = "",
        extension_name: str = "",
        attributes: List[Tuple[str, str]] | None = None,
    ) -> None:
        """
        Initialize a generic IIDM extension record.

        :param identifiable_id: Target identifiable ID.
        :param extension_name: XML tag name of the extension.
        :param attributes: List of (key, value) attribute pairs.
        """
        self.identifiable_id: str = identifiable_id
        self.extension_name: str = extension_name
        self.attributes: List[Tuple[str, str]] = list() if attributes is None else attributes
