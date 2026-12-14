# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional tests for GE Type 3 wind power aerodynamic conversion model."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.wind_generation.ge_type3_wind_power_model import (
    build_ge_type3_wind_power_model_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_wind_power(
        block: Block,
        values: dict[int, float],
        wind_speed: float,
        theta: float,
        omega: float,
) -> float:
    """Evaluate mechanical power output ``Pm`` for given wind, pitch, and speed.

    :param block: Wind_Power_Model symbolic block.
    :param values: Initialized parameter bindings.
    :param wind_speed: Wind speed input.
    :param theta: Pitch angle input.
    :param omega: Turbine speed input.
    :return: Mechanical power ``Pm``.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = wind_speed
    bindings[block.in_vars[1].uid] = theta
    bindings[block.in_vars[2].uid] = omega
    for _ in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == '-' and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_wind_power_model_default_equilibrium() -> None:
    """Default template builds and has zero algebraic residuals at initialization."""
    block: Block = build_ge_type3_wind_power_model_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)


def test_wind_power_model_cp_and_limiters() -> None:
    """Verify Cp evaluation, cubic wind scaling, and 0.1 lower limiters."""
    ki_val: float = 56.6
    kp_val: float = 0.00159
    block: Block = build_ge_type3_wind_power_model_template(
        VarFactory(), KI=ki_val, wndtge_kp=kp_val,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Normal operating point: Vw=10.0, Theta=0.0, omega=1.2 -> Lambda = 56.6 * 1.2 / 10.0 = 6.792.
    lam: float = ki_val * 1.2 / 10.0
    cp_expected: float = (
        -0.41909
        + 0.21808 * lam
        - 0.012406 * lam**2
        - 0.00013365 * lam**3
        + 0.000011524 * lam**4
    )
    pm_expected: float = kp_val * cp_expected * (10.0**3)
    assert _eval_wind_power(block, values, 10.0, 0.0, 1.2) == pytest.approx(pm_expected, rel=1e-12)

    # Zero wind speed gives zero mechanical power without division by zero.
    assert _eval_wind_power(block, values, 0.0, 0.0, 1.2) == pytest.approx(0.0, abs=1e-12)

    # Very high wind speed clamps Lambda at 0.1 via limiter2.
    lam_min: float = 0.1
    cp_min_lam: float = (
        -0.41909
        + 0.21808 * lam_min
        - 0.012406 * lam_min**2
        - 0.00013365 * lam_min**3
        + 0.000011524 * lam_min**4
    )
    pm_high_wind: float = kp_val * cp_min_lam * (1000.0**3)
    assert _eval_wind_power(block, values, 1000.0, 0.0, 1.2) == pytest.approx(pm_high_wind, rel=1e-12)
