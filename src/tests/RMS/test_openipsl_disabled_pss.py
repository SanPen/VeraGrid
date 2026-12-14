# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL DisabledPSS native RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.power_system_stabilizers.disabled_pss import build_disabled_pss_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values, linearized_response


def test_disabled_pss_equilibrium() -> None:
    """The DisabledPSS template builds cleanly and starts at exact equilibrium.

    :return: None.
    """
    # Build the template with default arguments and inspect the initialized DAE block.
    block: Block = build_disabled_pss_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)

    # DisabledPSS is purely algebraic with two BasePSS inputs and one zero output.
    assert len(block.state_vars) == 0
    assert len(block.diff_vars) == 0
    assert len(block.in_vars) == 2
    assert len(block.out_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)

    # Verify all algebraic residuals vanish at the initialized operating point.
    np.testing.assert_allclose([equation.eval_uid(values) for equation in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize('signal_value', (-5.0, 0.0, 1.5, 10.0))
def test_disabled_pss_constant_zero_output(signal_value: float) -> None:
    """The output remains identically zero regardless of input perturbations.

    :param signal_value: Test value applied to both PSS input ports.
    :return: None.
    """
    # Initialize the block and create an empty continuous state vector.
    block: Block = build_disabled_pss_template(VarFactory(), name='pss_test').block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[variable.uid] for variable in block.state_vars])

    # Perturb the second input directly and sweep the first input via evaluate_controller.
    values[block.in_vars[1].uid] = signal_value
    derivative: np.ndarray
    output: float
    derivative, output = evaluate_controller(block, values, states, signal_value)
    assert derivative.size == 0
    assert output == pytest.approx(0.0, abs=1e-12)

    # Confirm the small-signal frequency response from input to output is zero.
    assert linearized_response(block, values, signal_value, 1.0) == pytest.approx(0.0 + 0.0j, abs=1e-12)
