# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the DIgSILENT ActivePowerController template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.digsilent_active_power_controller import (
    build_active_power_controller_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_active_power_controller_equilibrium() -> None:
    """The controller initializes at exact equilibrium with zero derivatives and residuals."""
    block: Block = build_active_power_controller_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.6)


@pytest.mark.parametrize("frequency", (0.1, 1.0, 10.0))
def test_active_power_controller_pi_transfer(frequency: float) -> None:
    """In normal operation (pred=1), yo/yi matches the PI transfer K + K/(s*T)."""
    k_val: float = 0.05
    t_val: float = 0.2
    block: Block = build_active_power_controller_template(
        VarFactory(), k=k_val, t=t_val, yo_min=0.0, yo_max=2.0, id0=0.5
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = k_val + k_val / (s * t_val)
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(
        expected, rel=1e-5, abs=1e-8
    )


def test_active_power_controller_limits_and_frt() -> None:
    """Output clips to [yo_min, yo_max], t=0 disables I, and pred<1 applies FRT limit."""
    block: Block = build_active_power_controller_template(
        VarFactory(), k=2.0, t=0.0, yo_min=0.1, yo_max=0.9, id0=0.5
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    # With t=0, x=0 so yo1 = hard_sat(k*yi, 0.1, 0.9).
    assert evaluate_controller(block, values, states, 1.0)[1] == pytest.approx(0.9)
    assert evaluate_controller(block, values, states, -1.0)[1] == pytest.approx(0.1)

    # With pred = 0.5 (< 1), yo2 = tracker * 0.5 = 0.5 * 0.5 = 0.25 < yo1 (= 0.9).
    values[block.in_vars[1].uid] = 0.5
    assert evaluate_controller(block, values, states, 1.0)[1] == pytest.approx(0.25)
