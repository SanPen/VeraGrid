# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0


class IidmFictitiousInjection:
    """
    IIDM fictitious injection at a node-breaker node.
    """

    __slots__ = (
        "node",
        "fictitiousP0",
        "fictitiousQ0",
    )

    def __init__(self, node: int = -1, fictitious_p0: float = 0.0, fictitious_q0: float = 0.0) -> None:
        """
        Initialize a fictitious injection.

        :param node: Node index.
        :param fictitious_p0: Fictitious active power in MW.
        :param fictitious_q0: Fictitious reactive power in MVAr.
        """
        self.node: int = node
        self.fictitiousP0: float = fictitious_p0
        self.fictitiousQ0: float = fictitious_q0
