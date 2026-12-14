# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Tests for the OpenIPSL PSAT ThreeWindingTransformer RMS template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.transformers.three_winding_transformer import (
    build_three_winding_transformer_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.enumerations import DeviceType


def _eval_3w_with_inputs(
    block: Block,
    vm1: float,
    va1: float,
    vm2: float,
    va2: float,
    vm3: float,
    va3: float,
) -> dict[int, float]:
    """Initialize all algebraic variables of the 3-winding transformer block.

    :param block: Symbolic DAE block of the 3-winding transformer.
    :param vm1: Terminal 1 voltage magnitude in p.u.
    :param va1: Terminal 1 voltage angle in rad.
    :param vm2: Terminal 2 voltage magnitude in p.u.
    :param va2: Terminal 2 voltage angle in rad.
    :param vm3: Terminal 3 voltage magnitude in p.u.
    :param va3: Terminal 3 voltage angle in rad.
    :return: Dictionary mapping variable UIDs to evaluated values.
    """
    values: dict[int, float] = dict()
    for var, const in block.parameters.items():
        values[var.uid] = const.eval_uid(values)

    inputs: tuple[float, ...] = (vm1, va1, vm2, va2, vm3, va3)
    for var, val in zip(block.in_vars, inputs):
        values[var.uid] = val

    for iteration in range(len(block.init_eqs) + 1):
        for var, expr in block.init_eqs.items():
            if var.uid not in values and all(item.uid in values for item in expr.get_vars()):
                values[var.uid] = expr.eval_uid(values)
            else:
                pass

    return values


def test_three_winding_transformer_defaults_and_equilibrium() -> None:
    """Default template builds and has zero algebraic residuals at initialization.

    :return: None.
    """
    templ = build_three_winding_transformer_template(VarFactory())
    assert templ.tpe == DeviceType.Transformer3WDevice
    block: Block = templ.block
    assert len(block.state_eqs) == 0

    values: dict[int, float] = _eval_3w_with_inputs(block, 1.0, 0.05, 0.99, 0.0, 0.98, -0.02)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_three_winding_transformer_star_power_flow_consistency() -> None:
    """Terminal powers match analytical star-equivalent nodal solution.

    :return: None.
    """
    r12: float = 0.01
    r13: float = 0.02
    r23: float = 0.015
    x12: float = 0.10
    x13: float = 0.12
    x23: float = 0.08
    m: float = 0.98

    templ = build_three_winding_transformer_template(
        VarFactory(),
        r12=r12,
        r13=r13,
        r23=r23,
        x12=x12,
        x13=x13,
        x23=x23,
        m=m,
    )
    block: Block = templ.block
    vm1, va1 = 1.02, 0.06
    vm2, va2 = 1.00, 0.01
    vm3, va3 = 0.98, -0.03

    values: dict[int, float] = _eval_3w_with_inputs(block, vm1, va1, vm2, va2, vm3, va3)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    z1: complex = 0.5 * complex(r12 + r13 - r23, x12 + x13 - x23)
    z2: complex = 0.5 * complex(r12 + r23 - r13, x12 + x23 - x13)
    z3: complex = 0.5 * complex(r23 + r13 - r12, x23 + x13 - x12)
    y1: complex = 1.0 / z1
    y2: complex = 1.0 / z2
    y3: complex = 1.0 / z3

    v1: complex = vm1 * np.exp(1j * va1)
    v2: complex = vm2 * np.exp(1j * va2)
    v3: complex = vm3 * np.exp(1j * va3)
    v0: complex = (y1 * (v1 / m) + y2 * v2 + y3 * v3) / (y1 + y2 + y3)

    i1: complex = y1 * (v1 / (m ** 2) - v0 / m)
    i2: complex = y2 * (v2 - v0)
    i3: complex = y3 * (v3 - v0)

    s1: complex = v1 * np.conj(i1)
    s2: complex = v2 * np.conj(i2)
    s3: complex = v3 * np.conj(i3)

    assert values[block.out_vars[0].uid] == pytest.approx(s1.real, rel=1e-10, abs=1e-12)
    assert values[block.out_vars[1].uid] == pytest.approx(s1.imag, rel=1e-10, abs=1e-12)
    assert values[block.out_vars[2].uid] == pytest.approx(s2.real, rel=1e-10, abs=1e-12)
    assert values[block.out_vars[3].uid] == pytest.approx(s2.imag, rel=1e-10, abs=1e-12)
    assert values[block.out_vars[4].uid] == pytest.approx(s3.real, rel=1e-10, abs=1e-12)
    assert values[block.out_vars[5].uid] == pytest.approx(s3.imag, rel=1e-10, abs=1e-12)
