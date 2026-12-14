# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_enums import Side


class IidmTerminalRef:
    """
    Reference to an equipment terminal in IIDM.
    """

    __slots__ = (
        "id",
        "side",
    )

    def __init__(self, id_: str = "", side: Side | None = None) -> None:
        """
        Initialize a terminal reference.

        :param id_: Referenced equipment ID.
        :param side: Optional terminal side.
        """
        self.id: str = id_
        self.side: Side | None = side
