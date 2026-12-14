# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Time-current characteristics for overcurrent protection."""

import numpy as np
from numpy.typing import NDArray


class TimeCurrentCurve:
    """A curve of positive current multiples and operating times in seconds."""

    __slots__ = ("_currents", "_times")

    def __init__(self, currents: NDArray[np.float64] | None = None, times: NDArray[np.float64] | None = None) -> None:
        """Validate and retain independent copies of the ordered curve points.

        :param currents: Strictly increasing positive current multiples.
        :param times: Positive operating times in seconds.
        :return: None.
        """
        # Logarithmic interpolation requires positive, finite and distinct points.
        if currents is None and times is None:
            current_values: NDArray[np.float64] = np.empty(0, dtype=np.float64)
            time_values: NDArray[np.float64] = np.empty(0, dtype=np.float64)
        else:
            current_values = np.asarray(currents, dtype=np.float64)
            time_values = np.asarray(times, dtype=np.float64)
        if (current_values.ndim != 1 or time_values.ndim != 1
                or current_values.size != time_values.size):
            raise ValueError("Current and time points must be nonempty vectors of equal length")
        elif (not np.all(np.isfinite(current_values)) or not np.all(np.isfinite(time_values))
              or np.any(current_values <= 0.0) or np.any(time_values <= 0.0)
              or np.any(np.diff(current_values) <= 0.0)):
            raise ValueError("Curve points must be finite and positive, with increasing currents")
        else:
            self._currents: NDArray[np.float64] = current_values.copy()
            self._times: NDArray[np.float64] = time_values.copy()

    @property
    def points(self) -> NDArray[np.float64]:
        """Return independent current and time pairs.

        :return: Two-column array of curve points.
        """
        return np.column_stack((self._currents, self._times))

    def to_list(self) -> list[list[float]]:
        """Return current and time pairs for native project serialization.

        :return: Curve points.
        """
        return self.points.tolist()

    def parse(self, data: list[list[float]]) -> None:
        """Replace the curve with validated serialized current and time pairs.

        :param data: Curve points.
        :return: None.
        """
        if len(data) == 0:
            curve: TimeCurrentCurve = TimeCurrentCurve()
        else:
            points: NDArray[np.float64] = np.asarray(data, dtype=np.float64)
            if points.ndim != 2 or points.shape[1] != 2:
                raise ValueError("Curve points must have two columns")
            else:
                curve = TimeCurrentCurve(points[:, 0], points[:, 1])
        self._currents = curve._currents
        self._times = curve._times
