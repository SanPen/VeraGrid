# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from typing import List


class IidmDroopCurveSegment:
    """
    Segment of an IIDM AC/DC converter droop curve.
    """

    __slots__ = (
        "minV",
        "maxV",
        "k",
    )

    def __init__(self, min_v: float = 0.0, max_v: float = 0.0, k: float = 0.0) -> None:
        """
        Initialize a droop curve segment.

        :param min_v: Minimum DC voltage in kV.
        :param max_v: Maximum DC voltage in kV.
        :param k: Droop gain in MW/kV.
        """
        self.minV: float = min_v
        self.maxV: float = max_v
        self.k: float = k


class IidmDroopCurve:
    """
    Piecewise-linear droop curve for AC/DC converters.
    """

    __slots__ = (
        "segments",
    )

    def __init__(self, segments: List[IidmDroopCurveSegment] | None = None) -> None:
        """
        Initialize a droop curve.

        :param segments: List of droop curve segments.
        """
        self.segments: List[IidmDroopCurveSegment] = list() if segments is None else segments
