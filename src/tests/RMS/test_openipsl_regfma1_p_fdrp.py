# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the REGFMA1 PFdrp template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.converters.regfma1_p_fdrp import build_regfma1_p_fdrp_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_p_fdrp_equilibrium() -> None:
    """Default template builds and satisfies equilibrium at initialization.

    :return: None.
    """
    f0: float = 50.0
    block: Block = build_regfma1_p_fdrp_template(VarFactory(), f0=f0).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 1
    assert len(block.diff_vars) == 1
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert values[block.out_vars[0].uid] == pytest.approx(2.0 * math.pi * f0, rel=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0, abs=1e-12)
    assert values[block.out_vars[2].uid] == pytest.approx(0.0, abs=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize('frequency', (0.1, 1.0, 5.0))
def test_p_fdrp_frequency_response(frequency: float) -> None:
    """Linearized transfer from Pfilt to delta_droop matches -mp * omega0 / s.

    :param frequency: Sinusoidal test frequency in hertz.
    :return: None.
    """
    f0: float = 60.0
    mp: float = 0.02
    omega0: float = 2.0 * math.pi * f0
    block: Block = build_regfma1_p_fdrp_template(VarFactory(), f0=f0, mp=mp).block
    values: dict[int, float] = initialized_values(block)

    # Point out_vars[0] to delta_droop temporarily for linearized_response helper.
    block.out_vars = [block.out_vars[2]]
    s: complex = 2j * np.pi * frequency
    expected: complex = -mp * omega0 / s
    assert linearized_response(block, values, 0.0, frequency) == pytest.approx(expected, rel=1e-6, abs=1e-8)


def test_p_fdrp_droop_gain() -> None:
    """Active power mismatch produces expected speed deviation and angle derivative.

    :return: None.
    """
    f0: float = 50.0
    mp: float = 0.01
    omega0: float = 2.0 * math.pi * f0
    block: Block = build_regfma1_p_fdrp_template(VarFactory(), f0=f0, mp=mp).block
    values: dict[int, float] = initialized_values(block)
    # Set Pref = 0.5, Pfilt = 0.3, Plim_in = 0.001.
    values[block.in_vars[1].uid] = 0.5
    values[block.in_vars[2].uid] = 0.001
    states: np.ndarray = np.asarray([values[v.uid] for v in block.state_vars])
    deriv, _ = evaluate_controller(block, values, states, 0.3)
    expected_omega_dev: float = mp * (0.5 - 0.3) + 0.001
    assert deriv[0] == pytest.approx(omega0 * expected_omega_dev, rel=1e-12, abs=1e-12)
