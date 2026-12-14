# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL ESURRY (IEEE AC1A) template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.esurry import build_esurry_template
from VeraGridEngine.Utils.Symbolic.block import Block
from VeraGridEngine.Utils.Symbolic.symbolic import Const
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


def test_esurry_equilibrium_with_load_current() -> None:
    """ESURRY initializes at zero state derivative and algebraic residual with XADIFD > 0."""
    block: Block = build_esurry_template(
        VarFactory(), T_R=0.02, T_1=0.05, T_A=0.2, T_B=0.5, T_C=0.1, T_D=0.3,
    ).block
    # Set nonzero XADIFD to exercise invFEX and FEX consistency at equilibrium.
    block.init_eqs[block.in_vars[4]] = Const(1.5)
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)
    assert values[block.out_vars[0].uid] == pytest.approx(1.0)


def test_esurry_linearized_transfer_without_saturation() -> None:
    """Linearized ECOMP -> EFD transfer matches analytical AC1A loop at zero XADIFD."""
    t_r: float = 0.02
    t_a: float = 0.2
    t_b: float = 0.5
    t_e: float = 0.8
    k_10: float = 2.0
    k_16: float = 1.0
    k_e: float = 1.0
    k_f: float = 0.05
    t_f: float = 1.0
    block: Block = build_esurry_template(
        VarFactory(),
        T_R=t_r,
        T_1=0.0,
        T_A=t_a,
        T_B=t_b,
        T_C=0.0,
        T_D=0.0,
        T_E=t_e,
        K_10=k_10,
        K_16=k_16,
        K_F=k_f,
        T_F=t_f,
        S_EE_1=0.0,
        S_EE_2=0.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    freq: float = 0.4
    s: complex = 2j * np.pi * freq
    g_fwd: complex = -k_10 / (1.0 + s * t_r) * (1.0 + s * t_a) / (1.0 + s * t_b)
    h_fb: complex = k_e * (k_16 + k_f * s / (1.0 + s * t_f))
    expected: complex = g_fwd / (k_e + s * t_e + h_fb)
    assert linearized_response(block, values, 1.0, freq) == pytest.approx(expected, rel=1e-5, abs=1e-8)
