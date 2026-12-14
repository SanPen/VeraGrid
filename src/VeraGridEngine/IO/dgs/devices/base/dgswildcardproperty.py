# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations



from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty


class DgsWildcardProperty(DgsProperty):
    """Keep the literal wildcard used in PowerFactory filters."""

    # shortcut: empty and absent filters share a DGS cell; upgrade when a native distinction is verified.
    __slots__ = ()

    def parse(self, raw: str | None) -> str | None:
        """Parse a filter, retaining the wildcard as a value.

        :param raw: DGS cell content.
        :return: Exact filter text, or None when the column is absent.
        """
        if raw is None:
            return None
        else:
            return raw
