# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject
from VeraGridEngine.IO.iidm.devices.iidm_overload_management_system import IidmOverloadManagementSystem
from VeraGridEngine.IO.iidm.devices.iidm_three_windings_transformer import IidmThreeWindingsTransformer
from VeraGridEngine.IO.iidm.devices.iidm_two_windings_transformer import IidmTwoWindingsTransformer
from VeraGridEngine.IO.iidm.devices.iidm_voltage_level import IidmVoltageLevel


class IidmSubstation(IidmObject):
    """
    IIDM substation container.
    """

    __slots__ = (
        "country",
        "tso",
        "geographicalTags",
        "voltage_levels",
        "two_windings_transformers",
        "three_windings_transformers",
        "overload_management_systems",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        country: str = "",
        tso: str = "",
        geographical_tags: str = "",
    ) -> None:
        """
        Initialize an IIDM substation.

        :param id_: Substation ID.
        :param name: Substation name.
        :param fictitious: Fictitious flag.
        :param country: ISO country code.
        :param tso: Transmission System Operator code.
        :param geographical_tags: Comma-separated geographical tags.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.country: str = country
        self.tso: str = tso
        self.geographicalTags: str = geographical_tags
        self.voltage_levels: List[IidmVoltageLevel] = list()
        self.two_windings_transformers: List[IidmTwoWindingsTransformer] = list()
        self.three_windings_transformers: List[IidmThreeWindingsTransformer] = list()
        self.overload_management_systems: List[IidmOverloadManagementSystem] = list()
