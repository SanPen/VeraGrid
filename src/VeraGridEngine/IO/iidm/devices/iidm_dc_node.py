# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from VeraGridEngine.IO.iidm.devices.iidm_object import IidmObject


class IidmDcNode(IidmObject):
    """
    IIDM detailed DC node (IIDM >= 1.15).
    """

    __slots__ = (
        "nominalV",
        "v",
    )

    def __init__(
        self,
        id_: str = "",
        name: str = "",
        fictitious: bool = False,
        nominal_v: float = 0.0,
        v: float | None = None,
    ) -> None:
        """
        Initialize an IIDM DC node.

        :param id_: DC node ID.
        :param name: DC node name.
        :param fictitious: Fictitious flag.
        :param nominal_v: Nominal DC voltage in kV.
        :param v: Solved DC voltage in kV.
        """
        super().__init__(id_=id_, name=name, fictitious=fictitious)
        self.nominalV: float = nominal_v
        self.v: float | None = v
