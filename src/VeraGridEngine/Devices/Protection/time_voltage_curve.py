# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Persistent voltage thresholds and operating times."""

import numpy as np
from numpy.typing import NDArray


class TimeVoltageCurve:
    """Ordered voltage thresholds in per unit with their operating times."""

    __slots__ = ('_voltages', '_times')

    def __init__(self) -> None:
        """Create an empty characteristic.

        :return: None.
        """
        self._voltages: NDArray[np.float64] = np.empty(0, dtype=np.float64)
        self._times: NDArray[np.float64] = np.empty(0, dtype=np.float64)

    def to_list(self) -> list[list[float]]:
        """Return voltage and time pairs for serialization.

        :return: Curve points.
        """
        return np.column_stack((self._voltages, self._times)).tolist()

    def parse(self, data: list[list[float]]) -> None:
        """Replace points after validating the complete characteristic.

        :param data: Pairs of per-unit voltage and operating time in seconds.
        :return: None.
        """
        if len(data) == 0:
            points: NDArray[np.float64] = np.empty((0, 2), dtype=np.float64)
        else:
            points = np.asarray(data, dtype=np.float64)
        if (points.ndim != 2 or points.shape[1] != 2 or not np.all(np.isfinite(points))
                or np.any(points < 0.0) or np.any(np.diff(points[:, 0]) <= 0.0)):
            raise ValueError('Voltage curve points must be finite and nonnegative with increasing voltages')
        else:
            self._voltages = points[:, 0].copy()
            self._times = points[:, 1].copy()
