# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL RotatingExciterWithDemagnetization template."""
from __future__ import annotations

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter_with_demagnetization import (
    build_rotating_exciter_with_demagnetization_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import (
    evaluate_controller,
    initialized_values,
    linearized_response,
)


def test_rotating_exciter_demag_equilibrium_and_response() -> None:
    """Exciter with demagnetization initializes with zero residuals and matches transfer."""
    t_e: float = 0.8
    k_e: float = 1.0
    k_d: float = 0.48
    block: Block = build_rotating_exciter_with_demagnetization_template(
        VarFactory(), T_E=t_e, K_E=k_e, K_D=k_d, Efd0=1.0,
    ).block
    values: dict[int, float] = initialized_values(block)
    assert len(block.in_vars) == 2
    assert len(block.out_vars) == 2
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.algebraic_eqs], 0.0, atol=1e-12)

    s: complex = 2j * np.pi * 0.5
    expected: complex = 1.0 / (k_e + s * t_e)
    assert linearized_response(block, values, values[block.in_vars[0].uid], 0.5) == pytest.approx(
        expected, rel=1e-6, abs=1e-9,
    )


def test_rotating_exciter_demag_effect_on_vfe_and_derivative() -> None:
    """Armature current XADIFD adds K_D * XADIFD to V_FE and reduces d(EFD)/dt."""
    t_e: float = 0.8
    k_e: float = 1.0
    k_d: float = 0.5
    efd0: float = 1.0
    xadifd: float = 2.0
    block: Block = build_rotating_exciter_with_demagnetization_template(
        VarFactory(), T_E=t_e, K_E=k_e, K_D=k_d, Efd0=efd0,
    ).block
    values: dict[int, float] = initialized_values(block)

    # Set XADIFD = 2.0 while holding I_C at equilibrium (1.0) and EFD = 1.0.
    bindings: dict[int, float] = dict(values)
    bindings[block.in_vars[0].uid] = k_e * efd0
    bindings[block.in_vars[1].uid] = xadifd
    for eq in block.algebraic_eqs:
        bindings[eq.left.uid] = eq.right.eval_uid(bindings)

    v_fe: float = bindings[block.out_vars[1].uid]
    deriv: float = block.state_eqs[0].eval_uid(bindings)
    assert v_fe == pytest.approx(k_e * efd0 + k_d * xadifd, rel=1e-9)
    assert deriv == pytest.approx((-k_d * xadifd) / t_e, rel=1e-9)
