# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

from enum import Enum, IntEnum




class PowerFactoryVscType(IntEnum):
    """Identify the native PowerFactory PWM-converter topology.

    The numeric members are the declarative ``vsctype`` values exported by
    ``ElmVsc`` and ``ElmVscmono``.
    """

    TwoLevel = 0
    HalfBridgeMmc = 1
    FullBridgeMmc = 2
