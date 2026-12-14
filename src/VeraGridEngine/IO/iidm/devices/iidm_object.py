# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


from typing import List
from VeraGridEngine.IO.iidm.devices.iidm_alias_property import IidmAlias, IidmProperty


class IidmObject:
    """
    Base identifiable object for IIDM XML serialization and deserialization.
    """

    __slots__ = (
        "id",
        "name",
        "fictitious",
        "aliases",
        "properties",
    )

    def __init__(self, id_: str = "", name: str = "", fictitious: bool = False) -> None:
        """
        Initialize an IIDM identifiable object.

        :param id_: Unique IIDM identifier.
        :param name: Human-readable name.
        :param fictitious: Whether the element is fictitious.
        """
        self.id: str = id_
        self.name: str = name
        self.fictitious: bool = fictitious
        self.aliases: List[IidmAlias] = list()
        self.properties: List[IidmProperty] = list()
