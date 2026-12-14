# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Unit tests for the OpenIPSL PSS/E OEL over-excitation limiter template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_limiters.psse_oel import build_oel_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_psse_oel_equilibrium() -> None:
    """The OEL template initializes at equilibrium with zero residuals and derivatives."""
    block: Block = build_oel_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 4
    assert len(block.diff_vars) == 4
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(19.5)


@pytest.mark.parametrize(
    'ifd_val,expected_derivs',
    (
        (1.0, (0.0, 0.0, 0.0, 0.0)),
        (0.85, (0.0, -0.2, 0.0, 0.0)),
        (0.7, (0.0, 0.0, -0.4, 0.0)),
        (0.4, (0.0, 0.0, 0.0, -1.0)),
    ),
)
def test_psse_oel_branch_derivatives(ifd_val: float, expected_derivs: tuple[float, float, float, float]) -> None:
    """Each comparator branch drives its corresponding limited integrator with gain KMX."""
    block: Block = build_oel_template(VarFactory(), kmx=2.0).block
    values: dict[int, float] = initialized_values(block)
    states: np.ndarray = np.asarray([values[var.uid] for var in block.state_vars])
    derivs: np.ndarray
    voel: float
    derivs, voel = evaluate_controller(block, values, states, ifd_val)
    np.testing.assert_allclose(derivs, expected_derivs, atol=1e-12)
    assert voel == pytest.approx(19.5)


def test_psse_oel_anti_windup_bounds() -> None:
    """Limited integrators block outward motion at Vmin/Vmax and allow inward recovery."""
    block: Block = build_oel_template(VarFactory(), kmx=1.0, vmin=-0.05, vmax=0.0).block
    values: dict[int, float] = initialized_values(block)

    # At Vmin = -0.05, negative drive on integrator 1 is blocked while positive drive on integrator 0 recovers.
    at_lower: np.ndarray = np.array([-0.05, -0.05, 6.0, 7.5])
    derivs_low: np.ndarray
    voel_low: float
    derivs_low, voel_low = evaluate_controller(block, values, at_lower, 0.85)
    np.testing.assert_allclose(derivs_low, (0.0, 0.0, 0.0, 0.0), atol=1e-12)
    assert voel_low == pytest.approx(13.4)

    derivs_recover: np.ndarray
    voel_recover: float
    derivs_recover, voel_recover = evaluate_controller(block, values, at_lower, 1.0)
    np.testing.assert_allclose(derivs_recover, (100.0, 0.0, 0.0, 0.0), atol=1e-12)
    assert voel_recover == pytest.approx(13.4)
