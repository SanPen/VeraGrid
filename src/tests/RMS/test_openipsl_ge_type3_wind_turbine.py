# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for composite GE Type 3 wind turbine (GE_WT) template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_wind_turbine import (
    build_ge_type3_wind_turbine_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_openipsl_ge_type3_generator import _solve_generator_init


@pytest.mark.parametrize(
    'vm,va,pg,qg',
    (
        (1.03, 0.00735136412, 1.62, -0.370492231185345),
        (1.0, 0.0, 1.62, 0.0),
        (1.02, -0.1, 1.62, 0.25),
    ),
)
def test_ge_wt_power_flow_equilibrium(
        vm: float,
        va: float,
        pg: float,
        qg: float,
) -> None:
    """Composite GE_WT initializes at exact equilibrium from power flow."""
    template = build_ge_type3_wind_turbine_template(VarFactory())
    assert template.tpe is DeviceType.GeneratorDevice
    block: Block = template.block
    assert len(block.state_vars) == 15
    assert len(block.diff_vars) == 15
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert set(block.external_mapping.keys()) == {
        VarPowerFlowReferenceType.Vm,
        VarPowerFlowReferenceType.Va,
        VarPowerFlowReferenceType.P,
        VarPowerFlowReferenceType.Q,
    }

    values: dict[int, float] = _solve_generator_init(block, vm, va, pg, qg)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-11)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-11)
    assert values[block.out_vars[0].uid] == pytest.approx(pg)
    assert values[block.out_vars[1].uid] == pytest.approx(qg)
    assert values[block.out_vars[2].uid] == pytest.approx(vm)


def test_ge_wt_wind_speed_step_response() -> None:
    """Increasing wind speed increases turbine mechanical power and accelerates rotor."""
    block: Block = build_ge_type3_wind_turbine_template(VarFactory()).block
    values: dict[int, float] = _solve_generator_init(
        block, 1.03, 0.00735136412, 1.62, -0.370492231185345,
    )
    # Increase Wind_Speed from 10.0 to 12.0 m/s (+20% -> +72.8% aerodynamic power).
    wind_var = block.in_vars[2]
    values[wind_var.uid] = 12.0
    for _ in range(len(block.algebraic_eqs) + 1):
        for eq in block.algebraic_eqs:
            # Update algebraic variables that depend on Wind_Speed (Pm, etc.).
            if isinstance(eq, BinOp) and eq.op == '-' and isinstance(eq.left, Var):
                values[eq.left.uid] = eq.right.eval_uid(values)
            else:
                pass
    # Turbine speed state (wt_x6) must have positive acceleration d(wt_x6)/dt > 0.
    x6_idx: int = next(i for i, v in enumerate(block.state_vars) if 'wt_x6_' in v.name)
    assert block.state_eqs[x6_idx].eval_uid(values) > 0.0
