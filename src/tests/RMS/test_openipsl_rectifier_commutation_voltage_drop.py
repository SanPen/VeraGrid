# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL RectifierCommutationVoltageDrop template."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.rectifier_commutation_voltage_drop import (
    build_rectifier_commutation_voltage_drop_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values


def _eval_rectifier(block: Block, values: dict[int, float], v_ex: float, xadifd: float) -> float:
    """Evaluate EFD for supplied V_EX and XADIFD inputs.

    :param block: RectifierCommutationVoltageDrop symbolic block.
    :param values: Parameter bindings.
    :param v_ex: Internal exciter voltage.
    :param xadifd: Generator field current.
    :return: Delivered field voltage EFD.
    """
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = v_ex
    bindings[block.in_vars[1].uid] = xadifd
    for equation in block.algebraic_eqs:
        bindings[equation.left.uid] = equation.right.eval_uid(bindings)
    return bindings[block.out_vars[0].uid]


def test_rectifier_commutation_equilibrium() -> None:
    """Default template initializes with zero algebraic residual."""
    block: Block = build_rectifier_commutation_voltage_drop_template(VarFactory()).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.state_vars) == 0
    assert len(block.algebraic_vars) == len(block.algebraic_eqs)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


@pytest.mark.parametrize(
    "i_n,expected_fex",
    (
        (-0.5, 1.0),
        (0.0, 1.0),
        (0.2, 1.0 - 0.577 * 0.2),
        (0.6, math.sqrt(0.75 - 0.6 ** 2)),
        (0.85, 1.732 * (1.0 - 0.85)),
        (1.2, 0.0),
    ),
)
def test_rectifier_commutation_fex_regions(i_n: float, expected_fex: float) -> None:
    """Output EFD reproduces all five piecewise regions of OpenIPSL FEX."""
    k_c: float = 0.25
    v_ex: float = 2.0
    xadifd: float = i_n * v_ex / k_c
    block: Block = build_rectifier_commutation_voltage_drop_template(VarFactory(), K_C=k_c).block
    values: dict[int, float] = initialized_values(block)
    efd: float = _eval_rectifier(block, values, v_ex, xadifd)
    assert efd == pytest.approx(v_ex * expected_fex, rel=1e-9, abs=1e-12)
