# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL PSS/E static Load RMS template."""
from __future__ import annotations

import math
import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.load_characteristics.load import (
    PsseLoadCharacteristic,
    build_load_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType, VarPowerFlowReferenceType
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_algebraic(block: Block, values: dict[int, float], vm: float) -> tuple[float, float, float, float]:
    """Evaluate ``(kP, kI, P, Q)`` for a given bus voltage magnitude."""
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = vm
    for _iteration in range(len(block.algebraic_eqs) + 1):
        for equation in block.algebraic_eqs:
            assert isinstance(equation, BinOp) and equation.op == "-" and isinstance(equation.left, Var)
            bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return (
        bindings[block.algebraic_vars[0].uid],
        bindings[block.algebraic_vars[1].uid],
        bindings[block.out_vars[0].uid],
        bindings[block.out_vars[1].uid],
    )


def test_openipsl_load_defaults_and_equilibrium() -> None:
    """Default template attaches as a LoadDevice and initializes at zero residual."""
    template: RmsModelTemplate = build_load_template(VarFactory())
    assert template.tpe == DeviceType.LoadDevice
    block: Block = template.block
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    assert set(block.external_mapping.keys()) == {
        VarPowerFlowReferenceType.Vm,
        VarPowerFlowReferenceType.Va,
        VarPowerFlowReferenceType.P,
        VarPowerFlowReferenceType.Q,
    }
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(0.01)
    assert values[block.out_vars[1].uid] == pytest.approx(0.0)


@pytest.mark.parametrize("vm,expected_kp", [
    (0.2, 2.0 * (0.2 / 0.7) ** 2),
    (0.5, 1.0 - 2.0 * ((0.5 - 0.7) / 0.7) ** 2),
    (0.8, 1.0),
    (1.0, 1.0),
])
def test_openipsl_load_characteristic_1_zip_regions(vm: float, expected_kp: float) -> None:
    """Characteristic 1 reproduces piecewise kP and ZIP scaling across voltage regions."""
    block: Block = build_load_template(
        VarFactory(),
        S_b=100e6,
        P_0=50e6,
        Q_0=20e6,
        v_0=1.0,
        a=complex(0.2, 0.3),
        b=complex(0.3, 0.5),
        PQBRAK=0.7,
        characteristic=PsseLoadCharacteristic.CHARACTERISTIC_1,
    ).block
    values: dict[int, float] = initialized_values(block)
    kp_val, ki_val, p_val, q_val = _eval_algebraic(block, values, vm)
    assert kp_val == pytest.approx(expected_kp, rel=1e-12, abs=1e-12)
    assert ki_val == pytest.approx(1.0, rel=1e-12, abs=1e-12)
    expected_p: float = 0.5 * (0.2 * vm + 0.3 * vm * vm + expected_kp * 0.5)
    expected_q: float = 0.2 * (0.3 * vm + 0.5 * vm * vm + expected_kp * 0.2)
    assert p_val == pytest.approx(expected_p, rel=1e-12, abs=1e-12)
    assert q_val == pytest.approx(expected_q, rel=1e-12, abs=1e-12)


@pytest.mark.parametrize("vm", [0.3, 0.6, 0.9])
def test_openipsl_load_characteristic_2(vm: float) -> None:
    """Characteristic 2 reproduces trigonometric kP and exponential kI."""
    block: Block = build_load_template(
        VarFactory(),
        S_b=100e6,
        P_0=40e6,
        Q_0=10e6,
        v_0=1.0,
        a=complex(0.5, 0.5),
        b=complex(0.0, 0.0),
        PQBRAK=0.7,
        characteristic=2,
    ).block
    values: dict[int, float] = initialized_values(block)
    kp_val, ki_val, p_val, q_val = _eval_algebraic(block, values, vm)
    expected_kp: float = (
        0.4881 - 0.4999 * math.cos(vm * 3.964) + 0.1389 * math.sin(vm * 3.964)
        if vm < 0.7
        else 1.0
    )
    expected_ki: float = (
        1.502 * 1.769 * (vm ** (1.769 - 1.0)) * math.exp(-1.502 * (vm ** 1.769))
        if vm < 0.5
        else 1.0
    )
    assert kp_val == pytest.approx(expected_kp, rel=1e-12, abs=1e-12)
    assert ki_val == pytest.approx(expected_ki, rel=1e-12, abs=1e-12)
    assert p_val == pytest.approx(0.4 * (0.5 * ki_val * vm + 0.5 * kp_val), rel=1e-12, abs=1e-12)
    assert q_val == pytest.approx(0.1 * (0.5 * ki_val * vm + 0.5 * kp_val), rel=1e-12, abs=1e-12)
