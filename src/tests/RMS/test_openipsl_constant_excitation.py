# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL ConstantExcitation template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.constant_excitation import (
    build_constant_excitation_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


def test_constant_excitation_equilibrium_and_feedthrough() -> None:
    """ConstantExcitation initializes cleanly and passes EFD0 straight to EFD."""
    block: Block = build_constant_excitation_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 1
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)

    # Changing EFD0 updates EFD identically; other BaseExciter inputs have no effect.
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = 0.85
    bindings[block.in_vars[5].uid] = 2.34
    for eq in block.algebraic_eqs:
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    assert bindings[block.out_vars[0].uid] == pytest.approx(2.34)
