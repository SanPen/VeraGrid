# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Simulink TG TurbineTm template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.simulink_turbine_tm import build_simulink_turbine_tm_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_simulink_turbine_tm_equilibrium() -> None:
    """The turbine builds with defaults and starts at exact equilibrium."""
    block: Block = build_simulink_turbine_tm_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize('init_val', (0.5, 0.8))
@pytest.mark.parametrize('frequency', (0.05, 0.3, 2.0))
def test_simulink_turbine_tm_linearized_transfer(init_val: float, frequency: float) -> None:
    """Small-signal gate-to-torque transfer at nominal speed matches (1 - q0*s) / (1 + 0.5*q0*s)."""
    block: Block = build_simulink_turbine_tm_template(VarFactory(), init_Turbine_V1=init_val).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (1.0 - init_val * s) / (1.0 + 0.5 * init_val * s)
    assert linearized_response(block, values, init_val, frequency) == pytest.approx(expected, rel=1e-5, abs=1e-8)


def test_simulink_turbine_tm_nonlinear_step_and_speed_division() -> None:
    """Nonlinear mechanical torque equals (q * (q / z)^2) / Omega."""
    block: Block = build_simulink_turbine_tm_template(VarFactory(), init_Turbine_V1=0.5).block
    values: dict[int, float] = initialized_values(block)
    values[block.in_vars[1].uid] = 1.25
    deriv: np.ndarray
    tm: float
    deriv, tm = evaluate_controller(block, values, np.array([0.5]), 1.0)
    assert deriv[0] == pytest.approx(0.75)
    assert tm == pytest.approx(0.1)
