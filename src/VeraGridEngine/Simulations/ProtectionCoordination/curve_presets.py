# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tabulated starting points for protection time-current characteristics."""

import numpy as np

from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.enumerations import ProtectionCurvePreset


def protection_curve_preset(preset: ProtectionCurvePreset) -> TimeCurrentCurve:
    """Create an independently editable curve from a tabulated preset.

    The points reproduce the default current curves in OpenDSS-C's
    ``Executive/Executive.cpp``. They are not a claim that a particular
    manufacturer's fuse or relay follows the tabulation.

    :param preset: Curve to create.
    :return: New time-current curve, with current expressed as a pickup multiple.
    """
    if preset == ProtectionCurvePreset.Fast:
        currents: list[float] = [1.0, 2.5, 4.5, 8.0, 14.0]
        times: list[float] = [0.15, 0.07, 0.05, 0.045, 0.045]
    elif preset == ProtectionCurvePreset.Delayed:
        currents = [1.0, 2.5, 4.5, 8.0, 14.0]
        times = [6.0, 0.7, 0.2, 0.06, 0.02]
    elif preset == ProtectionCurvePreset.FuseT:
        currents = [2.0, 2.1, 3.0, 4.0, 6.0, 22.0, 50.0]
        times = [300.0, 100.0, 10.1, 4.0, 1.4, 0.1, 0.02]
    elif preset == ProtectionCurvePreset.FuseK:
        currents = [2.0, 2.2, 3.0, 4.0, 6.0, 30.0]
        times = [300.0, 20.0, 4.0, 1.3, 0.41, 0.02]
    elif preset in (ProtectionCurvePreset.ModerateInverse, ProtectionCurvePreset.VeryInverse,
                    ProtectionCurvePreset.ExtremelyInverse):
        currents = [1.1, 1.3, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 20.0, 50.0, 100.0]
        if preset == ProtectionCurvePreset.ModerateInverse:
            times = [27.1053, 9.9029, 6.439, 3.8032, 2.4322, 1.9458, 1.6883, 1.5255, 1.4117,
                     1.3267, 1.2604, 1.2068, 0.9481, 0.7468, 0.6478]
        elif preset == ProtectionCurvePreset.VeryInverse:
            times = [93.872, 28.9113, 16.179, 7.0277, 2.9423, 1.7983, 1.3081, 1.0513, 0.8995,
                     0.8023, 0.7361, 0.6891, 0.5401, 0.4988, 0.493]
        else:
            times = [134.4074, 40.9913, 22.6817, 9.5217, 3.6467, 2.0017, 1.2967, 0.9274, 0.7092,
                     0.5693, 0.4742, 0.4065, 0.1924, 0.133, 0.1245]
    elif preset == ProtectionCurvePreset.Definite:
        currents = [1.0, 1.001, 100.0]
        times = [300.0, 1.0, 1.0]
    else:
        raise ValueError('Unknown protection curve preset')
    return TimeCurrentCurve(np.asarray(currents, dtype=float), np.asarray(times, dtype=float))
