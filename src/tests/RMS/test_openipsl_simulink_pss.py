# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for the OpenIPSL Simulink PSS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.simulink_pss import build_simulink_pss_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_simulink_pss_default_equilibrium() -> None:
    """Default template builds a square graph at exact equilibrium."""
    block: Block = build_simulink_pss_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 3
    assert len(block.diff_vars) == 3
    assert len(block.state_eqs) == 3
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize('frequency', (0.05, 0.5, 2.0))
def test_simulink_pss_frequency_response(frequency: float) -> None:
    """Linearized transfer matches Kp*s/(1+s*Tw) * ((1+s*T1)/(1+s*T2))^2."""
    kp: float = 12.0
    tw: float = 8.0
    t1: float = 0.25
    t2: float = 0.04
    block: Block = build_simulink_pss_template(
        VarFactory(),
        Kp=kp,
        Tw=tw,
        T1=t1,
        T2=t2,
        C=5.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.state_eqs], 0.0, atol=1e-12)
    s: complex = 2j * np.pi * frequency
    expected: complex = (kp * s / (1.0 + tw * s)) * (((1.0 + t1 * s) / (1.0 + t2 * s)) ** 2)
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_simulink_pss_zero_lead_lag_reduces_to_washout() -> None:
    """Zero lead-lag times eliminate lead-lag states and match pure washout."""
    kp: float = 5.0
    tw: float = 4.0
    block: Block = build_simulink_pss_template(
        VarFactory(),
        Kp=kp,
        Tw=tw,
        T1=0.0,
        T2=0.0,
        C=2.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    frequency: float = 0.3
    s: complex = 2j * np.pi * frequency
    expected: complex = kp * s / (1.0 + tw * s)
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=2e-6, abs=1e-8)


def test_simulink_pss_output_limit() -> None:
    """Output Upss clips symmetrically at +C and -C for large speed steps."""
    limit: float = 0.15
    block: Block = build_simulink_pss_template(
        VarFactory(),
        Kp=10.0,
        Tw=2.0,
        T1=0.0,
        T2=0.0,
        C=limit,
    ).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])
    assert evaluate_controller(block, values, states, 1.0)[1] == pytest.approx(limit)
    assert evaluate_controller(block, values, states, -1.0)[1] == pytest.approx(-limit)


def test_simulink_pss_invalid_parameters() -> None:
    """Nonpositive Tw, negative times/limits or improper zero-lag raise ValueError."""
    with pytest.raises(ValueError):
        build_simulink_pss_template(VarFactory(), Tw=0.0)
    with pytest.raises(ValueError):
        build_simulink_pss_template(VarFactory(), C=-0.1)
    with pytest.raises(ValueError):
        build_simulink_pss_template(VarFactory(), T1=0.1, T2=0.0)
