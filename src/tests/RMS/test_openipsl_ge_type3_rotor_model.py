# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 two-mass rotor model."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_rotor_model import (
    build_ge_type3_rotor_model_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_rotor_model_default_equilibrium() -> None:
    """Default template builds and has zero state/algebraic residuals at equilibrium."""
    block: Block = build_ge_type3_rotor_model_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 4
    assert len(block.diff_vars) == 4
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)
    assert values[block.out_vars[1].uid] == pytest.approx(1.0)


def test_rotor_model_step_accelerations() -> None:
    """Verify shaft derivatives for a mechanical/electrical power imbalance."""
    block: Block = build_ge_type3_rotor_model_template(
        VarFactory(), H=2.0, Hg=0.5, wbase=377.0, Dtg=1.5, Ktg=20.0,
        wndtge_ang0=0.0, wndtge_spd0=1.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    # Set Pe = 0.4 while Pm = 0.8 (both speed deviations are 0, twist torque is 0).
    values[block.in_vars[1].uid] = 0.4
    derivs, omega_gen = evaluate_controller(block, values, states, 0.8)
    assert omega_gen == pytest.approx(1.0)
    # der(wt_x6) = 0.8 / (2 * 2.0) = 0.2; der(wt_x8) = -0.4 / (2 * 0.5) = -0.4.
    np.testing.assert_allclose(derivs, [0.2, 0.0, -0.4, 0.0], atol=1e-12)


@pytest.mark.parametrize('frequency', (0.1, 1.0, 5.0))
def test_rotor_model_linearized_transfer(frequency: float) -> None:
    """Verify linearized Pm -> omega_gen transfer against two-mass analytical formula."""
    h_val: float = 3.0
    hg_val: float = 0.8
    wbase_val: float = 2.0 * np.pi * 50.0
    dtg_val: float = 1.5
    ktg_val: float = 0.5
    spd0_val: float = 1.2
    block: Block = build_ge_type3_rotor_model_template(
        VarFactory(), H=h_val, Hg=hg_val, wbase=wbase_val,
        Dtg=dtg_val, Ktg=ktg_val, wndtge_spd0=spd0_val,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    # Two-mass transfer: G(s) = (Dtg*s + Ktg*wbase) / (spd0 * ((2*H*s + Dtg)*s + Ktg*wbase) * ((2*Hg*s + Dtg)*s + Ktg*wbase) / ... )
    # Explicitly: (2*H*s)*w_t = Pm/spd0 + (Dtg + Ktg*wbase/s)*(w_g - w_t), (2*Hg*s)*w_g = -(Dtg + Ktg*wbase/s)*(w_g - w_t).
    k_eff: complex = dtg_val + ktg_val * wbase_val / s
    denom: complex = spd0_val * (2.0 * h_val * s * 2.0 * hg_val * s + k_eff * (2.0 * h_val * s + 2.0 * hg_val * s))
    expected: complex = k_eff / denom
    actual: complex = linearized_response(block, values, 0.0, frequency)
    assert actual == pytest.approx(expected, rel=1e-5, abs=1e-8)
