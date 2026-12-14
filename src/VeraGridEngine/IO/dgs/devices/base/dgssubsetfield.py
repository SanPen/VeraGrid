# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgssubsetfieldkind import DgsSubsetFieldKind






class DgsSubsetField:
    """One named value decoded from a PFD subset row."""

    __slots__ = ("name", "kind", "value")

    def __init__(self, name: str, kind: DgsSubsetFieldKind, value: int | float | str | bytes | None) -> None:
        """Store the field name, source type and decoded value.

        :param name: PowerFactory attribute name.
        :param kind: Serialized field type.
        :param value: Decoded value, reference ID, or opaque string storage.
        :return: None.
        """
        self.name: str = name
        self.kind: DgsSubsetFieldKind = kind
        self.value: int | float | str | bytes | None = value
