# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Line_1Ph single-phase PI line template."""
from __future__ import annotations

import numpy as np

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.line_1ph import build_line_1ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_line_1ph_default_equilibrium() -> None:
    """The default Line_1Ph template builds and starts at zero algebraic residual.

    :return: None.
    """
    template: RmsModelTemplate = build_line_1ph_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.in_vars) == 4
    assert len(block.out_vars) == 4
    assert len(block.algebraic_eqs) == 4
    assert len(block.state_vars) == 0

    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_line_1ph_pi_admittance_equations() -> None:
    """Terminal currents match complex PI admittance equations for arbitrary voltages.

    :return: None.
    """
    g_ser: float = 1.2
    b_ser: float = -8.5
    b_sht: float = 0.04
    block: Block = build_line_1ph_template(
        VarFactory(),
        g_ser=g_ser,
        b_ser=b_ser,
        b_sht=b_sht,
    ).block

    values: dict[int, float] = initialized_values(block)
    v_in: complex = 1.02 + 0.08j
    v_out: complex = 0.97 - 0.11j
    values[block.in_vars[0].uid] = v_in.real
    values[block.in_vars[1].uid] = v_in.imag
    values[block.in_vars[2].uid] = v_out.real
    values[block.in_vars[3].uid] = v_out.imag

    for eq in block.algebraic_eqs:
        assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
        values[eq.left.uid] = eq.right.eval_uid(values)

    y_ser: complex = complex(g_ser, b_ser)
    y_sht: complex = complex(0.0, b_sht)
    expected_in: complex = (y_ser + y_sht) * v_in - y_ser * v_out
    expected_out: complex = -y_ser * v_in + (y_ser + y_sht) * v_out

    actual_in: complex = complex(values[block.out_vars[0].uid], values[block.out_vars[1].uid])
    actual_out: complex = complex(values[block.out_vars[2].uid], values[block.out_vars[3].uid])
    np.testing.assert_allclose([actual_in, actual_out], [expected_in, expected_out], rtol=1e-12, atol=1e-12)
