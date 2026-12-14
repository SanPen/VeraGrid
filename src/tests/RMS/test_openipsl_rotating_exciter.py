# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
# SPDX-License-Identifier: MPL-2.0
"""Functional checks for the OpenIPSL RotatingExciter template."""
from __future__ import annotations

import math

import numpy as np
import pytest

from VeraGridEngine.Devices.Dynamic.var_factory import VarFactory
from VeraGridEngine.Templates.Rms.excitation_systems.rotating_exciter import (
    build_rotating_exciter_template,
)
from VeraGridEngine.Utils.Symbolic.block import Block
from tests.RMS.test_native_turbine_governors import initialized_values, linearized_response


@pytest.mark.parametrize('frequency', (0.05, 0.5, 2.0))
def test_rotating_exciter_unsaturated_response(frequency: float) -> None:
    """Check the unsaturated response across three frequencies.

    :param frequency: Excitation frequency in hertz.
    :return: None.
    """
    t_e: float = .8
    k_e: float = 1.25
    block: Block = build_rotating_exciter_template(VarFactory(), T_E=t_e, K_E=k_e, Efd0=1.).block
    values: dict[int, float] = initialized_values(block)
    expected: complex = 1. / (k_e + 2j * np.pi * frequency * t_e)
    assert linearized_response(block, values, values[block.in_vars[0].uid], frequency) == pytest.approx(
        expected, rel=1e-6, abs=1e-9)


def test_rotating_exciter_equilibrium_with_saturation() -> None:
    """At Efd0 = E_2, equilibrium input I_C equals E_2 * (K_E + S_EE_2)."""
    e_1: float = 5.25
    e_2: float = 7.0
    s_ee_1: float = 0.03
    s_ee_2: float = 0.1
    k_e: float = 1.0
    block: Block = build_rotating_exciter_template(
        VarFactory(), T_E=0.8, K_E=k_e, E_1=e_1, E_2=e_2, S_EE_1=s_ee_1, S_EE_2=s_ee_2, Efd0=e_2,
    ).block
    values: dict[int, float] = initialized_values(block)
    np.testing.assert_allclose([eq.eval_uid(values) for eq in block.state_eqs], 0.0, atol=1e-12)
    assert values[block.in_vars[0].uid] == pytest.approx(e_2 * (k_e + s_ee_2), rel=1e-9)


@pytest.mark.parametrize("frequency", (0.1, 1.0))
def test_rotating_exciter_saturated_linear_response(frequency: float) -> None:
    """Small-signal transfer includes quadratic saturation slope 2 * B * (Efd0 - A)."""
    t_e: float = 0.8
    k_e: float = 1.0
    e_1: float = 5.25
    e_2: float = 7.0
    s_ee_1: float = 0.03
    s_ee_2: float = 0.1
    efd0: float = 7.0

    ratio: float = math.sqrt((s_ee_1 * e_1) / (s_ee_2 * e_2))
    threshold: float = e_2 - (e_1 - e_2) / (ratio - 1.0)
    coeff: float = s_ee_2 * e_2 * (ratio - 1.0) ** 2 / (e_1 - e_2) ** 2
    effective_gain: float = k_e + 2.0 * coeff * (efd0 - threshold)

    block: Block = build_rotating_exciter_template(
        VarFactory(), T_E=t_e, K_E=k_e, E_1=e_1, E_2=e_2, S_EE_1=s_ee_1, S_EE_2=s_ee_2, Efd0=efd0,
    ).block
    values: dict[int, float] = initialized_values(block)
    s: complex = 2j * np.pi * frequency
    expected: complex = 1.0 / (effective_gain + s * t_e)
    assert linearized_response(block, values, values[block.in_vars[0].uid], frequency) == pytest.approx(
        expected, rel=1e-6, abs=1e-9,
    )
