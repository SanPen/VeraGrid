# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List


class IidmCalculatedBus:
    """
    IIDM calculated bus in a node-breaker topology.
    """

    __slots__ = (
        "nodes",
        "v",
        "angle",
    )

    def __init__(
        self,
        nodes: List[int] | None = None,
        v: float | None = None,
        angle: float | None = None,
    ) -> None:
        """
        Initialize a calculated bus.

        :param nodes: List of node indices belonging to this calculated bus.
        :param v: Voltage magnitude in kV.
        :param angle: Voltage angle in degrees.
        """
        self.nodes: List[int] = list() if nodes is None else nodes
        self.v: float | None = v
        self.angle: float | None = angle
