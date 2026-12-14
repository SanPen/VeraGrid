# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
from __future__ import annotations

import numpy as np

from VeraGridEngine.Compilers.circuit_to_pgm import get_pgm_profile_column
from VeraGridEngine.Devices.Profiles import ProfileFloat


def test_pgm_profile_column_preserves_legacy_and_selects_requested_scenario() -> None:
    """Export the legacy vector unchanged and the requested scenario from a matrix.

    :return: None.
    """
    profile: ProfileFloat = ProfileFloat(default_value=0.0, arr=np.array([1.0, 2.0, 3.0], dtype=float))

    # Legacy profiles have no scenario axis and must remain byte-for-byte vector-like.
    assert np.array_equal(get_pgm_profile_column(profile=profile, scn_idx=0),
                          np.array([1.0, 2.0, 3.0], dtype=float))

    # The added scenario starts as an exact copy, then receives distinct values.
    profile.set_n_cols(n_cols=2)
    profile.set_at(time_index=0, scn_idx=1, value=10.0)
    profile.set_at(time_index=1, scn_idx=1, value=20.0)
    profile.set_at(time_index=2, scn_idx=1, value=30.0)

    assert np.array_equal(get_pgm_profile_column(profile=profile, scn_idx=0),
                          np.array([1.0, 2.0, 3.0], dtype=float))
    assert np.array_equal(get_pgm_profile_column(profile=profile, scn_idx=1),
                          np.array([10.0, 20.0, 30.0], dtype=float))
