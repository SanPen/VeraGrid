# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations



from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty


class DgsExactOptionalProperty(DgsProperty):
    """Preserve absent fields separately from present empty text."""

    __slots__ = ()

    def parse(self, raw: str | None) -> str | int | bool | float | None:
        """Parse an optional field while retaining the source text exactly.

        :param raw: DGS cell content.
        :return: Parsed value or None when absent.
        """
        if raw is None or raw == "*":
            return None
        elif self.py_type is str:
            return raw
        else:
            return super().parse(raw)

    def format(self, value: str | int | bool | float | None) -> str:
        """Write a missing value using the DGS placeholder.

        :param value: Field value.
        :return: Serialized cell.
        """
        if value is None:
            return "*"
        else:
            return super().format(value)
