# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Line_2Ph two-phase PI line template."""
from __future__ import annotations

import numpy as np

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.line_2ph import build_line_2ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_line_2ph_default_equilibrium() -> None:
    """The default Line_2Ph template builds and starts at zero algebraic residual.

    :return: None.
    """
    template: RmsModelTemplate = build_line_2ph_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.in_vars) == 8
    assert len(block.out_vars) == 8
    assert len(block.algebraic_eqs) == 8
    assert len(block.state_vars) == 0

    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_line_2ph_coupled_pi_admittance_equations() -> None:
    """Terminal currents match the 2x2 coupled complex PI admittance matrix.

    :return: None.
    """
    g_aa: float = 1.1
    b_aa: float = -9.0
    g_ab: float = 0.25
    b_ab: float = 1.4
    g_bb: float = 1.3
    b_bb: float = -8.2
    bs_aa: float = 0.05
    bs_ab: float = -0.01
    bs_bb: float = 0.06

    block: Block = build_line_2ph_template(
        VarFactory(),
        g_ser_aa=g_aa,
        b_ser_aa=b_aa,
        g_ser_ab=g_ab,
        b_ser_ab=b_ab,
        g_ser_bb=g_bb,
        b_ser_bb=b_bb,
        b_sht_aa=bs_aa,
        b_sht_ab=bs_ab,
        b_sht_bb=bs_bb,
    ).block

    values: dict[int, float] = initialized_values(block)
    v_in: np.ndarray = np.array([1.01 + 0.05j, -0.48 - 0.85j])
    v_out: np.ndarray = np.array([0.96 - 0.07j, -0.52 - 0.81j])

    values[block.in_vars[0].uid] = float(v_in[0].real)
    values[block.in_vars[1].uid] = float(v_in[0].imag)
    values[block.in_vars[2].uid] = float(v_in[1].real)
    values[block.in_vars[3].uid] = float(v_in[1].imag)
    values[block.in_vars[4].uid] = float(v_out[0].real)
    values[block.in_vars[5].uid] = float(v_out[0].imag)
    values[block.in_vars[6].uid] = float(v_out[1].real)
    values[block.in_vars[7].uid] = float(v_out[1].imag)

    for eq in block.algebraic_eqs:
        assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
        values[eq.left.uid] = eq.right.eval_uid(values)

    y_ser: np.ndarray = np.array([
        [complex(g_aa, b_aa), complex(g_ab, b_ab)],
        [complex(g_ab, b_ab), complex(g_bb, b_bb)],
    ])
    y_sht: np.ndarray = np.array([
        [complex(0.0, bs_aa), complex(0.0, bs_ab)],
        [complex(0.0, bs_ab), complex(0.0, bs_bb)],
    ])
    expected_in: np.ndarray = (y_ser + y_sht) @ v_in - y_ser @ v_out
    expected_out: np.ndarray = -y_ser @ v_in + (y_ser + y_sht) @ v_out

    actual_in: np.ndarray = np.array([
        complex(values[block.out_vars[0].uid], values[block.out_vars[1].uid]),
        complex(values[block.out_vars[2].uid], values[block.out_vars[3].uid]),
    ])
    actual_out: np.ndarray = np.array([
        complex(values[block.out_vars[4].uid], values[block.out_vars[5].uid]),
        complex(values[block.out_vars[6].uid], values[block.out_vars[7].uid]),
    ])
    np.testing.assert_allclose(actual_in, expected_in, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(actual_out, expected_out, rtol=1e-12, atol=1e-12)
