# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the Simulink-style excitation system without PSS."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.simulink_excitation_system_kp0 import (
    build_simulink_excitation_system_kp0_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_simulink_excitation_system_kp0_equilibrium() -> None:
    """The default excitation system without PSS initializes at exact equilibrium."""
    block: Block = build_simulink_excitation_system_kp0_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.in_vars) == 2
    assert len(block.state_vars) == len(block.state_eqs)
    assert len(block.diff_vars) == len(block.state_vars)
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize('frequency', (0.02, 0.2, 1.5))
def test_simulink_excitation_system_kp0_frequency_response(frequency: float) -> None:
    """Small-signal V-to-vfd response matches -G*(1+s*Ta)/((1+s*Tb)*(1+0.1*s))."""
    g: float = 60.0
    ta: float = 5.0
    tb: float = 15.0
    block: Block = build_simulink_excitation_system_kp0_template(
        VarFactory(), G=g, Ta=ta, Tb=tb
    ).block
    values: dict[int, float] = initialized_values(block)

    # Move V (index 1) to index 0 so linearized_response perturbs V.
    v_var = block.in_vars[1]
    block.in_vars[1] = block.in_vars[0]
    block.in_vars[0] = v_var
    eq_in: float = values[v_var.uid]

    s: complex = 2j * np.pi * frequency
    expected: complex = -g * (1.0 + ta * s) / ((1.0 + tb * s) * (1.0 + 0.1 * s))
    assert linearized_response(block, values, eq_in, frequency) == pytest.approx(expected, rel=1e-5, abs=1e-7)


def test_simulink_excitation_system_kp0_equal_tgr_times_and_lower_limit() -> None:
    """Equal Ta and Tb reduce TGR to an algebraic gain and vfd respects lower non-windup bound."""
    block: Block = build_simulink_excitation_system_kp0_template(
        VarFactory(), Ta=5.0, Tb=5.0, vfd0=0.0
    ).block
    values: dict[int, float] = initialized_values(block)
    # Only OELTimer and vfd remain as dynamic states when Ta == Tb.
    assert len(block.state_vars) == 2
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)

    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    vfd_idx: int = next(i for i, v in enumerate(block.state_vars) if v.name.startswith('vfd_'))
    # Raise V above V0 so raw vfd derivative is negative; non-windup clamps it to 0 at vfd == 0.
    values_high_v: dict[int, float] = dict(values)
    values_high_v[block.in_vars[1].uid] = 1.2
    deriv, out = evaluate_controller(block, values_high_v, states, 1.0)
    assert out == pytest.approx(0.0)
    assert deriv[vfd_idx] == pytest.approx(0.0)
