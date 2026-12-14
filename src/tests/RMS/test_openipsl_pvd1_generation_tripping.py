# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the WECC PVD1 GenerationTripping template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.solar_pv_generation.pvd1_generation_tripping import (
    build_pvd1_generation_tripping_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_tripping(
    block: Block, values: dict[int, float], u_val: float, umin_val: float, umax_val: float
) -> tuple[float, float]:
    """Evaluate (TrpLow, TrpHigh) for given u, umin, umax."""
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = u_val
    bindings[block.state_vars[0].uid] = umin_val
    bindings[block.state_vars[1].uid] = umax_val
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
            bindings[eq.left.uid] = eq.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid], bindings[block.out_vars[1].uid]


def test_generation_tripping_equilibrium() -> None:
    """At u=1.0, both outputs are 1.0 and state/algebraic residuals are zero."""
    block: Block = build_pvd1_generation_tripping_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)
    assert values[block.out_vars[1].uid] == pytest.approx(1.0)


def test_generation_tripping_curves_and_recovery() -> None:
    """Verify full-trip thresholds and partial recovery hysteresis."""
    block: Block = build_pvd1_generation_tripping_template(
        VarFactory(), lv0=0.8, lv1=0.9, lv2=1.1, lv3=1.2, recov=0.5
    ).block
    values: dict[int, float] = initialized_values(block)

    # Below Lv0 -> TrpLow = 0; above Lv3 -> TrpHigh = 0.
    assert _eval_tripping(block, values, 0.75, 0.8, 1.1)[0] == pytest.approx(0.0)
    assert _eval_tripping(block, values, 1.25, 0.9, 1.2)[1] == pytest.approx(0.0)

    # Partial dip to umin=0.85 then recovery to u=1.0: TrpLow = (0.85 - 0.8 + 0.5*(0.9 - 0.85)) / 0.1 = 0.75.
    assert _eval_tripping(block, values, 1.0, 0.85, 1.1)[0] == pytest.approx(0.75)

    # Partial swell to umax=1.15 then recovery to u=1.0: TrpHigh = (1.2 - 1.15 + 0.5*(1.15 - 1.1)) / 0.1 = 0.75.
    assert _eval_tripping(block, values, 1.0, 0.9, 1.15)[1] == pytest.approx(0.75)
