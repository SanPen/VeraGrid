# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0

from enum import Enum, auto


class AutomaticRoutingPolicy(Enum):
    """
    Define which collision constraints an automatic route may relax.

    Block penetration and core geometric invariants remain hard constraints in
    every policy. Only intersections with other connections are relaxable.

    :return: None.
    """

    STRICT = auto()
    ALLOW_WIRE_CROSSINGS = auto()
    # A planned route may cross other wires at right angles, inside both
    # segments, but never overlap them or touch them, which reads as a joint.
    ALLOW_PROPER_CROSSINGS = auto()


class RoutingGridRounding(Enum):
    """
    Define how a coordinate is moved onto the diagram grid.

    Clearance lines round away from their obstacle so snapping never reduces
    the clearance; free coordinates round to the nearest grid line.

    :return: None.
    """

    NEAREST = auto()
    DOWN = auto()
    UP = auto()
