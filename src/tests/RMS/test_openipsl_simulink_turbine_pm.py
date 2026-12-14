# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Simulink TG TurbinePm template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.simulink_turbine_pm import build_simulink_turbine_pm_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_simulink_turbine_pm_equilibrium() -> None:
    """The turbine builds with defaults and starts at exact equilibrium."""
    block: Block = build_simulink_turbine_pm_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)


@pytest.mark.parametrize('p0', (0.5, 0.8))
@pytest.mark.parametrize('frequency', (0.05, 0.3, 2.0))
def test_simulink_turbine_pm_linearized_transfer(p0: float, frequency: float) -> None:
    """Small-signal gate-to-power transfer matches (1 - p0*s) / (1 + 0.5*p0*s)."""
    block: Block = build_simulink_turbine_pm_template(VarFactory(), p0=p0).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = (1.0 - p0 * s) / (1.0 + 0.5 * p0 * s)
    assert linearized_response(block, values, p0, frequency) == pytest.approx(expected, rel=1e-5, abs=1e-8)


def test_simulink_turbine_pm_nonlinear_step() -> None:
    """Nonlinear head, flow derivative, and power match q^3 / z^2."""
    block: Block = build_simulink_turbine_pm_template(VarFactory(), p0=0.5).block
    values: dict[int, float] = initialized_values(block)
    deriv: np.ndarray
    pm: float
    deriv, pm = evaluate_controller(block, values, np.array([0.5]), 1.0)
    assert deriv[0] == pytest.approx(0.75)
    assert pm == pytest.approx(0.125)
