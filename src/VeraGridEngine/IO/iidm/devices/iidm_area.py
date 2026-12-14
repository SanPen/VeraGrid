# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_enums import Side
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmAreaBoundary:
    """
    IIDM area boundary element.
    """

    __slots__ = (
        "boundary_type",
        "id",
        "side",
        "ac",
    )

    def __init__(
        self,
        boundary_type: str = "",
        id_: str = "",
        side: Side | None = None,
        ac: bool = True,
    ) -> None:
        """
        Initialize an IIDM area boundary.

        :param boundary_type: Boundary type string.
        :param id_: Referenced equipment or terminal ID.
        :param side: Optional side enum.
        :param ac: Whether the boundary is AC.
        """
        self.boundary_type: str = boundary_type
        self.id: str = id_
        self.side: Side | None = side
        self.ac: bool = ac


class IidmArea(IidmObject):
    """
    IIDM control area.
    """

    __slots__ = (
        "area_type",
        "interchange_target",
        "voltage_level_ids",
        "boundaries",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        area_type: str = "",
        interchange_target: float | None = None,
    ) -> None:
        """
        Initialize an IIDM area.

        :param id_: Area ID.
        :param name: Area name.
        :param fictitious: Fictitious flag.
        :param area_type: Area type (e.g. ControlArea).
        :param interchange_target: Net interchange target in MW.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.area_type: str = area_type
        self.interchange_target: float | None = interchange_target
        self.voltage_level_ids: List[str] = list()
        self.boundaries: List[IidmAreaBoundary] = list()
