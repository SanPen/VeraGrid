# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from enum import Enum, IntEnum




class DgsSubsetFieldKind(Enum):
    """Identify the serialized value type in a PFD subset row."""

    Int32 = "i"
    Float32 = "r"
    Float64 = "d"
    FixedText = "a"
    ObjectReference = "p"
    StringStorage = "s"
