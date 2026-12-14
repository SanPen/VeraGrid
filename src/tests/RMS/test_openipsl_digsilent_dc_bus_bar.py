# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the DIgSILENT DCBusBar template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_dc_bus_bar import (
    build_dc_bus_bar_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


def test_dc_bus_bar_equilibrium_and_validation() -> None:
    """DCBusBar initializes at equilibrium and rejects nonpositive capacitance."""
    block: Block = build_dc_bus_bar_template(VarFactory(), c=1.5e-3).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([float(eq.eval_uid(values)) for eq in block.state_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)

    with pytest.raises(ValueError):
        build_dc_bus_bar_template(VarFactory(), c=0.0)


def test_dc_bus_bar_capacitor_derivative() -> None:
    """Verify dUdc/dt = (I_pv - P_conv / Udc) / C at a nonzero operating point."""
    cap: float = 2.0e-3
    block: Block = build_dc_bus_bar_template(VarFactory(), c=cap).block
    values: dict[int, float] = initialized_values(block)

    # Set operating point: Udc = 700 V, I_pv = 100 A, P_conv = 63000 W -> dUdc/dt = (100 - 90) / 0.002 = 5000 V/s.
    values[block.in_vars[0].uid] = 63000.0
    values[block.in_vars[1].uid] = 100.0
    values[block.state_vars[0].uid] = 700.0
    deriv: float = float(block.state_eqs[0].eval_uid(values))
    assert deriv == pytest.approx((100.0 - 63000.0 / 700.0) / cap)
