# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from enum import Enum, IntEnum




class PowerFactoryGeneratorTechnology(IntEnum):
    """Native ElmGenstat technology selector, in PowerFactory's declared order."""

    ThreePhase = 0
    ThreePhaseEarth = 1
    SinglePhaseEarth = 2
    SinglePhaseNeutral = 3
    SinglePhasePhase = 4
