# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


class IidmInternalConnection:
    """
    IIDM internal connection between two nodes in a node-breaker topology.
    """

    __slots__ = (
        "node1",
        "node2",
    )

    def __init__(self, node1: int, node2: int) -> None:
        """
        Initialize an internal connection.

        :param node1: First node index.
        :param node2: Second node index.
        """
        self.node1: int = node1
        self.node2: int = node2
