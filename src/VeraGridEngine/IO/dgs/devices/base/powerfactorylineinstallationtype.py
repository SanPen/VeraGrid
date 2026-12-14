# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from enum import Enum, IntEnum




class PowerFactoryLineInstallationType(Enum):
    """Classify the physical installation declared by a DGS line type.

    PowerFactory has used both the legacy ``aohl_`` text field and the newer
    ``cohl_`` integer field for the same cable-versus-overhead distinction.
    ``Unknown`` and ``Conflict`` preserve source uncertainty instead of
    replacing it with a parser default.
    """

    Unknown = 'unknown'
    Cable = 'cable'
    Overhead = 'overhead'
    Conflict = 'conflict'
