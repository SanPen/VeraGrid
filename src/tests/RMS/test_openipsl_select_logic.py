# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL SelectLogic template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.select_logic import (
    build_select_logic_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


def test_select_logic_equilibrium() -> None:
    """Default template initializes with zero algebraic residual."""
    block: Block = build_select_logic_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.in_vars) == 6
    assert len(block.out_vars) == 1
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


@pytest.mark.parametrize(
    "voel,vuel,expected",
    (
        (0.0, 0.0, 1.1),
        (-0.5, -0.2, 1.1),
        (0.0, 0.3, 2.2),
        (-0.5, 0.3, 2.2),
        (0.4, 0.0, 3.3),
        (0.4, 0.5, 3.3),
    ),
)
def test_select_logic_priority(voel: float, vuel: float, expected: float) -> None:
    """Selects V3 when VOEL > 0, else V2 when VUEL > 0, else V1."""
    block: Block = build_select_logic_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = 1.1
    bindings[block.in_vars[1].uid] = 2.2
    bindings[block.in_vars[2].uid] = 3.3
    bindings[block.in_vars[3].uid] = voel
    bindings[block.in_vars[4].uid] = vuel
    bindings[block.in_vars[5].uid] = 9.9
    for eq in block.algebraic_eqs:
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    assert bindings[block.out_vars[0].uid] == pytest.approx(expected)
