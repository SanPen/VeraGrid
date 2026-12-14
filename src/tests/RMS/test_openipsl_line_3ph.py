# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL Line_3Ph three-phase PI line template."""
from __future__ import annotations

import numpy as np

from VeraGridEngine.Devices.Dynamic.rms_template import RmsModelTemplate
from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.three_phase.line_3ph import build_line_3ph_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import BinOp, Var
from VeraGridEngine.enumerations import DeviceType
from tests.RMS.test_native_turbine_governors import initialized_values


def test_line_3ph_default_equilibrium() -> None:
    """The default Line_3Ph template builds and starts at zero algebraic residual.

    :return: None.
    """
    template: RmsModelTemplate = build_line_3ph_template(VarFactory())
    assert template.tpe == DeviceType.LineDevice
    block: Block = template.block
    assert len(block.in_vars) == 12
    assert len(block.out_vars) == 12
    assert len(block.algebraic_eqs) == 12
    assert len(block.state_vars) == 0

    values: dict[int, float] = initialized_values(block)
    residuals: list[float] = [eq.eval_uid(values) for eq in block.algebraic_eqs]
    np.testing.assert_allclose(residuals, 0.0, atol=1e-12)


def test_line_3ph_coupled_pi_admittance_equations() -> None:
    """Terminal currents match the 3x3 coupled complex PI admittance matrix.

    :return: None.
    """
    g_aa: float = 1.0
    b_aa: float = -10.0
    g_ab: float = 0.2
    b_ab: float = 1.5
    g_ac: float = 0.15
    b_ac: float = 1.2
    g_bb: float = 1.2
    b_bb: float = -9.5
    g_bc: float = 0.22
    b_bc: float = 1.3
    g_cc: float = 1.1
    b_cc: float = -9.8
    bs_aa: float = 0.05
    bs_ab: float = -0.01
    bs_ac: float = -0.008
    bs_bb: float = 0.055
    bs_bc: float = -0.012
    bs_cc: float = 0.048

    block: Block = build_line_3ph_template(
        VarFactory(),
        g_ser_aa=g_aa,
        b_ser_aa=b_aa,
        g_ser_ab=g_ab,
        b_ser_ab=b_ab,
        g_ser_ac=g_ac,
        b_ser_ac=b_ac,
        g_ser_bb=g_bb,
        b_ser_bb=b_bb,
        g_ser_bc=g_bc,
        b_ser_bc=b_bc,
        g_ser_cc=g_cc,
        b_ser_cc=b_cc,
        b_sht_aa=bs_aa,
        b_sht_ab=bs_ab,
        b_sht_ac=bs_ac,
        b_sht_bb=bs_bb,
        b_sht_bc=bs_bc,
        b_sht_cc=bs_cc,
    ).block

    values: dict[int, float] = initialized_values(block)
    v_in: np.ndarray = np.array([1.02 + 0.04j, -0.49 - 0.84j, -0.51 + 0.87j])
    v_out: np.ndarray = np.array([0.98 - 0.06j, -0.53 - 0.80j, -0.47 + 0.83j])

    for idx in range(3):
        values[block.in_vars[2 * idx].uid] = float(v_in[idx].real)
        values[block.in_vars[2 * idx + 1].uid] = float(v_in[idx].imag)
        values[block.in_vars[6 + 2 * idx].uid] = float(v_out[idx].real)
        values[block.in_vars[6 + 2 * idx + 1].uid] = float(v_out[idx].imag)

    for eq in block.algebraic_eqs:
        assert isinstance(eq, BinOp) and eq.op == "-" and isinstance(eq.left, Var)
        values[eq.left.uid] = eq.right.eval_uid(values)

    y_ser: np.ndarray = np.array([
        [complex(g_aa, b_aa), complex(g_ab, b_ab), complex(g_ac, b_ac)],
        [complex(g_ab, b_ab), complex(g_bb, b_bb), complex(g_bc, b_bc)],
        [complex(g_ac, b_ac), complex(g_bc, b_bc), complex(g_cc, b_cc)],
    ])
    y_sht: np.ndarray = np.array([
        [complex(0.0, bs_aa), complex(0.0, bs_ab), complex(0.0, bs_ac)],
        [complex(0.0, bs_ab), complex(0.0, bs_bb), complex(0.0, bs_bc)],
        [complex(0.0, bs_ac), complex(0.0, bs_bc), complex(0.0, bs_cc)],
    ])
    expected_in: np.ndarray = (y_ser + y_sht) @ v_in - y_ser @ v_out
    expected_out: np.ndarray = -y_ser @ v_in + (y_ser + y_sht) @ v_out

    actual_in: np.ndarray = np.array([
        complex(values[block.out_vars[0].uid], values[block.out_vars[1].uid]),
        complex(values[block.out_vars[2].uid], values[block.out_vars[3].uid]),
        complex(values[block.out_vars[4].uid], values[block.out_vars[5].uid]),
    ])
    actual_out: np.ndarray = np.array([
        complex(values[block.out_vars[6].uid], values[block.out_vars[7].uid]),
        complex(values[block.out_vars[8].uid], values[block.out_vars[9].uid]),
        complex(values[block.out_vars[10].uid], values[block.out_vars[11].uid]),
    ])
    np.testing.assert_allclose(actual_in, expected_in, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(actual_out, expected_out, rtol=1e-12, atol=1e-12)
