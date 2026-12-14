# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmTieLine(IidmObject):
    """
    IIDM tie line pairing two dangling lines.
    """

    __slots__ = (
        "danglingLineId1",
        "danglingLineId2",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        dangling_line_id1: str = "",
        dangling_line_id2: str = "",
    ) -> None:
        """
        Initialize an IIDM tie line.

        :param id_: Tie line ID.
        :param name: Tie line name.
        :param fictitious: Fictitious flag.
        :param dangling_line_id1: First dangling line ID.
        :param dangling_line_id2: Second dangling line ID.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.danglingLineId1: str = dangling_line_id1
        self.danglingLineId2: str = dangling_line_id2
