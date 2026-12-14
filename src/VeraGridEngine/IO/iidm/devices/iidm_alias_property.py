# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


class IidmAlias:
    """
    IIDM identifiable alias.
    """

    __slots__ = (
        "value",
        "alias_type",
    )

    def __init__(self, value: str = "", alias_type: str = "") -> None:
        """
        Initialize an IIDM alias.

        :param value: Alias string.
        :param alias_type: Optional alias type.
        """
        self.value: str = value
        self.alias_type: str = alias_type


class IidmProperty:
    """
    IIDM identifiable key-value property.
    """

    __slots__ = (
        "name",
        "value",
    )

    def __init__(self, name: str = "", value: str = "") -> None:
        """
        Initialize an IIDM property.

        :param name: Property key.
        :param value: Property value.
        """
        self.name: str = name
        self.value: str = value
