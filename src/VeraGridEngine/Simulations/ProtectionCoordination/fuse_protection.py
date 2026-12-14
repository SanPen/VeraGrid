# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Fuse melting and total clearing characteristics."""

from VeraGridEngine.Devices.Protection.fuse import FuseDevice
from VeraGridEngine.Devices.Protection.time_current_curve import TimeCurrentCurve
from VeraGridEngine.Simulations.ProtectionCoordination.overcurrent import current_curve_operating_time


def validate_fuse_curves(melting: TimeCurrentCurve, clearing: TimeCurrentCurve) -> None:
    """Check that a total clearing curve covers and follows the melting curve.

    Both curves use log-log interpolation and constant extrapolation above the
    last point, so checking their combined breakpoints covers every interval.

    :param melting: Minimum melting characteristic.
    :param clearing: Total clearing characteristic, or empty for the melting curve.
    :return: None.
    """
    melting_points: list[list[float]] = melting.to_list()
    clearing_points: list[list[float]] = clearing.to_list()
    if not clearing_points:
        pass
    elif not melting_points:
        raise ValueError('A total clearing curve requires a melting curve')
    elif clearing_points[0][0] > melting_points[0][0]:
        raise ValueError('The total clearing curve must cover the melting curve pickup')
    else:
        currents: set[float] = set()
        for points in (melting_points, clearing_points):
            for point in points:
                if point[0] >= melting_points[0][0]:
                    currents.add(point[0])
                else:
                    pass
        for current in currents:
            melt_time: float | None = current_curve_operating_time(melting, current)
            clear_time: float | None = current_curve_operating_time(clearing, current)
            if melt_time is None or clear_time is None or clear_time < melt_time * (1.0 - 1e-12):
                raise ValueError('Total clearing time must not be shorter than melting time')
            else:
                pass


def fuse_total_clearing_time(fuse: FuseDevice, current: float, melting_time: float | None) -> float | None:
    """Return total fuse clearing time including any extra opening delay.

    :param fuse: Fuse settings with previously validated characteristics.
    :param current: Phase current in primary amperes.
    :param melting_time: Evaluated minimum melting time, or None below pickup.
    :return: Total clearing time, or None below pickup.
    """
    if melting_time is None:
        return None
    elif not fuse.clearing_curve.to_list():
        return melting_time + fuse.delay
    else:
        total: float | None = current_curve_operating_time(fuse.clearing_curve, current / fuse.rated_current)
        if total is None or total < melting_time * (1.0 - 1e-12):
            raise ValueError('Total clearing curve does not cover the melting operation')
        else:
            return max(total, melting_time) + fuse.delay
