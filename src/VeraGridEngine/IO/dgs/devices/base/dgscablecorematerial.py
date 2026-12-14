# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from enum import Enum, IntEnum




class DgsCableCoreMaterial(IntEnum):
    """Core material codes verified against the installed native tutorial."""

    Copper = 1
    Aluminium = 2
