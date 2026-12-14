# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional and equilibrium tests for OpenIPSL PQ load."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.pq import build_pq_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
)


def test_pq_equilibrium_and_ports() -> None:
    """Default PQ load initializes at equilibrium with LoadDevice ports."""
    template = build_pq_template(VarFactory(), P_0=45e6, Q_0=15e6, S_b=100e6)
    block: Block = template.block
    values: dict[int, float] = initialized_values(block)

    assert template.tpe == DeviceType.LoadDevice
    assert VarPowerFlowReferenceType.Vm in block.external_mapping
    assert VarPowerFlowReferenceType.Va in block.external_mapping
    assert VarPowerFlowReferenceType.P in block.external_mapping
    assert VarPowerFlowReferenceType.Q in block.external_mapping

    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.45)
    assert values[block.out_vars[1].uid] == pytest.approx(0.15)


def test_pq_force_and_voltage_clamping() -> None:
    """forcePQ=True holds constant power; forcePQ=False scales quadratically outside [Vmin, Vmax]."""
    forced_block: Block = build_pq_template(VarFactory(), forcePQ=True, P_0=50e6, S_b=100e6).block
    forced_values: dict[int, float] = initialized_values(forced_block)
    assert evaluate_controller(forced_block, forced_values, np.zeros(0), 0.5)[1] == pytest.approx(0.5)
    assert evaluate_controller(forced_block, forced_values, np.zeros(0), 1.5)[1] == pytest.approx(0.5)

    clamped_block: Block = build_pq_template(
        VarFactory(), Vmax=1.2, Vmin=0.8, forcePQ=False, P_0=50e6, S_b=100e6
    ).block
    clamped_values: dict[int, float] = initialized_values(clamped_block)
    # Inside [Vmin, Vmax]: constant PQ.
    assert evaluate_controller(clamped_block, clamped_values, np.zeros(0), 1.05)[1] == pytest.approx(0.5)
    # Below Vmin: 0.5 * (0.4 / 0.8)^2 = 0.125.
    assert evaluate_controller(clamped_block, clamped_values, np.zeros(0), 0.4)[1] == pytest.approx(0.125)
    # Above Vmax: 0.5 * (1.5 / 1.2)^2 = 0.78125.
    assert evaluate_controller(clamped_block, clamped_values, np.zeros(0), 1.5)[1] == pytest.approx(0.78125)
