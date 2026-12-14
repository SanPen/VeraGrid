# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import pytest
import VeraGridEngine.Compilers.Gslv.activation as gslv_activation


@pytest.mark.skipif(
    not gslv_activation.GSLV_AVAILABLE,
    reason=gslv_activation.GSLV_UNAVAILABLE_REASON or "pygslv is not available or unlicensed",
)
def test_backend_startup() -> None:
    """Verify real pygslv activation against the local license at ~/.VeraGrid.

    :return: None.
    """
    assert gslv_activation.GSLV_AVAILABLE is True
    assert gslv_activation.pg is not None
    assert gslv_activation.pg.isLicensed() is True
    assert gslv_activation.GSLV_VERSION != ""
