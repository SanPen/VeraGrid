# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for OpenIPSL VoltageMagnitude template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.protection_relays.voltage_magnitude import build_voltage_magnitude_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_voltage_magnitude_equilibrium_and_mapping() -> None:
    """VoltageMagnitude initializes at 1.0 pu and exposes Vr/Vi external mapping."""
    block: Block = build_voltage_magnitude_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)
    assert VarPowerFlowReferenceType.Vr in block.external_mapping
    assert VarPowerFlowReferenceType.Vi in block.external_mapping


@pytest.mark.parametrize("vr_val,vi_val,expected_v", ((0.6, 0.8, 1.0), (0.3, -0.4, 0.5), (0.0, 1.2, 1.2)))
def test_voltage_magnitude_phasor_evaluation(vr_val: float, vi_val: float, expected_v: float) -> None:
    """VoltageMagnitude computes sqrt(vr^2 + vi^2) for arbitrary phasors."""
    block: Block = build_voltage_magnitude_template(VarFactory()).block
    bindings: dict[int, float] = initialized_values(block)
    bindings[block.in_vars[0].uid] = vr_val
    bindings[block.in_vars[1].uid] = vi_val
    eq: BinOp = block.algebraic_eqs[0]
    assert isinstance(eq, BinOp) and isinstance(eq.left, Var)
    v_val: float = eq.right.eval_uid(bindings)
    assert v_val == pytest.approx(expected_v)
