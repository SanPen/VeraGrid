# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from VeraGridEngine.IO.dgs.devices.base.dgsproperty import DgsProperty

from typing import Any, Dict, List, Tuple


from VeraGridEngine.IO.dgs.devices.base.dgselement import DGSElement



class DgsOption(DGSElement):
    """Base for PowerFactory equipment display and entry options."""

    __slots__ = ()
    properties_list: List[DgsProperty] = list()
    pfd_field_kinds: List[Tuple[str, int]]
    raw_pfd_payload: bytes | None
