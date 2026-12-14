# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium checks for OpenIPSL ConstantPower."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.governors.constant_power import build_constant_power_template
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import evaluate_controller, initialized_values


def test_constant_power_equilibrium_and_feedthrough() -> None:
    """ConstantPower initializes at equilibrium and feeds PMECH0 to PMECH regardless of SPEED."""
    block: Block = build_constant_power_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.5)

    # Change PMECH0 (in_vars[1]) and perturb SPEED (in_vars[0]); PMECH must equal PMECH0.
    values[block.in_vars[1].uid] = 0.73
    deriv, pmech = evaluate_controller(block, values, np.zeros(0), 0.12)
    assert deriv.size == 0
    assert pmech == pytest.approx(0.73)
