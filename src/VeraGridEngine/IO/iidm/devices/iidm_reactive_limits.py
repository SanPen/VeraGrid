# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List


class IidmPoint:
    """
    Point in an IIDM reactive capability curve.
    """

    __slots__ = (
        "p",
        "minQ",
        "maxQ",
    )

    def __init__(self, p: float, min_q: float, max_q: float) -> None:
        """
        Initialize a reactive capability point.

        :param p: Active power in MW.
        :param min_q: Minimum reactive power in MVAr.
        :param max_q: Maximum reactive power in MVAr.
        """
        self.p: float = p
        self.minQ: float = min_q
        self.maxQ: float = max_q


class IidmReactiveLimits:
    """
    Reactive power limits for generators, batteries, and VSC stations.
    """

    __slots__ = (
        "is_curve",
        "minQ",
        "maxQ",
        "points",
    )

    def __init__(
        self,
        is_curve: bool = False,
        min_q: float = -9999.99,
        max_q: float = 9999.99,
        points: List[IidmPoint] | None = None,
    ) -> None:
        """
        Initialize reactive limits.

        :param is_curve: True if defined by a reactive capability curve.
        :param min_q: Minimum Q in MVAr (for minMaxReactiveLimits).
        :param max_q: Maximum Q in MVAr (for minMaxReactiveLimits).
        :param points: Curve points (for reactiveCapabilityCurve).
        """
        self.is_curve: bool = is_curve
        self.minQ: float = min_q
        self.maxQ: float = max_q
        self.points: List[IidmPoint] = list() if points is None else points
