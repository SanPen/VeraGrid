# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from enum import Enum, IntEnum




class DgsShuntConnection(IntEnum):
    """Connection codes verified against native PowerFactory exports."""

    ThreePhaseDelta = 0
    ThreePhaseStar = 1
    ThreePhaseNeutralStar = 2
